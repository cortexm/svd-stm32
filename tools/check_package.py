"""Check of installed package (run outside of source tree)

Usage:
    python3 -I tools/check_package.py
"""

import xml.etree.ElementTree as ET
from importlib.metadata import entry_points

import svd_stm32


def main():
    modules = [ep.load() for ep in entry_points(group='cortexm.svd')]
    assert [m.__name__ for m in modules] == ['svd_stm32'], modules
    assert '/site-packages/' in svd_stm32.__file__.replace('\\', '/'), (
        f"not installed package: {svd_stm32.__file__}")
    names = svd_stm32.svd_names()
    series = svd_stm32.sources()
    assert names and set(names.values()) == set(series), series
    for name in sorted(names):
        with svd_stm32.open_svd(name) as svd_file:
            root = ET.parse(svd_file).getroot()
        assert root.tag == 'device', name
    print(f"{len(names)} SVD files OK")
    devices = svd_stm32.devices()
    for device, cores in devices.items():
        for core, info in cores.items():
            assert info['svd'] in names, (device, core, info)
    assert svd_stm32.svd_for_device('STM32H743xI') == 'STM32H743'
    assert svd_stm32.svd_for_device(
        'STM32H745BG', 'Cortex-M4') == 'STM32H745_CM4'
    print(f"{len(devices)} devices OK")
    # patched SVD: register with read side effect has readAction
    with svd_stm32.open_svd('STM32H743') as svd_file:
        root = ET.parse(svd_file).getroot()
    usart1 = next(
        p for p in root.iter('peripheral')
        if p.findtext('name') == 'USART1')
    rdr = next(
        r for r in usart1.iter('register')
        if r.findtext('name') == 'RDR')
    assert rdr.findtext('readAction') == 'modify'
    print("patched readAction OK")


if __name__ == '__main__':
    main()
