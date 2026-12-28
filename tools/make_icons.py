"""Writes the launcher icons: one per streak number and mood, and their manifest entries.
Android can't draw a number on an icon while running, so every icon has to exist in advance.
Run from the project folder: python3 tools/make_icons.py path/to/Poppins-Bold.ttf   (needs fonttools)"""
import re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
MAX = 99
NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'
RES = Path('app/src/main/res')
def line(d, w=4): return f'<path android:pathData="{d}" android:strokeColor="#FF121212" android:strokeWidth="{w}" android:strokeLineCap="round" android:strokeLineJoin="round" />'
def fill(d, c): return f'<path android:fillColor="{c}" android:pathData="{d}" />'
MOODS = {
    'done': ('#FFBF1F', line('M39,43 q5,-7 10,0 M59,43 q5,-7 10,0')),
    'wait': ('#DEDEDE', line('M44,40 v1 M64,40 v1', 7)),
    'late': ('#FF6F52', line('M44,42 v0.1 M64,42 v0.1', 7) + line('M39,36 l9,-4 M69,36 l-9,-4')),
    'frozen': ('#A9D8FF', fill('M0,0 H108 V27 q-6,9 -12,0 q-7,-5 -14,0 q-6,7 -12,0 q-8,-6 -16,0 q-5,10 -11,0 q-7,-6 -13,0 q-6,6 -11,0 q-9,-5 -19,0 z', '#FFFFFFFF') + line('M39,41 h10 M59,41 h10')),
    'zero': ('#DEDEDE', line('M39,39 q5,6 10,0 M59,39 q5,6 10,0')),
}
def write(p, body): (RES / p).parent.mkdir(parents=True, exist_ok=True); (RES / p).write_text(body + '\n')
def vector(body): return f'<vector {NS} android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">{body}</vector>'
font = TTFont(sys.argv[1]); glyphs = font.getGlyphSet(); cmap = font.getBestCmap()
def number(text):
    x = 0; spots = []
    for c in text: g = glyphs[cmap[ord(c)]]; spots.append((g, x)); x += g.width
    b = BoundsPen(glyphs)
    for g, at in spots: g.draw(TransformPen(b, (1, 0, 0, 1, at, 0)))
    x0, y0, x1, y1 = b.bounds; k = min(26 / (y1 - y0), 42 / (x1 - x0)); pen = SVGPathPen(glyphs, lambda v: f'{v:.1f}')
    for g, at in spots: g.draw(TransformPen(pen, (k, 0, 0, -k, 54 - k * (x0 + x1) / 2 + k * at, 63 + k * (y0 + y1) / 2)))
    return pen.getCommands()
aliases = []
def icon(name, num, mood, enabled=False):
    write(f'mipmap-anydpi-v26/{name}.xml', f'<adaptive-icon {NS}><background android:drawable="@color/mood_{mood}" /><foreground><layer-list><item android:drawable="@drawable/face_{mood}" /><item android:drawable="@drawable/{num}" /></layer-list></foreground></adaptive-icon>')
    aliases.append(f'''        <activity-alias android:name=".Icon_{name[2:]}" android:targetActivity=".MainActivity" android:icon="@mipmap/{name}" android:enabled="{str(enabled).lower()}" android:exported="true"><intent-filter><action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" /></intent-filter></activity-alias>''')
write('values/moods.xml', '<resources>' + ''.join(f'<color name="mood_{m}">{c}</color>' for m, (c, _) in MOODS.items()) + '</resources>')
for m, (_, f) in MOODS.items(): write(f'drawable/face_{m}.xml', vector(f))
# The home screen widget: the same faces cropped tight, and a rounded background per mood
for m, (_, f) in MOODS.items():
    strokes = ''.join(re.findall(r'<path android:pathData="[^>]*strokeColor[^>]*/>', f))
    write(f'drawable/widget_face_{m}.xml', f'<vector {NS} android:width="80dp" android:height="36dp" android:viewportWidth="40" android:viewportHeight="18"><group android:translateX="-34" android:translateY="-29">{strokes}</group></vector>')
    write(f'drawable/widget_bg_{m}.xml', f'<shape {NS}><solid android:color="@color/mood_{m}" /><corners android:radius="24dp" /></shape>')
for n in range(MAX + 2): write(f'drawable/num_{n}.xml', vector(fill(number(str(n) if n <= MAX else f'{MAX}+'), '#FF121212')))
icon('i_zero_0', 'num_0', 'zero', True)
for m in ('done', 'wait', 'late', 'frozen'):
    for n in range(1, MAX + 2): icon(f'i_{m}_{n}', f'num_{n}', m)
man = Path('app/src/main/AndroidManifest.xml'); s = man.read_text()
s = re.sub(r'(<!-- icons:start.*?-->\n).*?( *<!-- icons:end -->)', lambda k: k[1] + '\n'.join(aliases) + '\n' + k[2], s, flags=re.S); man.write_text(s)
