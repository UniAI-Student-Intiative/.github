"""Generate the UniAI organisation profile artwork (dark and light) into <out>/profile/assets.

Usage: python profile/tools/generate.py <path to the UNIAI site checkout> <path to this .github checkout>
Needs Pillow. Logo and photos are read from the site repository (public/logos, public/makeathon-2026).
"""
import base64, io, math, sys, os
from PIL import Image, ImageDraw

REPO = sys.argv[1]          # UNIAI checkout
OUT = sys.argv[2]           # .github checkout
A = os.path.join(OUT, 'profile', 'assets')
os.makedirs(A, exist_ok=True)

ORANGE, PURPLE = '#FF8210', '#A754C8'
THEMES = {
    'dark': dict(canvas='#0D1117', card='#1C1C1C', card2='#232323', line='#333333', text='#F5F5F5',
                 muted='#A8A8A8', orange_t='#FF8210', purple_t='#BC79D6', glow=.30, dash='#6B6B6B'),
    'light': dict(canvas='#FFFFFF', card='#FFFFFF', card2='#FBF8F6', line='#E6E0DA', text='#1C1C1C',
                  muted='#57534E', orange_t='#B35600', purple_t='#8A3FAD', glow=.16, dash='#C9C2BB'),
}
FONT = "system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',monospace"


def b64png(path, width):
    im = Image.open(path).convert('RGBA')
    im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(), im.size


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def svg(w, h, title, desc, body, style=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'fill="none" role="img" aria-labelledby="t d"><title id="t">{esc(title)}</title>'
            f'<desc id="d">{esc(desc)}</desc><style>text{{font-family:{FONT}}}.mono{{font-family:{MONO}}}{style}'
            f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>{body}</svg>')


def write(name, content):
    with open(os.path.join(A, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


# ---------- dodecahedron (the logo's shape) rotating in 3D ----------
phi = (1 + 5 ** .5) / 2
V = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
for a in (-1, 1):
    for b in (-1, 1):
        V += [(0, a / phi, b * phi), (a / phi, b * phi, 0), (a * phi, 0, b / phi)]
EDGES = [(i, j) for i in range(20) for j in range(i + 1, 20)
         if abs(math.dist(V[i], V[j]) - 2 / phi) < 1e-6]
# faces: 5-cycles of edges; find via centroid of the 12 face normals (icosahedron vertices)
FACE_N = []
for a in (-1, 1):
    for b in (-1, 1):
        FACE_N += [(0, a * phi, b), (a * phi, b, 0), (a, 0, b * phi)]
FACES = []
for n in FACE_N:
    d = [sum(v[k] * n[k] for k in range(3)) for v in V]
    m = max(d); FACES.append({i for i in range(20) if abs(d[i] - m) < 1e-6})
assert len(FACES) == 12 and all(len(F) == 5 for F in FACES), [len(F) for F in FACES]


_a = math.atan(-1 / phi)  # turn the face normal (0,phi,1) onto the y axis: rotating about y is then 5-fold periodic


def _pre(p):
    x, y, z = p
    return x, y * math.cos(_a) - z * math.sin(_a), y * math.sin(_a) + z * math.cos(_a)


V = [_pre(v) for v in V]
FACE_N = [_pre(n) for n in FACE_N]


def rot(p, ay, ax):
    x, y, z = p
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    return x, y, z


def dodeca(cx, cy, r, frames, period, th, cls='dd'):
    out = []
    s = r / math.sqrt(3)  # circumradius of this dodecahedron is sqrt(3)
    for f in range(frames):
        ay = 2 * math.pi / 5 * f / frames  # a fifth of a turn repeats exactly
        P = [rot(v, ay + .35, .55) for v in V]
        front = []
        for face, n in zip(FACES, FACE_N):
            nz = rot(n, ay + .35, .55)[2]
            front.append(nz > 0)
        g = []
        for i, j in EDGES:
            fs = [k for k, F in enumerate(FACES) if i in F and j in F]
            vis = any(front[k] for k in fs)
            x1, y1 = cx + P[i][0] * s, cy - P[i][1] * s
            x2, y2 = cx + P[j][0] * s, cy - P[j][1] * s
            if vis:
                g.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="fe"/>')
            else:
                g.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="be"/>')
        delay = -period * (frames - f) / frames
        out.append(f'<g class="{cls}" style="animation-delay:{delay:.3f}s">{"".join(g)}</g>')
    pct = 100 / frames
    style = (f'.{cls}{{opacity:0;animation:{cls}k {period}s step-end infinite}}'
             f'.{cls}:last-of-type{{opacity:1}}'
             f'@keyframes {cls}k{{0%{{opacity:1}}{pct:.4f}%,100%{{opacity:0}}}}'
             f'.fe{{stroke:{ORANGE};stroke-width:{th};stroke-linecap:round}}'
             f'.be{{stroke:{ORANGE};stroke-opacity:.55;stroke-width:{th*0.4:.1f};stroke-dasharray:6 6}}')
    return ''.join(out), style


LOGO, LOGO_SZ = b64png(os.path.join(REPO, 'public', 'logos', 'logo2.png'), 560)


def hero(t, T):
    W, H = 1200, 500
    dd, dds = dodeca(915, 228, 165, 36, 9, 6)
    stats = [('2023', 'founded in Athens'), ('18', 'events and workshops'),
             ('3', 'Makeathons'), ('40+', 'partner organisations')]
    st = ''
    for k, (n, l) in enumerate(stats):
        x = 64 + k * 272
        st += (f'<text x="{x}" y="436" font-size="34" font-weight="800" fill="{T["text"]}">{n}</text>'
               f'<text x="{x}" y="462" font-size="15" fill="{T["muted"]}">{l}</text>')
        if k:
            st += f'<line x1="{x-24}" y1="410" x2="{x-24}" y2="464" stroke="{T["line"]}"/>'
    lw = 300; lh = round(LOGO_SZ[1] * lw / LOGO_SZ[0])
    body = f'''<defs>
<clipPath id="c"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="28"/></clipPath>
<radialGradient id="go" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(960 120) scale(420)"><stop stop-color="{ORANGE}" stop-opacity="{T['glow']}"/><stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></radialGradient>
<radialGradient id="gp" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(820 420) scale(380)"><stop stop-color="{PURPLE}" stop-opacity="{T['glow']*1.1:.2f}"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>
<linearGradient id="hl" x1="80" y1="0" x2="400" y2="0" gradientUnits="userSpaceOnUse"><stop stop-color="{ORANGE}"/><stop offset="1" stop-color="{PURPLE}"/></linearGradient>
<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="{T['muted']}" fill-opacity=".18"/></pattern>
</defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="{T['card']}"/>
<rect x="640" width="560" height="{H}" fill="url(#grid)"/>
<rect width="{W}" height="{H}" fill="url(#go)"/><rect width="{W}" height="{H}" fill="url(#gp)"/>
<g class="orb"><ellipse cx="915" cy="228" rx="230" ry="70" stroke="{PURPLE}" stroke-opacity=".45" stroke-dasharray="2 8" transform="rotate(-14 915 228)"/>
<g transform="rotate(-14 915 228) translate(915 228) scale(1 .3043)"><g class="spin"><circle cx="230" cy="0" r="7" fill="{PURPLE}"/></g><g class="spin2"><circle cx="-230" cy="0" r="5" fill="{ORANGE}"/></g></g></g>
{dd}
<image href="{LOGO}" x="58" y="50" width="{lw}" height="{lh}"/>
<text x="64" y="232" font-size="60" font-weight="800" letter-spacing="-1.5" fill="{T['text']}">Learn AI by</text>
<text x="64" y="298" font-size="60" font-weight="800" letter-spacing="-1.5" fill="url(#hl)">building it.</text>
<text x="64" y="346" font-size="20" fill="{T['muted']}">A student-led artificial intelligence community in Greece.</text>
<line x1="64" y1="388" x2="{W-64}" y2="388" stroke="{T['line']}"/>
{st}
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="28" stroke="{T['line']}"/>'''
    style = dds + ('.spin{animation:sp 14s linear infinite}.spin2{animation:sp 22s linear infinite}'
                   '@keyframes sp{to{transform:rotate(360deg)}}')
    return svg(W, H, 'UniAI. Learn AI by building it.',
               'The UniAI logo and a rotating wireframe dodecahedron, the shape in the logo. A student-led '
               'artificial intelligence community in Greece: founded in Athens in 2023, 18 events and workshops, '
               '3 Makeathons, more than 40 partner organisations.', body, style)


ICONS = {
    'learn': '<path d="M4 10 20 3l16 7-16 7L4 10Z"/><path d="M11 13.5V21c0 2 4 4 9 4s9-2 9-4v-7.5"/><path d="M36 10v9"/>',
    'build': '<rect x="5" y="6" width="30" height="20" rx="3"/><path d="m13 13-4 3 4 3M27 13l4 3-4 3M22 11l-4 10"/><path d="M13 33h14M20 26v7"/>',
    'connect': '<circle cx="20" cy="9" r="5"/><circle cx="8" cy="29" r="5"/><circle cx="32" cy="29" r="5"/><path d="m17 13-6 11M23 13l6 11M13 29h14"/>',
}


def pillars(t, T):
    W, H = 1200, 290
    cards = [
        ('learn', '01', 'Learn', ['Seminars, hands-on workshops and', 'bootcamps, from first model to LLMs.'], ORANGE),
        ('build', '02', 'Build', ['Projects and the Makeathon, where', 'teams turn real challenges into AI.'], PURPLE),
        ('connect', '03', 'Connect', ['Students from every discipline, with', 'researchers and industry partners.'], ORANGE),
    ]
    cw, gap = 376, 36
    b = ''
    for k, (ic, num, head, lines, col) in enumerate(cards):
        x = k * (cw + gap) + 1
        b += (f'<g class="cd" style="animation-delay:{k*0.18:.2f}s">'
              f'<rect x="{x}" y="1" width="{cw-2}" height="{H-2}" rx="22" fill="{T["card"]}" stroke="{T["line"]}"/>'
              f'<rect x="{x+28}" y="30" width="64" height="64" rx="16" fill="{col}" fill-opacity=".12"/>'
              f'<g transform="translate({x+40} 42)" stroke="{col}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" fill="none">{ICONS[ic]}</g>'
              f'<text x="{x+cw-34}" y="62" text-anchor="end" class="mono" font-size="15" fill="{T["muted"]}">{num}</text>'
              f'<text x="{x+28}" y="150" font-size="32" font-weight="800" fill="{T["text"]}">{head}</text>'
              + ''.join(f'<text x="{x+28}" y="{196+i*28}" font-size="18" fill="{T["muted"]}">{esc(l)}</text>' for i, l in enumerate(lines))
              + f'<rect x="{x+28}" y="252" width="44" height="4" rx="2" fill="{col}"/></g>')
    style = ('.cd{animation:up .9s cubic-bezier(.2,.7,.2,1) both}'
             '@keyframes up{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}')
    return svg(W, H, 'What UniAI does: learn, build, connect.',
               '01 Learn: seminars, hands-on workshops and bootcamps, from a first model to LLMs. '
               '02 Build: projects and the Makeathon, where teams turn real challenges into AI. '
               '03 Connect: students from every discipline, with researchers and industry partners.', body=b, style=style)


EVENTS = [  # (x-month index from Sep 2023, label line 1, line 2, colour, above?)
    (0, 'Sep 2023', 'First kick-off', ORANGE, True),
    (1, 'Oct 2023', 'How to hack an LLM?', PURPLE, False),
    (7, 'Apr 2024', 'Makeathon 2024', ORANGE, True),
    (14, 'Nov 2024', 'Intro to AI', PURPLE, False),
    (18, 'Mar 2025', 'AI x Medicine', PURPLE, True),
    (20, 'May 2025', 'Makeathon 2025', ORANGE, False),
    (27, 'Dec 2025', 'RoboAI Lab', PURPLE, True),
    (30, 'Mar 2026', 'CodAIng Session', PURPLE, False),
    (32, 'May 2026', 'Makeathon 2026', ORANGE, True),
]
ALL_MONTHS = [0, 1, 2, 3, 4, 7, 13, 14, 15, 18, 20, 25, 26, 27, 30, 32]  # all 18 events (two share months)


def timeline(t, T):
    W, H = 1200, 330
    x0, x1, y = 70, 1130, 170
    X = lambda m: x0 + (x1 - x0) * m / 34
    b = (f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="{T["card"]}" stroke="{T["line"]}"/>'
         f'<defs><linearGradient id="tl" x1="{x0}" x2="{x1}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
         f'<stop stop-color="{ORANGE}"/><stop offset=".5" stop-color="{PURPLE}"/><stop offset="1" stop-color="{ORANGE}"/></linearGradient></defs>'
         f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{T["line"]}" stroke-width="4" stroke-linecap="round"/>'
         f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="url(#tl)" stroke-width="4" stroke-linecap="round" class="draw"/>')
    for yr, m in (('2024', 4), ('2025', 16), ('2026', 28)):
        b += (f'<line x1="{X(m)}" y1="{y-8}" x2="{X(m)}" y2="{y+8}" stroke="{T["muted"]}" stroke-opacity=".5"/>'
              '')
    for m in ALL_MONTHS:
        b += f'<circle cx="{X(m):.1f}" cy="{y}" r="4" fill="{T["card"]}" stroke="{T["muted"]}" stroke-width="2"/>'
    for k, (m, d, l, c, up) in enumerate(EVENTS):
        x = X(m); big = 'Makeathon' in l
        ty = y - 34 if up else y + 50
        b += (f'<g class="ev" style="animation-delay:{0.25+k*0.22:.2f}s">'
              f'<line x1="{x:.1f}" y1="{y + (-10 if up else 10)}" x2="{x:.1f}" y2="{y + (-24 if up else 24)}" stroke="{c}" stroke-width="2"/>'
              f'<circle cx="{x:.1f}" cy="{y}" r="{10 if big else 7}" fill="{c}"/>'
              + (f'<circle cx="{x:.1f}" cy="{y}" r="16" stroke="{c}" stroke-opacity=".5" class="ring"/>' if big else '')
              + f'<text x="{x:.1f}" y="{ty - (22 if up else 0)}" text-anchor="middle" class="mono" font-size="13" fill="{T["muted"]}">{d}</text>'
              f'<text x="{x:.1f}" y="{ty + (0 if up else 22)}" text-anchor="middle" font-size="16" font-weight="{700 if big else 600}" fill="{T["text"]}">{esc(l)}</text></g>')
    b += (f'<text x="{x0}" y="46" font-size="14" class="mono" fill="{T["orange_t"]}">SEP 2023 → MAY 2026</text>'
          f'<text x="{x1}" y="46" text-anchor="end" font-size="14" fill="{T["muted"]}">Every dot is a UniAI event</text>'
          f'<text x="{x0}" y="300" font-size="14" fill="{T["muted"]}">Athens: AUEB · Eugenides Foundation · Peace and Friendship Stadium · Medical School of Athens · Impact Hub</text>')
    style = ('.draw{stroke-dasharray:1100;animation:dr 2.4s cubic-bezier(.6,0,.2,1) .1s both}'
             '@keyframes dr{from{stroke-dashoffset:1100}to{stroke-dashoffset:0}}'
             '.ev{animation:fi .6s ease-out both}@keyframes fi{from{opacity:0}to{opacity:1}}'
             '.ring{transform-box:fill-box;transform-origin:center;animation:pu 2.6s ease-out 2.6s infinite}'
             '@keyframes pu{0%{opacity:.9;transform:scale(.6)}100%{opacity:0;transform:scale(1.6)}}')
    return svg(W, H, 'UniAI timeline, September 2023 to May 2026.',
               'Eighteen events on a timeline. Highlights: first kick-off (Sep 2023), How to hack an LLM? workshop '
               '(Oct 2023), Makeathon 2024 (Apr 2024), Intro to AI (Nov 2024), AI x Medicine (Mar 2025), Makeathon '
               '2025 (May 2025), RoboAI Lab (Dec 2025), CodAIng Session (Mar 2026), Makeathon 2026 (May 2026).',
               b, style)


def makeathon(t, T):
    W, H = 1200, 300
    eds = [('2024', '19–21 April', 'Eugenides Foundation'),
           ('2025', '23–25 May', 'Peace and Friendship Stadium'),
           ('2026', '15–17 May', 'Athens University of Economics and Business')]
    b = (f'<defs><linearGradient id="mk" x1="0" y1="0" x2="1200" y2="300" gradientUnits="userSpaceOnUse">'
         f'<stop stop-color="{ORANGE}" stop-opacity="{T["glow"]*.7:.2f}"/><stop offset=".55" stop-color="{PURPLE}" stop-opacity="{T["glow"]*.5:.2f}"/>'
         f'<stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient></defs>'
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="{T["card"]}" stroke="{T["line"]}"/>'
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="url(#mk)"/>'
         f'<text x="48" y="74" class="mono" font-size="14" fill="{T["orange_t"]}">FLAGSHIP EVENT</text>'
         f'<text x="48" y="128" font-size="46" font-weight="800" letter-spacing="-1" fill="{T["text"]}">Makeathon</text>'
         f'<text x="48" y="172" font-size="18" fill="{T["muted"]}">Three days. Challenges set by partner</text>'
         f'<text x="48" y="198" font-size="18" fill="{T["muted"]}">companies. Student teams design, build</text>'
         f'<text x="48" y="224" font-size="18" fill="{T["muted"]}">and pitch AI prototypes to a jury.</text>')
    for k, (y, d, v) in enumerate(eds):
        x = 470 + k * 240
        cur = k == 2
        b += (f'<g class="cd" style="animation-delay:{k*0.15:.2f}s">'
              f'<rect x="{x}" y="40" width="216" height="220" rx="18" fill="{T["card2"]}" stroke="{ORANGE if cur else T["line"]}" stroke-opacity="{1 if cur else 1}"/>'
              f'<text x="{x+24}" y="104" font-size="44" font-weight="800" fill="{ORANGE if cur else T["text"]}">{y}</text>'
              f'<text x="{x+24}" y="140" class="mono" font-size="14" fill="{T["muted"]}">{d}</text>')
        words = v.split(' '); lines = ['']
        for w_ in words:
            if len(lines[-1] + ' ' + w_) > 20: lines.append(w_)
            else: lines[-1] = (lines[-1] + ' ' + w_).strip()
        for i, l in enumerate(lines):
            b += f'<text x="{x+24}" y="{190+i*24}" font-size="16" fill="{T["text"]}">{esc(l)}</text>'
        b += '</g>'
    style = ('.cd{animation:up .9s cubic-bezier(.2,.7,.2,1) both}'
             '@keyframes up{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}')
    return svg(W, H, 'Makeathon, the UniAI flagship event.',
               'Three days. Challenges set by partner companies. Student teams design, build and pitch AI prototypes '
               'to a jury. Editions: 2024, 19 to 21 April, Eugenides Foundation. 2025, 23 to 25 May, Peace and '
               'Friendship Stadium. 2026, 15 to 17 May, Athens University of Economics and Business.', b, style)


def button(t, T, label, sub, col, ic):
    W, H = 380, 96
    icons = {
        'member': '<circle cx="12" cy="8" r="5"/><path d="M2 24c1.5-5 5.5-8 10-8s8.5 3 10 8"/><path d="M24 6v8M20 10h8"/>',
        'partner': '<path d="m2 13 6-6 5 3 5-3 6 6-9 9z"/><path d="m9 15 3 3M13 13l3 3"/>',
        'blog': '<path d="M5 3h12l6 6v16H5z"/><path d="M17 3v6h6M9 14h10M9 19h7"/>',
    }
    b = (f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="{T["card"]}" stroke="{T["line"]}"/>'
         f'<rect x="1" y="{H-5}" width="{W-2}" height="4" fill="{col}" class="bar"/>'
         f'<rect x="22" y="22" width="52" height="52" rx="14" fill="{col}" fill-opacity=".13"/>'
         f'<g transform="translate(34 34)" stroke="{col}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round" fill="none">{icons[ic]}</g>'
         f'<text x="94" y="45" font-size="20" font-weight="700" fill="{T["text"]}">{esc(label)}</text>'
         f'<text x="94" y="70" font-size="15" fill="{T["muted"]}">{esc(sub)}</text>'
         f'<path d="m{W-44} 40 8 8-8 8" stroke="{T["muted"]}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" class="ar"/>')
    style = ('.ar{animation:nu 2.4s ease-in-out infinite}@keyframes nu{50%{transform:translateX(4px)}}'
             f'.bar{{clip-path:inset(0 0 0 0 round 0 0 18px 18px)}}')
    return svg(W, H, label, f'{label}: {sub}', b, style)


def footer(t, T):
    W, H = 1200, 150
    lw = 210; lh = round(LOGO_SZ[1] * lw / LOGO_SZ[0])
    b = (f'<defs><linearGradient id="fl" x1="0" x2="{W}" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
         f'<stop stop-color="{ORANGE}" stop-opacity="0"/><stop offset=".3" stop-color="{ORANGE}"/>'
         f'<stop offset=".7" stop-color="{PURPLE}"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></linearGradient></defs>'
         f'<path class="wv" d="M0 22 C150 2 300 42 450 22 S750 2 900 22 S1200 42 1350 22 S1650 2 1800 22 S2100 42 2250 22" stroke="url(#fl)" stroke-width="2"/>'
         f'<image href="{LOGO}" x="{(W-lw)/2}" y="50" width="{lw}" height="{lh}"/>'
         f'<text x="{W/2}" y="140" text-anchor="middle" font-size="14" fill="{T["muted"]}">Athens, Greece · uniai.gr</text>')
    style = '.wv{animation:wv 12s linear infinite}@keyframes wv{to{transform:translateX(-900px)}}'
    return svg(W, H, 'UniAI Student Initiative', 'UniAI logo. Athens, Greece. uniai.gr', b, style)


def photos(t, T):
    files = ['teams_1.jpg', 'pitching_1.jpg', 'team_photo_1.jpg']
    W, gap, h = 1200, 18, 300
    w = (W - 2 * gap) // 3
    canvas = Image.new('RGB', (W * 2, h * 2), T['canvas'])
    for k, f in enumerate(files):
        im = Image.open(os.path.join(REPO, 'public', 'makeathon-2026', f)).convert('RGB')
        tw, th = w * 2, h * 2
        sc = max(tw / im.size[0], th / im.size[1])
        im = im.resize((round(im.size[0] * sc), round(im.size[1] * sc)), Image.LANCZOS)
        l = (im.size[0] - tw) // 2; tp = (im.size[1] - th) // 2
        im = im.crop((l, tp, l + tw, tp + th))
        mask = Image.new('L', (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw - 1, th - 1), radius=36, fill=255)
        canvas.paste(im, (k * (w + gap) * 2, 0), mask)
    canvas.save(os.path.join(A, f'makeathon-photos-{t}.jpg'), quality=80, optimize=True, progressive=True)


for t, T in THEMES.items():
    write(f'hero-{t}.svg', hero(t, T))
    write(f'pillars-{t}.svg', pillars(t, T))
    write(f'timeline-{t}.svg', timeline(t, T))
    write(f'makeathon-{t}.svg', makeathon(t, T))
    write(f'btn-member-{t}.svg', button(t, T, 'Become a member', 'Join a team and build with us', ORANGE, 'member'))
    write(f'btn-partner-{t}.svg', button(t, T, 'Become a partner', 'Set a challenge, host a workshop', PURPLE, 'partner'))
    write(f'btn-blog-{t}.svg', button(t, T, 'Read our blog', 'Articles and news, in EN and GR', ORANGE, 'blog'))
    write(f'footer-{t}.svg', footer(t, T))
    photos(t, T)
print('ok')
