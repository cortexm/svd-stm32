"""Download SVD files of series listed in svd_stm32/sources.json

SVD files are taken from CMSIS device family packs (DFP) on ST pack
server, list of SVD files and license file are read from pack
description (.pdsc). Original SVD and license files are stored in
svd/<SERIES>/ without changes, existing files of series are replaced (SVD
files removed from pack are deleted). devices.json in package directory
of series lists cores of each device with its SVD and access port (from
pack description).

Corrected SVD files are built from originals and patches by
tools/build_svd.py.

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
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE_DIR = os.path.join(ROOT_DIR, 'svd_stm32')
SVD_DIR = os.path.join(ROOT_DIR, 'svd')
SOURCES_FILE = os.path.join(PACKAGE_DIR, 'sources.json')
DEVICES_FILE = 'devices.json'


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


def svd_stem(path):
    """SVD name from path in pack: 'SVD/STM32H743.svd' -> 'STM32H743'"""
    return os.path.splitext(os.path.basename(path.replace('\\', '/')))[0]


def device_cores(pdsc):
    """Cores of each device with SVD name and access port

    Processors and debug descriptions are inherited from family through
    subfamily and device to variant, debug can be for one processor
    (Pname) or for all.

    Return:
        dict: {device: {core: {'svd': name, 'ap': number}}}
    """
    devices = {}

    def cores(processors, debugs):
        result = {}
        for pname, core in processors.items():
            # element without children is false: no `or`
            debug = debugs.get(pname)
            if debug is None:
                debug = debugs.get('')
            if debug is None:
                continue
            svd = debug.get('svd')
            if not svd:
                continue
            info = {'svd': svd_stem(svd)}
            if debug.get('__ap') is not None:
                info['ap'] = int(debug.get('__ap'), 0)
            result[core] = info
        return result

    def walk(element, processors, debugs, device_name):
        processors = dict(processors)
        debugs = dict(debugs)
        for processor in element.findall('processor'):
            processors[processor.get('Pname', '')] = processor.get('Dcore')
        for debug in element.findall('debug'):
            if debug.get('svd'):
                debugs[debug.get('Pname', '')] = debug
        if element.tag == 'device':
            device_name = element.get('Dname')
        if device_name:
            # variant adds its cores into its device
            device = devices.setdefault(device_name, {})
            for core, info in cores(processors, debugs).items():
                if device.get(core, info) != info:
                    raise ValueError(
                        f"{device_name}: different SVD for {core}:"
                        f" {device[core]} and {info}")
                device[core] = info
        for child in element:
            if child.tag in ('subFamily', 'device', 'variant'):
                walk(child, processors, debugs, device_name)

    for family in pdsc.iter('family'):
        walk(family, {}, {}, None)
    devices = {name: cores_ for name, cores_ in devices.items() if cores_}
    return {name.upper(): devices[name] for name in sorted(devices)}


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
        series_dir = os.path.join(SVD_DIR, series)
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
    devices = device_cores(pdsc)
    svd_stems = {svd_stem(path) for path in paths}
    for name, cores in devices.items():
        for core, info in cores.items():
            if info['svd'] not in svd_stems:
                raise ValueError(f"{name} {core}: missing SVD {info['svd']}")
    package_dir = os.path.join(PACKAGE_DIR, series)
    os.makedirs(package_dir, exist_ok=True)
    with open(
            os.path.join(package_dir, DEVICES_FILE), 'w',
            encoding='utf-8') as devices_file:
        # one device per line: readable diff between versions
        devices_file.write('{\n')
        devices_file.write(',\n'.join(
            f"{json.dumps(name)}: {json.dumps(cores, sort_keys=True)}"
            for name, cores in devices.items()))
        devices_file.write('\n}\n')
    print(
        f"{series} {version}: {len(paths)} SVD files, {len(devices)} devices,"
        f" {total / 1e6:.1f} MB (pack {len(data) / 1e6:.1f} MB)")


def check_duplicates():
    """SVD names must be unique across all series"""
    names = {}
    for series in sorted(os.listdir(SVD_DIR)):
        series_dir = os.path.join(SVD_DIR, series)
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
        epilog='\n'.join(__doc__.splitlines()[13:]))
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
        print("Build corrected SVD files: python3 tools/build_svd.py")


if __name__ == '__main__':
    main()
