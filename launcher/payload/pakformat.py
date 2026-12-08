import io,struct,hashlib
from fontops import P,U,check
Q=lambda b,o=0:struct.unpack_from('<Q',b,o)[0]
S=lambda x:P('I',len(x.encode())+1)+x.encode()+b'\0'
sha1=lambda b:hashlib.sha1(b).digest()
MAGIC=bytes.fromhex('e1126f5a')
def parse_pak(p):
    fo=p.rfind(MAGIC); check(fo>=17,'PAK footer missing'); foot=p[fo-17:]
    ver,ix,sz=struct.unpack_from('<Iqq',p,fo+4); check(ver==11 and 0<ix<len(p),'Unsupported PAK')
    idx=p[ix:ix+sz]; check(sha1(idx)==p[fo+24:fo+44] and idx[:14]==S('../../../'),'PAK index invalid')
    count=U(idx,14); seed=Q(idx,18); hp,hs=struct.unpack_from('<QQ',idx,30); dp,ds=struct.unpack_from('<QQ',idx,70)
    hi=p[hp:hp+hs]; di=p[dp:dp+ds]; check(sha1(hi)==idx[46:66] and sha1(di)==idx[86:106],'PAK secondary index invalid')
    enc=idx[110:110+U(idx,106)]; check(len(enc)==count*12 and U(hi)==count,'Unsupported PAK record count')
    hashes={U(hi,12+i*12):hi[4+i*12:12+i*12] for i in range(count)}
    f=io.BytesIO(di); readu=lambda:struct.unpack('<I',f.read(4))[0]; reads=lambda:f.read(readu())[:-1].decode(); entries={}; dirs={}
    for _ in range(readu()):
        d=reads(); dirs[d]=[]
        for __ in range(readu()):
            nm=reads(); j=readu(); dirs[d].append((nm,j)); entries[d+nm]=j
    check(f.tell()==len(di) and len(entries)==count and set(entries.values())==set(hashes),'Directory index invalid')
    payload={}
    for path,j in entries.items():
        fl,off,size=struct.unpack_from('<III',enc,j); check(fl==0xe0000000 and off+53+size<=ix,'Unsupported compressed entry')
        data=p[off+53:off+53+size]; check(sha1(data)==p[off+28:off+48],'Payload hash invalid: '+path); payload[path]=data
    return dict(ix=ix,foot=foot,seed=seed,enc=enc,hashes=hashes,entries=entries,dirs=dirs,payload=payload)

def pathhash(path):
    n=0xcbf29ce484222325
    for b in path.lower().lstrip('/').encode('utf-16le'):
        n=((n^b)*0x100000001b3)&0xffffffffffffffff
    return P('Q',n)

def build_pak(payloads):
    data=bytearray(); enc=bytearray(); hashes=[]; dirs={'/':[]}
    for path,blob in sorted(payloads.items()):
        parts=path.split('/'); check(all(parts),'Bad path')
        for i in range(1,len(parts)): dirs.setdefault('/'.join(parts[:i])+'/',[])
        off=len(data); j=len(enc); n=len(blob)
        data+=P('QQQI',0,n,n,0)+sha1(blob)+bytes(5)+blob
        enc+=P('III',0xe0000000,off,n); hashes.append(pathhash(path)+P('I',j)); dirs['/'.join(parts[:-1])+'/'].append((parts[-1],j))
    count=len(payloads); check(len({x[:8] for x in hashes})==count,'Path hash collision')
    hi=P('I',count)+b''.join(hashes)+bytes(4)
    di=P('I',len(dirs))+b''.join(S(d)+P('I',len(files))+b''.join(S(n)+P('I',j) for n,j in files) for d,files in sorted(dirs.items()))
    ix=len(data); sz=114+len(enc); hp=ix+sz; dp=hp+len(hi)
    idx=S('../../../')+P('IQIQQ',count,0,1,hp,len(hi))+sha1(hi)+P('IQQ',1,dp,len(di))+sha1(di)+P('I',len(enc))+enc+bytes(4)
    check(len(idx)==sz,'Bad index size')
    result=bytes(data)+idx+hi+di+bytes(17)+MAGIC+P('IQQ',11,ix,len(idx))+sha1(idx)+bytes(160)
    read=parse_pak(result); check(read['payload']==payloads,'Roundtrip failed'); check(all(read['hashes'][i]==pathhash(k) for k,i in read['entries'].items()),'Path hash failed')
    return result
