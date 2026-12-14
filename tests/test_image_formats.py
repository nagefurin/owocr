import io

from PIL import Image

from owocr.ocr import SUPPORTED_IMAGE_EXTENSIONS, input_to_pil_image


def _round_trip_image_format(image_format):
    source = Image.new("RGB", (3, 2), (120, 45, 210))
    encoded = io.BytesIO()
    source.save(encoded, format=image_format, lossless=True if image_format == "JXL" else False)

    decoded, is_path = input_to_pil_image(encoded.getvalue())
    assert decoded is not None
    assert is_path is False
    decoded.load()
    assert decoded.size == source.size
    assert decoded.convert("RGB").getpixel((0, 0)) == (120, 45, 210)


def test_jpeg_xl_input():
    _round_trip_image_format("JXL")


def test_avif_input():
    _round_trip_image_format("AVIF")


def test_new_formats_are_scanned_from_directories():
    assert ".jxl" in SUPPORTED_IMAGE_EXTENSIONS
    assert ".avif" in SUPPORTED_IMAGE_EXTENSIONS
