"""Render only daily contribution intensities. No repository or commit details."""
import datetime as dt
import json
import os
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ('NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE')
COLORS = ('#202a34', '#167553', '#20a770', '#3bd793', '#85ffbf')
QUERY = """query($login:String!) {
  user(login:$login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionLevel } }
      }
    }
  }
}"""


def fetch():
    data = json.dumps({'query': QUERY, 'variables': {'login': 'Mohd-Hanan'}}).encode()
    request = urllib.request.Request('https://api.github.com/graphql', data=data,
        headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                 'Content-Type': 'application/json', 'User-Agent': 'profile-calendar'})
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = json.load(response)
    if payload.get('errors'):
        raise RuntimeError('GitHub calendar unavailable. Leaving the current SVG intact.')
    weeks = payload['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return {dt.date.fromisoformat(day['date']): LEVELS.index(day['contributionLevel'])
            for week in weeks for day in week['contributionDays']}


def render(days):
    if not days or any(type(v) is not int or not 0 <= v < 5 for v in days.values()):
        raise ValueError('Invalid contribution levels')
    end = max(days)
    start = end - dt.timedelta(days=52 * 7 + (end.weekday()+1) % 7)
    if not 360 <= len(days) <= 375 or (end-min(days)).days + 1 != len(days):
        raise ValueError('Incomplete calendar')
    output = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1078 192" width="1078" height="192" role="img">
<title>GitHub contributions through {end.isoformat()}</title>
<desc>Each column is a week. Brighter mint squares indicate more contributions.</desc>
<style>
@keyframes scan {{0%,100% {{transform:translateX(0)}} 45%,55% {{transform:translateX(-1046px)}}}}
@media (prefers-reduced-motion:no-preference) {{.beam {{animation:scan 18s ease-in-out infinite}}}}
</style>
<defs><linearGradient id="glow"><stop stop-color="#66ffac" stop-opacity="0"/><stop offset=".5" stop-color="#66ffac" stop-opacity=".32"/><stop offset="1" stop-color="#66ffac" stop-opacity="0"/></linearGradient></defs>
<rect width="1078" height="192" fill="#0d1117" rx="14"/>''']
    last_label = -4
    for column in range(53):
        first = start + dt.timedelta(weeks=column)
        x = 11 + column*20
        if first.day <= 7 and column-last_label >= 3 and column<=50:
            output.append(f'<text x="{x}" y="28" fill="#afbdc9" font-family="Arial, sans-serif" font-size="20">{first:%b}</text>')
            last_label = column
        for row in range(7):
            day = first + dt.timedelta(days=row)
            if day not in days:
                continue
            color = COLORS[days[day]]
            output.append(f'<rect x="{x}" y="{42+row*20}" width="16" height="16" rx="3" fill="{color}"/>')
    output.append('''<g class="beam"><rect x="1042" y="38" width="40" height="144" fill="url(#glow)"/><rect x="1061" y="38" width="2" height="144" fill="#90ffbf"/></g>
</svg>''')
    return '\n'.join(output) + '\n'


if __name__ == '__main__':
    calendar = render(fetch())
    (ROOT / 'assets/vision/activity.svg').write_text(calendar, encoding='utf-8')
