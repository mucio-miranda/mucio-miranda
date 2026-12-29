"""Desenha os cartões do perfil com dados da API do GitHub. Sem dependências."""
import json, os, urllib.request
from collections import Counter
from html import escape
from pathlib import Path

LOGIN = "mucio-miranda"
QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions restrictedContributionsCount totalPullRequestContributions
    contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) { totalCount
    nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } } } } }"""
STYLE = """<style>
text { font-family: 'Segoe UI', Ubuntu, Helvetica, Arial, sans-serif; font-size: 14px; fill: #38bdae }
.title { font-size: 18px; font-weight: 600; fill: #70a5fd } .n { font-weight: 700; fill: #c0caf5 } .small { font-size: 12px }
</style>"""


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    headers = {"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json", "User-Agent": "profile-cards"}
    with urllib.request.urlopen(urllib.request.Request("https://api.github.com/graphql", body, headers), timeout=30) as r:
        answer = json.load(r)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    return answer["data"]["user"]


def card(width, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="195" viewBox="0 0 {width} 195" role="img" aria-label="{escape(title)}">'
            f'{STYLE}<rect width="{width}" height="195" rx="6" fill="#1a1b27"/><text class="title" x="25" y="36">{escape(title)}</text>{body}</svg>\n')


def number(n):
    return f"{n:,}".replace(",", ".")


def activity(user):
    c = user["contributionsCollection"]
    days = [d["contributionCount"] for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    rows = [("Contribuições", c["contributionCalendar"]["totalContributions"]), ("Commits públicos", c["totalCommitContributions"]),
            ("Contribuições privadas", c["restrictedContributionsCount"]), ("Pull requests", c["totalPullRequestContributions"]),
            ("Dias com atividade", sum(d > 0 for d in days))]
    return card(400, "Último ano no GitHub", "".join(
        f'<text x="25" y="{68 + i * 25}">{name}</text><text class="n" x="375" y="{68 + i * 25}" text-anchor="end">{number(n)}</text>' for i, (name, n) in enumerate(rows)))


def languages(user):
    sizes, colors = Counter(), {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] += e["size"]
            colors[e["node"]["name"]] = e["node"]["color"] or "#888"
    top, total, x, bar, names = sizes.most_common(8), sum(sizes.values()) or 1, 25.0, "", ""
    shown = sum(s for _, s in top) or 1
    for i, (name, size) in enumerate(top):
        w = 350 * size / shown
        bar += f'<rect x="{x:.1f}" y="54" width="{w:.1f}" height="8" fill="{colors[name]}"/>'
        x += w
        cx, y = 30 + i % 2 * 180, 90 + i // 2 * 25
        share = f"{100 * size / total:.1f}".replace(".", ",")
        names += f'<circle cx="{cx}" cy="{y - 4}" r="5" fill="{colors[name]}"/><text class="small" x="{cx + 13}" y="{y}">{escape(name)} {share}%</text>'
    return card(400, "Linguagens nos repositórios públicos", f'<clipPath id="b"><rect x="25" y="54" width="350" height="8" rx="4"/></clipPath><g clip-path="url(#b)">{bar}</g>{names}')


if __name__ == "__main__":
    user, here = fetch(), Path(__file__).parent
    (here / "atividade.svg").write_text(activity(user), encoding="utf-8", newline="\n")
    (here / "linguagens.svg").write_text(languages(user), encoding="utf-8", newline="\n")
