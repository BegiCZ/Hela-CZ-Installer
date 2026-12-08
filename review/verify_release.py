"""Static check and optional reproducible build of the exact reviewed EXE.
Does not execute the installer, access a game installation, or download anything.
Requires Python 3; --rebuild also requires the locally installed Go 1.23.2 toolchain.
"""
import argparse, hashlib, io, json, os, pathlib, shutil, struct, subprocess, tempfile, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'release-manifest.json').read_text(encoding='utf-8'))

def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok, message):
    if not ok: raise ValueError(message)

def verify(path):
    m = MANIFEST
    require(path.stat().st_size == m['exe']['bytes'], 'EXE length mismatch')
    data = path.read_bytes()
    require(sha(data) == m['exe']['sha256'], 'EXE SHA-256 mismatch; not this release')
    require(data[:2] == b'MZ' and data[-16:] == b'HELACZ-OFFLINE1!', 'Invalid executable/overlay')
    n = struct.unpack_from('<Q', data, len(data)-24)[0]
    require(n == m['overlay_zip']['bytes'] and 0 < n <= 64 * 1024**2, 'Invalid overlay length')
    prefix, blob = data[:-56-n], data[-56-n:-56]
    require(len(prefix) == m['launcher']['bytes'] and sha(prefix) == m['launcher']['sha256'], 'Launcher mismatch')
    require(hashlib.sha256(blob).digest() == data[-56:-24] and sha(blob) == m['overlay_zip']['sha256'], 'Overlay hash mismatch')
    result = {}
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == len(m['dependencies']) and set(names) == set(m['dependencies']), 'Unexpected dependency entries')
        for name, info in m['dependencies'].items():
            entry = z.getinfo(name)
            require(entry.file_size == info['bytes'], 'Dependency length mismatch: '+name)
            value = z.read(name)
            require(sha(value) == info['sha256'], 'Dependency hash mismatch: '+name)
            result[name] = value
            print('PASS', name, info['sha256'])
    print('PASS release executable, launcher prefix, and offline overlay')
    return data, prefix, result

def rebuild(original, prefix, files, output):
    # All build inputs are already present locally. No executable from the reviewed package is run.
    env = dict(os.environ, GOTOOLCHAIN='local', GOPROXY='off', GOSUMDB='off', GOENV='off', GOFLAGS='', CGO_ENABLED='0', GOAMD64='v1', GOWORK='off', GOEXPERIMENT='')
    require(subprocess.check_output(['go','version'],env=env,text=True).split()[2] == MANIFEST['go_version'], 'Use Go 1.23.2 for exact reproduction')
    with tempfile.TemporaryDirectory(prefix='hela-review-') as td:
        tmp = pathlib.Path(td)
        rt = tmp / 'inputs'; rt.mkdir()
        for name,value in files.items():
            p = rt / name; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(value)
        rebuilt_launcher = tmp / 'launcher.exe'
        subprocess.run(['go','build','-trimpath','-ldflags=-s -w','-o',str(rebuilt_launcher),'main.go','payload.go','overlay.go'],cwd=ROOT/'launcher',env=dict(env,GOOS='windows',GOARCH='amd64'),check=True)
        require(rebuilt_launcher.read_bytes()==prefix, 'Rebuilt launcher is not byte-identical')
        print('PASS independently compiled launcher is byte-identical')
        shutil.copyfile(ROOT/'builder'/'build.go',tmp/'build.go')
        shutil.copyfile(ROOT/'review'/'rebuild_driver.go',tmp/'rebuild_driver.go')
        rebuilt=tmp/'rebuilt.exe'
        hostenv=dict(env);hostenv.pop('GOOS',None);hostenv.pop('GOARCH',None)
        subprocess.run(['go','run','rebuild_driver.go','build.go',str(rt),str(rt/'fonts'),str(rebuilt_launcher),str(rebuilt)],cwd=tmp,env=hostenv,check=True)
        require(rebuilt.read_bytes()==original, 'Full rebuilt EXE differs')
        print('PASS full rebuilt EXE is byte-identical:',sha(original))
        if output is not None:
            with output.open('xb') as f: f.write(rebuilt.read_bytes())

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('exe',type=pathlib.Path);p.add_argument('--rebuild',action='store_true');p.add_argument('--output',type=pathlib.Path,help='Optional rebuilt EXE; never overwrites an existing file')
    a=p.parse_args();require(a.output is None or a.rebuild,'--output requires --rebuild')
    data,prefix,files=verify(a.exe)
    if a.rebuild:rebuild(data,prefix,files,a.output)
if __name__=='__main__':main()
