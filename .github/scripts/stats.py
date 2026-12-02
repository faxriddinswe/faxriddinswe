"""Generate stats/activity.svg and stats/languages.svg for the profile README.
Uses only the standard library. Needs GH_TOKEN (the Actions GITHUB_TOKEN is enough)."""
import json, os, sys, urllib.request, html

USER = os.environ.get("GH_USER", "faxriddinswe")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "stats")
COLORS = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
          "CSS": "#663399", "Astro": "#ff5a03", "Shell": "#89e051", "Dockerfile": "#384d54",
          "PLpgSQL": "#336790", "Jupyter Notebook": "#DA5B0B", "SCSS": "#c6538c", "Java": "#b07219",
          "C++": "#f34b7d", "C": "#555555", "Go": "#00ADD8", "Rust": "#dea584", "Mako": "#0b7261"}
FALLBACK = ["#8b949e", "#6e7681", "#484f58", "#30363d"]

def api(path, data=None):
    req = urllib.request.Request("https://api.github.com" + path,
                                 data=json.dumps(data).encode() if data else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect():
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    pub = [r for r in repos if not r["private"]]
    langs = {}
    for r in pub:
        if r["fork"]:
            continue
        for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
            langs[k] = langs.get(k, 0) + v
    q = """query($login:String!){user(login:$login){
      contributionsCollection{totalCommitContributions totalIssueContributions totalPullRequestContributions
        contributionCalendar{totalContributions}}}}"""
    g = api("/graphql", {"query": q, "variables": {"login": USER}})["data"]["user"]["contributionsCollection"]
    stars = sum(r["stargazers_count"] for r in pub if not r["fork"])
    return {"contributions": g["contributionCalendar"]["totalContributions"], "commits": g["totalCommitContributions"],
            "prs": g["totalPullRequestContributions"], "issues": g["totalIssueContributions"],
            "repos": len(pub), "stars": stars}, langs

STYLE = ("<style>text{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}"
         ".t{font-size:15px;font-weight:600;fill:#e6edf3}.s{font-size:11px;fill:#8b949e}"
         ".n{font-size:24px;font-weight:700;fill:#e6edf3}.l{font-size:11px;fill:#8b949e}"
         ".k{font-size:12px;fill:#c9d1d9}.p{font-size:12px;fill:#8b949e}</style>")

def activity_svg(a):
    items = [("contributions", a["contributions"]), ("commits", a["commits"]), ("pull requests", a["prs"]),
             ("issues", a["issues"]), ("public repositories", a["repos"]), ("stars earned", a["stars"])]
    body = ""
    for i, (label, val) in enumerate(items):
        x, y = 24 + (i % 3) * 118, 92 + (i // 3) * 62
        body += f'<text class="n" x="{x}" y="{y}">{val:,}</text><text class="l" x="{x}" y="{y+16}">{label}</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="224" viewBox="0 0 400 224" role="img" aria-label="GitHub activity">{STYLE}'
            f'<rect x=".5" y=".5" width="399" height="223" rx="10" fill="#0d1117" stroke="#30363d"/>'
            f'<text class="t" x="24" y="34">GitHub activity</text><text class="s" x="24" y="52">Last 12 months · refreshed weekly</text>{body}</svg>')

def languages_svg(langs):
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:8]
    other = total - sum(v for _, v in top)
    if other > 0:
        top.append(("Other", other))
    bar, x, i_f = "", 24.0, 0
    legend = ""
    for i, (name, v) in enumerate(top):
        col = COLORS.get(name) or FALLBACK[i_f % len(FALLBACK)]
        if name not in COLORS:
            i_f += 1
        w = 352 * v / total
        bar += f'<rect x="{x:.1f}" y="70" width="{max(w,1):.1f}" height="8" fill="{col}"/>'
        x += w
        lx, ly = 24 + (i % 2) * 178, 106 + (i // 2) * 24
        legend += (f'<circle cx="{lx+5}" cy="{ly-4}" r="5" fill="{col}"/><text class="k" x="{lx+16}" y="{ly}">{html.escape(name)}</text>'
                   f'<text class="p" x="{lx+150}" y="{ly}" text-anchor="end">{100*v/total:.1f}%</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="224" viewBox="0 0 400 224" role="img" aria-label="Most used languages">{STYLE}'
            f'<rect x=".5" y=".5" width="399" height="223" rx="10" fill="#0d1117" stroke="#30363d"/>'
            f'<text class="t" x="24" y="34">Most used languages</text><text class="s" x="24" y="52">By code size across public repositories</text>'
            f'<clipPath id="c"><rect x="24" y="70" width="352" height="8" rx="4"/></clipPath><g clip-path="url(#c)">{bar}</g>{legend}</svg>')

def main():
    if os.environ.get("MOCK"):
        a = {"contributions": 123, "commits": 100, "prs": 7, "issues": 2, "repos": 34, "stars": 5}
        langs = {"Python": 700000, "TypeScript": 300000, "JavaScript": 90000, "HTML": 60000, "CSS": 40000, "Astro": 20000}
    else:
        a, langs = collect()
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "activity.svg"), "w", encoding="utf-8").write(activity_svg(a))
    open(os.path.join(OUT, "languages.svg"), "w", encoding="utf-8").write(languages_svg(langs))
    print("stats written", a)

if __name__ == "__main__":
    main()
