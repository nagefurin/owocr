# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_dynamic_libs, collect_submodules

import sys
import pathlib
import importlib.util
sys.path.insert(0, str(pathlib.Path().absolute()))
from owocr import __version__, __version_string__

datas = collect_data_files('rapidocr', include_py_files=False)
openvino_datas, openvino_binaries, openvino_hiddenimports = collect_all('openvino')
datas += openvino_datas
datas += collect_data_files('unidic_lite', include_py_files=False)
datas += collect_data_files('manga_ocr', include_py_files=True)
datas += collect_data_files('manga_ocr_cpt', include_py_files=True)
# Transformers imports Hugging Face's `kernels` package at runtime. Its
# dependency manifests and other JSON resources are not discovered as Python imports.
kernels_spec = importlib.util.find_spec('kernels')
if kernels_spec is not None:
    datas += collect_data_files('kernels')

datas += [( 'third_party_licenses/manga-ocr-CPT-LICENSE', 'third_party_licenses' )]
datas += [( 'third_party_licenses/manga-ocr-CPT-NOTICE.md', 'third_party_licenses' )]
datas += [( 'third_party_licenses/PP-OCRv6-Manga-LICENSE', 'third_party_licenses' )]
datas += [( 'third_party_licenses/PP-OCRv6-Manga-NOTICE.md', 'third_party_licenses' )]
datas += [( 'owocr/data', 'owocr/data' )]
datas += [( 'ndlocr_lite/config', 'ndlocr_lite/config' )]
hiddenimports = collect_submodules('pynputfix')
hiddenimports += collect_submodules('PIL')
hiddenimports += ['pillow_jxl']
hiddenimports += collect_submodules('manga_ocr_cpt')
hiddenimports += collect_submodules('manga_ocr_charspot_small')
hiddenimports += collect_submodules('manga_ocr_charspot_nano')
hiddenimports += collect_submodules('pystrayfix')
hiddenimports += collect_submodules('desktop_notifier')
hiddenimports += collect_submodules('onnxruntime')
hiddenimports += openvino_hiddenimports
hiddenimports += ['owocr.ppocrv6_lm']

info_plist = {
    'CFBundleShortVersionString': __version_string__,
    'CFBundleVersion': __version_string__,
    'CFBundleSupportedPlatforms': ['MacOSX'],
    'NSHumanReadableCopyright': '©2026 Aurora Wright and contributors',
    'LSMinimumSystemVersion': '10.15',
    'LSApplicationCategoryType': 'public.app-category.utilities',
    'LSUIElement': 1,
    'LSMultipleInstancesProhibited': 1,
}

binaries = list(openvino_binaries) + collect_dynamic_libs('onnxruntime')

a = Analysis(
    ['owocr/__main__.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='owocr',
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=True,
    upx=False,
    upx_exclude=[],
    name='owocr',
)
app = BUNDLE(
    coll,
    name='owocr.app',
    icon='owocr/data/icon.png',
    bundle_identifier='com.aury.owocr',
    info_plist=info_plist,
)
