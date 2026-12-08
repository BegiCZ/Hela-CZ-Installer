import hashlib,io,os,struct
from pathlib import Path
P=lambda fmt,*v:struct.pack('<'+fmt,*v)
U=lambda b,o=0:struct.unpack_from('<I',b,o)[0]
sha=lambda b:hashlib.sha256(b).hexdigest().upper()
CZ='áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽäåöÄÅÖ'
REQUIRED=set(map(ord,CZ))|set(range(32,127))
PREFIX='Hela/Content/SH/UI/Style/Fonts/'
STYLES={'Regular':(400,False),'Bold':(700,False),'Italic':(400,True),'BoldItalic':(700,True),'Light':(300,False),'LightItalic':(300,True)}
FAMILIES={'Lora':('lora','Lora')}
def check(ok,msg):
    if not ok: raise ValueError(msg)

def fetch(folder,name,cache):
    root=Path(os.environ['HELA_CZ_OFFLINE_DIR'])
    p=root/folder/name
    check(p.is_file(), 'Chybí offline font: '+folder+'/'+name)
    check(0<p.stat().st_size<=15_000_000,'Neplatná velikost offline fontu')
    return p

def make_font(src,ref,style,weight,italic,family):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    from fontTools.pens.boundsPen import BoundsPen
    f=TTFont(src,recalcTimestamp=False); r=TTFont(ref)
    if 'fvar' in f:
        axes={a.axisTag:a.defaultValue for a in f['fvar'].axes}
        for a in f['fvar'].axes:
            if a.axisTag=='wght': axes[a.axisTag]=max(a.minValue,min(a.maxValue,weight))
        f=instantiateVariableFont(f,axes,inplace=True)
    check('fvar' not in f and 'glyf' in f,'Static TrueType required')
    cmap=f.getBestCmap(); missing=sorted(REQUIRED-set(cmap)); check(not missing,'Missing glyphs: '+''.join(map(chr,missing)))
    up=f['head'].unitsPerEm; ru=r['head'].unitsPerEm; ratio=up/ru
    old=[f['hhea'].ascent,f['hhea'].descent,f['hhea'].lineGap]
    target=[round(getattr(r['hhea'],x)*ratio) for x in ('ascent','descent','lineGap')]
    gs=f.getGlyphSet(); bounds=[]
    for c in REQUIRED:
        pen=BoundsPen(gs); gs[cmap[c]].draw(pen)
        if pen.bounds: bounds.append(pen.bounds)
    top=max(v[3] for v in bounds); bottom=min(v[1] for v in bounds)
    # Match vertical spacing, but never shrink Windows clipping bounds below glyph extents.
    adjusted=[max(target[0],int(top+1)),min(target[1],int(bottom-1)),target[2]]
    f['hhea'].ascent,f['hhea'].descent,f['hhea'].lineGap=adjusted
    os2=f['OS/2']; ro=r['OS/2']; os2.sTypoAscender=max(round(ro.sTypoAscender*ratio),int(top+1)); os2.sTypoDescender=min(round(ro.sTypoDescender*ratio),int(bottom-1)); os2.sTypoLineGap=round(ro.sTypoLineGap*ratio)
    os2.usWinAscent=max(round(ro.usWinAscent*ratio),int(top+1),int(f['head'].yMax)); os2.usWinDescent=max(round(ro.usWinDescent*ratio),int(-bottom+1),-int(f['head'].yMin)); os2.fsSelection=(os2.fsSelection&~128)|(ro.fsSelection&128)
    # Modified fonts get a new family name; keep copyright and licence name records.
    names=f['name']; newfamily='HelaCZ Serif'; ps='HelaCZSerif-'+style
    for n in list(names.names):
        val={1:newfamily,2:style,3:ps,4:newfamily+' '+style,6:ps,16:newfamily,17:style,21:newfamily,22:style}.get(n.nameID)
        if val is not None: names.setName(val,n.nameID,n.platformID,n.platEncID,n.langID)
    if 'DSIG' in f: del f['DSIG']
    samples=['Přidat: Lepivka','Ledokvět','Voskovka říční','Hopsinková šťáva','Výdrž','Žabůžek']
    def width(ff,s):
        cm=ff.getBestCmap(); return sum(ff['hmtx'].metrics[cm.get(ord(c),'.notdef')][0] for c in s)/ff['head'].unitsPerEm
    widths={s:round(width(f,s),3) for s in samples}
    refwidth={s:round(width(r,s),3) for s in samples if all(ord(c) in r.getBestCmap() for c in s)}
    out=io.BytesIO(); f.save(out); blob=out.getvalue(); reread=TTFont(io.BytesIO(blob)); check(REQUIRED<=set(reread.getBestCmap()),'Saved font glyph validation failed')
    return blob,dict(style=style,source=src.name,source_sha256=sha(src.read_bytes()),reference=ref.name,reference_sha256=sha(ref.read_bytes()),font_sha256=sha(blob),unitsPerEm=up,old_hhea=old,reference_hhea=target,new_hhea=adjusted,accent_bounds=[bottom,top],hhea_contains_required_glyphs=(bottom>=adjusted[1] and top<=adjusted[0]),reference_hhea_expanded=(adjusted!=target),actual_weight=os2.usWeightClass,win_bounds=[-os2.usWinDescent,os2.usWinAscent],sample_width_em=widths,reference_sample_width_em=refwidth,missing=[])

def create_fonts(family,cache):
    folder,name=FAMILIES[family]; licence=fetch(folder,'OFL.txt',cache); check('SIL OPEN FONT LICENSE' in licence.read_text(encoding='utf-8-sig').upper(),'Missing OFL license')
    reflic=fetch('averiaseriflibre','OFL.txt',cache); check('SIL OPEN FONT LICENSE' in reflic.read_text(encoding='utf-8-sig').upper(),'Missing reference OFL license')
    fonts={}; report=[]
    for style,(weight,italic) in STYLES.items():
        src=fetch(folder,name+('-Italic' if italic else '')+'[wght].ttf',cache)
        ref=fetch('averiaseriflibre','AveriaSerifLibre-'+style+'.ttf',cache)
        blob,info=make_font(src,ref,style,weight,italic,family); fonts[PREFIX+'ASL'+style+'.ufont']=blob; report.append(info)
        print(style,': CZ glyphs OK; hhea',info['old_hhea'],'->',info['new_hhea'],flush=True)
        if info['reference_hhea_expanded']: print('  NOTE: reference line metrics expanded to protect accents.',flush=True)
    return fonts,report
