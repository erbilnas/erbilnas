"""Updates dynamic parts of README.md from data/*.json.

- stats.svg alt text so screen readers get today's numbers
- contribution-city.svg alt text when calendar data exists
- the starred-lists block (header + clickable list cards) between
  <!-- lists:start --> and <!-- lists:end -->

Everything else in the README is left exactly as it is.
"""
import datetime
import html
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
README = HERE.parent.parent / "README.md"
DATA = HERE / "data"


def days(n):
    return f"{n} day" if n == 1 else f"{n} days"


def stats_alt(d):
    since = datetime.date.fromisoformat(d["created_at"][:10])
    langs = sorted(d["languages"].items(), key=lambda kv: -kv[1])[:5]
    parts = [f'{d["stars"]} total stars',
             (f'{d["contributions_year"]} contributions in {d["year"]}, {d["contributions_all"]} all time'
              if "contributions_year" in d else f'{d["commits_year"]} commits in {d["year"]}, {d["commits_all"]} all time'),
             f'{d["prs"]} pull requests ({d["prs_merged"]} merged)',
             f'current streak {days(d["streak_current"])}, longest {days(d["streak_longest"])}',
             f'{d["followers"]} followers', f'{d["forks"]} forks',
             f'member since {since:%B %Y}', f'{d["hackathon_wins"]} hackathon wins']
    text = "Stats: " + "; ".join(parts) + ". Top languages: " + ", ".join(k for k, _ in langs) + "."
    return html.escape(text, quote=True)


def city_alt(calendar):
    total = sum(n for _, n in calendar)
    busiest = max(calendar, key=lambda t: t[1]) if calendar else None
    text = (f"Contribution city: an isometric night skyline with one building per day of the last year. "
            f"{total:,} contributions")
    if busiest and busiest[1]:
        d = datetime.date.fromisoformat(busiest[0])
        text += f", busiest day {d:%B} {d.day} with {busiest[1]}"
    return html.escape(text + ".", quote=True)



LISTS_START = "<!-- lists:start -->"
LISTS_END = "<!-- lists:end -->"


def lists_alt(item):
    count = int(item.get("count", 0))
    label = f"{count} repo" if count == 1 else f"{count} repos"
    text = f'{item["name"]}, {label}.'
    if item.get("description"):
        text += " " + item["description"]
    return html.escape(text, quote=True)


def lists_block(lists):
    n = len(lists)
    repos = sum(int(item.get("count", 0)) for item in lists)
    head_alt = html.escape(f"{n} public GitHub star lists, {repos} repositories.", quote=True)
    lines = [f'<img src="./assets/lists.svg" width="100%" align="top" alt="{head_alt}">']
    i = 0
    while i < len(lists):
        row = []
        for item in lists[i:i + 2]:
            url = html.escape(item["url"], quote=True)
            slug = item["slug"]
            row.append(
                f'<a href="{url}"><img src="./assets/list-{slug}.svg" width="50%" align="top" alt="{lists_alt(item)}"></a>'
            )
        if len(row) == 1:
            row.append('<img src="./assets/list-spacer.svg" width="50%" align="top" alt="">')
        lines.append("".join(row))
        i += 2
    return "\n".join(lines)


def replace_lists(readme, lists):
    if LISTS_START not in readme or LISTS_END not in readme:
        sys.exit("error: README needs <!-- lists:start --> and <!-- lists:end --> markers")
    start = readme.index(LISTS_START) + len(LISTS_START)
    end = readme.index(LISTS_END)
    return readme[:start] + "\n" + lists_block(lists) + "\n" + readme[end:]


def main():
    stats = json.loads((DATA / "stats.json").read_text())
    s = README.read_text()

    s, n = re.subn(r'(<img src="\./assets/stats\.svg"[^>]*?alt=")[^"]*(")',
                   lambda m: m.group(1) + stats_alt(stats) + m.group(2), s)
    if n != 1:
        sys.exit("error: README needs exactly one stats.svg image with an alt attribute")

    cal_file = DATA / "calendar.json"
    if cal_file.exists():
        s = re.sub(r'(<img src="\./assets/contribution-city\.svg"[^>]*?alt=")[^"]*(")',
                   lambda mm: mm.group(1) + city_alt(json.loads(cal_file.read_text())) + mm.group(2), s)

    lists_file = DATA / "lists.json"
    if lists_file.exists():
        s = replace_lists(s, json.loads(lists_file.read_text()))

    README.write_text(s)
    print("README updated")


if __name__ == "__main__":
    main()
