"""Select the Bengaluru banner using the local date and render a motion-free copy."""
from datetime import datetime
from math import cos, pi, sin
from pathlib import Path
import random
import re
import sys
from zoneinfo import ZoneInfo

DIGITS = [
    [14,17,17,17,17,17,14], [4,12,4,4,4,4,14], [14,17,1,2,4,8,31],
    [30,1,1,14,1,1,30], [2,6,10,18,31,2,2], [31,16,16,30,1,1,30],
    [14,16,16,30,17,17,14], [31,1,2,4,8,8,8], [14,17,17,14,17,17,14],
    [14,17,17,15,1,1,14],
]


def year_lights(year):
    dots = []
    for digit, value in enumerate(str(year)):
        for row, bits in enumerate(DIGITS[int(value)]):
            for col in range(5):
                if bits & (16 >> col):
                    x = 376 + 15*digit + 2.5*col
                    dots.append(f"M{x} {19+row*2.5}h2v2h-2Z")
    return f'''<g style="animation:skyline 8s infinite">
      <ellipse cx="404" cy="28" rx="50" ry="18" fill="url(#bloom)" opacity=".25"/>
      <path d="{''.join(dots)}" fill="#ffe59a"/>
    </g>'''


def burst(x, y, radius, color, delay):
    rng = random.Random(x)
    rays = []
    for ray in range(24):
        angle = ray * pi / 12
        length = radius * rng.uniform(.79, 1.05)
        for step, distance in enumerate((1, .89, .78, .65, .51, .36, .23)):
            if step > 1 and rng.random() < .07*step:
                continue
            a = round(cos(angle)*distance*length)
            b = round(sin(angle)*distance*length)
            size = 1.8 if step == 0 else 1.1
            rays.append(f'M{a} {b}h{size}v{size}h-{size}Z')
    return f'''<g transform="translate({x} {y})">
      <g opacity="0" style="animation:launch 8s ease-out -{delay}s infinite">
        <path fill="{color}" d="M0 0h1v11H0zM0 13h1v4H0zM0 19h1v1H0z"/>
        <rect x="-1" y="-1" width="3" height="3" fill="#fff9dd"/>
      </g>
      <g opacity="{1 if delay < 3 else 0}" style="animation:fall 8s ease-in -{delay}s infinite">
        <g style="animation:burst 8s ease-out -{delay}s infinite">
          <circle r="{radius*1.35}" fill="url(#bloom)" opacity=".25"/>
          <path d="{''.join(rays)}" fill="{color}"/>
        </g>
      </g>
    </g>'''


def celebration(year):
    return '\n'.join(['''<style>
      @keyframes launch {
        0% {transform:translateY(70px);opacity:0}
        4% {opacity:.9}
        12% {transform:translateY(0);opacity:1}
        13%,100% {opacity:0}
      }
      @keyframes burst {
        0%,11.5% {transform:scale(.04);opacity:0}
        13% {transform:scale(.13);opacity:1}
        25% {transform:scale(.86);opacity:1}
        32% {opacity:.86}
        42%,100% {transform:scale(1.1);opacity:0}
      }
      @keyframes fall {
        0%,14% {transform:translateY(0);opacity:1}
        42%,100% {transform:translateY(19px);opacity:1}
      }
      @keyframes skyline {0%,55%,100% {opacity:1} 70%,90% {opacity:.72}}
    </style>''', year_lights(year),
        burst(343, 32, 26, '#ffbc7e', 2.2),
        burst(471, 28, 26, '#85ffdc', 1.65),
        burst(288, 17, 12, '#b7c5ff', 6.7),
        burst(362, 43, 15, '#93f3ff', 5.5),
        burst(457, 21, 18, '#ff90cd', 5.9),
        burst(491, 49, 13, '#ffed9d', 3.4),
    ])


def banner(today):
    winter = today.month in (12, 1)
    new_year = (today.month == 12 and today.day >= 26) or (today.month == 1 and today.day <= 6)
    source = Path('assets/winter.svg' if winter else 'assets/bengaluru.svg').read_text()
    if new_year:
        show = celebration(today.year + (today.month == 12))
        source = source.replace('<!-- celebration -->', show)
    return source


def still(svg):
    return re.sub(r' style="animation:[^"]+"', '', re.sub(r'<style>.*?</style>', '', svg, flags=re.S))


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    scene = banner(datetime.now(ZoneInfo('Asia/Kolkata')).date())
    (folder / 'skyline.svg').write_text(scene)
    (folder / 'skyline-still.svg').write_text(still(scene))
    projects = {'ledger': 'Ledger', 'gateway': 'Gateway', 'release': 'Rollouts'}
    for project, short_name in projects.items():
        scene = Path(f'assets/{project}-scene.svg').read_text()
        (folder / f'{project}-still.svg').write_text(still(scene))

        # On phones, crop the outer mountains so the art and titles stay readable.
        compact = scene.replace('viewBox="0 0 172 98" width="516"', 'viewBox="32 0 108 98" width="324"')
        compact = compact.replace('<rect width="172" height="98" rx="6"', '<rect x="32" width="108" height="98" rx="6"')
        compact = re.sub(r'>[^<>]*</text>', f'>{short_name}</text>', compact)
        (folder / f'{project}-mobile.svg').write_text(compact)
        (folder / f'{project}-mobile-still.svg').write_text(still(compact))
