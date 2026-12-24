"""Run from the profile repo root. Use only publicly visible GitHub data."""

import utils.session
import datetime as dt
import calendar
import html
import json
import re
import os
import time
from urllib.error import HTTPError, URLError
from collections import Counter
from pathlib import Path
from urllib.request import urlopen, Request



def fetch(url, payload=None):
    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {"User-Agent": "Limhai12-OB-profile", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if payload:
        headers["Content-Type"] = "application/json"
    for attempt in range(3):
        try:
            with urlopen(Request(url, data=json.dumps(payload).encode() if payload else None,
                                 headers=headers), timeout=30) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


until = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
first = until.replace(month=1, day=1)
query = """query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    contributionsCollection(from:$from,to:$to) {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}"""
result = fetch("https://api.github.com/graphql", {"query": query, "variables": {
    "login": "Limhai12-OB", "from": first.isoformat() + "T00:00:00Z",
    "to": until.isoformat() + "T23:59:59Z"}})
if result.get("errors"):
    raise ValueError("GitHub GraphQL contribution query failed")
calendar_data = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar_data["weeks"]
counts = {dt.date.fromisoformat(d["date"]): d["contributionCount"]
          for w in weeks for d in w["contributionDays"]}
months = Counter()
week = Counter()
longest = run = 0
span = "NO STREAK YET"
for offset in range((until - first).days + 1):
    d = first + dt.timedelta(days=offset)
    # Abort on missing dates or changed markup, preserving the last good cards.
    n = counts[d]
    months[d.month] += n
    week[d.strftime("%a")] += n
    run = run + 1 if n else 0
    if run > longest:
        longest = run
        span = f"{d - dt.timedelta(days=run - 1):%b %d} – {d:%b %d}".upper()
total = sum(months.values())
if total != calendar_data["totalContributions"]:
    raise ValueError("Contribution calendar total does not match daily counts")
print(f"Validated API-visible contributions: {first} to {until}: {total}")
best, peak = months.most_common(1)[0]
weekday, frequency = week.most_common(1)[0]
repos = {}
page = 1
while True:
    batch = (
        fetch(
            "https://api.github.com/users/Limhai12-OB/repos?per_page=100"
            + (f"&page={page}" if page > 1 else "")
        )
    )
    for repo in batch:
        if not repo["private"]:
            repos[repo["id"]] = repo
    if len(batch) < 100:
        break
    page += 1
if not repos:
    raise ValueError("Empty repository list")
stars = sum(r["stargazers_count"] for r in repos.values())
languages = Counter()
for repo in repos.values():
    if not repo["fork"]:
        languages.update(fetch(repo["languages_url"]))
classified = sum(languages.values())
top = languages.most_common(4)
other = classified - sum(n for _, n in top)
if other:
    top.append(("Other", other))
print(until, total, longest, stars, top)
# Native SVG rendering: no raster images or external fonts.
bg, white, lime, pink, blue, purple, orange = (
    "#101112", "#fafaf6", "#deff26", "#ff69a5", "#2514f5", "#c7baff", "#ff6028")
legend = [f"{name} {100*n/max(classified,1):.1f}%" for name, n in top]


def render(theme):
    global bg, white
    bg, white = ("#101112", "#fafaf6") if theme == "dark" else ("#f4f4ef", "#171717")
    ink = "#101112"
    parts = []
    def rect(x,y,w,h,c,r=20):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
    def label(x,y,t,size=24,c=ink,weight=700):
        parts.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{weight}">{html.escape(str(t))}</text>')
    def save(name,h):
        Path("assets").mkdir(exist_ok=True)
        Path(f"assets/{name}-{theme}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {h}" font-family="Arial, sans-serif">' +
            "".join(parts) + "</svg>\n")
        parts.clear()
    rect(0,0,1000,380,bg,28)
    label(40,65,"GITHUB WRAPPED / @LIMHAI12-OB",24,white)
    label(40,165,"Limhai’s",90,white)
    label(40,270,f"{until.year} Wrapped",90,white)
    label(40,335,"Computer Science student · Web development",25,white)
    rect(820,45,140,140,lime,70)
    rect(790,200,170,120,pink,30)
    rect(745,125,90,90,blue,18)
    save("cover",380)
    rect(0,0,1000,1040,bg,28)
    rect(30,30,590,330,lime)
    rect(640,30,330,330,pink)
    label(55,75,"API-VISIBLE CONTRIBUTIONS",20)
    label(55,185,f"{total:,}",100)
    for i in range(12):
        h = 100 * months[i+1] / max(peak,1)
        if h: rect(55+i*45,310-h,32,h,ink,4)
        label(55+i*45,340,calendar.month_abbr[i+1],15)
    label(665,75,"LONGEST STREAK")
    label(665,185,longest,100)
    label(665,230,span,19)
    label(665,285,f"Current: {run} days",24)
    for i,(color,title,value,sub) in enumerate([
        (purple,"BEST MONTH",calendar.month_abbr[best] if total else "—",f"{peak} contributions"),
        (orange,"TOP WEEKDAY",weekday if total else "—",f"{frequency} contributions"),
        (blue,"STARS",stars,f"{len(repos)} public repos")]):
        x=30+i*320
        c="#ffffff" if i==2 else ink
        rect(x,380,300,190,color)
        label(x+20,425,title,22,c)
        label(x+20,505,value,58,c)
        label(x+20,545,sub,20,c)
    label(30,620,"LANGUAGE BYTES · PUBLIC NON-FORK REPOS",24,white)
    x=30
    colors=[lime,pink,purple,orange,"#b8bcc5"]
    for (name,n),color in zip(top,colors):
        w=940*n/max(classified,1)
        rect(x,650,w,28,color,0)
        x+=w
    for i,((name,n),color) in enumerate(zip(top,colors)):
        x=30+(i%3)*320
        y=720+(i//3)*36
        rect(x,y-16,16,16,color,3)
        label(x+24,y,f"{name} ({100*n/max(classified,1):.1f}%)",20,white)
    label(30,810,"DAILY CONTRIBUTION HEATMAP",24,white)
    origin = first - dt.timedelta(days=(first.weekday()+1)%7)
    maximum = max(counts.values(), default=0)
    for d,n in sorted(counts.items()):
        if not first <= d <= until:
            continue
        offset = (d-origin).days
        shade = "#55585b" if not n else ["#47652c","#719d32","#a5c928",lime][min(3, int(4*n/max(maximum,1)))]
        rect(30+(offset//7)*17.5,830+(offset%7)*17,14,14,shade,3)
    label(30,990,f"Jan 1 – {until:%b %d, %Y} UTC · API-visible activity",19,white)
    save("activity",1040)


for theme in ("dark","light"):
    render(theme)

readme = Path("README.md")
text = readme.read_text()
summary = (
    f"Jan 1 through {until:%b %d, %Y}. {total} contributions. Longest streak in this period: {longest} days. {stars} stars across {len(repos)} public repositories. Primary languages: "
    + ", ".join(legend)
    + "."
)
for name, alt in [("activity", summary), ("cover", f"Limhai’s {until.year} GitHub Wrapped.")]:
    picture = (
        f'<picture>\n'
        f'  <source media="(prefers-color-scheme: dark)" srcset="./assets/{name}-dark.svg">\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="./assets/{name}-light.svg">\n'
        f'  <img src="./assets/{name}-dark.svg" width="100%" alt="{html.escape(alt)}">\n'
        f'</picture>'
    )
    pattern = r'<picture>\s*<source[^>]*srcset="./assets/' + name + r'-dark\.svg"[\s\S]*?</picture>|<img src="./assets/' + name + r'\.png"[^>]*>'
    text, changes = re.subn(pattern, lambda m: picture, text)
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
    "**Language bytes across public non-fork repos:** "
    + " · ".join(f"{name} ({100*n/max(classified,1):.1f}%)" for name, n in top),
    "",
    f"<sub>Jan 1 – {until:%b %d, %Y} · API-visible activity through the last completed UTC day; may differ from the signed-in GitHub calendar. Refreshed automatically.</sub>",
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
