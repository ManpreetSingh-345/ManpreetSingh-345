"""Draw the last year of GitHub contributions as an EEG-style trace.

Standard library only. Run by .github/workflows/year-trace.yml, which supplies
GITHUB_TOKEN and PROFILE_USER. Writes assets/year-light.svg and year-dark.svg.
"""
import json
import math
import os
import urllib.request
from datetime import date
from pathlib import Path

THEMES = {
    "light": dict(paper="#EDF2FB", grid="#D3DEF1", ink="#2340C7", text="#16224A", hi="#FFD84D"),
    "dark": dict(paper="#15213F", grid="#223257", ink="#A9BCFF", text="#EEF2FF", hi="#FFD84D"),
}
W, H, LEFT, RIGHT, BASE, PEAK = 840, 200, 30, 810, 140, 84
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""
FONT = "font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "year-trace"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API error: {payload['errors']}")
    calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in calendar["weeks"] for d in w["contributionDays"]]
    return calendar["totalContributions"], days


def render(total, days, c, label=None):
    step = (RIGHT - LEFT) / len(days)
    top = max(max(n for _, n in days), 1)
    points, months, best = [(0, BASE), (LEFT, BASE)], "", (0, LEFT, BASE)
    for i, (day, count) in enumerate(days):
        x = LEFT + i * step
        # Square root keeps quiet days visible beside very busy ones.
        height = PEAK * math.sqrt(count / top)
        if count:
            points += [(x + step * .4, BASE - height), (x + step * .7, BASE + height * .22), (x + step, BASE)]
            if count > best[0]:
                best = (count, x + step * .4, BASE - height)
        else:
            points.append((x + step, BASE))
        d = date.fromisoformat(day)
        if d.day == 1 and d.month % 2 == 1 and x < RIGHT - 30:
            months += f'<text x="{x:.0f}" y="186" font-size="18">{d:%b}</text>'
    points.append((W, BASE))
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    label = label or f"{total:,} contributions in the last year"
    marker = note = ""
    if best[0]:
        marker = f'<circle cx="{best[1]:.1f}" cy="{best[2]:.1f}" r="6" fill="{c["hi"]}" stroke="{c["text"]}" stroke-width="1.5"/>'
        note = f'<text x="{RIGHT}" y="34" text-anchor="end" font-size="20">Busiest day: {best[0]}</text>'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><title>{label}</title>'
        f'<defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{c["grid"]}"/></pattern></defs>'
        f'<rect width="{W}" height="{H}" rx="6" fill="{c["paper"]}"/><rect width="{W}" height="{H}" rx="6" fill="url(#g)"/>'
        f'<path d="{path}" fill="none" stroke="{c["ink"]}" stroke-width="2" stroke-linejoin="round"/>{marker}'
        f'<g {FONT} fill="{c["text"]}"><text x="{LEFT}" y="34" font-size="23" font-weight="600">{label}</text>{note}{months}</g></svg>\n'
    )


if __name__ == "__main__":
    total, days = fetch(os.environ["PROFILE_USER"], os.environ["GITHUB_TOKEN"])
    for mode, colors in THEMES.items():
        Path(f"assets/year-{mode}.svg").write_text(render(total, days, colors), encoding="utf-8")
