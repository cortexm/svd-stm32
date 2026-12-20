"""Build: corrected SVD files are built from originals and patches

Original SVD files (svd/) are patched (patches/, svd-patch) by
tools/build_svd.py: built package gets compressed SVD files (.svd.xz),
editable install gets plain SVD files in source tree (svd_stm32/, ignored
by git).

All metadata are in pyproject.toml
"""

import os
import sys

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
PACKAGE = 'svd_stm32'


def _build_svd():
    sys.path.insert(0, os.path.join(ROOT_DIR, 'tools'))
    import build_svd
    return build_svd


class BuildPySvd(build_py):
    """build_py which adds corrected SVD files into package"""

    def run(self):
        super().run()
        build_svd = _build_svd()
        if self.editable_mode:
            # package data are used from source tree
            build_svd.build(os.path.join(ROOT_DIR, PACKAGE), ROOT_DIR)
            self._svd_outputs = []
        else:
            self._svd_outputs = build_svd.build(
                os.path.join(self.build_lib, PACKAGE), ROOT_DIR,
                compress=True)

    def get_outputs(self, include_bytecode=True):
        return (
            super().get_outputs(include_bytecode)
            + getattr(self, '_svd_outputs', []))


setup(cmdclass={'build_py': BuildPySvd})
