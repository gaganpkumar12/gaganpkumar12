"""Render the GitHub profile's public numbers and an animated calendar. No dependencies."""
import json
import random
import sys
from datetime import date
from itertools import groupby
from pathlib import Path

WIDTH = 960
PITCH = 17
EMPTY = "#293356"
COLORS = ("#6253ad", "#8773ee", "#54bcf2", "#6cf2cf")
BODY = ("#ffbc59", "#ffa156", "#ff825f", "#ff716e", "#f35983", "#e64e94", "#ce4fa9", "#b55aca")


def cycle(columns):
    """Splice clockwise 2x2 loops into a single continuous route with no overlaps."""
    edges = {}
    for y in range(0, 8, 2):
        for x in range(0, columns, 2):
            a, b, c, d = (x, y), (x+1, y), (x+1, y+1), (x, y+1)
            edges.update({a: b, b: c, c: d, d: a})

    # A fixed seed keeps the route stable between daily renders.
    rng = random.Random(91)
    visited = {(0, 0)}
    frontier = [(0, 0)]
    while frontier:
        x, y = rng.choice(frontier)
        # Each adjacent pair of loops shares two oppositely directed edges.
        links = {
            (x+2, y): ((x+1, y), (x+2, y+1)),
            (x-2, y): ((x, y+1), (x-1, y)),
            (x, y+2): ((x+1, y+1), (x, y+2)),
            (x, y-2): ((x, y), (x+1, y-1)),
        }
        choices = [q for q in links if q in edges and q not in visited]
        if not choices:
            frontier.remove((x, y))
            continue
        target = rng.choice(choices)
        a, b = links[target]
        edges[a], edges[b] = edges[b], edges[a]
        visited.add(target)
        frontier.append(target)

    path = [(0, 0)]
    for _ in range(len(edges) - 1):
        path.append(edges[path[-1]])
    assert len(set(path)) == len(edges) and path[-1] == (0, 1)
    return path


def route(columns, food):
    path = cycle(columns)
    # Skip empty detours while preserving every square that contains a contribution.
    turns = []
    for cell in path:
        index = len(turns) - 1
        while index > 0 and turns[index] not in food:
            x, y = turns[index-1]
            if abs(x-cell[0]) + abs(y-cell[1]) == 1:
                del turns[index:]
                break
            index -= 1
        turns.append(cell)
    assert food <= set(turns)
    return [(-i, 0) for i in range(3, 0, -1)] + turns + [(-i, 1) for i in range(1, 13)]


def stats(user):
    collection = user["contributionsCollection"]
    calendar = collection["contributionCalendar"]
    weeks = calendar["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    if not 52 <= len(weeks) <= 54 or sum(counts) != calendar["totalContributions"]:
        raise ValueError("Incomplete calendar. Keeping the previous graphics.")
    streak = max((len(list(g)) for active, g in groupby(counts, bool) if active), default=0)
    numbers = [
        ("Contributions", f'{sum(counts):,}', 'pulse'),
        ("Active days", str(sum(map(bool, counts))), 'calendar'),
        ("Best streak", f'{streak}d', 'flame'),
        ("Public commits", f'{collection["totalCommitContributions"]:,}', 'commit'),
        ("Public PRs", f'{collection["totalPullRequestContributions"]:,}', 'branch'),
        ("Public repos", f'{user["repositories"]["totalCount"]:,}', 'book'),
    ]
    return numbers, days


def stamp(d):
    return f'{d:%b} {d.day}, {d.year}'


def calendar_grid(days):
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    cells = {}
    for day in days:
        dt = date.fromisoformat(day["date"])
        n = (dt - first).days + (first.weekday()+1) % 7
        cells[divmod(n, 7)] = day["contributionCount"]
    return cells, f"{stamp(first)} – {stamp(last)}"


def icon(name, x, y):
    artwork = {
        'pulse': '''
          <path fill="#277985" d="M1 10h4v5H1zM6 6h4v9H6zM11 1h4v14h-4z"/>
          <path fill="#6cf2cf" d="M1 9h3v5H1zM6 5h3v9H6zM11 0h3v14h-3z"/>
          <path fill="#ceffed" d="M1 9h3v1H1zM6 5h3v1H6zM11 0h3v1h-3z"/>''',
        'calendar': '''
          <path fill="#8461cf" d="M1 3h14v12H1z"/>
          <path fill="#e0caff" d="M1 3h14v3H1zM2 7h12v7H2z"/>
          <path fill="#9972ed" d="M3 1h2v3H3zM11 1h2v3h-2z"/>
          <path fill="#463988" d="M4 8h2v2H4zM7 8h2v2H7zM10 8h2v2h-2zM4 11h2v2H4zM7 11h2v2H7z"/>''',
        'flame': '''
          <path fill="#ff715e" d="M7 0h2v2h2v2h1v3h1V5h1v3h1v4h-1v2h-2v1H4v-1H2v-2H1V8h1V6h1V4h1v3h1V5h1V3h1z"/>
          <path fill="#ffb549" d="M7 4h2v2h1v2h1v2h1V9h1v4h-2v2H5v-1H3v-4h2v1h1V8h1z"/>
          <path fill="#ffefab" d="M8 9h1v2h1v2h1v2H6v-3h1v-1h1z"/>''',
        'commit': '''
          <path fill="#ffb071" fill-rule="evenodd" d="M0 7h3V5h2V3h6v2h2v2h3v2h-3v2h-2v2H5v-2H3V9H0zM5 7v2h1v2h4V9h1V7h-1V5H6v2z"/>
          <path fill="#ffe5a2" d="M5 3h6v1H5zM3 5h2v1H3z"/>''',
        'branch': '''
          <path fill="#66cfff" fill-rule="evenodd" d="M1 1h5v5H4v5h2v5H1v-5h1V6H1zM3 3v1h1V3zM3 13v1h1v-1zM10 0h1v3h3v1h1v7h1v5h-5v-5h2V5h-2v2h-1V6H9V5H8V4H7V3h1V2h1V1h1zM13 13v1h1v-1z"/>''',
        'book': '''
          <path fill="#f985bc" d="M2 1h12v13H3v-1H2z"/>
          <path fill="#ffbfda" d="M2 1h2v11H2zM5 2h8v1H5zM5 4h1v1H5zM5 6h1v1H5zM5 8h1v1H5z"/>
          <path fill="#ffdfeb" d="M3 11h10v2H3z"/>
          <path fill="#bd528f" d="M6 12h4v4H9v-1H7v1H6z"/>''',
    }
    return f'<g transform="translate({x} {y}) scale(2.6)">{artwork[name]}</g>'


def header(numbers, dates, mobile, height):
    scale, cols = (1.5, 2) if mobile else (1, 3)
    boundary = 280 if mobile else 196
    lines = "M320 31v220M24 280h592" if mobile else "M320 31v139M640 31v139M30 196h900"
    result = [f'''<defs>
  <linearGradient id="night" x2="1" y2="1">
    <stop stop-color="#191f49"/><stop offset=".55" stop-color="#151c3e"/><stop offset="1" stop-color="#111833"/>
  </linearGradient>
</defs>
<rect width="960" height="{height}" rx="12" fill="url(#night)"/>
<g transform="scale({scale})">
<path stroke="#363c67" stroke-width="2" d="{lines}"/>''']
    for i, (label, value, symbol) in enumerate(numbers):
        x, y = 39 + 320*(i % cols), 57 + 84*(i // cols)
        result.append(icon(symbol, x, y-21))
        result.append(f'<text x="{x+63}" y="{y}" font-size="42" font-weight="bold" fill="#fff9ee">{value}</text>')
        result.append(f'<text x="{x+63}" y="{y+30}" font-size="{26 if mobile else 24}" fill="#c2cdee">{label}</text>')
    result.append(f'<g transform="translate(0 {boundary-196})">')
    result.append(f'<text x="31" y="232" font-size="21" fill="#c3cded">{dates}</text>')
    result.append(f'<g transform="translate({-312 if mobile else 0} 0)">')
    result.append('<g font-size="19" fill="#adb9dc"><text x="690" y="232">Less</text><text x="882" y="232">More</text></g>')
    for i, color in enumerate((EMPTY, *COLORS)):
        result.append(f'<rect x="{748+26*i}" y="216" width="17" height="17" rx="3" fill="{color}"/>')
    result.append("</g></g></g>")
    return result


def animation(path, food, center):
    """The head, tail and squares all share one timeline, including the reset."""
    frames = len(path) + 20
    millis = 100
    timing = f"{frames*millis}ms linear infinite"
    css = [f".tile {{animation: {timing} -1700ms}}", "@keyframes crawl {"]
    turns = ["@keyframes turn {"]
    previous = None
    for i, point in enumerate(path):
        x, y = center(point)
        t = f"{100*i/frames:.3f}%"
        css.append(f"{t}{{transform:translate({x}px,{y}px)}}")
        if i+1 < len(path):
            dx, dy = (b-a for a, b in zip(point, path[i+1]))
            angle = {(1, 0): 0, (0, 1): 90, (-1, 0): 180, (0, -1): 270}[dx, dy]
            if angle != previous:
                turns.append(f"{t}{{transform:rotate({angle}deg)}}")
                previous = angle
    css.extend(["100%{transform:translate(-40px,280px)}}", *turns, "}"])
    for i, point in enumerate(path):
        if point in food:
            t = 100*i/frames
            css.append(f"@keyframes eat{i}{{0%,{t-.1:.3f}%{{opacity:1}}"
                       f"{t:.3f}%,96%{{opacity:0}}99%,100%{{opacity:1}}}}")
    css.append("@keyframes flick{0%,65%{opacity:0}66%,100%{opacity:1}}")

    snake = []
    for i in range(len(BODY), 0, -1):
        size = 17 - i//2
        snake.append(f'<rect width="{size}" height="{size}" rx="4" x="{-size/2}" y="{-size/2}" '
                     f'fill="{BODY[i-1]}" style="animation:crawl {timing} {(i-17)*millis}ms"/>')
    snake.append(f'''<g style="animation:crawl {timing} -1700ms">
      <g style="animation:turn {frames*millis}ms steps(1) infinite -1700ms">
        <path d="M9 0h6m0 0 3-3m-3 3 3 3" stroke="#ff8290" stroke-width="2.5" fill="none"
              style="animation:flick .6s steps(1) infinite"/>
        <rect x="-10" y="-10" width="21" height="20" rx="6" fill="#ffdb77" stroke="#2b2241" stroke-width="1.5"/>
        <path fill="#fff4b1" d="M-6-8h12v2H-6z"/>
        <path fill="#211335" d="M2-7h4v5H2zM2 2h4v5H2z"/>
        <path fill="white" d="M4-6h2v2H4zM4 3h2v2H4z"/>
      </g>
    </g>''')
    return '<style>\n' + '\n'.join(css) + '\n</style>', snake


def render(user, animated, mobile=False):
    height = 650 if mobile else 410
    top = height - 143
    numbers, days = stats(user)
    cells, dates = calendar_grid(days)
    columns = max(x for x, _ in cells) + 1
    start = (WIDTH-(columns-1)*PITCH)//2
    food = {xy for xy, count in cells.items() if count}
    path = route(columns, food)
    arrivals = {point: i for i, point in enumerate(path)}

    def center(point):
        x, y = point
        return start+x*PITCH, top+y*PITCH

    summary = ", ".join(f"{n} {label.lower()}" for label, n, _ in numbers)
    pieces = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}"
    font-family="Arial, sans-serif" role="img" aria-labelledby="title desc">
<title id="title">GitHub stats and contribution calendar</title>
<desc id="desc">{dates}. {summary}.</desc>''']
    pieces.extend(header(numbers, dates, mobile, height))
    snake = []
    if animated:
        style, snake = animation(path, food, center)
        pieces.append(style)

    # Levels use fixed thresholds so a single unusually busy day cannot wash out the year.
    for point, count in cells.items():
        x, y = center(point)
        square = f'<rect x="{x-7}" y="{y-7}" width="14" height="14" rx="3"'
        pieces.append(f'{square} fill="{EMPTY}"/>')
        if count:
            level = sum(count >= n for n in (3, 8, 20))
            effect = f' class="tile" style="animation-name:eat{arrivals[point]}"' if animated else ''
            pieces.append(f'{square} fill="{COLORS[level]}"{effect}/>')
    pieces.extend(snake)
    pieces.append("</svg>\n")
    return "\n".join(pieces)


if __name__ == "__main__":
    profile = json.load(sys.stdin)["data"]["user"]
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    for mobile, size in [(False, ""), (True, "-mobile")]:
        for animated, motion in [(True, ""), (False, "-still")]:
            filename = output / f"activity{size}{motion}.svg"
            filename.write_text(render(profile, animated, mobile), encoding="utf-8")
