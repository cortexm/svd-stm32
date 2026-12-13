"""Download SVD files listed in svd_stm32/sources.json

Supported sources are GitHub repositories (CMSIS packs from
STMicroelectronics), files are taken from SVD/ directory of given tag.
Existing SVD files of series are replaced (removed files are deleted).

Usage: python3 tools/update.py [SERIES ...]
    without SERIES all series are updated
"""

import argparse
import json
import os
import subprocess
import sys

PACKAGE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'svd_stm32')
SOURCES_FILE = os.path.join(PACKAGE_DIR, 'sources.json')
GITHUB = 'https://github.com/'
LICENSE_FILE = 'LICENSE.md'


def get(url):
    """Download URL (curl uses system certificates)"""
    return subprocess.run(
        ['curl', '-fsSL', '--max-time', '300', url],
        capture_output=True, check=True).stdout


def update_series(series, source):
    """Download SVD files and license of one series"""
    url = source['url']
    if not url.startswith(GITHUB):
        raise ValueError(f"{series}: unsupported source: {url}")
    repo = url[len(GITHUB):].strip('/')
    tag = source['version']
    tree = json.loads(get(
        f"https://api.github.com/repos/{repo}/git/trees/{tag}?recursive=1"))
    paths = [
        item['path'] for item in tree['tree']
        if item['path'].startswith('SVD/')
        and item['path'].lower().endswith('.svd')]
    if not paths:
        raise ValueError(f"{series}: no SVD files in {url} {tag}")
    series_dir = os.path.join(PACKAGE_DIR, series)
    os.makedirs(series_dir, exist_ok=True)
    for name in os.listdir(series_dir):
        if name.lower().endswith('.svd'):
            os.remove(os.path.join(series_dir, name))
    raw = f"https://raw.githubusercontent.com/{repo}/{tag}/"
    total = 0
    for path in paths + [LICENSE_FILE]:
        data = get(raw + path)
        with open(os.path.join(series_dir, os.path.basename(path)), 'wb') as f:
            f.write(data)
        total += len(data)
    print(f"{series} {tag}: {len(paths)} SVD files, {total / 1e6:.1f} MB")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('series', nargs='*', help='series to update')
    args = parser.parse_args()
    with open(SOURCES_FILE, encoding='utf-8') as f:
        sources = json.load(f)
    for series in args.series:
        if series not in sources:
            sys.exit(f"Unknown series: {series}")
    for series in args.series or sorted(sources):
        update_series(series, sources[series])


if __name__ == '__main__':
    main()
