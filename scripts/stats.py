"""Rewrite the stats block in README.md. Any failed lookup raises, so the old text stays."""
import json, os, pathlib, re, urllib.request

def get(url, **headers):
    req = urllib.request.Request(url, headers={'User-Agent': 'profile-stats', **headers})
    return urllib.request.urlopen(req, timeout=30).read()

def api(path):
    token = os.environ.get('GITHUB_TOKEN')
    return json.loads(get('https://api.github.com/' + path, **({'Authorization': f'Bearer {token}'} if token else {})))

def downloads(package):
    # ponytail: reads the number off the pepy badge; switch to the pepy API (needs a key) if the badge changes
    n, unit = re.findall(r'>([\d.]+)([kM]?)<', get(f'https://static.pepy.tech/badge/{package}').decode())[-1]
    return float(n) * {'': 1, 'k': 1e3, 'M': 1e6}[unit]

total = downloads('voyage-embedders-haystack') + downloads('llama-cpp-haystack')
assert total >= 10_000, 'download count looks wrong'
stars = api('repos/ontogr/agentic-graphrag')['stargazers_count']

readme = pathlib.Path('README.md')
text = readme.read_text()
projects = set(re.findall(r'github\.com/((?:ontogr|avnlp)/[\w-]+)', text))
assert projects, 'no projects found'
tiles = [(len(projects), 'Open-Source AI projects'), (f'{stars // 10 * 10}+', 'GitHub stars'),
         (f'{int(total // 10_000) * 10}K+', 'Integration downloads on PyPI')]
table = ('<div align="center">\n<table>\n<tr>\n' + ''.join(f'<td align="center" width="33%"><h2>{big}</h2>{small}</td>\n' for big, small in tiles)
         + '</tr>\n</table>\n</div>')
text, n = re.subn(r'(<!-- stats:start -->\n).*?(<!-- stats:end -->)',
                  lambda m: m[1] + table + '\n' + m[2], text, flags=re.S)
assert n == 1, 'stats markers not found'
readme.write_text(text)
