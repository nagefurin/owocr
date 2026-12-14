import sys

import pytest
from types import ModuleType
from PIL import Image

from owocr.ocr import HayaiOCREngine


def make_fake_hayai(monkeypatch):
    fake = ModuleType('hayai_ocr')

    class FakeHayaiOcr:
        last_kwargs = None

        def __init__(self, **kwargs):
            FakeHayaiOcr.last_kwargs = kwargs
            self.kwargs = kwargs

        def __call__(self, image):
            return '上の行\\n\\n下の行'

    fake.HayaiOcr = FakeHayaiOcr
    monkeypatch.setitem(sys.modules, 'hayai_ocr', fake)
    return FakeHayaiOcr


def make_complete_hayai_onnx_export(directory):
    directory.mkdir(parents=True, exist_ok=True)
    required_files = ['hayai_onnx_config.json', 'pos_embedding.npy', 'tokenizer.json']
    for precision in ('fp32', 'fp16', 'int8', 'int4'):
        suffix = '' if precision == 'fp32' else f'_{precision}'
        required_files.extend((
            f'hayai_prefill{suffix}.onnx',
            f'hayai_decode{suffix}.onnx',
        ))
    for filename in required_files:
        (directory / filename).write_bytes(b'test')


def test_hayai_engine_multiline(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'backend': 'torch', 'compile': False, 'force_cpu': True})
    ok, result = engine(Image.new('RGB', (64, 64), 'white'))

    assert ok is True
    assert result == ['上の行', '\\n', '下の行']
    assert FakeHayaiOcr.last_kwargs['pretrained_model_name_or_path'] == 'JustANormalTinkerer/hayai-ocr-v2.7-supernova'
    assert 'use_v2' not in FakeHayaiOcr.last_kwargs
    assert FakeHayaiOcr.last_kwargs['force_cpu'] is True


def test_hayai_engine_uses_v25_path(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    HayaiOCREngine(config={'use_v25': True, 'hayainova_path': 'local/v25', 'compile': False})

    assert FakeHayaiOcr.last_kwargs['pretrained_model_name_or_path'] == 'local/v25'
    assert FakeHayaiOcr.last_kwargs['use_v25'] is True


def test_hayai_engine_uses_v2_path(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    HayaiOCREngine(config={'use_v2': True, 'hayaiv2_path': 'local/v2', 'compile': False})

    assert FakeHayaiOcr.last_kwargs['pretrained_model_name_or_path'] == 'local/v2'
    assert FakeHayaiOcr.last_kwargs['use_v2'] is True


def test_hayai_engine_uses_v1_path(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    HayaiOCREngine(config={'use_v1': True, 'hayaiv1_path': 'local/v1', 'compile': False})

    assert FakeHayaiOcr.last_kwargs['pretrained_model_name_or_path'] == 'local/v1'
    assert FakeHayaiOcr.last_kwargs['use_v1'] is True


def test_hayai_engine_rejects_both_legacy_model_switches(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'use_v1': True, 'use_v2': True})
    assert engine.available is False
    assert FakeHayaiOcr.last_kwargs is None


def test_hayai_engine_rejects_unknown_backend(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'backend': 'unknown'})
    assert engine.available is False
    assert FakeHayaiOcr.last_kwargs is None

def test_hayai_onnx_backend_uses_v27_export(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    exports = tmp_path / 'hayai_onnx'
    make_complete_hayai_onnx_export(exports)

    engine = HayaiOCREngine(config={
        'use_onnx': True,
        'onnx_precision': 'fp16',
        'onnx_model_path': str(exports),
        'onnx_threads': 4,
        'force_cpu': True,
        'compile': False,
    })

    assert engine.available is True
    assert FakeHayaiOcr.last_kwargs['backend'] == 'onnx'
    assert FakeHayaiOcr.last_kwargs['onnx_precision'] == 'fp16'
    assert FakeHayaiOcr.last_kwargs['onnx_model_path'] == str(exports)
    assert 'onnx_repo' not in FakeHayaiOcr.last_kwargs
    assert FakeHayaiOcr.last_kwargs['onnx_threads'] == 4
    assert FakeHayaiOcr.last_kwargs['force_cpu'] is True
    assert 'pretrained_model_name_or_path' not in FakeHayaiOcr.last_kwargs


@pytest.mark.parametrize('directory_exists', [False, True])
def test_hayai_onnx_backend_downloads_missing_export_into_configured_directory(
    monkeypatch, tmp_path, directory_exists
):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    exports = tmp_path / 'configured_onnx'
    if directory_exists:
        exports.mkdir()
    calls = {}

    fake_hub = ModuleType('huggingface_hub')

    def fake_snapshot_download(**kwargs):
        calls.update(kwargs)
        make_complete_hayai_onnx_export(exports)
        return str(exports)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    engine = HayaiOCREngine(config={
        'use_onnx': True,
        'onnx_precision': 'int4',
        'onnx_model_path': str(exports),
    })

    assert engine.available is True
    assert calls == {
        'repo_id': 'JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx',
        'local_dir': str(exports),
    }
    assert FakeHayaiOcr.last_kwargs['onnx_model_path'] == str(exports)
    assert FakeHayaiOcr.last_kwargs['onnx_precision'] == 'int4'


def test_hayai_onnx_backend_downloads_full_repository(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    snapshot = tmp_path / 'hayai-onnx-snapshot'
    snapshot.mkdir()
    calls = {}

    fake_hub = ModuleType('huggingface_hub')

    def fake_snapshot_download(**kwargs):
        calls.update(kwargs)
        return str(snapshot)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    engine = HayaiOCREngine(config={
        'use_onnx': True,
        'onnx_precision': 'int4',
        'onnx_model_path': 'JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx',
        'force_cpu': True,
    })

    assert engine.available is True
    assert calls == {'repo_id': 'JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx'}
    assert 'allow_patterns' not in calls
    assert FakeHayaiOcr.last_kwargs['onnx_model_path'] == str(snapshot)
    assert FakeHayaiOcr.last_kwargs['onnx_precision'] == 'int4'
    assert 'onnx_repo' not in FakeHayaiOcr.last_kwargs


def test_hayai_onnx_backend_defaults_to_int8_and_downloads_all_precisions(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    snapshot = tmp_path / 'default-hayai-onnx-snapshot'
    snapshot.mkdir()
    calls = {}

    fake_hub = ModuleType('huggingface_hub')

    def fake_snapshot_download(**kwargs):
        calls.update(kwargs)
        return str(snapshot)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    engine = HayaiOCREngine(config={'use_onnx': True})

    assert engine.available is True
    assert calls == {'repo_id': 'JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx'}
    assert 'allow_patterns' not in calls
    assert FakeHayaiOcr.last_kwargs['onnx_precision'] == 'int8'
    assert FakeHayaiOcr.last_kwargs['onnx_model_path'] == str(snapshot)
    assert 'onnx_repo' not in FakeHayaiOcr.last_kwargs


def test_hayai_use_onnx_switch_selects_onnx_for_supernova(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    snapshot = tmp_path / 'use-onnx-snapshot'
    snapshot.mkdir()
    calls = {}

    fake_hub = ModuleType('huggingface_hub')

    def fake_snapshot_download(**kwargs):
        calls.update(kwargs)
        return str(snapshot)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    engine = HayaiOCREngine(config={
        'backend': 'torch',
        'use_onnx': True,
        'force_cpu': True,
    })

    assert engine.available is True
    assert calls == {'repo_id': 'JustANormalTinkerer/hayai-ocr-v2.7-supernova-onnx'}
    assert FakeHayaiOcr.last_kwargs['backend'] == 'onnx'
    assert FakeHayaiOcr.last_kwargs['onnx_precision'] == 'int8'
    assert FakeHayaiOcr.last_kwargs['onnx_model_path'] == str(snapshot)
    assert 'pretrained_model_name_or_path' not in FakeHayaiOcr.last_kwargs


def test_hayai_use_onnx_switch_rejects_legacy_models(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'use_onnx': True, 'use_v25': True})

    assert engine.available is False
    assert FakeHayaiOcr.last_kwargs is None


def test_hayai_onnx_backend_rejects_legacy_model_switches(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'use_onnx': True, 'use_v25': True})

    assert engine.available is False
    assert FakeHayaiOcr.last_kwargs is None


def test_hayai_litert_quant_selects_local_variant(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    exports = tmp_path / 'litert_exports'
    exports.mkdir()

    HayaiOCREngine(config={
        'use_litert': True,
        'litert_quant': 'wi8',
        'litert_model_path': str(exports),
    })

    assert FakeHayaiOcr.last_kwargs['litert_quant'] == 'wi8_afp32'
    assert FakeHayaiOcr.last_kwargs['litert_model_path'] == str(exports / 'wi8_afp32')


def test_hayai_litert_switch_selects_v2_automatically(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    exports = tmp_path / 'litert_exports'
    exports.mkdir()

    engine = HayaiOCREngine(config={
        'use_litert': True,
        'hayaiv2_path': 'local/v2',
        'litert_model_path': str(exports),
    })

    assert engine.available is True
    assert FakeHayaiOcr.last_kwargs['backend'] == 'litert'
    assert FakeHayaiOcr.last_kwargs['pretrained_model_name_or_path'] == 'local/v2'
    assert FakeHayaiOcr.last_kwargs['use_v2'] is True


def test_hayai_legacy_backend_onnx_is_migrated(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    snapshot = tmp_path / 'legacy-onnx-snapshot'
    snapshot.mkdir()
    fake_hub = ModuleType('huggingface_hub')
    fake_hub.snapshot_download = lambda **kwargs: str(snapshot)
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    engine = HayaiOCREngine(config={'backend': 'onnx'})

    assert engine.available is True
    assert FakeHayaiOcr.last_kwargs['backend'] == 'onnx'


def test_hayai_legacy_backend_litert_is_migrated(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'backend': 'litert'})

    assert engine.available is True
    assert FakeHayaiOcr.last_kwargs['backend'] == 'litert'
    assert FakeHayaiOcr.last_kwargs['use_v2'] is True


def test_hayai_runtime_switches_cannot_both_be_enabled(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    engine = HayaiOCREngine(config={'use_onnx': True, 'use_litert': True})

    assert engine.available is False
    assert FakeHayaiOcr.last_kwargs is None


def test_hayai_litert_rejects_nova_and_v1(monkeypatch):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)

    nova_engine = HayaiOCREngine(config={'use_litert': True, 'use_v25': True})
    assert nova_engine.available is False

    v1_engine = HayaiOCREngine(config={'use_litert': True, 'use_v1': True})
    assert v1_engine.available is False
    assert FakeHayaiOcr.last_kwargs is None


def test_hayai_litert_float_selects_none_folder(monkeypatch, tmp_path):
    FakeHayaiOcr = make_fake_hayai(monkeypatch)
    exports = tmp_path / 'litert_exports'
    exports.mkdir()

    HayaiOCREngine(config={
        'use_litert': True,
        'litert_quant': 'float',
        'litert_model_path': str(exports),
    })

    assert FakeHayaiOcr.last_kwargs['litert_quant'] == 'none'
    assert FakeHayaiOcr.last_kwargs['litert_model_path'] == str(exports / 'none')
