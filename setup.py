"""Build: SVD files are compressed with xz in built package

All metadata are in pyproject.toml
"""

import lzma
import os

from setuptools import setup
from setuptools.command.build_py import build_py

SVD_SUFFIX = '.svd'


class BuildPyCompressSvd(build_py):
    """build_py which replaces SVD files with .svd.xz"""

    def build_package_data(self):
        super().build_package_data()
        for _, _, build_dir, filenames in self.data_files:
            for filename in filenames:
                if not filename.endswith(SVD_SUFFIX):
                    continue
                path = os.path.join(build_dir, filename)
                with open(path, 'rb') as src:
                    data = src.read()
                with open(path + '.xz', 'wb') as dst:
                    dst.write(lzma.compress(data, preset=9))
                os.remove(path)

    def get_outputs(self, include_bytecode=True):
        return [
            path + '.xz' if path.endswith(SVD_SUFFIX) else path
            for path in super().get_outputs(include_bytecode)]


setup(cmdclass={'build_py': BuildPyCompressSvd})
