# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_dynamic_libs, collect_submodules
from PyInstaller.utils.win32.versioninfo import (
    VSVersionInfo,
    FixedFileInfo,
    StringFileInfo,
    StringTable,
    StringStruct,
    VarFileInfo,
    VarStruct,
)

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

datas += collect_data_files('hayai_ocr', include_py_files=True)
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
hiddenimports += collect_submodules('hayai_ocr')
hiddenimports += collect_submodules('pystrayfix')
hiddenimports += collect_submodules('desktop_notifier')
hiddenimports += collect_submodules('onnxruntime')
hiddenimports += openvino_hiddenimports
hiddenimports += ['owocr.ppocrv6_lm']

# On Windows, PyInstaller may not resolve torchvision._C through the package's
# import hook because importing torchvision can fail before its extension is
# found. Add the native extension directly from the installed wheel.
binaries = list(openvino_binaries)
binaries += collect_dynamic_libs('onnxruntime')
torchvision_spec = importlib.util.find_spec('torchvision')
if torchvision_spec and torchvision_spec.origin:
    torchvision_dir = pathlib.Path(torchvision_spec.origin).parent
    torchvision_extensions = list(torchvision_dir.glob('_C*.pyd'))
    if not torchvision_extensions:
        raise RuntimeError(f'Could not find torchvision native extension in {torchvision_dir}')
    binaries += [(str(extension), 'torchvision') for extension in torchvision_extensions]

version_info = VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=__version__ + (0,),
        prodvers=__version__ + (0,),
        mask=0x3F,
        flags=0x0,
        OS=0x40004,
        fileType=0x1,
        subtype=0x0,
        date=(0, 0),
    ),
    kids=[
        StringFileInfo(
            [
                StringTable(
                    '040904B0',
                    [
                        StringStruct('Comments', 'owocr'),
                        StringStruct('CompanyName', '©2026 Aurora Wright and contributors'),
                        StringStruct('FileDescription', 'owocr'),
                        StringStruct('FileVersion', __version_string__),
                        StringStruct('LegalCopyright', '©2026 Aurora Wright and contributors'),
                        StringStruct('ProductName', 'owocr'),
                        StringStruct('ProductVersion', __version_string__),
                    ],
                )
            ]
        ),
        VarFileInfo([VarStruct('Translation', [1033, 1200])]),
    ],
)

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
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='owocr/data/icon.png',
    version=version_info,
    contents_directory='data',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='owocr',
)
