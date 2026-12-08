"""Read only the exact verified original OTF from offline package.
"""
import hashlib,io,os,stat,struct,uuid,zipfile
from pathlib import Path

OTF_SHA='C1434773B367323645E4479566C8EA5BB519971495A24273727492B6CEDBD2A8'
WRAPPER_SHA='FE63ABBE731969BA70B77851C3B29EB8D59E941F5BD737C661A4B383666FF0D0'
OTF_SIZE=447496
MAX_ZIP=8*1024*1024

def check(ok,msg):
    if not ok:raise ValueError(msg)

def sha(data):return hashlib.sha256(data).hexdigest().upper()

def wrap_otf(data):
    check(len(data)==OTF_SIZE and data[:4]==b'OTTO' and sha(data)==OTF_SHA,
          'Stazeny Quentin.otf neodpovida overene herni verzi (SHA-256).')
    wrapped=struct.pack('<I',len(data))+data+bytes(4)
    check(sha(wrapped)==WRAPPER_SHA,'Quentin: nesouhlasi herni obal SHA-256.')
    return wrapped

def from_export(path):
    path=Path(path)
    check(path.is_file() and path.stat().st_size==OTF_SIZE+8,'Neplatna velikost mistniho Quentin.ufont.')
    data=path.read_bytes()
    check(sha(data)==WRAPPER_SHA,'Mistni Quentin.ufont neodpovida overenemu SHA-256.')
    return wrap_otf(data[4:-4])

def from_zip(data):
    check(0<len(data)<=MAX_ZIP,'Neplatna velikost archivu Quentin.')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            entries=z.infolist();check(len(entries)<=128,'Prilis mnoho polozek v archivu Quentin.')
            candidates=[e for e in entries if not e.is_dir() and e.filename.replace('\\','/').rsplit('/',1)[-1].casefold()=='quentin.otf']
            check(len(candidates)==1,'Archiv neobsahuje prave jeden Quentin.otf.')
            e=candidates[0]
            check(not stat.S_ISLNK(e.external_attr>>16) and not e.flag_bits&1 and e.file_size==OTF_SIZE,'Neplatny zaznam Quentin.otf.')
            with z.open(e) as fp:otf=fp.read(OTF_SIZE+1)
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as e:
        raise ValueError('Neplatny ZIP fontu Quentin.') from e
    return wrap_otf(otf)

def get(cache,log=print):
    path=Path(os.environ['HELA_CZ_OFFLINE_DIR'])/'quentin-verified.otf'
    check(path.is_file() and path.stat().st_size==OTF_SIZE,'Chybí ověřený offline Quentin.')
    raw=wrap_otf(path.read_bytes());log('Quentin: offline SHA-256 ověřen: '+OTF_SHA)
    return raw
