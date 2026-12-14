import sys
from pathlib import Path
from types import ModuleType

from PIL import Image

from owocr.ocr import CharSpotOCREngine


def install_fake_charspot(monkeypatch, tmp_path):
    calls = {'downloads': [], 'instances': []}
    fake_hub = ModuleType('huggingface_hub')

    def fake_snapshot_download(**kwargs):
        calls['downloads'].append(kwargs)
        model_dir = Path(
            kwargs.get('local_dir')
            or (tmp_path / 'huggingface-cache' / kwargs['repo_id'].replace('/', '--'))
        )
        model_dir.mkdir(parents=True, exist_ok=True)
        for filename in ('config.json', 'vocab.json', 'model.onnx'):
            (model_dir / filename).write_bytes(b'test')
        return str(model_dir)

    fake_hub.snapshot_download = fake_snapshot_download
    monkeypatch.setitem(sys.modules, 'huggingface_hub', fake_hub)

    def make_package(module_name, class_name):
        package = ModuleType(module_name)

        class FakeCharSpot:
            def __init__(self, **kwargs):
                self.kwargs = kwargs
                calls['instances'].append(self)

            def read(self, image):
                assert image.mode == 'RGB'
                return {
                    'text': '日本',
                    'chars': [
                        {'char': '日', 'box': [10, 5, 30, 25], 'score': 0.99},
                        {'char': '本', 'box': [35, 5, 55, 25], 'score': 0.98},
                    ],
                }

        setattr(package, class_name, FakeCharSpot)
        monkeypatch.setitem(sys.modules, module_name, package)

    make_package('manga_ocr_charspot_small', 'MangaOcrCharspotSmall')
    make_package('manga_ocr_charspot_nano', 'MangaOcrCharspotNano')
    return calls


def test_charspot_defaults_to_small_and_returns_character_boxes(monkeypatch, tmp_path):
    calls = install_fake_charspot(monkeypatch, tmp_path)
    model_root = tmp_path / 'models'

    engine = CharSpotOCREngine(config={
        'charspot_path': str(model_root),
        'threads': 4,
    })
    assert engine.available is True
    assert engine.model is None  # model download/loading is lazy

    success, result = engine(Image.new('RGB', (100, 50), 'white'))

    assert success is True
    assert calls['downloads'][0]['repo_id'] == 'muscgab/manga-ocr-charspot-small'
    assert calls['downloads'][0]['local_dir'] == str(model_root / 'small')
    assert calls['instances'][0].kwargs == {
        'model_dir': model_root / 'small',
        'backend': 'onnx',
        'threads': 4,
    }

    assert result.image_properties.width == 100
    assert result.image_properties.height == 50
    assert len(result.paragraphs) == 1
    line = result.paragraphs[0].lines[0]
    assert line.text == '日本'
    assert len(line.words) == 1
    assert [symbol.text for symbol in line.words[0].symbols] == ['日', '本']
    assert line.words[0].symbols[0].bounding_box.center_x == 0.2
    assert line.words[0].symbols[0].bounding_box.center_y == 0.3
    assert engine.capabilities.symbol_bounding_boxes is True


def test_charspot_can_select_nano_and_uses_default_huggingface_cache(monkeypatch, tmp_path):
    calls = install_fake_charspot(monkeypatch, tmp_path)

    engine = CharSpotOCREngine(config={'model': 'nano'})
    assert engine.available is True

    success, result = engine(Image.new('RGB', (100, 50), 'white'))

    assert success is True
    download = calls['downloads'][0]
    assert download['repo_id'] == 'muscgab/manga-ocr-charspot-nano'
    assert 'local_dir' not in download
    assert download['cache_dir'].endswith('charspot')
    assert calls['instances'][0].kwargs['backend'] == 'onnx'
    assert result.paragraphs[0].lines[0].text == '日本'


def test_charspot_rejects_unknown_model_variant():
    engine = CharSpotOCREngine(config={'model': 'ns3-98k'})
    assert engine.available is False
    assert not hasattr(engine, 'model')
