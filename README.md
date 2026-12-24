# svd-stm32

Archive of original SVD (System View Description) files for STM32
microcontrollers from STMicroelectronics. Files are never edited.

It is an input for [cortexm-data](https://github.com/cortexm/cortexm-data),
where peripherals are unified and errors are fixed. New versions from ST are
compared there with the previous ones, so changes made by ST are visible also
in history of this repository.

```
sources.json                 pack and version of each series
svd/<SERIES>/*.svd           original SVD files
svd/<SERIES>/LICENSE*        license of ST pack
svd/<SERIES>/devices.json    cores of each device, its SVD and access port
tools/update.py              download of SVD files
```

Series: STM32C0, C5, F0, F1, F2, F3, F4, F7, G0, G4, G5, H5, H7, H7P, L0,
L1, L4, L5, N6, U0, U3, U5, WB, WB0, WBA, WL (213 SVD files).

## Source

SVD files are taken from CMSIS device family packs (DFP) on ST pack server
(`https://developer.st.com/st-pack-server/api/v1/pack/`).

`devices.json` holds facts from pack description which are missing or wrong in
SVD files:

```
"STM32H745BG": {
    "Cortex-M4": {"ap": 3, "svd": "STM32H745_CM4"},
    "Cortex-M7": {"ap": 0, "svd": "STM32H745_CM7"}}
```

## Update

Check new versions on ST pack server:

```
python3 tools/update.py --latest
```

Change version in `sources.json` (or add new series) and run:

```
python3 tools/update.py [SERIES ...]
```

## License

- license of each SVD file is in its header: Apache-2.0
- files without license header (STM32H7P) are under license of their pack:
  BSD-3-Clause
- license of whole pack is in `LICENSE.md` or `LICENSE.txt` in
  `svd/<SERIES>/`. Other files of packs (`.pdsc`, headers, flash algorithms)
  are mostly under SLA0044 and must not be added into this repository.
- Python code: MIT
