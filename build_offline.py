#!/usr/bin/env python3
"""Build a portable single-file edition. No network needed after download."""
from pathlib import Path
import base64,json,re,sys
BASE=Path(__file__).resolve().parent / 'dist'
target=Path(sys.argv[1]) if len(sys.argv)>1 else Path('Be-Vui-Kham-Pha-4.0.html')
html=(BASE/'index.html').read_text(encoding='utf-8')
assets={p.name:base64.b64encode(p.read_bytes()).decode('ascii') for p in sorted(BASE.glob('*.webp'))}
assert len(assets)==7
prelude="""<script>
window.BV_MEDIA = Object.fromEntries(Object.entries("""+json.dumps(assets,separators=(',',':'))+""").map(([name,b64])=>{
 try{const str=atob(b64),bytes=Uint8Array.from(str,c=>c.charCodeAt(0));return [name,URL.createObjectURL(new Blob([bytes],{type:'image/webp'}))]}catch(_){return [name,'data:image/webp;base64,'+b64]}
}));
</script>"""
def css_inline(m):
    path=m.group(1)
    css=(BASE/path).read_text(encoding='utf-8')
    css=re.sub(r'^@import[^;]+;\s*','',css,flags=re.M)
    assert '</style>' not in css
    return '<style>\n'+css+'\n</style>'
html=re.sub(r'<link\s+rel="stylesheet"\s+href="\./([^"?]+)(?:\?[^"]+)?"\s*/?>',css_inline,html)
def js_inline(m):
    path=m.group(1)
    js=(BASE/path).read_text(encoding='utf-8')
    if path=='world.js':
        old='src="./hero-world.webp"'
        assert old in js
        js=js.replace(old,'src="\'+window.BV_MEDIA["hero-world.webp"]+\'"')
    if path=='visuals.js':
        changes={
          "href='./toys-3d-'+(found[0]+1)+'.webp'":"href=window.BV_MEDIA['toys-3d-'+(found[0]+1)+'.webp']",
          "url='./puzzle-'+(level===1?'fire':'excavator')+'.webp'":"url=window.BV_MEDIA['puzzle-'+(level===1?'fire':'excavator')+'.webp']",
          "image.src='./toys-3d-'+n+'.webp'":"image.src=window.BV_MEDIA['toys-3d-'+n+'.webp']",
        }
        for old,new in changes.items():
            assert old in js
            js=js.replace(old,new)
    assert '</script>' not in js
    return '<script>\n'+js+'\n</script>'
html=re.sub(r'<script\s+src="\./([^"?]+)(?:\?[^"]+)?"\s+defer></script>',js_inline,html)
html=html.replace('</head>',prelude+'\n</head>',1)
assert not re.search(r'<script\s+src=|<link\s+rel="stylesheet"|@import\s+url',html)
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(html,encoding='utf-8')
print(f'{target}: {target.stat().st_size:,} bytes, {len(assets)} embedded images')
