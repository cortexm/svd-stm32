"""SVD (System View Description) files for STM32 microcontrollers

SVD files are stored in directory of each series. In built package they
are compressed with xz (.svd.xz), in source tree (editable install) they
are plain (.svd).

Package is registered under entry point group `cortexm.svd`, so tools
can find all installed SVD packages.
"""

import importlib.resources as _resources
import json as _json
import lzma as _lzma

SVD_SUFFIX = '.svd'
SVD_XZ_SUFFIX = '.svd.xz'


def _iter_files():
    """Yield (series, file) of all SVD files in package"""
    for series in _resources.files(__name__).iterdir():
        if not series.is_dir() or series.name.startswith(('_', '.')):
            continue
        for svd_file in series.iterdir():
            if svd_file.name.endswith((SVD_SUFFIX, SVD_XZ_SUFFIX)):
                yield series.name, svd_file


def _svd_name(svd_file):
    """SVD name from file name (upper case, without suffix)"""
    name = svd_file.name
    for suffix in (SVD_XZ_SUFFIX, SVD_SUFFIX):
        if name.endswith(suffix):
            name = name[:-len(suffix)]
            break
    return name.upper()


def sources():
    """Source and version of SVD files of each series

    Return:
        dict: {series: {'url': ..., 'version': ...}}
    """
    data = _resources.files(__name__).joinpath('sources.json').read_text()
    return _json.loads(data)


def svd_names():
    """Names of all available SVD files

    Return:
        dict: {name: series}, name is upper case without suffix
    """
    return {
        _svd_name(svd_file): series
        for series, svd_file in _iter_files()}


def open_svd(name):
    """Open SVD file by name

    Arguments:
        name: SVD name (case insensitive), e.g. 'STM32H7P4'

    Return:
        binary file object with SVD (XML) content, decompressed

    Raises:
        FileNotFoundError: SVD with this name is not in package
    """
    name = name.upper()
    for _, svd_file in _iter_files():
        if _svd_name(svd_file) != name:
            continue
        if svd_file.name.endswith(SVD_XZ_SUFFIX):
            return _lzma.open(svd_file.open('rb'))
        return svd_file.open('rb')
    raise FileNotFoundError(f"SVD '{name}' not found in {__name__}")
