"""Gera profile/heatmap.svg com as contribuições reais do último ano.

Uso:
    GITHUB_TOKEN=... GH_LOGIN=MathSMB python .github/scripts/heatmap.py
    python .github/scripts/heatmap.py --placeholder   # grade vazia, sem dados

Busca o calendário de contribuições pela API GraphQL do GitHub e desenha
no mesmo estilo "blueprint" do resto do perfil. Só usa a biblioteca padrão.
"""
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'profile', 'heatmap.svg')

BG = '#0a1a33'; GRID = '#12294d'; GRID2 = '#173463'; LINE = '#7cc4ff'; MUTED = '#7f9cc4'; ORANGE = '#ff9248'
SHADES = {'NONE': '#132a4d', 'FIRST_QUARTILE': '#1d4a80', 'SECOND_QUARTILE': '#2f73b8',
          'THIRD_QUARTILE': '#58a6ec', 'FOURTH_QUARTILE': '#a9dcff'}
MONO = "'JetBrains Mono','Cascadia Code',Consolas,'SF Mono',Menlo,monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount contributionLevel weekday date } }
      }
    }
  }
}
"""


def fetch(login, token):
    body = json.dumps({'query': QUERY, 'variables': {'login': login}}).encode()
    req = urllib.request.Request('https://api.github.com/graphql', data=body, headers={
        'Authorization': f'bearer {token}', 'Content-Type': 'application/json', 'User-Agent': 'profile-heatmap'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if 'errors' in data:
        raise SystemExit(f"Erro da API: {data['errors']}")
    return data['data']['user']['contributionsCollection']['contributionCalendar']


def text(x, y, s, size, fill, weight=400, anchor='start', ls=None):
    l = f' letter-spacing="{ls}"' if ls is not None else ''
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{l}>{escape(s)}</text>')


def render(cal):
    W, H = 880, 210
    weeks = cal['weeks'][-53:] if cal else [{'contributionDays': [{'contributionLevel': 'NONE', 'weekday': d} for d in range(7)]}] * 53
    defs = (f'<pattern id="gs" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="{GRID}"/></pattern>'
            f'<pattern id="g" width="100" height="100" patternUnits="userSpaceOnUse"><rect width="100" height="100" fill="url(#gs)"/>'
            f'<path d="M100 0H0V100" fill="none" stroke="{GRID2}" stroke-width="1.2"/></pattern>')
    b = (f'<rect width="{W}" height="{H}" rx="6" fill="{BG}"/><rect width="{W}" height="{H}" rx="6" fill="url(#g)"/>'
         f'<rect x="8.5" y="8.5" width="{W-17}" height="{H-17}" fill="none" stroke="{LINE}" stroke-opacity=".5"/>')
    b += text(32, 44, 'TELEMETRIA · CONTRIBUIÇÕES (12 MESES)', 13, ORANGE, 700, ls=2.5)
    if cal:
        b += text(W - 32, 44, f"{cal['totalContributions']} contribuições", 12, LINE, 700, 'end')
    for w, week in enumerate(weeks):
        col = ''
        for day in week['contributionDays']:
            fill = SHADES.get(day['contributionLevel'], SHADES['NONE'])
            title = f"<title>{day['date']}: {day['contributionCount']}</title>" if cal else ''
            col += (f'<rect x="{32 + w*15.4:.1f}" y="{60 + day["weekday"]*15.4:.1f}" width="12" height="12" rx="1.5" fill="{fill}">{title}</rect>')
        # colunas aparecem em sequência, como uma varredura
        b += (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{.1 + w*.035:.3f}s" dur=".3s" fill="freeze"/>{col}</g>')
    b += (f'<rect x="30" y="56" width="3" height="112" fill="{ORANGE}" opacity=".9">'
          f'<animate attributeName="x" values="30;846;846" keyTimes="0;.8;1" dur="5s" repeatCount="indefinite"/></rect>')
    note = 'gerado diariamente por GitHub Action' if cal else 'aguardando a primeira execução da GitHub Action'
    b += text(32, 190, note, 11, MUTED)
    title = f"{cal['totalContributions']} contribuições no último ano" if cal else 'Contribuições no último ano'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">\n'
            f'<title>{escape(title)}</title>\n<defs>{defs}</defs>\n{b}\n</svg>\n')


def main():
    if '--placeholder' in sys.argv:
        cal = None
    else:
        token = os.environ.get('GITHUB_TOKEN')
        if not token:
            raise SystemExit('Defina GITHUB_TOKEN')
        cal = fetch(os.environ.get('GH_LOGIN', 'MathSMB'), token)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(render(cal))
    print('heatmap.svg atualizado', '(placeholder)' if cal is None else f"({cal['totalContributions']} contribuições)")


if __name__ == '__main__':
    main()
