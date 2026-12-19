"""Rewrite the stats block in README.md. Any failed lookup raises, so the old text stays."""
import json, os, pathlib, re, urllib.parse, urllib.request

def get(url, **headers):
    req = urllib.request.Request(url, headers={'User-Agent': 'profile-stats', **headers})
    return urllib.request.urlopen(req, timeout=30).read()

def api(path):
    token = os.environ.get('GITHUB_TOKEN')
    return json.loads(get('https://api.github.com/' + path, **({'Authorization': f'Bearer {token}'} if token else {})))

def merged_prs():
    q = 'author:awinml is:pr is:merged is:public -user:awinml -user:avnlp -user:ontogr'
    owners, page = [], 1
    while True:
        data = api('search/issues?' + urllib.parse.urlencode({'q': q, 'per_page': 100, 'page': page}))
        owners += [i['repository_url'].split('/')[-2] for i in data['items']]
        if not data['items'] or len(owners) >= data['total_count']:
            assert owners and len(owners) == data['total_count'], 'incomplete PR search'
            return owners
        page += 1

def downloads(package):
    # ponytail: reads the number off the pepy badge; switch to the pepy API (needs a key) if the badge changes
    n, unit = re.findall(r'>([\d.]+)([kM]?)<', get(f'https://static.pepy.tech/badge/{package}').decode())[-1]
    return float(n) * {'': 1, 'k': 1e3, 'M': 1e6}[unit]

def img(org):
    return f'<img src="https://github.com/{org}.png?size=32" width="16" height="16" align="absmiddle" alt="">'

prs = merged_prs()
total = downloads('voyage-embedders-haystack') + downloads('llama-cpp-haystack')
assert total >= 10_000, 'download count looks wrong'
stars = api('repos/ontogr/agentic-graphrag')['stargazers_count']

tiles = [(len(prs), 'merged upstream pull requests'), ('ICLR 2025', 'co-author of MMTEB'),
         (f'{int(total // 10_000) * 10}K+', 'PyPI downloads of my integrations'),
         (f'{stars // 10 * 10}+', 'GitHub stars on Agentic GraphRAG')]
counts = [f'{img(owners[0])} {name} {sum(o in owners for o in prs)}' for name, owners in [
    ('Haystack', ['deepset-ai']), ('MTEB', ['embeddings-benchmark']),
    ('scikit-learn', ['scikit-learn', 'scikit-learn-contrib']), ('Hugging Face', ['huggingface'])]]
block = ('<table>\n<tr>\n' + ''.join(f'<td align="center" width="25%"><h2>{big}</h2>{small}</td>\n' for big, small in tiles)
         + '</tr>\n</table>\n\n<p align="center">Merged pull requests: ' + ' · '.join(counts) + '</p>')

readme = pathlib.Path('README.md')
text, n = re.subn(r'(<!-- stats:start -->\n).*?(<!-- stats:end -->)',
                  lambda m: m[1] + block + '\n' + m[2], readme.read_text(), flags=re.S)
assert n == 1, 'stats markers not found'
readme.write_text(text)
