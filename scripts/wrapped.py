"""Run from the profile repo root. Uses only publicly visible GitHub data.

Reads the contribution calendar and public repos of the account, then
rewrites the block between the WRAPPED markers in README.md as plain text.
"""

import calendar
import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen

USER = "Limhai12-OB"


def fetch(url):
    with urlopen(
        Request(url, headers={"User-Agent": f"{USER}-profile"}), timeout=30
    ) as response:
        return response.read().decode()


# Use complete days so a partial day cannot distort the streak.
until = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
first = until.replace(month=1, day=1)
s = fetch(f"https://github.com/users/{USER}/contributions")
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
span = ""
for offset in range((until - first).days + 1):
    d = first + dt.timedelta(days=offset)
    # Abort on missing dates or changed markup, preserving the last good README.
    n = int(counts[dates[d]].replace("No", "0").replace(",", ""))
    months[d.month] += n
    week[d.strftime("%A")] += n
    run = run + 1 if n else 0
    if run > longest:
        longest = run
        span = f"{d - dt.timedelta(days=run - 1):%b %d} – {d:%b %d}"
total = sum(months.values())
best, peak = months.most_common(1)[0]
weekday, frequency = week.most_common(1)[0]

repos = {}
page = 1
while True:
    batch = json.loads(
        fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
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
top = languages.most_common(5)
other = sum(languages.values()) - sum(n for _, n in top)
if other:
    top.append(("Other", other))
print(until, total, longest, stars, top)


def plural(n, word):
    return f"{n:,} {word}" + ("" if n == 1 else "s")


month_range = range(1, until.month + 1)
lines = [
    f"## {until.year} on GitHub",
    "",
    "| Contributions | Longest streak | Best month | Top weekday | Stars | Public repos |",
    "| :-: | :-: | :-: | :-: | :-: | :-: |",
    "| **{}** | **{}**{} | **{}**<br><sub>{}</sub> | **{}**<br><sub>{}</sub> | **{}** | **{}** |".format(
        f"{total:,}",
        plural(longest, "day"),
        f"<br><sub>{span}</sub>" if span else "",
        calendar.month_abbr[best] if total else "—",
        plural(peak, "contribution"),
        weekday if total else "—",
        plural(frequency, "contribution"),
        stars,
        len(repos),
    ),
    "",
    "**Contributions by month**",
    "",
    "| " + " | ".join(calendar.month_abbr[m] for m in month_range) + " |",
    "| " + " | ".join(":-:" for _ in month_range) + " |",
    "| " + " | ".join(f"{months[m]:,}" for m in month_range) + " |",
    "",
    "**Languages across my repos:** "
    + " · ".join(f"{name} ({n})" for name, n in top),
    "",
    f"<sub>Jan 1 – {until:%b %d, %Y} · pulled from my public GitHub activity, updated daily.</sub>",
]

readme = Path("README.md")
text, changes = re.subn(
    r"(<!-- WRAPPED:START -->\n).*?(<!-- WRAPPED:END -->)",
    lambda m: m[1] + "\n".join(lines) + "\n" + m[2],
    readme.read_text(),
    flags=re.S,
)
if changes != 1:
    raise ValueError("Missing or duplicate WRAPPED markers in README.md")
readme.write_text(text)
