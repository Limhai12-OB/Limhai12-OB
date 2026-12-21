"""Run from the profile repo root. Use only publicly visible GitHub data."""

import datetime as dt
import calendar
import html
import json
import re
from collections import Counter
from pathlib import Path
from urllib.request import urlopen, Request
from PIL import Image, ImageDraw, ImageFont


def fetch(url):
    with urlopen(
        Request(url, headers={"User-Agent": "Limhai12-OB-profile"}), timeout=30
    ) as response:
        return response.read().decode()


# Use complete days so a partial day cannot distort the streak.
until = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
first = until.replace(month=1, day=1)
s = fetch("https://github.com/users/Limhai12-OB/contributions")
counts = dict(
    re.findall(
        r'for="(contribution-day-component-[\d-]+)"[^>]*>(No|[\d,]+) contributions? on',
        s,
    )
)
dates = {
    dt.date.fromisoformat(date): key
    for date, key in re.findall(r'data-date="([^"]+)" id="([^"]+)"', s)
}
months = Counter()
week = Counter()
longest = run = 0
span = "NO STREAK YET"
for offset in range((until - first).days + 1):
    d = first + dt.timedelta(days=offset)
    # Abort on missing dates or changed markup, preserving the last good cards.
    n = int(counts[dates[d]].replace("No", "0").replace(",", ""))
    months[d.month] += n
    week[d.strftime("%a")] += n
    run = run + 1 if n else 0
    if run > longest:
        longest = run
        span = f"{d - dt.timedelta(days=run - 1):%b %d} – {d:%b %d}".upper()
total = sum(months.values())
best, peak = months.most_common(1)[0]
weekday, frequency = week.most_common(1)[0]
repos = {}
page = 1
while True:
    batch = json.loads(
        fetch(
            "https://api.github.com/users/Limhai12-OB/repos?per_page=100"
            + (f"&page={page}" if page > 1 else "")
        )
    )
    for repo in batch:
        repos[repo["id"]] = repo
    if len(batch) < 100:
        break
    page += 1
if not repos:
    raise ValueError("Empty repository list")
stars = sum(r["stargazers_count"] for r in repos.values())
languages = Counter(r["language"] for r in repos.values() if r["language"])
classified = sum(languages.values())
top = languages.most_common(4)
other = classified - sum(n for _, n in top)
if other:
    top.append(("Other", other))
print(until, total, longest, stars, top)
S = 3
bg = "#101112"
white = "#fafaf6"
lime = "#deff26"
pink = "#ff69a5"
blue = "#2514f5"
purple = "#c7baff"
orange = "#ff6028"


def start(h):
    global im, g
    im = Image.new("RGB", (1000 * S, h * S), bg)
    g = ImageDraw.Draw(im)


def box(x, y, w, h, r, c):
    g.rounded_rectangle(tuple(i * S for i in (x, y, x + w, y + h)), r * S, fill=c)


def label(x, y, t, size, c=bg, bold=820, tracking=-0.04, mono=False):
    f = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
        if mono
        else "scripts/inter.ttf",
        round(size * S),
    )
    if not mono:
        f.set_variation_by_axes([32, bold])
    for ch in t:
        g.text((round(x * S), y * S), ch, font=f, fill=c, anchor="ls")
        x += f.getlength(ch) / S + tracking * size


def tag(x, y, t, c=bg, size=18):
    label(x, y, t, size, c, tracking=0.04, mono=True)


def rail(n):
    for i in range(5):
        box(30 + i * 190, 24, 180, 6, 3, white if i < n else "#47484a")


def star(x, y, r, c):
    pts = []
    for a, b in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
        for i in range(51):
            t = i / 50
            u = r * (1 - t) ** 2
            v = r * t * t
            pts.append(((x + a * u - b * v) * S, (y + b * u + a * v) * S))
    g.polygon(pts, c)


def save(name):
    im.resize((2000, im.height * 2 // 3), Image.Resampling.LANCZOS).save(
        "assets/" + name + ".png"
    )


start(538)
rail(1)
tag(46, 99, "GITHUB WRAPPED  /  @LIMHAI12-OB", lime, 20)
for i, t in enumerate(["Limhai’s", str(until.year), "Wrapped"]):
    label(40, 220 + i * 109, t, 125, lime if i == 1 else white, 850, -0.045)
label(46, 500, "Third-year CS student into web development.", 27, white, 590, -0.015)
box(668, 60, 302, 302, 151, lime)
g.pieslice((790 * S, 323 * S, 1150 * S, 683 * S), 180, 270, pink)
box(939, 472, 31, 31, 0, bg)
box(908, 441, 62, 62, 31, pink)
tile = Image.new("RGBA", (210 * S, 210 * S))
ImageDraw.Draw(tile).rounded_rectangle(
    (30 * S, 30 * S, 180 * S, 180 * S), 24 * S, fill=blue
)
im.paste(
    (rot := tile.rotate(14, resample=Image.Resampling.BICUBIC)), (567 * S, 280 * S), rot
)
star(901, 337, 47, white)
save("cover")
start(875)
rail(2)
box(30, 58, 588, 335, 34, lime)
box(634, 58, 336, 335, 34, pink)
tag(60, 108, "CONTRIBUTIONS")
label(53, 239, str(total), min(149, 850 / len(str(total))))
for i, letter in enumerate("JFMAMJJASOND"):
    x = 59 + i * 44.7
    h = 6 + months[i + 1] * 99 / max(peak, 1)
    if months[i + 1]:
        box(x, 339 - h, 34, h, 5, bg if i + 1 == best else "#a3bd15")
    tag(x + 12, 368, letter, size=16)
tag(665, 108, "LONGEST STREAK")
label(658, 243, str(longest), min(149, 420 / len(str(longest))))
label(666, 284, "day" if longest == 1 else "days in a row", 33, bold=650)
tag(666, 362, span, size=17)


def contributions(n):
    return f"{n} CONTRIBUTION" + ("S" if n != 1 else "")


for i, (c, title, v, sub) in enumerate(
    [
        (
            purple,
            "BEST MONTH",
            calendar.month_abbr[best] if total else "—",
            contributions(peak),
        ),
        (orange, "TOP WEEKDAY", weekday if total else "—", contributions(frequency)),
        (blue, "STARS", str(stars), f"{len(repos)} PUBLIC REPOS"),
    ]
):
    x = 30 + i * 319
    ink = white if i == 2 else bg
    box(x, 409, 302, 239, 32, c)
    tag(x + 28, 456, title, ink)
    label(x + 24, 572, v, min(104, 370 / len(v)), ink)
    tag(x + 28, 618, sub, ink, 16)
star(913, 461, 31, lime)
tag(32, 713, "PRIMARY LANGUAGES BY REPOSITORY", white)
leader = top[0][0] if top else "—"
label(680, 715, leader, min(44, 410 / len(leader)), white)
x = 30
legend = [f"{name} {n}" for name, n in top]
units = [len(t) + 4 for t in legend]
left = 30
for (name, n), t, u, c in zip(
    top, legend, units, [lime, pink, purple, orange, "#b8bcc5"]
):
    width = n * (940 - 5 * (len(top) - 1)) / classified
    box(x, 741, width, 27, min(6, width / 2), c)
    x += width + 5
    space = 940 * u / sum(units)
    box(left, 796, 13, 13, 6, c)
    label(left + 22, 810, t, min(21, (space - 27) / (0.61 * len(t))), white, 600, -0.01)
    left += space
tag(32, 853, until.strftime("JAN 01 – %b %d, %Y").upper(), "#b8bcc5", 15)
tag(600, 853, f"{classified} REPOS WITH A DETECTED LANGUAGE", "#b8bcc5", 15)
save("activity")
readme = Path("README.md")
text = readme.read_text()
summary = (
    f"Jan 1 through {until:%b %d, %Y}. {total} contributions. Longest streak in this period: {longest} days. {stars} stars across {len(repos)} public repositories. Primary languages: "
    + ", ".join(legend)
    + "."
)
for name, alt in [
    ("activity", summary),
    (
        "cover",
        f"Limhai’s {until.year} GitHub Wrapped. I’m Limhai, a third-year Computer Science student interested in web development.",
    ),
]:
    text, changes = re.subn(
        r'(<img src="./assets/' + name + r'.png"[^>]* alt=")[^"]*"',
        lambda m: m[1] + html.escape(alt) + '"',
        text,
    )
    if changes != 1:
        raise ValueError("Missing or duplicate image: " + name)
readme.write_text(text)

# Same live numbers as plain text, inside the WRAPPED markers.
def plural(n, word):
    return f"{n:,} {word}" + ("" if n == 1 else "s")


month_range = range(1, until.month + 1)
day_names = {calendar.day_abbr[i]: calendar.day_name[i] for i in range(7)}
lines = [
    "<details>",
    "<summary>View these stats as text</summary>",
    "",
    "| Contributions | Longest streak | Best month | Top weekday | Stars | Public repos |",
    "| :-: | :-: | :-: | :-: | :-: | :-: |",
    "| **{}** | **{}**{} | **{}**<br><sub>{}</sub> | **{}**<br><sub>{}</sub> | **{}** | **{}** |".format(
        f"{total:,}",
        plural(longest, "day"),
        f"<br><sub>{span.title()}</sub>" if longest else "",
        calendar.month_abbr[best] if total else "—",
        plural(peak, "contribution"),
        day_names.get(weekday, weekday) if total else "—",
        plural(frequency, "contribution"),
        stars,
        len(repos),
    ),
    "",
    "| " + " | ".join(calendar.month_abbr[m] for m in month_range) + " |",
    "| " + " | ".join(":-:" for _ in month_range) + " |",
    "| " + " | ".join(f"{months[m]:,}" for m in month_range) + " |",
    "",
    "**Languages across my repos:** "
    + " · ".join(f"{name} ({n})" for name, n in top),
    "",
    f"<sub>Jan 1 – {until:%b %d, %Y} · pulled from my public GitHub activity, updated daily.</sub>",
    "</details>",
]
text, changes = re.subn(
    r"(<!-- WRAPPED:START -->\n).*?(<!-- WRAPPED:END -->)",
    lambda m: m[1] + "\n".join(lines) + "\n" + m[2],
    readme.read_text(),
    flags=re.S,
)
if changes != 1:
    raise ValueError("Missing or duplicate WRAPPED markers in README.md")
readme.write_text(text)
