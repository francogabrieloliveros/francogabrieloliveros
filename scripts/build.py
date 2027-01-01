"""Draws the cards in assets/. Without GH_TOKEN the stats show as placeholders."""

import base64
import json
import os
import random
import textwrap
import urllib.request
from datetime import date, datetime, timedelta, timezone

USER = os.environ.get("GH_USER", "francogabrieloliveros")
TOKEN = os.environ.get("GH_TOKEN")
TODAY = datetime.now(timezone(timedelta(hours=8))).date()
CARD, INNER, LINE, FG, DIM = "#000000", "#000000", "#ffffff", "#ffffff", "#ffffff"
HEAD = json.load(open("scripts/headings.json"))


def uri(data, kind="image/png"):
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"


def box(x, y, w, h, fill=CARD, r=12):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{LINE}"/>'


def text(x, y, s, size=14, fill=FG, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>'


def heading(key, y):
    return f'<g fill="{FG}" transform="translate(16 {y}) scale(0.028 -0.028)">{HEAD[key]}</g>'


def save(name, body, x, y, w, h):
    """Saves one crop of a card, so each button can be its own link."""
    with open(f"assets/{name}.svg", "w") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" '
            f'font-family="Roboto,-apple-system,Segoe UI,Helvetica,sans-serif">{body}</svg>'
        )


def button(x, y, label):
    return box(x, y, 61, 23, "none", 6) + text(
        x + 30.5, y + 16, label, 12, FG, 'text-anchor="middle"'
    )


def intro():
    with open("scripts/photo.jpeg", "rb") as f:
        photo = uri(f.read())
    body = box(1, 1, 732, 188) + heading("hi", 42)
    for i, line in enumerate(
        [
            "I’m a Software and AI Engineer with experience in building full-stack",
            "applications with high-concurrency backends and AI integration.",
        ]
    ):
        body += text(16, 80 + i * 20, line, 14, DIM)
    body += text(16, 133, "Philippines | BS Computer Science, UP Los Baños", 11, DIM)
    body += (
        box(556, 16, 160, 159, "none", 8)
        + f'<image x="558" y="19" width="156" height="156" href="{photo}" preserveAspectRatio="xMidYMax meet"/>'
    )
    names = ["Portfolio", "Resume", "Email", "LinkedIn"]
    body += "".join(button(16 + i * 70, 158, n) for i, n in enumerate(names))
    save("intro-top", body, 0, 0, 734, 150)
    save("intro-left", body, 0, 150, 12, 40)
    for i, n in enumerate(names):
        save(f"intro-{n.lower()}", body, 12 + i * 70, 150, 70, 40)
    save("intro-right", body, 292, 150, 442, 40)


def pixel_art(name, x, y):
    """A mirrored 8x8 sprite. Seeded by name, so it stays the same on every run."""
    rng = random.Random(name)
    main, accent = "#ffffff", "#808080"
    out = box(x, y, 100, 100, "#000000", 6)
    for row in range(8):
        for col in range(4):
            color = rng.choice([None, None, main, main, accent])
            for c in (col, 7 - col):
                if color:
                    out += f'<rect x="{x + 10 + c * 10}" y="{y + 10 + row * 10}" width="10" height="10" fill="{color}"/>'
    return out


def projects():
    items = json.load(open("scripts/projects.json"))
    frame = box(1, 1, 732, 710)
    save("projects-head", frame + heading("projects", 42), 0, 0, 734, 56)
    for row in range(len(items) // 2):
        y, body = 56 + row * 130, frame
        for col, (img, title, desc, live) in enumerate(items[row * 2 : row * 2 + 2]):
            x = 16 + col * 358
            body += box(x, y, 344, 120, INNER)
            body += pixel_art(img, x + 10, y + 10)
            body += text(x + 120, y + 22, title, 12, FG, 'font-weight="600"')
            body += "".join(
                text(x + 120, y + 40 + i * 13, s, 11, DIM)
                for i, s in enumerate(textwrap.wrap(desc, 38))
            )
            body += button(x + 120, y + 87, "GitHub") + (
                button(x + 188, y + 87, "Live") if live else ""
            )
        save(f"row{row}-top", body, 0, y, 734, 80)
        cuts = [0, 132, 200, 268, 490, 558, 626, 734]
        height = 50 if row < 4 else 712 - y - 80
        for i in range(7):
            save(f"row{row}-{i}", body, cuts[i], y + 80, cuts[i + 1] - cuts[i], height)


def gql(query, **v):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": v}).encode(),
        {"Authorization": f"bearer {TOKEN}"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "errors" in res:
        raise SystemExit(res["errors"])
    return res["data"]["user"]


def activity():
    days = {}
    if TOKEN:
        first = int(
            gql("query($u:String!){user(login:$u){createdAt}}", u=USER)["createdAt"][:4]
        )
        for y in range(first, TODAY.year + 1):
            c = gql(
                """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
              contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
                u=USER,
                f=f"{y}-01-01T00:00:00Z",
                t=f"{y}-12-31T23:59:59Z",
            )
            for w in c["contributionsCollection"]["contributionCalendar"]["weeks"]:
                for d in w["contributionDays"]:
                    if date.fromisoformat(d["date"]) <= TODAY:
                        days[date.fromisoformat(d["date"])] = d["contributionCount"]
    best = run = cur = 0
    for d in sorted(days):
        run = run + 1 if days[d] else 0
        best = max(best, run)
    d = TODAY if days.get(TODAY) else TODAY - timedelta(1)
    while days.get(d):
        cur, d = cur + 1, d - timedelta(1)
    year = sum(n for k, n in days.items() if k.year == TODAY.year)
    body = box(1, 1, 732, 246) + heading("activity", 42)
    start = TODAY - timedelta((TODAY.weekday() + 1) % 7 + 22 * 7)
    peak = max([n for k, n in days.items() if k >= start] or [1]) or 1
    for i in range((TODAY - start).days + 1):
        level = min(4, -(-days.get(start + timedelta(i), 0) * 4 // peak))
        color = ("#1a1a1a", "#4d4d4d", "#808080", "#bfbfbf", "#ffffff")[level]
        body += f'<rect x="{16 + i // 7 * 20}" y="{64 + i % 7 * 22}" width="15" height="15" rx="3" fill="{color}"/>'
    stats = [
        ("CURRENT STREAK", f"{cur} days"),
        ("BEST STREAK", f"{best} days"),
        ("THIS YEAR", f"{year:,}"),
    ]
    for i, (label, value) in enumerate(stats):
        body += text(550, 74 + i * 62, label, 11, DIM) + text(
            550, 102 + i * 62, value if TOKEN else "--", 22, FG, 'font-weight="600"'
        )
    save("activity", body, 0, 0, 734, 248)


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    intro()
    projects()
    activity()
