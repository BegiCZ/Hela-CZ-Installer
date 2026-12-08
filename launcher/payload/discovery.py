"""Limited read-only discovery; explicit selection is always required."""
import os,re
from pathlib import Path
MARKERS={'Hela-WinGDK.pak':'PC Game Pass / Microsoft Store','Hela-Windows.pak':'Steam (experimentální)'}

def find_paks(path):
    p=Path(path).expanduser().resolve()
    for q in (p,p.parent if p.name=='~mods' else p,p/'Content/Hela/Content/Paks',p/'Hela/Content/Paks',p/'Content/Paks'):
        if q.name.lower()=='paks' and q.is_dir() and any((q/k).is_file() for k in MARKERS):return q
    raise ValueError('Nenalezena složka Paks s Hela-WinGDK.pak nebo Hela-Windows.pak. Vyber složku plné hry Hela.')

def original(paks):
    found=[(paks/k,v) for k,v in MARKERS.items() if (paks/k).is_file()]
    if len(found)!=1:raise ValueError('Nejednoznačný typ původního archivu hry.')
    return found[0]

def steam_roots():
    if os.name!='nt':return []
    import winreg
    result=[]
    for hive,key,value in [(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam','SteamPath'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Valve\Steam','InstallPath'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Valve\Steam','InstallPath')]:
        try:
            with winreg.OpenKey(hive,key) as k:result.append(Path(winreg.QueryValueEx(k,value)[0]))
        except OSError:pass
    if os.environ.get('ProgramFiles(x86)'):result.append(Path(os.environ['ProgramFiles(x86)'])/'Steam')
    return result

def steam_libraries(roots):
    libs=set(roots)
    for root in roots:
        try:
            vdf=root/'steamapps/libraryfolders.vdf'
            if vdf.stat().st_size>4*1024*1024:continue
            text=vdf.read_text(encoding='utf-8-sig',errors='replace')
            for value in re.findall(r'"path"\s*"((?:\\.|[^"\\])*)"',text,re.I):libs.add(Path(value.replace('\\\\','\\')))
        except OSError:pass
    return libs

def candidates(drives=None,roots=None):
    drives=list(drives if drives is not None else (os.listdrives() if os.name=='nt' and hasattr(os,'listdrives') else []))
    roots=steam_roots() if roots is None else list(roots)
    search=[]
    for d in drives:
        # Avoid recursively scanning a drive; only known directory layouts.
        for name in ('XboxGames','Games','Program Files/XboxGames','SteamLibrary/steamapps/common','Steam/steamapps/common'):
            search.append(Path(d)/name/'Hela')
    for lib in steam_libraries(roots):
        steamapps=lib/'steamapps'; app=steamapps/'appmanifest_3161310.acf'
        try:
            if app.stat().st_size>1024*1024:continue
            text=app.read_text(encoding='utf-8-sig',errors='replace');m=re.search(r'"installdir"\s*"([^"/\\]+)"',text,re.I)
            if m and m[1] not in ('.','..'):search.append(steamapps/'common'/m[1])
        except OSError:pass
        search.append(steamapps/'common/Hela')
    seen=set();out=[]
    for p in search:
        try:
            q=find_paks(p)
            if q not in seen:seen.add(q);out.append(q)
        except (ValueError,OSError):pass
    return sorted(out,key=str)
