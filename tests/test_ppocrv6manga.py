from pathlib import Path

import numpy as np

from owocr.ppocrv6_lm import CtcLm
from owocr.ocr import (
    PP_OCRV6_MANGA_FILES,
    PP_OCRV6_MANGA_FP16_FILES,
    PP_OCRV6_MANGA_FP32_FILES,
    PP_OCRV6_MANGA_LM_FILE,
    PPOCRv6Manga,
    _ppocrv6_manga_decode_ctc,
    _ppocrv6_manga_missing_files,
    _ppocrv6_manga_model_files,
    _ppocrv6_manga_resize_dimensions,
)


def test_ppocrv6_manga_ctc_greedy_decode_collapses_repeats_and_blanks():
    vocabulary = ["blank", "あ", "い", "う", " "]
    assert _ppocrv6_manga_decode_ctc([1, 1, 0, 1, 2, 2, 0, 3], vocabulary) == "ああいう"


def test_ppocrv6_manga_resize_dimensions_align_to_32():
    width, height = _ppocrv6_manga_resize_dimensions(1600, 2400)
    assert width % 32 == 0
    assert height % 32 == 0
    assert max(width, height) >= 928
    assert max(width, height) <= 992


def test_ppocrv6_manga_long_strip_uses_limited_pixel_budget():
    width, height = _ppocrv6_manga_resize_dimensions(800, 5000)
    assert width % 32 == 0
    assert height % 32 == 0
    assert width * height <= int(0.75 * 960 * 960) + 50000


def test_ppocrv6_manga_download_manifest_is_complete():
    assert PP_OCRV6_MANGA_FILES == PP_OCRV6_MANGA_FP16_FILES
    assert PP_OCRV6_MANGA_FP16_FILES == (
        "config.json",
        "ppocrv6_dict.txt",
        "det/manga_det_fp16.onnx",
        "rec/manga_rec_fp16.onnx",
    )
    assert PP_OCRV6_MANGA_FP32_FILES == (
        "config.json",
        "ppocrv6_dict.txt",
        "det/manga_det.onnx",
        "rec/manga_rec.onnx",
    )
    assert _ppocrv6_manga_model_files("fp16", use_lm=True) == (
        *PP_OCRV6_MANGA_FP16_FILES,
        PP_OCRV6_MANGA_LM_FILE,
    )
    assert _ppocrv6_manga_model_files("fp32", use_lm=True) == (
        *PP_OCRV6_MANGA_FP32_FILES,
        PP_OCRV6_MANGA_LM_FILE,
    )


def test_ppocrv6_manga_missing_files_check(tmp_path: Path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    assert _ppocrv6_manga_missing_files(model_dir) == list(PP_OCRV6_MANGA_FILES)

    for filename in PP_OCRV6_MANGA_FILES:
        target = model_dir / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"test")

    assert _ppocrv6_manga_missing_files(model_dir) == []


def test_ppocrv6_manga_missing_optional_lm_is_downloaded_when_enabled(tmp_path: Path):
    model_files = _ppocrv6_manga_model_files("fp16", use_lm=True)
    for filename in PP_OCRV6_MANGA_FP16_FILES:
        target = tmp_path / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"test")

    assert _ppocrv6_manga_missing_files(tmp_path, model_files) == [
        PP_OCRV6_MANGA_LM_FILE
    ]

    lm_target = tmp_path / PP_OCRV6_MANGA_LM_FILE
    lm_target.parent.mkdir(parents=True, exist_ok=True)
    lm_target.write_bytes(b"test")
    assert _ppocrv6_manga_missing_files(tmp_path, model_files) == []


def test_ppocrv6_manga_engine_advertises_full_page_line_coordinates():
    assert PPOCRv6Manga.name == "ppocrv6manga"
    assert PPOCRv6Manga.coordinate_support is True
    assert PPOCRv6Manga.capabilities.lines is True
    assert PPOCRv6Manga.capabilities.line_bounding_boxes is True



def test_ppocrv6_manga_optional_lm_loads_and_decodes(tmp_path: Path):
    lm_path = tmp_path / "manga_lm.npz"
    np.savez(
        lm_path,
        chars=np.asarray(["あ", "い"], dtype=np.str_),
        N=np.asarray(3),
        V=np.asarray(4),
        gk=np.asarray([], dtype=np.uint64),
        gv=np.asarray([], dtype=np.float64),
        ck=np.asarray([], dtype=np.uint64),
        cv=np.asarray([], dtype=np.float64),
    )
    lm = CtcLm(
        ["blank", "あ", "い", "う"],
        lm_path,
        beam=2,
        candidates=3,
        veto=None,
    )
    probabilities = np.asarray([
        [0.01, 0.80, 0.10, 0.09],
        [0.01, 0.10, 0.80, 0.09],
    ], dtype=np.float32)
    assert isinstance(lm(probabilities, "あい"), str)
