"""Simulations, not Windows or Unreal tests. Requires local originals for Quentin."""
import sys,os,struct,json,tempfile,hashlib,zlib,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'launcher/payload'))
import beta as b,core as c,gamepak as g,pakformat as pf,fontops as f,discovery as d,quentin as q
base=Path(sys.argv[1]);qfile=Path(sys.argv[2]);fontpath=Path(sys.argv[3]);orig=base.read_bytes();qr=qfile.read_bytes();localfont,_=f.make_font(fontpath,fontpath,'Regular',400,False,'Test')
assert f.sha(orig)==g.ORIGINAL_LOC_SHA and f.sha(qr)==g.QUENTIN_SHA
# Network replaced with exact local fixture; cache deterministic conversion for transaction tests.
import quentin_source as qs, functools
offline=tempfile.TemporaryDirectory(); os.environ['HELA_CZ_OFFLINE_DIR']=offline.name; (Path(offline.name)/'quentin-verified.otf').write_bytes(qr[4:-4])
import socket
def no_net(*args,**kwargs):raise AssertionError('Network is forbidden in offline tests')
socket.create_connection=no_net
assert qs.get(Path(offline.name))==qr
q.make_truetype=functools.lru_cache(maxsize=2)(q.make_truetype)
originalpak=pf.build_pak({g.QUENTIN:qr,g.LOC:orig})
P=f.P;S=pf.S;H=pf.sha1
passed=[]
def ok(label):passed.append(label);print('PASS',label,flush=True)
def fail(fn):
 try:fn()
 except Exception:return
 raise AssertionError('Expected failure')
def compressed_fixture(raw):
 name=g.QUENTIN;compressed=zlib.compress(raw);start=73
 data=P('QQQI',0,len(compressed),len(raw),1)+H(compressed)+P('IQQBI',1,start,start+len(compressed),0,len(raw))+compressed
 enc=P('IIIII',(1<<31)|(1<<30)|(1<<29)|(1<<23)|(1<<6)|63,len(raw),0,len(raw),len(compressed))
 hi=P('I',1)+pf.pathhash(name)+P('II',0,0)
 folder,filename=name.rsplit('/',1);di=P('I',1)+S(folder+'/')+P('I',1)+S(filename)+P('i',0)
 ix=len(data);sz=114+len(enc);hp=ix+sz;dp=hp+len(hi)
 idx=S('../../../')+P('IQIQQ',1,0,1,hp,len(hi))+H(hi)+P('IQQ',1,dp,len(di))+H(di)+P('I',len(enc))+enc+bytes(4)
 footer=bytes(17)+pf.MAGIC+P('IQQ',11,ix,len(idx))+H(idx)+b'Zlib'.ljust(32,b'\0')+bytes(128)
 return data+idx+hi+di+footer
with tempfile.TemporaryDirectory() as td:
 root=Path(td);p=root/'Games/Hela/Content/Hela/Content/Paks';p.mkdir(parents=True);game=p/'Hela-WinGDK.pak';game.write_bytes(originalpak);mods=p/'~mods';mods.mkdir();other=mods/'OtherMod.pak';other.write_bytes(b'other')
 assert d.find_paks(root/'Games/Hela')==p and p in d.candidates([root],[]);ok('Game Pass discovery: drive / Games / Hela')
 steam=root/'Steam';steam.mkdir();lib=root/'OtherDisk';(steam/'steamapps').mkdir();(steam/'steamapps/libraryfolders.vdf').write_text('"libraryfolders" { "1" { "path" "'+str(lib)+'" } }');sp=lib/'steamapps/common/Hela/Hela/Content/Paks';sp.mkdir(parents=True);(sp/'Hela-Windows.pak').write_bytes(originalpak);(lib/'steamapps/appmanifest_3161310.acf').write_text('"AppState" { "installdir" "Hela" }');assert sp in d.candidates([], [steam]);ok('Steam VDF and appmanifest discovery (synthetic)')
 assert g.verified(game,g.LOC)==orig and g.verified(game,g.QUENTIN)==qr;ok('Read-only PAK extraction, exact original source hashes')
 z=root/'compressed.pak';z.write_bytes(compressed_fixture(qr));assert g.verified(z,g.QUENTIN)==qr;ok('Zlib-compressed entry extraction (synthetic)')
 damaged=bytearray(originalpak);damaged[-205]=1;z.write_bytes(damaged);fail(lambda:g.extract(z,g.QUENTIN));ok('Encrypted PAK refused')
 z.write_bytes(pf.build_pak({g.LOC:b'other build'}));fail(lambda:g.verified(z,g.LOC));ok('Changed original localization refused')
 f.create_fonts=lambda *args:({k:localfont for k in c.FONTS},[])
 assert b.install(p,True);rec,payload=b.current(p);qbytes=payload[c.Q];assert qbytes==q.make_truetype(qr)[0];assert payload[c.LOC]==b.loc();ok('Clean install, local Quentin, all Czech characters validated')
 before=c.signatures(mods,c.STEM);assert b.install(p,True) and c.signatures(mods,c.STEM)==before;ok('Existing standalone v0.9 no-op, fonts and archives byte identical')
 assert not any((mods/(c.LEGACY+'.'+x)).exists() for x in c.EXTS);assert other.read_bytes()==b'other';assert game.read_bytes()==originalpak;ok('Original archive and unrelated mod unchanged')
 # Simulate previously installed v0.8 text with preserved fonts, using trusted fixture journal.
 oldloc=payload[c.LOC];oldpayload=dict(payload);oldpayload[c.LOC]=b'old translation fixture';target=c.paths(mods,c.STEM)['pak'];target.write_bytes(pf.build_pak(oldpayload));r=b.record(p);r['new']['pak']=c.digest(target);c.save_json(b.journal(p),r);oldhash=r['new']['pak'];assert b.install(p,True);newrec,newpayload=b.current(p);assert newpayload[c.LOC]==oldloc and all(newpayload[k]==v for k,v in oldpayload.items() if k!=c.LOC);assert newrec['new']['ucas']==r['new']['ucas'] and newrec['new']['utoc']==r['new']['utoc'];assert any(c.digest(x)==oldhash for x in c.root_for(p).glob('update-*/previous.pak'));ok('Transactional localization update preserves seven font entries and companions')
 # Failed replacement: record created, new file inaccessible.
 target.write_bytes(pf.build_pak(oldpayload));r=b.record(p);r['new']['pak']=c.digest(target);c.save_json(b.journal(p),r);expected=c.signatures(mods,c.STEM);replace=c.os.replace
 def block(src,dst):
  if Path(dst)==target:raise PermissionError('synthetic blocked target')
  return replace(src,dst)
 c.os.replace=block
 try:fail(lambda:b.install(p,True))
 finally:c.os.replace=replace
 assert c.signatures(mods,c.STEM)==expected and not b.pending(p).exists();ok('Blocked update: exact rollback, journal restored')
 # Simulate failure after replacing PAK, before new journal commit.
 before=c.signatures(mods,c.STEM);save=c.save_json;done=[False]
 def badsave(path,rec):
  if path==b.journal(p) and not done[0]:done[0]=True;raise OSError('synthetic journal failure')
  return save(path,rec)
 c.save_json=badsave
 try:fail(lambda:b.install(p,True))
 finally:c.save_json=save
 assert c.signatures(mods,c.STEM)==before and not b.pending(p).exists();ok('Failed journal commit after write: exact rollback')
 # Verify altered target fails closed on uninstall.
 clean=target.read_bytes();target.write_bytes(clean+b'bad');fail(lambda:b.remove(p));assert target.read_bytes()==clean+b'bad';target.write_bytes(clean);ok('Changed mod never overwritten/deleted')
 b.remove(p);assert not c.signatures(mods,c.STEM) and other.read_bytes()==b'other' and game.read_bytes()==originalpak;ok('Uninstall restores clean original state')
 assert not b.install(p,False);assert c.Q not in b.current(p)[1];b.remove(p);ok('No Quentin permission: original font not extracted or replaced')
 # Concurrent operation check.
 with b.operation_lock(p):fail(lambda:b.install(p,False))
 ok('Concurrent operation rejected')
 game.write_bytes(pf.build_pak({g.LOC:b'changed version'}));fail(lambda:b.install(p,False));ok('Unknown source rejected by default')
 # Actual local font patch must not alter all other glyphs: q.make_font includes outline/width roundtrip.
 assert len(q.make_font(qr)[1])==14;ok('Quentin: all 14 glyphs created, previous outlines and advances checked')
result={'passed':passed,'count':len(passed),'fixture':'Synthetic PAKs using locally supplied exact export; DejaVu Serif substitute in place of downloaded Lora. No original full game archive.','platform':'Linux simulation','windows_tested':False,'unreal_tested':False,'network_blocked':True,'steam_game_tested':False,'python_runtime':'not executed on Windows','fontTools':__import__('fontTools').__version__}
Path(__file__).with_name('QA.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print('TOTAL',len(passed))
