"""Generates assets/stats.svg, languages.svg and streak.svg from the GitHub API."""
import os, json, urllib.request, datetime as dt
from collections import Counter

USER = os.environ.get("GH_USER", "Rakibu777")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
BG, BORDER, TITLE, TEXT = "#0d1117", "#30363d", "#8b5cf6", "#a78bfa"


def api(url, data=None):
    req = urllib.request.Request(url, data=data)
    req.add_header("User-Agent", "profile-readme")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{BG}" stroke="{BORDER}"/>'
            f'<text x="20" y="32" font-family="Segoe UI,Arial,sans-serif" font-size="18" font-weight="700" fill="{TITLE}">{title}</text>'
            f'{body}</svg>')


def t(x, y, s, size=14, anchor="start", weight="400", fill=TEXT):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Segoe UI,Arial,sans-serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}">{s}</text>')


user = api(f"https://api.github.com/users/{USER}")
repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner")
repos = [r for r in repos if not r["fork"]]

# ---- stats ----
rows = [("Public Repos", user["public_repos"]),
        ("Followers", user["followers"]),
        ("Total Stars", sum(r["stargazers_count"] for r in repos)),
        ("Total Forks", sum(r["forks_count"] for r in repos))]
body = "".join(t(20, 68 + i * 30, k) + t(380, 68 + i * 30, v, anchor="end", weight="700")
               for i, (k, v) in enumerate(rows))
open("assets/stats.svg", "w", encoding="utf-8").write(card(400, 190, f"{USER}'s GitHub Stats", body))

# ---- languages (by primary language of each repo) ----
langs = Counter(r["language"] for r in repos if r["language"])
total = sum(langs.values()) or 1
body = ""
for i, (lang, n) in enumerate(langs.most_common(5)):
    pct = n / total * 100
    y = 62 + i * 26
    body += t(20, y + 12, lang) + t(380, y + 12, f"{pct:.0f}%", anchor="end")
    body += f'<rect x="130" y="{y+2}" width="200" height="10" rx="5" fill="{BORDER}"/>'
    body += f'<rect x="130" y="{y+2}" width="{2*pct:.0f}" height="10" rx="5" fill="{TITLE}"/>'
open("assets/languages.svg", "w", encoding="utf-8").write(card(400, 190, "Most Used Languages", body))

# ---- streak (GraphQL contributions, last year) ----
q = json.dumps({"query": "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}",
                "variables": {"l": USER}}).encode()
try:
    cal = api("https://api.github.com/graphql", q)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = sorted((d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"])
    today = dt.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    cur, seq = 0, days[:]
    if seq and seq[-1][1] == 0:  # today not contributed yet
        seq = seq[:-1]
    for _, c in reversed(seq):
        if c == 0:
            break
        cur += 1
    cols = [(cal["totalContributions"], "Contributions (1 yr)"), (cur, "Current Streak"), (longest, "Longest Streak")]
    body = "".join(t(135 + i * 270, 85, v, 34, "middle", "700") + t(135 + i * 270, 115, lab, 13, "middle")
                   for i, (v, lab) in enumerate(cols))
    open("assets/streak.svg", "w", encoding="utf-8").write(card(810, 150, "Contribution Streak", body))
except Exception as e:  # keep the previous streak.svg if the API call fails
    print("streak skipped:", e)
