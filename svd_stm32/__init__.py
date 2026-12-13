"""SVD (System View Description) files for STM32 microcontrollers

SVD files are stored in directory of each series. In built package they
are compressed with xz (.svd.xz), in source tree (editable install) they
are plain (.svd).

devices.json in directory of each series lists cores of each device with
its SVD name and access port (AP), from pack description.

Package is registered under entry point group `cortexm.svd`, so tools
can find all installed SVD packages.
"""

import importlib.resources as _resources
import json as _json
import lzma as _lzma
import re as _re

SVD_SUFFIX = '.svd'
SVD_XZ_SUFFIX = '.svd.xz'
DEVICES_FILE = 'devices.json'


def _iter_series():
    """Yield directories of all series"""
    for series in _resources.files(__name__).iterdir():
        if series.is_dir() and not series.name.startswith(('_', '.')):
            yield series


def _iter_files():
    """Yield (series, file) of all SVD files in package"""
    for series in _iter_series():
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
    """Pack and its version of each series

    Return:
        dict: {series: {'pack': ..., 'version': ...}}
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


def devices():
    """Cores of all devices with SVD name and access port

    Return:
        dict: {device: {core: {'svd': name, 'ap': number}}}
            device is upper case without package suffix ('STM32H743ZI'),
            core is name from pack ('Cortex-M7', 'Cortex-M0+'),
            SVD name is upper case as in svd_names() ('STM32F3X8')
    """
    result = {}
    for series in _iter_series():
        devices_file = series.joinpath(DEVICES_FILE)
        if not devices_file.is_file():
            continue
        for device, cores in _json.loads(devices_file.read_text()).items():
            for info in cores.values():
                # pack uses file name ('STM32F3x8')
                info['svd'] = info['svd'].upper()
            result[device] = cores
    return result


def find_devices(pattern):
    """Devices matching pattern

    Arguments:
        pattern: device name or its begin, case insensitive, lower case
            'x' is wildcard for one character ('STM32H743xI', 'stm32f4')

    Return:
        dict: {device: {core: {'svd': name, 'ap': number}}}
    """
    regex = _re.compile(''.join(
        '.' if char == 'x' else _re.escape(char.upper())
        for char in pattern))
    return {
        name: cores for name, cores in devices().items()
        if regex.match(name)}


def svd_for_device(name, core=None):
    """SVD name for device

    Arguments:
        name: device name or its begin (see find_devices())
        core: core name ('Cortex-M7'), needed for multi-core devices

    Return:
        SVD name or None if no device or core matches

    Raises:
        ValueError: name matches devices with different SVD files, or
            multi-core device without core
    """
    svds = set()
    for device, cores in find_devices(name).items():
        if core is None:
            if len(cores) > 1:
                raise ValueError(
                    f"{device} has more cores ({', '.join(sorted(cores))}),"
                    " core must be selected")
            svds.update(info['svd'] for info in cores.values())
            continue
        for core_name, info in cores.items():
            if core_name.upper() == core.upper():
                svds.add(info['svd'])
    if len(svds) > 1:
        raise ValueError(
            f"'{name}' matches devices with different SVD:"
            f" {', '.join(sorted(svds))}")
    return svds.pop() if svds else None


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
