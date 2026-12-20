"""Build corrected SVD files: original SVD from ST + patches

Original SVD files (svd/<SERIES>/*.svd, never edited) are patched by all
patch files (patches/**/*.toml, svd-patch) and written into package
(svd_stm32/<SERIES>/). SVD files without applied change are copied
unchanged (byte exact).

Patch files are applied in order: patches/_common/, then other
directories, files sorted by name. File only for include has
`svd = []` in its meta.

Usage:
    python3 tools/build_svd.py [SERIES ...]
        plain SVD files into svd_stm32/ (for editable install, ignored
        by git)
    python3 tools/build_svd.py --xz --output DIR
        compressed SVD files (built package)

Build fails on conflicts and errors, stale entries (unmatched in all SVD
files the patch file applies to) are reported.
"""

import argparse
import concurrent.futures
import glob
import lzma
import os
import sys
import time

from svd_patch import apply as _apply
from svd_patch import patch as _patch
from svd_patch import svd as _svd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVD_DIR = 'svd'
PATCHES_DIR = 'patches'
PACKAGE_DIR = 'svd_stm32'
SVD_SUFFIX = '.svd'
XZ_SUFFIX = '.xz'


def patch_paths(root=ROOT_DIR):
    """Patch files relative to root, in order of applying"""
    paths = sorted(
        os.path.relpath(path, root) for path in glob.glob(
            os.path.join(root, PATCHES_DIR, '**', '*.toml'), recursive=True))
    common = os.path.join(PATCHES_DIR, '_common') + os.sep
    return (
        [path for path in paths if path.startswith(common)]
        + [path for path in paths if not path.startswith(common)])


def svd_files(root=ROOT_DIR, series=None):
    """List of (series, path relative to root) of original SVD files"""
    result = []
    for series_dir in sorted(glob.glob(os.path.join(root, SVD_DIR, '*'))):
        name = os.path.basename(series_dir)
        if not os.path.isdir(series_dir) or (series and name not in series):
            continue
        for path in sorted(os.listdir(series_dir)):
            if path.lower().endswith(SVD_SUFFIX):
                result.append((
                    name, os.path.relpath(
                        os.path.join(series_dir, path), root)))
    return result


def _entry_id(entry):
    return f"{entry.source}: {entry.path}"


def build_file(root, series, svd_path, output_dir, patches, compress):
    """Build one SVD file (runs in worker process)

    Return:
        dict: name, counts, problems (conflicts, errors), seen and matched
            entries (ids), applied (bool)
    """
    os.chdir(root)
    patch_files = [_patch.load(path) for path in patches]
    with open(svd_path, 'rb') as svd_file:
        original = svd_file.read()
    name = os.path.splitext(os.path.basename(svd_path))[0]
    document = _svd.loads(original)
    report = _apply.apply(document, patch_files, name)
    applied = bool(report.by_status(_apply.APPLIED))
    data = _svd.dumps(document) if applied else original
    out_dir = os.path.join(output_dir, series)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, os.path.basename(svd_path))
    if compress:
        data = lzma.compress(data, preset=9)
        out_path += XZ_SUFFIX
    with open(out_path, 'wb') as out_file:
        out_file.write(data)
    entries = [
        result for result in report.results if result.entry is not None]
    return {
        'name': name,
        'path': out_path,
        'counts': report.counts(),
        'problems': [
            str(result) for result in report.results
            if result.status in (_apply.CONFLICT, _apply.ERROR)],
        'seen': {_entry_id(result.entry) for result in entries},
        'matched': {
            _entry_id(result.entry) for result in entries
            if result.status != _apply.UNMATCHED},
    }


def build(
        output_dir, root=ROOT_DIR, compress=False, series=None, jobs=None,
        verbose=False):
    """Build SVD files of all (or given) series

    Return:
        list of paths of built files

    Raise:
        RuntimeError on conflicts and errors
    """
    start = time.time()
    output_dir = os.path.abspath(output_dir)
    patches = patch_paths(root)
    files = svd_files(root, series)
    # fail early on invalid patch file
    for path in patches:
        _patch.load(os.path.join(root, path))
    results = []
    with concurrent.futures.ProcessPoolExecutor(jobs) as executor:
        futures = [
            executor.submit(
                build_file, root, file_series, svd_path, output_dir,
                patches, compress)
            for file_series, svd_path in files]
        for future in futures:
            results.append(future.result())
    totals = dict.fromkeys(_apply.STATUSES, 0)
    seen = set()
    matched = set()
    problems = []
    for result in results:
        for status, count in result['counts'].items():
            totals[status] += count
        seen |= result['seen']
        matched |= result['matched']
        problems += [
            f"{result['name']}: {problem}" for problem in result['problems']]
        if verbose:
            counts = ', '.join(
                f"{status} {count}"
                for status, count in result['counts'].items() if count)
            print(f"  {result['name']}: {counts or 'unchanged'}")
    for entry in sorted(seen - matched):
        print(f"Warning: stale entry (matched in no SVD file): {entry}")
    print(
        f"{len(results)} SVD files, {len(patches)} patch files: "
        + ', '.join(f"{status} {count}" for status, count in totals.items()
            if count and status != _apply.UNMATCHED)
        + f" ({time.time() - start:.0f} s)")
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        raise RuntimeError(f"{len(problems)} conflicts or errors in patches")
    return [result['path'] for result in results]


def main():
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='\n'.join(__doc__.splitlines()[10:]))
    parser.add_argument('series', nargs='*', help='series to build')
    parser.add_argument(
        '-o', '--output', default=os.path.join(ROOT_DIR, PACKAGE_DIR),
        help='output directory (default: svd_stm32 in source tree)')
    parser.add_argument(
        '--xz', action='store_true', help='compress SVD files with xz')
    parser.add_argument('-j', '--jobs', type=int, help='parallel processes')
    parser.add_argument(
        '-v', '--verbose', action='store_true',
        help='print result of each SVD file')
    args = parser.parse_args()
    try:
        build(
            args.output, compress=args.xz, series=args.series,
            jobs=args.jobs, verbose=args.verbose)
    except (RuntimeError, _patch.PatchError, _svd.SvdError) as err:
        sys.exit(f"Error: {err}")


if __name__ == '__main__':
    main()
