from pathlib import Path
from types import ModuleType

import pytest

from owocr.ocr import (
    MEIKIOCR_MODEL_FILES,
    _find_meikiocr_model_file,
    _meikiocr_hub_cache_dir,
    _patch_meikiocr_model_loader,
)


def _make_model_files(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for filenames in MEIKIOCR_MODEL_FILES.values():
        for filename in filenames:
            path = folder / filename
            path.write_bytes(b"fake onnx model")
            paths.append(path)
    return paths


def test_meikiocr_loads_direct_local_models_without_hub(monkeypatch, tmp_path):
    model_paths = _make_model_files(tmp_path)
    module = ModuleType("meikiocr.ocr")
    calls = []

    def fake_hub_download(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Hugging Face must not be called for complete local models")

    module.hf_hub_download = fake_hub_download
    module._get_model_path = lambda repo_id, filename: "unexpected"

    restore = _patch_meikiocr_model_loader(module, tmp_path)
    try:
        resolved = [
            module._get_model_path(repo_id, filename)
            for repo_id, filenames in MEIKIOCR_MODEL_FILES.items()
            for filename in filenames
        ]
    finally:
        restore()

    assert resolved == [str(path) for path in model_paths]
    assert calls == []


def test_meikiocr_reuses_existing_huggingface_snapshots(tmp_path):
    expected = {}
    for repo_id, filenames in MEIKIOCR_MODEL_FILES.items():
        snapshot = tmp_path / "hub" / f"models--{repo_id.replace('/', '--')}" / "snapshots" / "abc123"
        snapshot.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            path = snapshot / filename
            path.write_bytes(b"fake onnx model")
            expected[(repo_id, filename)] = path

    for key, path in expected.items():
        assert _find_meikiocr_model_file(tmp_path, *key) == path


def test_meikiocr_configured_path_sets_explicit_hub_cache(tmp_path):
    module = ModuleType("meikiocr.ocr")
    calls = []

    def fake_hub_download(*args, **kwargs):
        calls.append(kwargs)
        return "downloaded-model.onnx"

    module.hf_hub_download = fake_hub_download
    module._get_model_path = lambda repo_id, filename: module.hf_hub_download(
        repo_id=repo_id, filename=filename, local_files_only=True
    )

    restore = _patch_meikiocr_model_loader(module, tmp_path)
    try:
        result = module._get_model_path("rtr46/meiki.text.detect.v0", "meiki.text.detect.v0.1.960x544.onnx")
    finally:
        restore()

    assert result == "downloaded-model.onnx"
    assert calls[0]["cache_dir"] == str(tmp_path / "hub")



def test_meikiocr_reuses_shared_hub_cache_before_downloading(monkeypatch, tmp_path):
    shared_cache = tmp_path / "shared-hub"
    snapshot = shared_cache / "models--rtr46--meiki.text.detect.v0" / "snapshots" / "abc123"
    snapshot.mkdir(parents=True)
    filename = "meiki.text.detect.v0.1.960x544.onnx"
    cached_model = snapshot / filename
    cached_model.write_bytes(b"cached model")

    hub_package = ModuleType("huggingface_hub")
    hub_package.__path__ = []
    constants = ModuleType("huggingface_hub.constants")
    constants.HF_HUB_CACHE = str(shared_cache)
    monkeypatch.setitem(__import__("sys").modules, "huggingface_hub", hub_package)
    monkeypatch.setitem(__import__("sys").modules, "huggingface_hub.constants", constants)

    module = ModuleType("meikiocr.ocr")
    calls = []

    def fake_hub_download(*args, **kwargs):
        calls.append(kwargs)
        if kwargs.get("cache_dir") == str(shared_cache):
            return str(cached_model)
        return "downloaded-model.onnx"

    module.hf_hub_download = fake_hub_download
    module._get_model_path = lambda repo_id, filename: module.hf_hub_download(
        repo_id=repo_id, filename=filename, local_files_only=True
    )

    restore = _patch_meikiocr_model_loader(module, tmp_path)
    try:
        result = module._get_model_path("rtr46/meiki.text.detect.v0", filename)
    finally:
        restore()

    assert result == str(cached_model)
    assert calls[0]["cache_dir"] == str(shared_cache)
    assert calls[0]["local_files_only"] is True


def test_meikiocr_accepts_hub_cache_directory_directly(tmp_path):
    (tmp_path / "models--rtr46--meiki.text.detect.v0").mkdir()
    assert _meikiocr_hub_cache_dir(tmp_path) == tmp_path


def test_meikiocr_rejects_incomplete_flat_model_directory(tmp_path):
    (tmp_path / "meiki.text.detect.v0.1.960x544.onnx").write_bytes(b"partial")
    module = ModuleType("meikiocr.ocr")
    module.hf_hub_download = lambda *args, **kwargs: "should-not-download"
    module._get_model_path = lambda repo_id, filename: "unexpected"

    with pytest.raises(FileNotFoundError, match="incomplete"):
        _patch_meikiocr_model_loader(module, tmp_path)
