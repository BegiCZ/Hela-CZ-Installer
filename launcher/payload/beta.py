"""Install/update/repair orchestration. Local only, preserves existing backup."""
import io,json,os,uuid,tempfile,struct
from contextlib import contextmanager
from pathlib import Path
import core as c
import discovery as d
import gamepak as g
import fontops as f
import quentin as q
import quentin_source as qs
VERSION='0.9 Beta'

def check(ok,msg):c.check(ok,msg)

def journal(paks):return c.root_for(paks)/'installation.json'
def pending(paks):return c.root_for(paks)/'update-pending.json'

def record(paks):
    p=journal(paks);check(p.is_file(),'Instalace není evidována.');r=json.loads(p.read_text(encoding='utf-8'));check(r.get('format')==1 and r.get('status')=='installed','Předchozí instalace není dokončena. Použij obnovu.');return r

def current(paks):
    rec=record(paks); mods=paks/'~mods';check(c.signatures(mods,c.STEM)==rec['new'],'Soubory českého modu byly změněny nebo chybějí; nebudou přepsány.');check(not c.signatures(mods,c.LEGACY),'Vedle nové češtiny se objevil starší mod; nebude změněn.');return rec,c.parse_pak(c.paths(mods,c.STEM)['pak'].read_bytes())['payload']

def known_source(paks):
    p,platform=d.original(paks)
    try:g.verified(p,g.LOC);return platform,True,'SHA-256 původní lokalizace odpovídá ověřenému exportu.'
    except (OSError,ValueError,UnicodeError,OverflowError,struct.error) as e:return platform,False,str(e)


def font_from_source(paks,log=print):
    raw=qs.get(c.root_for(paks)/'font-cache',log)
    font,report=q.make_truetype(raw)
    log('Quentin: originál SHA-256 '+report['original_sha256'])
    log('Quentin: 14 znaků doplněno; nový TrueType SHA-256 '+report['patched_sha256'])
    log('Quentin: maximální rozdíl obrysových mezí '+str(round(report['max_bounds_delta'],3))+' / 1000 jednotek; šířky posunu zachovány.')
    return font

def verify_installed(paks,log=print,expected_quentin=None):
    rec,payload=current(paks);c.validate_payloads(payload)
    if expected_quentin is not None:
        check(payload.get(c.Q)==expected_quentin,'Instalovaný Quentin se liší od připravené ověřené opravy.')
    if c.Q in payload:
        from fontTools.ttLib import TTFont
        raw=payload[c.Q];font=TTFont(io.BytesIO(raw[4:4+f.U(raw)]));glyph=font.getBestCmap().get(0x011b)
        check(glyph is not None,'V instalovaném Quentinu chybí ě.')
        log('Ověřen skutečný záznam Quentin.ufont v PAK: '+c.sha(raw)+'; '+('TrueType' if 'glyf' in font else 'OpenType/CFF')+'; U+011B = '+glyph)
    return c.Q in payload

def loc():
    b=(c.HERE/'Hela_CS_v09.locres').read_bytes();check(c.sha(b)==c.LOC_SHA and len(b)<=c.SLOT,'Poškozená lokalizace.');return b.ljust(c.SLOT,b'\0')

def clean_payload(paks,fix,log,legacy=None):
    # Existing verified fonts only reused locally. Font sources are bundled for offline use.
    payload=c.make_payloads(paks,None,log,legacy)
    if fix:
        log('Získávám ověřený originální Quentin pouze pro lokální úpravu.');payload[c.Q]=font_from_source(paks,log)
    c.validate_payloads(payload);return payload

def recover_update(paks,log=print):
    c.closed();p=pending(paks)
    if not p.exists():return False
    r=json.loads(p.read_text(encoding='utf-8'));old=r['old'];new=r['new'];name=r['backup'];check(name.startswith('update-') and Path(name).name==name,'Neplatná cesta zálohy aktualizace.')
    backup=c.root_for(paks)/name/'previous.pak';check(c.digest(backup)==old['new']['pak'],'Záloha aktualizace je poškozená.')
    mods=paks/'~mods';actual=c.signatures(mods,c.STEM);check(set(actual)==set(c.EXTS),'Neúplný aktuální mod; nutná ruční kontrola.');check(all(actual[e]==old['new'][e]==new['new'][e] for e in ('ucas','utoc')),'Doprovodný archiv byl změněn.')
    check(actual['pak'] in (old['new']['pak'],new['new']['pak']),'PAK byl cizím způsobem změněn.')
    if actual['pak']!=old['new']['pak']:c.safe_write(c.paths(mods,c.STEM)['pak'],backup.read_bytes())
    check(c.signatures(mods,c.STEM)==old['new'],'Obnova aktualizace selhala.');c.save_json(journal(paks),old);p.unlink();log('Nedokončená aktualizace vrácena.');return True

def update(paks,fix,log=print):
    c.closed();check(not pending(paks).exists(),'Nedokončená aktualizace. Nejprve použij obnovu.');old,payload=current(paks);oldpayload=dict(payload)
    payload[c.LOC]=loc()
    if fix:payload[c.Q]=font_from_source(paks,log)
    c.validate_payloads(payload)
    if payload==oldpayload:log('Již nainstalována stejná česká data. Beze změny.');return verify_installed(paks,log,payload.get(c.Q) if fix else None)
    result=c.build_pak(payload);mods=paks/'~mods';root=c.root_for(paks);folder=root/('update-'+uuid.uuid4().hex);folder.mkdir();path=c.paths(mods,c.STEM)['pak'];backup=folder/'previous.pak';backup.write_bytes(path.read_bytes());check(c.digest(backup)==old['new']['pak'],'Chyba zálohy aktualizace.')
    new=dict(old);new['new']=dict(old['new']);new['new']['pak']=c.sha(result);new['release']=VERSION
    stage=folder/'new.pak';stage.write_bytes(result);check(c.digest(stage)==new['new']['pak'],'Chyba přípravy aktualizace.')
    check(c.signatures(mods,c.STEM)==old['new'],'Mod se mezitím změnil.');c.save_json(pending(paks),{'old':old,'new':new,'backup':folder.name})
    try:
        c.closed();check(c.signatures(mods,c.STEM)==old['new'],'Mod se mezitím změnil.');os.replace(stage,path);check(c.signatures(mods,c.STEM)==new['new'],'Chyba kontroly aktualizace.');c.save_json(journal(paks),new);pending(paks).unlink()
    except Exception:
        try:recover_update(paks,log)
        except Exception as e:log('Automatická obnova nedokončena: '+str(e)+'; záloha: '+str(folder))
        raise
    log('Aktualizováno. Předchozí PAK uložen: '+str(backup));return verify_installed(paks,log,payload.get(c.Q) if fix else None)

def _install(paks,fix,log=print,allow_unknown=False):
    c.closed();check(not pending(paks).exists(),'Nedokončená aktualizace. Nejprve použij obnovu.')
    if journal(paks).exists():return update(paks,fix,log)
    legacy=c.preflight(paks)
    if not legacy:
        platform,verified,reason=known_source(paks);log(platform+'; '+reason)
        check(verified or (allow_unknown and 'Jiná verze původního souboru' not in reason),'Původní verze hry není ověřena nebo se liší; instalace zastavena.')
    payload=clean_payload(paks,fix,log,legacy);result=c.build_set(payload);c.install_prepared(paks,result,legacy[0] if legacy else {},log);return verify_installed(paks,log,payload.get(c.Q) if fix else None)

def _remove(paks,log=print):
    if pending(paks).exists():recover_update(paks,log);return 'Nedokončená aktualizace vrácena; čeština zůstala nainstalována. Pro odinstalování spusť znovu.'
    c.uninstall(paks,log);return 'Obnoven přesný stav před instalací samostatného českého modu.'

@contextmanager
def operation_lock(paks):
    root=c.root_for(paks);root.mkdir(parents=True,exist_ok=True)
    with (root/'installer.lock').open('a+b') as handle:
        handle.seek(0,2)
        if handle.tell()==0:handle.write(b'0');handle.flush()
        handle.seek(0)
        if os.name=='nt':
            import msvcrt
            try:msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e:raise ValueError('Jiný instalátor právě pracuje.') from e
            try:yield
            finally:handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except OSError as e:raise ValueError('Jiný instalátor právě pracuje.') from e
            try:yield
            finally:fcntl.flock(handle,fcntl.LOCK_UN)

def install(paks,fix,log=print,allow_unknown=False):
    with operation_lock(paks):return _install(paks,fix,log,allow_unknown)

def remove(paks,log=print):
    with operation_lock(paks):return _remove(paks,log)
