# -*- coding: utf-8 -*-
"""Independent local Hela CZ beta installer. Uses locally packaged verified font sources."""
import os,sys,json,shutil,subprocess,uuid,io,struct
from pathlib import Path
import fontops as f
from pakformat import build_pak,parse_pak
HERE=Path(__file__).resolve().parent
STEM='pakchunk99-HelaCZ_P'; LEGACY='pakchunk99-HelaThai_P'; EXTS=('pak','ucas','utoc')
LOC='Hela/Content/Localization/Game/en/Game.locres'; Q=f.PREFIX+'Quentin.ufont'
FONTS={f.PREFIX+'ASL'+s+'.ufont' for s in f.STYLES}
LOC_SHA='95A94E04ACEED262F4B3BEFA336D8AF4C9BFEB0C404718CD333DCA1A9C724714'
SLOT=585417; PAD_SHA='61239B77F358DA1A53CB609744CD9BBEBDDFB5EC41744C2C4032272DACF9FC8D'
# Wrapper metadata for each Unreal font face; contains no font data.
TAILS={f.PREFIX+'ASL'+s+'.ufont': (b'\1'+bytes(19) if s in ('Regular','Bold') else bytes(4)) for s in f.STYLES}

def check(ok,msg):
    if not ok: raise ValueError(msg)

def sha(x):return f.sha(x)
def digest(path):
    import hashlib
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest().upper() if hasattr(hashlib,'file_digest') else sha(stream.read())
def paths(d,stem):return {e:d/(stem+'.'+e) for e in EXTS}
def signatures(d,stem):return {e:digest(p) for e,p in paths(d,stem).items() if p.is_file()}
def safe_write(path,data):
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:tmp.write_bytes(data); os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
def save_json(path,record):safe_write(path,json.dumps(record,indent=2,ensure_ascii=False).encode('utf-8'))
def root_for(paks):return paks.parent/'Hela_CZ_Installer_Backup'
from discovery import find_paks
def closed():
    if os.name=='nt':
        import csv
        r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,check=True, text=True,errors='replace',creationflags=0x08000000)
        names=[row[0].lower() for row in csv.reader(r.stdout.splitlines()) if row]
        check(not any(n in ('hela.exe','fmodel.exe') or (n.startswith('hela-') and n.endswith('.exe')) for n in names),'Ukonči hru Hela a FModel, potom zkus znovu.')

def get_legacy(paks):
    mods=paks/'~mods'; sig=signatures(mods,LEGACY)
    if not sig:return None
    check(len(sig)==3,'Nekompletní starší mod. Nejprve obnov funkční stav.')
    found=False
    for parent in list(paks.parents)[:5]:
        path=parent/'Hela_CZ_backups/v090-known.json'
        if path.is_file():
            try:
                rec=json.loads(path.read_text(encoding='utf-8'))
                if any(isinstance(x,dict) and x.get('new')==sig for x in rec.values()): found=True;break
            except (OSError,ValueError):pass
    check(found,'Nalezen cizí nebo neověřený mod HelaThai. Nebude přepsán. Odinstaluj jej samostatně.')
    a=parse_pak(paths(mods,LEGACY)['pak'].read_bytes()); check(sha(a['payload'][LOC])==PAD_SHA and FONTS|{Q}<=set(a['payload']),'Starší mod není očekávaná v0.9.')
    return sig,{k:a['payload'][k] for k in FONTS|{Q}}

def make_payloads(paks,quentin=None,log=print,existing=None):
    loc=(HERE/'Hela_CS_v09.locres').read_bytes();check(sha(loc)==LOC_SHA,'Poškozená lokalizační data.')
    payload={LOC:loc.ljust(SLOT,b'\0')}; check(sha(payload[LOC])==PAD_SHA,'Chyba lokalizace')
    if existing is not None:
        log('Používám místní, již nainstalovanou Loru a opravený Quentin v0.9.')
        payload.update(existing[1]);
    else:
        log('Používám přibalenou Loru a referenční písmo (OFL).')
        fonts,report=f.create_fonts('Lora',root_for(paks)/'font-cache')
        for k,b in fonts.items():payload[k]=f.P('I',len(b))+b+TAILS[k]
        if quentin:
            import quentin as q
            log('Doplňuji 14 znaků do místní kopie Quentinu (soukromý test).')
            payload[Q],_=q.make_font(Path(quentin).read_bytes())
    validate_payloads(payload)
    return payload

def validate_payloads(payload):
    from fontTools.ttLib import TTFont
    check(set(payload) in ({LOC}|FONTS,{LOC}|FONTS|{Q}),'Neočekávané položky')
    check(sha(payload[LOC])==PAD_SHA,'Nesprávný překlad')
    for k in set(payload)-{LOC}:
        b=payload[k]; n=f.U(b); check(n+4<len(b),'Neplatný font'); font=TTFont(io.BytesIO(b[4:4+n]));check(set(map(ord,f.CZ[:-6]))<=set(font.getBestCmap()),'Chybí český znak: '+k)
        if k!=Q:check(b[4+n:]==TAILS[k] and 'glyf' in font,'Neplatný fontový obal')
        else:check(b[4+n:]==bytes(4) and ('CFF ' in font or 'glyf' in font),'Neplatný Quentin')

def build_set(payload):
    validate_payloads(payload)
    toc=(HERE/'empty.utoc').read_bytes(); cas=(HERE/'empty.ucas').read_bytes()
    check(sha(toc)=='EA8AB6A2921E99FC95E51CA720DB60FAD4E3091CEF4F6CEFE830A971EA624798' and sha(cas)=='055D8E650A8DC09C9C1973D6013C2B76013D69AD205DB14B147A44A83CE546DA','Poškozené pomocné archivy')
    return {'pak':build_pak(payload),'utoc':toc,'ucas':cas}

def preflight(paks):
    mods=paks/'~mods'; root=root_for(paks); journal=root/'installation.json'
    check(not journal.exists(),'Tento instalátor již eviduje instalaci nebo nedokončenou operaci. Nejdřív použij Odinstalovat / obnovit.')
    check(not signatures(mods,STEM) and not any(p.exists() for p in paths(mods,STEM).values()),'Cílové soubory již existují; nebudou přepsány.')
    return get_legacy(paks)

def install(paks,quentin=None,log=print):
    closed(); legacy=preflight(paks); root=root_for(paks); root.mkdir(parents=True,exist_ok=True)
    payload=make_payloads(paks,quentin,log,legacy); result=build_set(payload)
    install_prepared(paks,result,legacy[0] if legacy else {},log)
    return Q in payload

def install_prepared(paks,result,old,log=print):
    closed(); mods=paks/'~mods'; root=root_for(paks); root.mkdir(parents=True,exist_ok=True); journal=root/'installation.json'
    check(not journal.exists() and not any(p.exists() for p in paths(mods,STEM).values()),'Instalace již existuje')
    check(signatures(mods,LEGACY)==old,'Původní mod se mezitím změnil')
    run=root/('backup-'+uuid.uuid4().hex);run.mkdir(); staged=run/'staged';staged.mkdir(); backup=run/'previous';backup.mkdir()
    for e,b in result.items():paths(staged,STEM)[e].write_bytes(b)
    new={e:sha(b) for e,b in result.items()};check(signatures(staged,STEM)==new,'Chyba přípravy')
    for e in old:shutil.copyfile(paths(mods,LEGACY)[e],paths(backup,LEGACY)[e])
    check(signatures(backup,LEGACY)==old,'Chyba zálohy')
    record={'format':1,'run':run.name,'new':new,'old':old,'status':'pending'};save_json(journal,record)
    try:
        closed();check(signatures(mods,LEGACY)==old,'Původní mod se změnil')
        mods.mkdir(parents=True,exist_ok=True)
        for e in old:paths(mods,LEGACY)[e].unlink()
        for e in EXTS:
            dst=paths(mods,STEM)[e];check(not dst.exists(),'Cílový soubor se mezitím objevil');os.replace(paths(staged,STEM)[e],dst)
        check(signatures(mods,STEM)==new and not signatures(mods,LEGACY),'Kontrola po instalaci selhala')
        record['status']='installed';save_json(journal,record)
    except Exception:
        try: uninstall(paks,log)
        except Exception as recovery:log('Obnova vyžaduje zásah: '+str(recovery)+'; záloha: '+str(run))
        raise
    log('Instalace dokončena. Záloha: '+str(run))

def uninstall(paks,log=print):
    closed(); mods=paks/'~mods';root=root_for(paks);journal=root/'installation.json';check(journal.is_file(),'Není evidována instalace tohoto prototypu.')
    rec=json.loads(journal.read_text(encoding='utf-8'));name=rec['run'];check(name.startswith('backup-') and Path(name).name==name,'Neplatný záznam zálohy');backup=root/name/'previous'
    new,old=rec['new'],rec['old'];check(set(new)==set(EXTS) and set(old) in (set(),set(EXTS)),'Neplatný záznam')
    check(signatures(backup,LEGACY)==old,'Záloha neodpovídá kontrolním součtům')
    check(not any(p.exists() and not p.is_file() for stem in (STEM,LEGACY) for p in paths(mods,stem).values()),'Neočekávaná složka v místě archivu; nebude změněna.')
    actual=signatures(mods,STEM);before=signatures(mods,LEGACY)
    check(all(new.get(e)==x for e,x in actual.items()),'Cílový mod byl změněn; nebude odstraněn.')
    check(all(old.get(e)==x for e,x in before.items()),'Původní mod byl změněn; nebude přepsán.')
    for e in actual:paths(mods,STEM)[e].unlink()
    for e in old:
        dst=paths(mods,LEGACY)[e]
        if not dst.exists():safe_write(dst,paths(backup,LEGACY)[e].read_bytes())
    check(not signatures(mods,STEM) and signatures(mods,LEGACY)==old,'Obnova nedokončena; spusť ji znovu.')
    journal.unlink();log('Obnoveno přesně do stavu před instalací. Záloha ponechána.')
