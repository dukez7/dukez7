import base64, io, sys, os
from html import escape
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else REPO, 'images')
FD = os.path.join(HERE, 'fonts')

BG, CYAN, DIM, TEXT, MUTED = '#000000', '#22d3ee', '#164e57', '#d4dadc', '#6b7f85'
W = 900

FONTS = {k: instancer.instantiateVariableFont(TTFont(os.path.join(FD, 'FiraCode.ttf')), {'wght': w}) for k, w in (('FR', 400), ('FB', 600))}
USED = {k: set() for k in FONTS}

def width(font, text, size):
    f = FONTS[font]
    cmap, hmtx, upm = f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm
    return sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text) * size / upm

def wrap(font, text, size, maxw):
    lines, cur = [], ''
    for word in text.split(' '):
        t = (cur + ' ' + word).strip()
        if width(font, t, size) > maxw and cur:
            lines.append(cur); cur = word
        else:
            cur = t
    return lines + [cur]

def txt(font, x, y, size, text, fill, extra=''):
    USED[font].update(text)
    return f'<text class="{font}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{extra}>{escape(text)}</text>'

def spans(x, y, size, parts, extra=''):
    out = ''
    for font, text, fill in parts:
        USED[font].update(text)
        out += f'<tspan class="{font}" fill="{fill}">{escape(text)}</tspan>'
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" xml:space="preserve"{extra}>{out}</text>'

def boxtitle(x, y, label, size, fill, font='FB'):
    w = width(font, label, size) + 16
    return f'<rect x="{x:.1f}" y="{y-10}" width="{w:.1f}" height="20" fill="{BG}"/>' + txt(font, x + 8, y + size * .35, size, label, fill)

scene = []
def add(markup, box, *fonts):
    scene.append((markup, box, set(fonts)))

# ---------- layout ----------
FX0, FX1, FY0 = 16, 884, 20
PX = 48
HERO_H = 330
CARD_W, CARD_H = 384, 112
CARD_XS = (PX, W - PX - CARD_W)
N_CARDS = 5
ROW_YS = [512 + 144 * k for k in range((N_CARDS + 1) // 2)]
FIND_Y = ROW_YS[-1] + CARD_H + 44
H = FIND_Y + 44 + 40
FY1 = H - 16

add(f'<rect width="{W}" height="{H}" fill="{BG}"/>'
    f'<rect x="{FX0}" y="{FY0}" width="{FX1-FX0}" height="{FY1-FY0}" fill="none" stroke="{DIM}" stroke-width="1.5"/>', (0, 0, W, H))
add(boxtitle(FX0 + 16, FY0, '~/dukez7', 13, CYAN), (FX0, 0, 200, 40), 'FB')
st = '● online'
add(f'<rect x="{FX1-24-width("FR", st, 12)-16:.1f}" y="{FY0-10}" width="{width("FR", st, 12)+16:.1f}" height="20" fill="{BG}"/>'
    + txt('FR', FX1 - 24 - width('FR', st, 12) - 8, FY0 + 4, 12, st, MUTED), (700, 0, W, 40), 'FR')

# hero
add(txt('FR', PX, 76, 14, '$ whoami', MUTED), (PX, 60, 400, 82), 'FR')
add(spans(PX, 132, 46, [('FB', "Hi, I'm ", TEXT), ('FB', 'Duke', CYAN)]), (PX, 90, 600, 144), 'FB')

LINES = ['I make Discord bots for fun', 'music, spam protection, Valorant stats...', 'building things at my own pace']
CS, cy = 15, 172
tx = PX + width('FB', '> ', CS)
STEP, HOLD = 0.07, 1.54
dur = sum(len(l) * STEP + HOLD for l in LINES)
chip = [txt('FB', PX, cy, CS, '>', CYAN)]
t0, caret_k, caret_v = 0.0, [], []
for i, line in enumerate(LINES):
    keys, vals = [0.0], [0.0]
    for n in range(len(line) + 1):
        keys.append((t0 + n * STEP) / dur); vals.append(width('FR', line[:n], CS))
        caret_k.append((t0 + n * STEP) / dur); caret_v.append(tx + vals[-1] + 1)
    end = t0 + len(line) * STEP + HOLD
    if end < dur - 1e-9:
        keys.append(end / dur); vals.append(0.0)
    if keys[1] == 0.0:
        keys, vals = keys[1:], vals[1:]
    kt = ';'.join(f'{k:.4f}' for k in keys); vv = ';'.join(f'{v:.1f}' for v in vals)
    chip.append(f'<clipPath id="tc{i}"><rect x="{tx:.1f}" y="{cy-16}" height="22" width="0"><animate attributeName="width" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vv}"/></rect></clipPath>')
    chip.append(txt('FR', tx, cy, CS, line, TEXT, f' clip-path="url(#tc{i})"'))
    t0 = end
ck = ';'.join(f'{k:.4f}' for k in caret_k); cv = ';'.join(f'{v:.1f}' for v in caret_v)
chip.append(f'<rect class="caret" x="{tx:.1f}" y="{cy-13}" width="9" height="17" fill="{CYAN}"><animate attributeName="x" dur="{dur:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{ck}" values="{cv}"/></rect>')
add(''.join(chip), (PX, cy - 20, 620, cy + 8), 'FB', 'FR')

BIO_TEXT = "I make Discord bots for fun, whenever I have some free time. I enjoy tinkering with ideas and building things at my own pace - there's no schedule, just a hobby I like coming back to."
by = 220
for line in wrap('FR', BIO_TEXT, 14, 580):
    add(txt('FR', PX, by, 14, line, MUTED), (PX, by - 18, 620, by + 6), 'FR'); by += 24

# avatar in a framed box
AS, AX, AY = 176, W - PX - 176, 64
im = Image.open(os.path.join(REPO, 'images', 'avatar.png')).convert('RGBA')
s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((352, 352), Image.LANCZOS)
flat = Image.new('RGB', im.size, '#ffffff'); flat.paste(im, mask=im.split()[3])

buf = io.BytesIO(); flat.save(buf, 'JPEG', quality=86)
avatar = base64.b64encode(buf.getvalue()).decode()
add(f'<image href="data:image/jpeg;base64,{avatar}" x="{AX}" y="{AY}" width="{AS}" height="{AS}"/>'
    f'<rect x="{AX-6}" y="{AY-6}" width="{AS+12}" height="{AS+12}" fill="none" stroke="{DIM}" stroke-width="1.5"/>'
    + boxtitle(AX + 4, AY - 6, 'avatar.png', 11, MUTED, 'FR'), (AX - 10, AY - 20, AX + AS + 10, AY + AS + 10), 'FR')

add(f'<line x1="{PX}" y1="{HERO_H-24}" x2="{W-PX}" y2="{HERO_H-24}" stroke="{DIM}" stroke-width="1.5" stroke-dasharray="6 6"/>', (PX, HERO_H - 28, W - PX, HERO_H - 20))

# intro
pre, link, post = 'One of my projects is ', 'DukeTheBot', ', a free Discord bot with music, spam protection, image background removal, Valorant stats, giveaways, and more.'
add(txt('FR', PX, HERO_H + 22, 14, '$ cat about.txt', MUTED), (PX, HERO_H + 4, 400, HERO_H + 28), 'FR')
IY = HERO_H + 52
lw = width('FR', pre, 14) + width('FB', link, 14)
rest = wrap('FR', post, 14, W - 2 * PX - lw)
add(spans(PX, IY, 14, [('FR', pre, TEXT), ('FB', link, CYAN), ('FR', rest[0], TEXT)]), (PX, IY - 18, W - PX, IY + 6), 'FR', 'FB')
y = IY
for line in wrap('FR', ' '.join(rest[1:]), 14, W - 2 * PX):
    y += 24; add(txt('FR', PX, y, 14, line, TEXT), (PX, y - 18, W - PX, y + 6), 'FR')
add(spans(PX, y + 48, 14, [('FR', '$ ls ~/projects', MUTED), ('FR', "   # a few things I've made", DIM)]), (PX, y + 30, W - PX, y + 54), 'FR')

CARDS = [
    ('dukethebot', 'https://dukethebot.xyz', 'DukeTheBot', 'A Discord bot with server-specific settings and no Administrator permission requirement.'),
    ('cyan-mono-tui-new-tab', 'https://github.com/dukez7/cyan-mono-tui-new-tab', 'Cyan Mono TUI New Tab', 'A text-based user interface for Firefox.'),
    ('minigame-arena', 'https://minigame-arena.dukethebot.xyz', 'MiniGame Arena', 'Knockout tournaments of browser minigames. Friends join with a room code and the slowest players drop out each round.'),
    ('autoredeem', 'https://github.com/dukez7/AutoRedeemGiftCode', 'AutoRedeemGiftCodeDF', 'Browser extension to redeem giftcode DF automatically.'),
    ('cyan-mono', 'https://github.com/dukez7/cyan-mono', 'Cyan Mono', 'Flat dark VS Code theme with a cyan accent, built on Dark Modern.'),
]
assert len(CARDS) == N_CARDS
for i, (_, url, title, desc) in enumerate(CARDS):
    alone = i == len(CARDS) - 1 and len(CARDS) % 2
    x, y, cw = (PX if alone else CARD_XS[i % 2]), ROW_YS[i // 2], (W - 2 * PX if alone else CARD_W)
    host = url.split('//')[1]
    parts = [f'<rect x="{x}" y="{y}" width="{cw}" height="{CARD_H}" fill="{BG}" stroke="{DIM}" stroke-width="1.5"/>',
             boxtitle(x + 12, y, f'{i+1:02d} {title}', 15, CYAN)]
    for j, line in enumerate(wrap('FR', desc, 13, cw - 40)):
        parts.append(txt('FR', x + 20, y + 36 + 21 * j, 13, line, TEXT))
    parts.append(txt('FR', x + 20, y + CARD_H - 16, 12, '↗ ' + host, MUTED))
    add(''.join(parts), (x - 4, y - 14, x + cw + 4, y + CARD_H + 4), 'FB', 'FR')

# find me as a status bar
FY = FIND_Y
add(f'<line x1="{FX0}" y1="{FY-20}" x2="{FX1}" y2="{FY-20}" stroke="{DIM}" stroke-width="1.5"/>', (FX0, FY - 24, FX1, FY - 16))
add(txt('FR', PX, FY + 27, 14, '$ find me', MUTED), (PX, FY, 180, FY + 44), 'FR')
def key(x, label, filled):
    w = width('FB', label, 14) + 32
    return (f'<rect x="{x}" y="{FY+4}" width="{w:.1f}" height="34" fill="{CYAN if filled else BG}" stroke="{CYAN}" stroke-width="1.5"/>'
            + txt('FB', x + 16, FY + 26, 14, label, BG if filled else CYAN)), w
g, gw = key(200, 'github @dukez7', False)
add(g, (196, FY, 200 + gw + 4, FY + 44), 'FB')
w_, ww = key(420, 'web dukethebot.xyz', True)
add(w_, (416, FY, 420 + ww + 4, FY + 44), 'FB')
assert 200 + gw + 4 < 405, gw

# ---------- fonts ----------
def woff(k):
    out = io.BytesIO(); FONTS[k].save(out); out.seek(0)
    ff = TTFont(out)
    opt = subset.Options(); opt.flavor = 'woff'; opt.layout_features = ['kern']; opt.name_IDs = []
    sub = subset.Subsetter(opt); sub.populate(text=''.join(USED[k]) + ' '); sub.subset(ff)
    b = io.BytesIO(); ff.flavor = 'woff'; ff.save(b)
    return base64.b64encode(b.getvalue()).decode()
FACE = {k: woff(k) for k in FONTS}
WEIGHT = {'FR': 400, 'FB': 600}

CSS = ('@keyframes blink{50%{opacity:0}}.caret{animation:blink 1s step-end infinite}'
       '@media (prefers-reduced-motion:reduce){*{animation:none!important}}')

def slice_svg(name, x, y, w, h, label):
    items = [(m, f) for m, (a, b, c, d), f in scene if a < x + w and c > x and b < y + h and d > y]
    fonts = set().union(*(f for _, f in items))
    css = ''.join(f"@font-face{{font-family:{k};src:url(data:font/woff;base64,{FACE[k]}) format('woff')}}"
                  f".{k}{{font-family:{k},'Fira Code',monospace;font-weight:{WEIGHT[k]}}}" for k in sorted(fonts))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{x} {y} {w} {h}" role="img" aria-label="{escape(label)}">'
           f'<title>{escape(label)}</title><style>{css}{CSS}</style>{"".join(m for m, _ in items)}</svg>')
    open(os.path.join(OUT, name), 'w', encoding='utf8', newline='').write(svg)

INTRO_END = ROW_YS[0] - 24
SLICES = [('header.svg', 0, 0, W, HERO_H, "Hi, I'm Duke. " + BIO_TEXT),
          ('intro.svg', 0, HERO_H, W, INTRO_END - HERO_H, pre + link + post + " A few things I've made:")]
ROW_CUTS = [INTRO_END] + [y + CARD_H + 20 for y in ROW_YS[:-1]] + [FIND_Y - 28]
for i, (slug, _, title, desc) in enumerate(CARDS):
    r0, r1 = ROW_CUTS[i // 2], ROW_CUTS[i // 2 + 1]
    alone = i == len(CARDS) - 1 and len(CARDS) % 2
    SLICES.append((f'card-{slug}.svg', 0 if alone else 450 * (i % 2), r0, W if alone else 450, r1 - r0, f'{title}: {desc}'))
SLICES += [('label-find.svg', 0, FIND_Y - 28, 180, H - FIND_Y + 28, 'Find me'),
           ('btn-github.svg', 180, FIND_Y - 28, 225, H - FIND_Y + 28, 'GitHub: @dukez7'),
           ('btn-website.svg', 405, FIND_Y - 28, 495, H - FIND_Y + 28, 'Website: dukethebot.xyz')]
for s in SLICES:
    slice_svg(*s)
    print(s[0], s[1:5], os.path.getsize(os.path.join(OUT, s[0])))
print('H', H)
