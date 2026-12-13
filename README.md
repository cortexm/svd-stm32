# svd-stm32

SVD (System View Description) files for STM32 microcontrollers, packaged
for Python. SVD files describe peripherals, registers and bit fields of
MCU, they are used by [pyswd](https://github.com/cortexm/pyswd) to access
registers by name.

SVD files are from STMicroelectronics without changes, source and version
of each series is in [svd_stm32/sources.json](svd_stm32/sources.json).

## Installation

```
pip install svd-stm32
```

## Usage

```Python
>>> import svd_stm32
>>> svd_stm32.svd_names()['STM32H7P4']
'STM32H7P'
>>> import xml.etree.ElementTree as ET
>>> with svd_stm32.open_svd('STM32H7P4') as svd_file:
...     device = ET.parse(svd_file).getroot()
```

- `svd_names()` - dict of all SVD names (upper case) and their series
- `open_svd(name)` - open SVD file by name (case insensitive), returns
  binary file object
- `sources()` - source URL and version of each series

Package is registered in entry point group `cortexm.svd`, so tools can find
all installed SVD packages (also for other vendors):

```Python
>>> from importlib.metadata import entry_points
>>> [ep.load() for ep in entry_points(group='cortexm.svd')]
```

## Size

SVD files are large XML files, in built package (wheel) they are
compressed with xz (~60x smaller) and decompressed on open. In git
repository they are plain, so changes between versions are visible.

## Versions

Version is date of SVD files snapshot: `YYYY.M.D` (e.g. `2026.12.13`),
another release in same day is `YYYY.M.D.N`.

## Update SVD files

Change version in `svd_stm32/sources.json` (or add new series) and run:

```
python3 tools/update.py [SERIES ...]
```

## Build

```
python3 -m build
```

## Release

GitHub Actions (`.github/workflows/release.yml`) builds and tests package
on every push, on pushed tag `v{version}` it is published to PyPI (trusted
publishing, environment `pypi`):

1. set version in `pyproject.toml`, commit
2. `git tag v2026.12.13`
3. `git push origin main v2026.12.13`

Tag must match version in `pyproject.toml`, otherwise nothing is published.

## License

SVD files: BSD-3-Clause, STMicroelectronics (`LICENSE.md` in directory of
each series). Python code and build scripts: MIT.
