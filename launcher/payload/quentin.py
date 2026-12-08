# Local test only. No font data included.
import io
import fontops as h
SOURCE='FE63ABBE731969BA70B77851C3B29EB8D59E941F5BD737C661A4B383666FF0D0'
CZ='áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ'
DESIGN={
 'č':('c','caron',.46,55), 'ě':('e','caron',.45,55), 'ň':('n','caron',.48,55), 'ř':('r','caron',.48,55), 'ů':('u','ring',.48,48),
 'Č':('C','caron',.48,45), 'Ď':('D','caron',.52,45), 'Ě':('E','caron',.48,45), 'Ň':('N','caron',.48,45), 'Ř':('R','caron',.49,45), 'Ť':('T','caron',.65,45), 'Ů':('U','ring',.48,40),
 'ď':('d','quoteright',.78,-135), 'ť':('t','quoteright',.92,-90)}
def make_font(raw):
 from fontTools.ttLib import TTFont
 from fontTools.pens.boundsPen import BoundsPen
 from fontTools.pens.t2CharStringPen import T2CharStringPen
 from fontTools.pens.transformPen import TransformPen
 from fontTools.pens.recordingPen import RecordingPen
 from fontTools.agl import UV2AGL
 h.check(h.sha(raw)==SOURCE,'Wrong original Quentin.ufont. Export original from Hela-WinGDK.pak.')
 n=h.U(raw); h.check(raw[4:8]==b'OTTO' and raw[4+n:]==bytes(4),'Unexpected original font wrapper')
 f=TTFont(io.BytesIO(raw[4:4+n]),recalcTimestamp=False); cm=f.getBestCmap(); gs=f.getGlyphSet(); top=f['CFF '].cff.topDictIndex[0]; cs=top.CharStrings; private=top.Private; order=list(f.getGlyphOrder()); report={}; original={}
 def bounds(name):
  p=BoundsPen(gs); gs[name].draw(p); return p.bounds
 for ch,(base,accent,frac,gap) in DESIGN.items():
  h.check(ord(ch) not in cm,'Original already contains '+ch); b=cm[ord(base)]; a=accent; name=UV2AGL.get(ord(ch),'uni%04X'%ord(ch)); h.check(name not in order,'Glyph name conflict'); bb=bounds(b); ab=bounds(a); aw,lsb=f['hmtx'][b]; scale=1.15 if base.isupper() else 1.0
  if ch in 'ďť': scale=.70
  dx=round(aw*frac-(ab[0]+ab[2])*scale/2); dy=round(bb[3]+gap-ab[1]*scale)
  width=None if aw==private.defaultWidthX else aw-private.nominalWidthX
  pen=T2CharStringPen(width,None); gs[b].draw(pen); gs[a].draw(TransformPen(pen,(scale,0,0,scale,dx,dy))); char=pen.getCharString(private=private,globalSubrs=top.GlobalSubrs)
  cs.charStrings[name]=len(cs.charStringsIndex); cs.charStringsIndex.append(char); order.append(name); top.charset.append(name)
  f['hmtx'][name]=(aw,min(lsb,round(ab[0]*scale+dx)))
  for table in f['cmap'].tables:
   if table.isUnicode() and table.format in (4,12,13): table.cmap[ord(ch)]=name
  report[ch]={'base':base,'accent':accent,'offset':[dx,dy],'scale':scale,'advance':aw}; original[name]=b
 f.setGlyphOrder(order); f['maxp'].numGlyphs=len(order)
 # Preserve legacy kern pairs for accented letters. Existing GPOS/GSUB remains intact;
 # accented glyphs are not added to discretionary ligatures.
 if 'kern' in f:
  for table in f['kern'].kernTables:
   if hasattr(table,'kernTable'):
    old=dict(table.kernTable)
    for (a,b),val in old.items():
     for aa in [a]+[n for n,x in original.items() if x==a]:
      for bb in [b]+[n for n,x in original.items() if x==b]: table.kernTable.setdefault((aa,bb),val)
 if 'DSIG' in f: del f['DSIG']
 # Expand clipping metrics only if needed; retain baseline/line spacing.
 gs2=f.getGlyphSet(); tops=[]; bottoms=[]
 for name in original:
  pen=BoundsPen(gs2);gs2[name].draw(pen); h.check(pen.bounds is not None,'Empty added glyph');tops.append(pen.bounds[3]);bottoms.append(pen.bounds[1])
 import math
 f['OS/2'].usWinAscent=max(f['OS/2'].usWinAscent,math.ceil(max(tops))); f['OS/2'].usWinDescent=max(f['OS/2'].usWinDescent,math.ceil(-min(bottoms)))
 out=io.BytesIO(); f.save(out); blob=out.getvalue(); r=TTFont(io.BytesIO(blob)); cmap=r.getBestCmap(); h.check(set(map(ord,CZ))<=set(cmap),'Incomplete Czech coverage'); h.check(len(r.getGlyphOrder())==len(order),'Glyph count mismatch')
 # Original glyph outlines and advances unchanged after serialization.
 old=TTFont(io.BytesIO(raw[4:4+n])); og=old.getGlyphSet(); ng=r.getGlyphSet()
 for name in old.getGlyphOrder():
  p=RecordingPen();q=RecordingPen();og[name].draw(p);ng[name].draw(q); h.check(p.value==q.value and old['hmtx'][name]==r['hmtx'][name],'Original glyph changed: '+name)
 return h.P('I',len(blob))+blob+raw[4+n:],report

def make_truetype(raw):
 """Local conversion only: retain advances/layout; cubic-to-quadratic tolerance 0.5 font units."""
 from fontTools.ttLib import TTFont,newTable
 from fontTools.pens.ttGlyphPen import TTGlyphPen
 from fontTools.pens.cu2quPen import Cu2QuPen
 from fontTools.pens.boundsPen import BoundsPen
 from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
 from fontTools.fontBuilder import FontBuilder
 cff,report=make_font(raw)
 ft=TTFont(io.BytesIO(cff[4:4+h.U(cff)]),recalcTimestamp=False)
 order=ft.getGlyphOrder(); gs=ft.getGlyphSet(); metrics=dict(ft['hmtx'].metrics); glyphs={}; bounds={}
 for name in order:
  pen=TTGlyphPen(None); gs[name].draw(Cu2QuPen(pen,0.5,reverse_direction=True)); glyphs[name]=pen.glyph()
  p=BoundsPen(gs);gs[name].draw(p);bounds[name]=p.bounds
 del ft['CFF '];ft.sfntVersion='\x00\x01\x00\x00'
 fb=FontBuilder(font=ft);fb.isTTF=True;fb.setupGlyf(glyphs);fb.setupMaxp()
 # TrueType LSB must match the integer control-point bounds to avoid horizontal shifting.
 adjusted={}
 for name,glyph in glyphs.items():
  glyph.recalcBounds(ft['glyf']);adjusted[name]=(metrics[name][0],getattr(glyph,'xMin',metrics[name][1]))
 fb.setupHorizontalMetrics(adjusted)
 # Explicit full Unicode table, plus existing BMP subtables. Mark language coverage.
 cmap=ft.getBestCmap().copy(); t=CmapSubtable.newSubtable(12);t.platformID=3;t.platEncID=10;t.language=0;t.cmap=cmap;ft['cmap'].tables.append(t)
 ft['OS/2'].recalcUnicodeRanges(ft);ft['OS/2'].recalcCodePageRanges(ft)
 # PostScript glyph names required for original OpenType layout; use explicit post v2 names.
 ft['post'].formatType=2.0;ft['post'].extraNames=[];ft['post'].mapping={};ft['post'].glyphOrder=order
 out=io.BytesIO();ft.save(out); blob=out.getvalue();rt=TTFont(io.BytesIO(blob));rg=rt.getGlyphSet()
 h.check('glyf' in rt and 'CFF ' not in rt and set(map(ord,CZ))<=set(rt.getBestCmap()),'TrueType Czech coverage invalid')
 h.check(rt.getGlyphOrder()==order and all(rt['hmtx'][n][0]==metrics[n][0] for n in order),'TrueType glyph order or advances changed')
 maxdelta=0
 for name in order:
  p=BoundsPen(rg);rg[name].draw(p);old=bounds[name]
  h.check((p.bounds is None)==(old is None),'TrueType empty glyph mismatch: '+name)
  if old is not None:
   delta=max(abs(a-b) for a,b in zip(old,p.bounds));maxdelta=max(maxdelta,delta)

 h.check(maxdelta<=2.5,'TrueType outline bounds differ too much: '+str(maxdelta))
 return h.P('I',len(blob))+blob+bytes(4),{'glyphs':report,'format':'TrueType','max_bounds_delta':maxdelta,'original_sha256':SOURCE,'patched_sha256':h.sha(h.P('I',len(blob))+blob+bytes(4))}
