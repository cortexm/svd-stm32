# svd-stm32

SVD (System View Description) files for STM32 microcontrollers, packaged
for Python. SVD files describe peripherals, registers and bit fields of
MCU, they are used by [pyswd](https://github.com/cortexm/pyswd) to access
registers by name.

SVD files are from STMicroelectronics without changes, they are taken from
CMSIS device family packs (DFP) on ST pack server
(`https://developer.st.com/st-pack-server/api/v1/pack/`). Pack and version
of each series is in [svd_stm32/sources.json](svd_stm32/sources.json).

Series: STM32C0, C5, F0, F1, F2, F3, F4, F7, G0, G4, G5, H5, H7, H7P, L0,
L1, L4, L5, N6, U0, U3, U5, WB, WB0, WBA, WL (213 SVD files).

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
- `sources()` - pack name and version of each series

Package is registered in entry point group `cortexm.svd`, so tools can find
all installed SVD packages (also for other vendors):

```Python
>>> from importlib.metadata import entry_points
>>> [ep.load() for ep in entry_points(group='cortexm.svd')]
```

## Size

SVD files are large XML files (~1 GB), in built package (wheel) they are
compressed with xz (~60x smaller) and decompressed on open. In git
repository they are plain, so changes between versions are visible.

## Versions

Version is date of SVD files snapshot: `YYYY.M.D` (e.g. `2026.12.13`),
another release in same day is `YYYY.M.D.N`.

## Update SVD files

Check new versions on ST pack server:

```
python3 tools/update.py --latest
```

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

SVD files are from STMicroelectronics:

- license of each SVD file is in its header: Apache-2.0
- files without license header (STM32H7P) are under license of their pack:
  BSD-3-Clause
- license of whole pack (it contains also headers, flash algorithms, ...)
  is in `LICENSE.md` or `LICENSE.txt` in directory of each series

Python code and build scripts: MIT.
