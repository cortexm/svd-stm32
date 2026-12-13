"""Download SVD files of series listed in svd_stm32/sources.json

SVD files are taken from CMSIS device family packs (DFP) on ST pack
server, list of SVD files and license file are read from pack
description (.pdsc). Existing SVD and license files of series are replaced
(SVD files removed from pack are deleted).

Usage:
    python3 tools/update.py [SERIES ...]
        download version from sources.json, all series without SERIES
    python3 tools/update.py --latest [SERIES ...]
        only print latest versions on pack server (edit sources.json
        and run again to update)
"""

import argparse
import io
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

PACK_SERVER = 'https://developer.st.com/st-pack-server/api/v1/pack/'
PACKAGE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'svd_stm32')
SOURCES_FILE = os.path.join(PACKAGE_DIR, 'sources.json')


def get(url):
    """Download URL (curl uses system certificates)"""
    return subprocess.run(
        ['curl', '-fsSL', '--max-time', '600', url],
        capture_output=True, check=True).stdout


def get_pdsc(pack):
    """Download and parse pack description"""
    return ET.fromstring(get(f"{PACK_SERVER}{pack}.pdsc"))


def latest_version(pdsc):
    """Latest release in pack description"""
    return pdsc.find('releases/release').get('version')


def svd_paths(pdsc):
    """Paths of SVD files in pack"""
    return sorted({
        debug.get('svd').replace('\\', '/')
        for debug in pdsc.iter('debug') if debug.get('svd')})


def update_series(series, source):
    """Download pack and extract its SVD files and license"""
    pack = source['pack']
    version = source['version']
    data = get(f"{PACK_SERVER}{pack}.{version}.pack")
    with zipfile.ZipFile(io.BytesIO(data)) as pack_zip:
        pdsc_name = f"{pack}.pdsc"
        pdsc = ET.fromstring(pack_zip.read(pdsc_name))
        if latest_version(pdsc) != version:
            raise ValueError(
                f"{series}: pack version {latest_version(pdsc)}"
                f" is not {version}")
        paths = svd_paths(pdsc)
        if not paths:
            raise ValueError(f"{series}: no SVD files in {pack} {version}")
        license_path = pdsc.findtext('license')
        series_dir = os.path.join(PACKAGE_DIR, series)
        os.makedirs(series_dir, exist_ok=True)
        for name in os.listdir(series_dir):
            if name.lower().endswith('.svd') or name.startswith('LICENSE'):
                os.remove(os.path.join(series_dir, name))
        total = 0
        files = paths + ([license_path] if license_path else [])
        for path in files:
            content = pack_zip.read(path)
            out_path = os.path.join(series_dir, os.path.basename(path))
            with open(out_path, 'wb') as out_file:
                out_file.write(content)
            total += len(content)
    print(
        f"{series} {version}: {len(paths)} SVD files,"
        f" {total / 1e6:.1f} MB (pack {len(data) / 1e6:.1f} MB)")


def check_duplicates():
    """SVD names must be unique across all series"""
    names = {}
    for series in sorted(os.listdir(PACKAGE_DIR)):
        series_dir = os.path.join(PACKAGE_DIR, series)
        if not os.path.isdir(series_dir) or series.startswith('_'):
            continue
        for name in os.listdir(series_dir):
            if not name.lower().endswith('.svd'):
                continue
            key = name[:-4].upper()
            if key in names:
                sys.exit(f"Duplicate SVD {key}: {names[key]} and {series}")
            names[key] = series
    print(f"{len(names)} SVD files in {len(set(names.values()))} series")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='\n'.join(__doc__.splitlines()[6:]))
    parser.add_argument('series', nargs='*', help='series to update')
    parser.add_argument(
        '--latest', action='store_true',
        help='print latest versions on pack server')
    args = parser.parse_args()
    with open(SOURCES_FILE, encoding='utf-8') as sources_file:
        sources = json.load(sources_file)
    for series in args.series:
        if series not in sources:
            sys.exit(f"Unknown series: {series}")
    for series in args.series or sorted(sources):
        if args.latest:
            latest = latest_version(get_pdsc(sources[series]['pack']))
            current = sources[series]['version']
            mark = '' if latest == current else '  <- update available'
            print(f"{series:10s} {current:8s} latest {latest}{mark}")
        else:
            update_series(series, sources[series])
    if not args.latest:
        check_duplicates()


if __name__ == '__main__':
    main()
