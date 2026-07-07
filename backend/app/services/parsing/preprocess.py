"""Image preprocessing to keep OCR memory-safe.

Phone photos / scans are often very high resolution (e.g. 4000×3000). Loading those into
Docling's layout + OCR models can exhaust memory on a modest laptop and hard-crash the process.
Downscaling to a sane maximum dimension first keeps text legible while slashing memory use.

Best-effort: if Pillow isn't available or the image can't be read, the original path is returned
unchanged (the parser then handles it as before).
"""

from __future__ import annotations

import tempfile
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}


def downscale_if_large(file_path: Path, filename: str, max_dim: int = 2200) -> Path:
    """Return a path to an image no larger than ``max_dim`` on its longest side.

    If downscaling happens, a NEW temp PNG is written and its path returned (caller must clean it
    up). Otherwise the original ``file_path`` is returned.
    """
    if Path(filename).suffix.lower() not in IMAGE_EXTS:
        return file_path
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover - Pillow ships with the parsing extra
        return file_path

    try:
        with Image.open(file_path) as img:
            img.load()
            w, h = img.size
            if max(w, h) <= max_dim:
                return file_path
            scale = max_dim / float(max(w, h))
            resized = img.convert("RGB").resize((max(1, int(w * scale)), max(1, int(h * scale))))
            fd, out = tempfile.mkstemp(suffix=".png")
            import os

            os.close(fd)
            out_path = Path(out)
            resized.save(out_path, format="PNG")
            return out_path
    except Exception:
        # Any decode/resize issue → let the parser try the original.
        return file_path
