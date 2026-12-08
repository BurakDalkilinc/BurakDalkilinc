"""Profil README'si için tek parça siyah panel üretir: assets/profile.svg

İçinde: animasyonlu imza, teknolojiler, GitHub istatistikleri, seri ve projeler.
Kullanım:  GH_TOKEN=... python scripts/profile.py BurakDalkilinc
GitHub Action içinde her gün çalışıp sayıları günceller.

Teknolojileri ve projeleri değiştirmek için aşağıdaki TECH ve PROJECTS listelerini düzenle.
"""
import datetime as dt, json, os, sys, urllib.request
from html import escape

USER = sys.argv[1] if len(sys.argv) > 1 else "BurakDalkilinc"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "assets", "profile.svg")

TECH = ["JavaScript", "TypeScript", "Python", "Unity", "C#", "HTML", "CSS",
        "PHP", "Laravel", "PostgreSQL", "Docker"]

PROJECTS = [
    {
        "name": "Kelime Battle Royale",
        "desc": "20 kişilik battle royale. Sırası gelen oyuncu bir kelime yazar; kelime yaratığa "
                "ya da olaya dönüşür, diğerleri kaçar.",
        "tags": ["Unity 6", "C#", "Steamworks"],
    },
    {
        "name": "CV-Matcher",
        "desc": "Becerileri iş ilanlarıyla eşleştirip her ilan için ayrı CV üretir. "
                "Olmayan beceriyi uydurmaz, var olanı ilanın diline göre öne çıkarır.",
        "tags": ["Python", "NLP", "Bi-encoder", "React"],
    },
    {
        "name": "Ders Programı",
        "desc": "Anketten profil çıkarıp greedy yerleştirme ve tavlama benzetimiyle "
                "haftalık çalışma programı kurar.",
        "tags": ["Laravel 12", "PostgreSQL", "Docker"],
    },
    {
        "name": "Film Öneri Sistemi",
        "desc": "Streamlit üzerinde çalışan film öneri sistemi.",
        "tags": ["Python", "Streamlit"],
    },
    {
        "name": "Paradox Çevirici",
        "desc": "Paradox oyunlarının dil dosyalarını Google Çeviri ya da yapay zekâ "
                "API'siyle çevirir.",
        "tags": ["Python", "Yapay zekâ"],
    },
    {
        "name": "Portfolyo",
        "desc": "Kişisel sitem.",
        "tags": ["TypeScript", "Vercel"],
    },
]

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

W = 1200
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def streaks(weeks):
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    today = dt.date.today().isoformat()
    days = [d for d in days if d["date"] <= today]
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    cur = 0
    rev = days[::-1]
    if rev and rev[0]["contributionCount"] == 0:   # bugün henüz katkı yoksa dünden say
        rev = rev[1:]
    for d in rev:
        if not d["contributionCount"]:
            break
        cur += 1
    return cur, longest


def wrap(text, n):
    lines, line = [], ""
    for w in text.split():
        if len(line) + len(w) + 1 > n and line:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return lines + [line] if line else lines


def tag_row(tags, x, y, size=13, pad=14, gap=10, cls="tag"):
    """Yuvarlak kenarlı etiketler; genişlik karakter sayısından tahmin edilir."""
    out = []
    for t in tags:
        w = len(t) * size * 0.62 + pad * 2
        out.append(
            f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{size * 2.3:.1f}" rx="{size * 1.15:.1f}" '
            f'fill="none" stroke="#fff" stroke-opacity=".22"/>'
            f'<text x="{x + w / 2:.1f}" y="{y + size * 1.55:.1f}" class="{cls}" text-anchor="middle">{escape(t)}</text>'
        )
        x += w + gap
    return "".join(out), x - gap


def section_label(text, y):
    return f'<text x="80" y="{y}" class="sec">{escape(text)}</text>'


def main():
    sig = json.load(open(os.path.join(HERE, "signature.json"), encoding="utf-8"))
    u = fetch()
    cc = u["contributionsCollection"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
    cur, longest = streaks(cc["contributionCalendar"]["weeks"])

    stats = [
        ("Bu yıl katkı", cc["contributionCalendar"]["totalContributions"]),
        ("Commit", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("Açık repo", u["repositories"]["totalCount"]),
        ("Güncel seri", f"{cur} gün"),
        ("En uzun seri", f"{longest} gün"),
        ("Yıldız", sum(r["stargazerCount"] for r in repos)),
    ]

    body = []

    # ── 1. İmza ────────────────────────────────────────────────────────────
    t = 0.25
    for g in sig["glyphs"]:
        dur = 0.28 + (g["x1"] - g["x0"]) / 260
        body.append(
            f'<path class="s" pathLength="1" d="{g["d"]}" '
            f'style="animation-delay:{t:.2f}s,{t + dur * 0.7:.2f}s;animation-duration:{dur:.2f}s,.6s"/>'
        )
        t += dur * 0.55
    sig_end = t + 0.3
    body.append(f'<path class="f" pathLength="1" d="{sig["flourish"]}" style="animation-delay:{sig_end:.2f}s"/>')
    body.append(f'<path class="sub fade" d="{sig["sub"]}" style="animation-delay:{sig_end + 0.5:.2f}s"/>')

    def divider(y):
        body.append(f'<line x1="80" y1="{y}" x2="{W - 80}" y2="{y}" stroke="#fff" stroke-opacity=".1"/>')

    # Diğer bölümler imza yazılırken sırayla belirir
    delay = [0.8]

    def group(content):
        body.append(f'<g class="fade" style="animation-delay:{delay[0]:.2f}s">{content}</g>')
        delay[0] += 0.25

    # ── 2. Teknolojiler ────────────────────────────────────────────────────
    y = 360
    divider(y)
    tags, end_x = tag_row(TECH, 0, 0, size=14)
    group(section_label("TEKNOLOJİLER", y + 50) +
          f'<g transform="translate(80,{y + 78})">{tags}</g>')

    # ── 3. İstatistikler + diller ──────────────────────────────────────────
    y = 520
    divider(y)
    nums = []
    for i, (label, val) in enumerate(stats):
        x, yy = 80 + (i % 3) * 165, y + 115 + (i // 3) * 105
        nums.append(f'<text x="{x}" y="{yy}" class="num">{escape(str(val))}</text>'
                    f'<text x="{x}" y="{yy + 26}" class="lbl">{escape(label.upper())}</text>')
    group(section_label("GITHUB", y + 50) + "".join(nums))

    bars = [f'<text x="640" y="{y + 50}" class="sec">EN ÇOK KULLANDIĞIM DİLLER</text>']
    for i, (name, size) in enumerate(top):
        yy = y + 92 + i * 30
        bw = max(2, 290 * size / top[0][1])
        bars.append(
            f'<text x="640" y="{yy + 9}" class="lang">{escape(name)}</text>'
            f'<rect x="770" y="{yy}" width="290" height="2" fill="#fff" fill-opacity=".1"/>'
            f'<rect class="bar" style="animation-delay:{delay[0] + 0.2 + i * 0.08:.2f}s" x="770" y="{yy}" '
            f'width="{bw:.1f}" height="2" fill="#fff"/>'
            f'<text x="{W - 80}" y="{yy + 9}" class="pct" text-anchor="end">%{size / total * 100:.1f}</text>'
        )
    group("".join(bars))

    # ── 4. Projeler ────────────────────────────────────────────────────────
    y = 830
    divider(y)
    body.append(f'<g class="fade" style="animation-delay:{delay[0]:.2f}s">{section_label("PROJELER", y + 50)}</g>')
    col_w = (W - 160 - 40) / 2
    row_y = y + 75
    for r in range(0, len(PROJECTS), 2):
        row = PROJECTS[r:r + 2]
        wrapped = [wrap(p["desc"], 58) for p in row]
        h = 150 + 24 * max(len(l) for l in wrapped)   # aynı satırdaki kartlar eşit boyda
        cards = []
        for i, (p, lines) in enumerate(zip(row, wrapped)):
            x = 80 + i * (col_w + 40)
            desc = "".join(f'<tspan x="{x + 28}" dy="{0 if j == 0 else 24}">{escape(l)}</tspan>'
                           for j, l in enumerate(lines))
            tags, _ = tag_row(p["tags"], 0, 0, size=12, pad=11, cls="tag sm")
            cards.append(
                f'<rect x="{x}" y="{row_y}" width="{col_w:.0f}" height="{h}" rx="14" fill="#fff" fill-opacity=".03" '
                f'stroke="#fff" stroke-opacity=".12"/>'
                f'<text x="{x + 28}" y="{row_y + 45}" class="pname">{escape(p["name"])}</text>'
                f'<text x="{x + 28}" y="{row_y + 81}" class="desc">{desc}</text>'
                f'<g transform="translate({x + 28},{row_y + h - 56})">{tags}</g>'
            )
        group("".join(cards))
        row_y += h + 24

    # ── 5. Alt bilgi ───────────────────────────────────────────────────────
    y = row_y - 24 + 50
    divider(y)
    group(f'<text x="{W / 2}" y="{y + 45}" class="foot" text-anchor="middle">'
          f'İMZANIN ÜZERİNDEN FAREYLE GEÇMEK İÇİN TIKLA  →</text>')
    H = y + 85

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Burak Dalkılınç — GitHub profili">
  <title>Burak Dalkılınç</title>
  <style>
    text {{ font-family: {FONT}; fill: #fff; }}
    .s {{
      fill: #fff; fill-opacity: 0;
      stroke: #fff; stroke-width: 1.1; stroke-linecap: round; stroke-linejoin: round;
      stroke-dasharray: 1; stroke-dashoffset: 1;
      animation-name: draw, ink;
      animation-timing-function: cubic-bezier(.45,0,.25,1), ease-out;
      animation-fill-mode: forwards;
    }}
    .f {{ fill: none; stroke: #fff; stroke-width: 1.4; stroke-linecap: round; opacity: .55;
          stroke-dasharray: 1; stroke-dashoffset: 1; animation: draw 1.1s cubic-bezier(.6,0,.2,1) forwards; }}
    @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
    @keyframes ink  {{ to {{ fill-opacity: 1; }} }}
    .sub   {{ fill: #8a8a8a; }}
    .fade  {{ opacity: 0; animation: up .8s cubic-bezier(.2,.7,.2,1) forwards; }}
    @keyframes up {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
    .bar  {{ transform-box: fill-box; transform-origin: left; transform: scaleX(0);
             animation: grow 1s cubic-bezier(.2,.7,.2,1) forwards; }}
    @keyframes grow {{ to {{ transform: scaleX(1); }} }}
    .sec  {{ font-size: 12px; fill: #8a8a8a; letter-spacing: .28em; }}
    .tag  {{ font-size: 14px; fill: #e6e6e6; }}
    .sm   {{ font-size: 12px; }}
    .num  {{ font-size: 38px; font-weight: 300; letter-spacing: -.02em; }}
    .lbl  {{ font-size: 11px; fill: #8a8a8a; letter-spacing: .2em; }}
    .lang {{ font-size: 14px; fill: #d0d0d0; }}
    .pct  {{ font-size: 13px; fill: #8a8a8a; }}
    .pname {{ font-size: 22px; font-weight: 600; }}
    .desc {{ font-size: 15px; fill: #b5b5b5; }}
    .foot {{ font-size: 12px; fill: #6b6b6b; letter-spacing: .28em; }}
    @media (prefers-reduced-motion: reduce) {{
      .s, .f, .fade, .bar {{ animation: none; }}
      .s {{ fill-opacity: 1; stroke-dashoffset: 0; }}
      .f {{ stroke-dashoffset: 0; }}
      .fade {{ opacity: 1; }}
      .bar {{ transform: none; }}
    }}
  </style>
  <rect width="{W}" height="{H}" rx="20" fill="#000"/>
  {"".join(body)}
</svg>
'''
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("profile.svg:", W, "x", H, dict((k, v) for k, v in stats))


if __name__ == "__main__":
    main()
