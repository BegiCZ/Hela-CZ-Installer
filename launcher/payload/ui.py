"""Windows native dialogs, no tkinter, no installed Python dependency."""
import ctypes as C,sys,os,traceback,struct
from ctypes import wintypes as W
from pathlib import Path
import beta as b,core as c,discovery as d,quentin_source as qs
TITLE='Hela CZ v0.9 Beta | offline instalátor'
user=C.windll.user32; shell=C.windll.shell32; ole=C.windll.ole32
user.MessageBoxW.argtypes=[W.HWND,W.LPCWSTR,W.LPCWSTR,W.UINT];user.MessageBoxW.restype=C.c_int

def msg(s,flags=0):return user.MessageBoxW(None,s,TITLE,flags|0x10000)
def yes(s):return msg(s,0x24)==6

def choose_folder():
    class BrowseInfo(C.Structure):
        _fields_=[('hwndOwner',W.HWND),('pidlRoot',C.c_void_p),('pszDisplayName',W.LPWSTR),('lpszTitle',W.LPCWSTR),('ulFlags',W.UINT),('lpfn',C.c_void_p),('lParam',W.LPARAM),('iImage',C.c_int)]
    shell.SHBrowseForFolderW.argtypes=[C.POINTER(BrowseInfo)];shell.SHBrowseForFolderW.restype=C.c_void_p
    shell.SHGetPathFromIDListW.argtypes=[C.c_void_p,W.LPWSTR];shell.SHGetPathFromIDListW.restype=W.BOOL
    ole.CoTaskMemFree.argtypes=[C.c_void_p];ole.CoInitializeEx.argtypes=[C.c_void_p,W.DWORD];ole.CoInitializeEx.restype=C.c_long
    init=ole.CoInitializeEx(None,2);buf=C.create_unicode_buffer(260);display=C.create_unicode_buffer(260);info=BrowseInfo(None,None,C.cast(display,W.LPWSTR),'Vyber složku hry Hela nebo Paks.',0x41,None,0,0)
    try:
        pidl=shell.SHBrowseForFolderW(C.byref(info))
        if not pidl:return None
        try:return Path(buf.value) if shell.SHGetPathFromIDListW(pidl,buf) else None
        finally:ole.CoTaskMemFree(pidl)
    finally:
        if init in (0,1):ole.CoUninitialize()

def select_game():
    choices=d.candidates()
    for p in choices:
        ans=msg('Nalezena hra:\n'+str(p)+'\n\nAno = vybrat; Ne = další možnost; Storno = ukončit.',0x23)
        if ans==6:return p
        if ans==2:return None
    while True:
        p=choose_folder()
        if p is None:return None
        try:return d.find_paks(p)
        except (OSError,ValueError) as e:msg(str(e),0x30)

def main():
    print(TITLE,flush=True)
    print('Autoři: Martin Begi Beck a ChatGPT (OpenAI).',flush=True)
    p=select_game()
    if p is None:return 0
    path,platform=d.original(p)
    print('Hra:',p,'|',platform,flush=True)
    if '--diagnose' in sys.argv:
        _,known,reason=b.known_source(p);report=platform+'\nPůvodní lokalizace: '+('OVĚŘENA' if known else 'NEOVĚŘENA')+'\n'+reason
        if b.journal(p).exists():
            try:b.verify_installed(p);report+='\nAktivní mod: integrita ověřena (detaily v konzoli).'
            except Exception as e:report+='\nAktivní mod: '+str(e)
        if yes('Prověřit také přibalený originální Quentin?'):
            try:qs.get(c.root_for(p)/'font-cache');report+='\nQuentin: zdroj odpovídá známému SHA-256.'
            except Exception as e:report+='\nQuentin: nelze ověřit – '+str(e)
        print(report,flush=True);msg(report+'\nŽádná herní data nebyla změněna.',0x40);return 0
    r=msg('Zvolená instalace:\n'+str(p)+'\n'+platform+'\n\nAno = instalovat / aktualizovat češtinu\nNe = odinstalovat / obnovit\nStorno = nic neměnit',0x23)
    if r==2:return 0
    if r==7:
        if not yes('Odinstalovat pouze evidovanou češtinu, případně obnovit nedokončenou aktualizaci? Předchozí mody a zálohy zůstanou zachovány.'):return 0
        c.closed();print('Obnovuji…',flush=True);result=b.remove(p);msg(result,0x40);return 0
    if not yes('Jde o neoficiální fanouškovskou lokalizaci. Pokračuj pouze v rozsahu oprávnění držitelů práv. Pokračovat?'):return 0
    c.closed();allow=False
    if b.pending(p).exists():raise ValueError('Nedokončená aktualizace. Zvol Odinstalovat / obnovit.')
    if b.journal(p).exists():
        try:b.current(p)
        except ValueError as e:raise ValueError('Nedokončený nebo pozměněný stav předchozí instalace. Zkus nejprve volbu Ne – odinstalovat / obnovit. Zálohy nemaž. '+str(e)) from e
    else:
        legacy=c.preflight(p)
        if not legacy:
            _,known,reason=b.known_source(p)
            if not known:
                if 'Jiná verze původního souboru' in reason:raise ValueError('Původní lokalizace má jiný SHA-256. Tato beta není pro danou verzi ověřena; instalace odmítnuta.')
                if not yes('Původní verzi nelze ověřit:\n'+reason+'\n\nJde o experimentální instalaci. Pokračovat pouze v soukromém testu?'):return 0
                allow=True
    if platform.startswith('Steam') and not yes('Steam zatím nebyl prakticky testován. Pokračovat v experimentální instalaci?'):return 0
    fix=True
    qs.get(c.root_for(p)/'font-cache')
    if not yes('Nainstalovat / aktualizovat češtinu v0.9 Beta?\n\nVšechny potřebné soubory jsou uvnitř EXE. Internet není potřeba. Quentin bude doplněn o české znaky. Hra i FModel musí být vypnuté. Původní archivy nebudou přepsány.\n\nAutoři: Martin Begi Beck a ChatGPT (OpenAI).'):return 0
    if (c.root_for(p)/'clean-test-active.json').exists():print('Starší záloha čistého testu zůstává zachována.',flush=True)
    print('Připravuji instalaci…',flush=True);result=b.install(p,fix,allow_unknown=allow)
    msg('Hotovo. Ve hře zvol English.\n'+('České znaky v místním fontu Quentin byly ověřeny v PAKu. Vykreslení ve hře ještě zkontroluj (Větrovír).' if result else 'Quentin zůstává původní; nadpisy mohou mít neúplnou diakritiku.')+'\n\nPro odinstalování spusť stejný EXE a zvol Ne.',0x40);return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        traceback.print_exc();msg('Operace nebyla dokončena:\n'+str(e)+'\n\nPři potížích zachovej zálohy. Neukončuj běžící instalaci násilně.',0x10);sys.exit(1)
