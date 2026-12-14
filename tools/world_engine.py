#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://hahaton.cloudpark.site/'
CACHE = ROOT / '.cache/world_cache.json'
NOISE = re.compile(r'погод|рецепт|рассад', re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self.parts = []
        self.links = []
        self.skip = 0
        self.in_title = False
        self.href = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style', 'nav', 'footer'):
            self.skip += 1
        if tag == 'title':
            self.in_title = True
        if tag == 'a':
            self.href = attrs.get('href')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'nav', 'footer') and self.skip:
            self.skip -= 1
        if tag == 'title':
            self.in_title = False
        if tag == 'a':
            self.href = None

    def handle_data(self, data):
        value = ' '.join(data.split())
        if not value or self.skip:
            return
        if self.in_title:
            self.title += value
        else:
            self.parts.append(value)
            if self.href:
                self.links.append((self.href, value))


def token():
    if os.getenv('HAHATON_TOKEN'):
        return os.environ['HAHATON_TOKEN']
    for name in ('.env', '.evn'):
        path = ROOT / name
        if path.exists():
            for line in path.read_text(encoding='utf-8').splitlines():
                match = re.match(r'^\s*(?:export\s+)?HAHATON_TOKEN\s*=\s*(.*?)\s*$', line)
                if match:
                    return match.group(1).strip('"\'')
    raise SystemExit('HAHATON_TOKEN not found in environment, .env or .evn')


def request(url):
    host = urlparse(url).hostname or ''
    if host != 'hahaton.cloudpark.site' and not host.endswith('.hahaton.cloudpark.site'):
        raise ValueError('URL outside world host')
    headers = {'Authorization': 'Bearer ' + token(), 'User-Agent': 'world-engine/1.0'}
    for attempt in range(3):
        try:
            time.sleep(0.4 * (attempt + 1))
            with urlopen(Request(url, headers=headers), timeout=15) as response:
                return response.read().decode(response.headers.get_content_charset() or 'utf-8', 'replace')
        except (URLError, TimeoutError, HTTPError):
            if attempt == 2:
                raise


def cache():
    return json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}


def get(url):
    data = cache()
    if url not in data:
        html = request(url)
        page = Page()
        page.feed(html)
        seen = set()
        parts = []
        for part in page.parts:
            digest = hashlib.sha256(part.casefold().encode()).hexdigest()
            if digest not in seen and not NOISE.search(part):
                seen.add(digest)
                parts.append(part)
        data[url] = {'title': page.title, 'text': ' '.join(parts), 'links': page.links, 'html': html}
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return data[url]


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('search').add_argument('--q', required=True)
    commands.add_parser('fetch').add_argument('--url', required=True)
    args = parser.parse_args()
    if args.command == 'fetch':
        url = urljoin(BASE, args.url)
        page = get(url)
        print('URL:', url, '\nTitle:', page['title'], '\nText:', page['text'][:1500])
    else:
        url = urljoin(BASE, '/search?' + urlencode({'q': args.q}))
        page = get(url)
        print('URL:', url, '\nTitle:', page['title'])
        for href, label in page['links'][:10]:
            target = urljoin(BASE, href)
            print(target, '|', label[:120])
        for match in list(re.finditer(re.escape(args.q), page['text'], re.I))[:10]:
            print('Snippet:', page['text'][max(0, match.start()-100):match.end()+100][:250])


if __name__ == '__main__':
    try:
        main()
    except (HTTPError, URLError, ValueError) as error:
        print(f'Error: {error}', file=sys.stderr)
        sys.exit(1)
