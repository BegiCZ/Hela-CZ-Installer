"""Read only two known files from unencrypted v10/v11 UE PAKs.
Format references: repak documentation and public format implementation.
No encryption keys. Only Zlib and Gzip; no Oodle dependency.
"""
import io,struct,hashlib,zlib
from pathlib import Path
MAGIC=b'\xe1\x12\x6f\x5a'
MAXINDEX=64*1024*1024; MAXFILE=8*1024*1024
ORIGINAL_LOC_SHA='D316CFB687D4DFF74E70AD4A8D05C9DC73469279A89AC46B04667762D8BB6464'
QUENTIN_SHA='FE63ABBE731969BA70B77851C3B29EB8D59E941F5BD737C661A4B383666FF0D0'
QUENTIN='Hela/Content/SH/UI/Style/Fonts/Quentin.ufont'
LOC='Hela/Content/Localization/Game/en/Game.locres'

def check(ok,msg):
    if not ok: raise ValueError(msg)

def take(f,n):
    check(0<=n<=MAXINDEX,'Neplatná délka PAK'); b=f.read(n); check(len(b)==n,'Neúplná data PAK');return b

def num(f,fmt): return struct.unpack('<'+fmt,take(f,struct.calcsize('<'+fmt)))[0]

def string(f):
    n=num(f,'i');check(abs(n)<=16384,'Neplatný název PAK')
    if n==0:return ''
    if n>0:
        b=take(f,n);check(b[-1:]==b'\0','Neukončený název PAK');return b[:-1].decode('utf-8',errors='strict')
    b=take(f,-n*2);check(b[-2:]==b'\0\0','Neukončený název PAK');return b[:-2].decode('utf-16-le',errors='strict')

def extract(path,target):
    check(target in (LOC,QUENTIN),'Nepovolený soubor')
    path=Path(path); size=path.stat().st_size
    check(size>=221,'Neplatný PAK')
    with path.open('rb') as f:
        footer_off=size-221;f.seek(footer_off);foot=take(f,221)
        check(foot[17:21]==MAGIC,'Neznámá patička PAK');check(foot[16]==0,'Šifrovaný index: nepodporováno')
        ver,ix,sz=struct.unpack_from('<IQQ',foot,21);check(ver in (10,11),'Nepodporovaná verze PAK')
        methods=[foot[61+i*32:93+i*32].split(b'\0',1)[0].decode('ascii').lower() for i in range(5)]
        def read_at(off,n,limit=MAXINDEX):
            check(0<=off<=footer_off and 0<=n<=limit and off+n<=footer_off,'Neplatný rozsah PAK');f.seek(off);return take(f,n)
        def index(off,n,digest):
            b=read_at(off,n);check(hashlib.sha1(b).digest()==digest,'Nesouhlasí kontrolní součet indexu PAK');return b
        idx=io.BytesIO(index(ix,sz,foot[41:61]));mount=string(idx);check(mount.startswith('../../../'),'Neznámá cesta PAK')
        count=num(idx,'I');check(count<=2_000_000,'Příliš mnoho záznamů');num(idx,'Q')
        if num(idx,'I'):take(idx,36)
        check(num(idx,'I')==1,'Chybí adresářový index PAK')
        di=io.BytesIO(index(num(idx,'Q'),num(idx,'Q'),take(idx,20)))
        encoded=take(idx,num(idx,'I'));found=[]
        dirs=num(di,'I');check(dirs<=count+1000,'Neplatný počet adresářů')
        for _ in range(dirs):
            directory=string(di).lstrip('/');n=num(di,'I');check(n<=count,'Neplatný počet souborů')
            for _ in range(n):
                name=string(di);offset=num(di,'i')
                joined=(mount[len('../../../'):]+directory+name).replace('\\','/').lstrip('/')
                if joined.casefold()==target.casefold() and offset!=-2147483648:found.append(offset)
        check(len(found)==1,'Soubor v PAK nenalezen nebo není jednoznačný: '+target)
        pos=found[0];check(0<=pos<len(encoded),'Nepodporovaný typ záznamu PAK')
        r=io.BytesIO(encoded);r.seek(pos);bits=num(r,'I');method=(bits>>23)&63;check(not bits&(1<<22),'Šifrovaný soubor: nepodporováno')
        if bits&63==63:num(r,'I')
        off=num(r,'I' if bits&(1<<31) else 'Q');usize=num(r,'I' if bits&(1<<30) else 'Q');csize=num(r,'I' if bits&(1<<29) else 'Q') if method else usize
        check(0<usize<=MAXFILE and 0<csize<=MAXFILE and off<ix,'Neplatná velikost souboru PAK')
        f.seek(off);header=take(f,48);_,cs,us,m=struct.unpack_from('<QQQI',header);check((cs,us,m)==(csize,usize,method),'Nesouhlasí hlavička souboru PAK')
        blocks=[]
        if method:
            check(1<=method<=len(methods),'Neznámá komprese');n=num(f,'I');check(0<n<=512,'Neplatné bloky');blocks=[(num(f,'Q'),num(f,'Q')) for _ in range(n)]
        flags=num(f,'B');blocksize=num(f,'I');check(flags==0,'Šifrovaný nebo odstraněný soubor');dataoff=f.tell()
        if not method: result=read_at(dataoff,csize,MAXFILE)
        else:
            kind=methods[method-1];check(kind in ('zlib','gzip'),'Komprese '+kind+' není podporována; původní data nebudou měněna.')
            parts=[];total=0
            for a,b in blocks:
                check(a>=dataoff-off and b>=a and b-a<=csize and off+b<=ix,'Neplatný komprimovaný blok')
                data=read_at(off+a,b-a,MAXFILE)
                d=zlib.decompressobj(31 if kind=='gzip' else 15);decoded=d.decompress(data,usize-total+1)
                check(d.eof and not d.unconsumed_tail and len(decoded)+total<=usize,'Neplatný komprimovaný obsah')
                parts.append(decoded);total+=len(decoded)
            result=b''.join(parts)
        check(len(result)==usize,'Nesouhlasí délka rozbalených dat')
        return result

def verified(path,target):
    data=extract(path,target)
    expected=ORIGINAL_LOC_SHA if target==LOC else QUENTIN_SHA
    check(hashlib.sha256(data).hexdigest().upper()==expected,'Jiná verze původního souboru: '+target)
    return data
