"""Join individually clickable GitHub images into one snowy, gapless profile."""
import random
import re
import sys
from html import escape
from pathlib import Path
from season import still

# The dimensions below use one coordinate system across a row, including links.
SKY = '#121c3e'
PROJECTS = {
    'ledger': 'Ledger', 'gateway': 'Gateway', 'release': 'Rollouts',
    'disputes': 'Disputes', 'restore': 'Restore', 'invoice': 'Invoices',
}
NAV = [
    ('portfolio', 'Portfolio', 25), ('resume', 'Résumé', 21),
    ('linkedin', 'LinkedIn', 22), ('x', 'X', 10), ('email', 'Email', 22)
]


def snow(width, height, seed, animated, opacity):
    """Two tiled planes of pixel snow with different speeds and sizes."""
    rng = random.Random(seed)
    parts = []
    if animated:
        parts.append('''<style>
 @keyframes powder {0%{transform:translate(0,0)}25%{transform:translate(9px,35px)}
  50%{transform:translate(2px,70px)}75%{transform:translate(-6px,105px)}
  100%{transform:translate(0,140px)}}
</style>''')
    for i, (size, seconds, density) in enumerate([(2, 8, 700), (3, 4.6, 1800)]):
        dots = []
        for _ in range(max(3, round(width*140 / density))):
            x, y = rng.randint(-8, width+8), rng.randrange(140)
            if rng.random() < .12 and i:
                dots.append(f'M{x-2} {y}h7v2h-7ZM{x+1} {y-3}h1v8h-1Z')
            else:
                dots.append(f'M{x} {y}h{size}v{size}h-{size}Z')
        motion = f' style="animation:powder {seconds}s linear infinite"' if animated else ''
        parts.append(f'<defs><path id="dots{i}" d="{"".join(dots)}"/></defs>')
        parts.append(f'<g opacity="{opacity*(.65 if i == 0 else 1):.2f}" fill="#e2f6ff"{motion}>')
        for y in range(-140, height+2, 140):
            parts.append(f'<use href="#dots{i}" y="{y}"/>')
        parts.append('</g>')
    return '\n'.join(parts)


def frame(width, height, label, content, animated, opacity=.77):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"
  style="background:{SKY}" preserveAspectRatio="none" font-family="Arial, sans-serif" role="img" aria-label="{escape(label)}">
<rect x="-5" y="-5" width="{width+10}" height="{height+10}" fill="{SKY}"/>
{snow(width, height, label, animated, opacity)}
{content}
</svg>
'''


def text(x, y, size, title, color='#f5f9ff', anchor='middle', weight=600):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(title)}</text>'


def pine(x, base, scale):
    return f'''<g transform="translate({x} {base}) scale({scale})">
<path d="M-3 0v-7h-20l11-15h-7l13-17h-8L0-63l14 24H6l13 17h-7l11 15H3v7Z" fill="#314b83"/>
<path d="M0-63l-10 18 6-3 4 5 4-5 6 3ZM-6-39l-12 16 10-5 2 3 6-6 5 5 4-2 9 5-12-16-6 5ZM-12-22l-10 14 9-4 3 2 10-6 7 5 6-1 9 4-10-14-12 6Z" fill="#a3c9f2"/>
<path d="M0-63l-6 12 6-3 4 2ZM-5-39l-8 11 9-6 3 2 1-2Z" fill="#f3fcff"/>
<path d="M-5-43h3v3h-3ZM8-23h3v3H8zM-12-10h3v3h-3Z" fill="#ffc996"/></g>'''


def heading(width, label, mobile, motion):
    h = 72 if mobile else 94
    size = 31 if mobile else 38
    y = h//2+3
    end = {'Projects': 221, 'Skills': 178, 'GitHub stats': 285}[label]
    if not mobile:
        end += 47
    ice = f'''<g transform="translate({34 if mobile else 52} {y}) scale({1 if mobile else 1.26})">
 <path d="M-16 0H16M0-16V16M-11-11 11 11M-11 11 11-11M-5-14 0-10 5-14M-5 14 0 10 5 14M-14-5 -10 0 -14 5M14-5 10 0 14 5" fill="none" stroke="#7de5fb" stroke-width="2.6"/>
 <rect x="-3" y="-3" width="6" height="6" fill="#deffff"/></g>'''
    title = text(64 if mobile else 91, y+size*.34, size, label, anchor='start', weight=700)
    ridge = f'<path d="M{end} {y}H{width-34}" stroke="#456496" stroke-width="2"/>'
    trees = ''.join(pine(width-d, y+7, size) for d, size in [(72,.45),(47,.63),(27,.39)])
    return frame(width,h,label,ice+title+ridge+trees,motion,.55)


def links(width, mobile, motion):
    h = 70 if mobile else 89
    for key, label, pct in NAV:
        w = width*pct//100
        x = w//2
        if not mobile:
            x += {'portfolio':57, 'resume':-4, 'linkedin':-51, 'x':-41, 'email':-34}[key]
        else:
            x += {'portfolio':5, 'email':-8}.get(key,0)
        name = text(x, h*.68, 24 if mobile else 29, label, '#99edff')
        length = (13 if mobile else 16)*len(label)
        name += f'<path d="M{x-length//2} {h*.68+7}h{length}" stroke="#62b6dc" stroke-width="1.5"/>'
        yield key,frame(w,h,label,name,motion,.52)
    h = 52 if mobile else 62
    role = 'Software engineer at Clean Fanatics'
    content = text(width//2, h*.59, 23 if mobile else 27, role+' ↗', '#e4eaff', weight=500)
    yield 'job',frame(width,h,role,content,motion,.45)


def project(name, short, mobile, motion):
    # Pad each landscape with sky, keeping the same aspect ratio in each row.
    source = Path(f'assets/{name}-scene.svg').read_text()
    if mobile:
        source = source.replace('viewBox="0 0 172 98"', 'viewBox="32 0 108 98"')
        source = source.replace('<rect width="172" height="98" rx="6"', '<rect x="32" width="108" height="98" rx="6"')
        source = re.sub(r'>[^<>]*</text>', f'>{short}</text>', source)
    w, h = (200, 165) if mobile else (400, 210)
    pad = 12 if mobile else 27
    source = source.replace('width="516" height="294"',f'x="{pad}" y="3" width="{w-2*pad}" height="{h-6}"')
    return frame(w,h,short,source if motion else still(source),motion)


def panels(mobile, motion):
    width = 600 if mobile else 1200
    yield from links(width,mobile,motion)
    for name,label in [('projects','Projects'),('skills','Skills'),('stats','GitHub stats')]:
        yield name+'-title',heading(width,label,mobile,motion)
    for name,short in PROJECTS.items():
        yield name,project(name,short,mobile,motion)
    h = 50 if mobile else 66
    demo = text(width//6, h*.61, 24 if mobile else 26, 'Demo ↗','#95e4ff')
    yield 'demo',frame(width//3,h,'Demo',demo,motion,.6)

    suffix = ('-mobile' if mobile else '') + ('' if motion else '-still')
    skills = Path(f'assets/skills{suffix}.svg').read_text()
    w,h = (616,618) if mobile else (1024,405)
    skills = skills.replace('<svg ', f'<svg style="background:{SKY}" preserveAspectRatio="none" ',1)
    skills = skills.replace('rx="12" fill="url(#sky)"',f'fill="{SKY}"')
    yield 'skills',skills.replace('<path stroke="#aebee8"',snow(w,h,'skills',motion,.34)+'\n<path stroke="#aebee8"',1)


def draw(folder):
    for mobile in [False,True]:
        for motion in [True,False]:
            suffix = ('-mobile' if mobile else '') + ('' if motion else '-still')
            for name,src in panels(mobile, motion):
                (folder / f'{name}{suffix}.svg').write_text(src)
            path = folder / f'activity{suffix}.svg'
            stats = path.read_text().replace('<svg ', f'<svg style="background:{SKY}" preserveAspectRatio="none" ', 1)
            field = snow(960,650 if mobile else 410,'stats',motion,.34)
            stats = stats.replace('rx="12" fill="url(#night)"/>',f'fill="{SKY}"/>\n{field}')
            path.write_text(stats)
    # The top illustration should meet the next row without rounded lower corners.
    for suffix in ['', '-still']:
        path = folder / f'skyline{suffix}.svg'
        path.write_text(path.read_text().replace('height="180" rx="6"', 'height="188" rx="6"'))


if __name__ == '__main__':
    draw(Path(sys.argv[1]))
