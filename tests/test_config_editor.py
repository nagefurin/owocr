from owocr.config_editor import _create_config_parser


def test_config_parser_preserves_percent_environment_variables(tmp_path):
    path = tmp_path / "owocr_config.ini"
    configured_path = '"%USERPROFILE%\\\\Pictures\\\\OCR"'

    config = _create_config_parser()
    config["hayaiocr"] = {"onnx_model_path": configured_path}
    with path.open("w", encoding="utf-8") as stream:
        config.write(stream)

    loaded = _create_config_parser()
    loaded.read(path, encoding="utf-8")

    assert loaded["hayaiocr"]["onnx_model_path"] == configured_path
