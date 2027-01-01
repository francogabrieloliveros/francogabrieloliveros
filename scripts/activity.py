"""Builds assets/activity-{light,dark}.svg from the GitHub GraphQL API."""

import json
import os
import urllib.request
from datetime import date, datetime, timedelta, timezone

USER = os.environ.get("GH_USER", "francogabrieloliveros")
TODAY = datetime.now(timezone(timedelta(hours=8))).date()  # Philippine time


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": f"bearer {os.environ['GH_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:  # fail loudly so old images are kept
        raise SystemExit(body["errors"])
    return body["data"]["user"]


def fetch():
    user = gql(
        """query($u:String!){user(login:$u){createdAt followers{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100)
      {totalCount nodes{stargazerCount}}}}""",
        u=USER,
    )
    days = {}
    for year in range(int(user["createdAt"][:4]), TODAY.year + 1):
        cal = gql(
            """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
          contributionsCollection(from:$f,to:$t){contributionCalendar{
          weeks{contributionDays{date contributionCount}}}}}}""",
            u=USER,
            f=f"{year}-01-01T00:00:00Z",
            t=f"{year}-12-31T23:59:59Z",
        )
        for week in cal["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                day = date.fromisoformat(d["date"])
                if day <= TODAY:
                    days[day] = d["contributionCount"]
    return user, days


def streaks(days):
    best = run = 0
    for day in sorted(days):
        run = run + 1 if days[day] else 0
        best = max(best, run)
    # an empty today doesn't break the streak until the day is over
    day = TODAY if days.get(TODAY) else TODAY - timedelta(1)
    current = 0
    while days.get(day):
        current, day = current + 1, day - timedelta(1)
    return current, best


def render(user, days, theme):
    bg, fg, muted, levels = {
        "light": (
            "#ffffff",
            "#18181b",
            "#71717a",
            ["#ebedf0", "#c7c9d1", "#8e919c", "#55575f", "#18181b"],
        ),
        "dark": (
            "#0d1117",
            "#f4f4f5",
            "#a1a1aa",
            ["#1f242d", "#454a55", "#737885", "#b0b4bd", "#f4f4f5"],
        ),
    }[theme]
    current, best = streaks(days)
    this_year = sum(n for d, n in days.items() if d.year == TODAY.year)
    repos = user["repositories"]
    rows = [
        [
            (current, "current streak (days)"),
            (best, "best streak (days)"),
            (this_year, f"contributions in {TODAY.year}"),
        ],
        [
            (sum(days.values()), "all-time contributions"),
            (repos["totalCount"], "public repositories"),
            (sum(r["stargazerCount"] for r in repos["nodes"]), "stars earned"),
        ],
    ]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 340" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
        f'<rect width="840" height="340" rx="12" fill="{bg}"/>',
    ]
    for y, row in enumerate(rows):
        for x, (value, label) in enumerate(row):
            px, py = 28 + x * 280, 56 + y * 76
            out.append(
                f'<text x="{px}" y="{py}" font-size="36" font-weight="700" fill="{fg}">{value:,}</text>'
                f'<text x="{px}" y="{py + 22}" font-size="14" fill="{muted}">{label}</text>'
            )
    start = TODAY - timedelta((TODAY.weekday() + 1) % 7 + 52 * 7)  # a Sunday
    peak = max((n for d, n in days.items() if d >= start), default=0) or 1
    for i in range((TODAY - start).days + 1):
        day = start + timedelta(i)
        n = days.get(day, 0)
        level = min(4, -(-n * 4 // peak))
        out.append(
            f'<rect x="{28 + i // 7 * 14.85:.1f}" y="{200 + i % 7 * 15}" width="12" height="12" rx="3" fill="{levels[level]}"/>'
        )
    out.append(
        f'<text x="28" y="325" font-size="12" fill="{muted}">Last 53 weeks. Updated {TODAY:%b %d, %Y}.</text></svg>'
    )
    return "".join(out)


if __name__ == "__main__":
    user, days = fetch()
    os.makedirs("assets", exist_ok=True)
    for theme in ("light", "dark"):
        with open(f"assets/activity-{theme}.svg", "w") as f:
            f.write(render(user, days, theme))
