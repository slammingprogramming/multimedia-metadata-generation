from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image

from mmmeta.extractors.base import ExtractorResult


def parse_image(path: Path) -> ExtractorResult:
    with Image.open(path) as image:
        exif = {str(key): str(value) for key, value in image.getexif().items()}
        pixels = image.resize((8, 8)).convert("L")
        perceptual = hashlib.sha256(pixels.tobytes()).hexdigest()
        colors = image.convert("RGB").resize((1, 1)).getpixel((0, 0))
        metadata = {
            "image": {
                "width": image.width,
                "height": image.height,
                "mode": image.mode,
                "format": image.format,
                "exif": exif,
                "dominant_color": {"r": colors[0], "g": colors[1], "b": colors[2]},
                "perceptual_hash": perceptual,
            }
        }
    return ExtractorResult(
        extractor_name="image_parser",
        path=path,
        metadata=metadata,
        search_text=f"{path.name} {metadata['image']['format']} {metadata['image']['mode']}",
    )

