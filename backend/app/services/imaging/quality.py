"""Non-diagnostic image-quality metrics.

Dimensions are parsed from file headers with zero dependencies (works in CI). If Pillow is
installed (the `imaging` extra), richer stats — brightness, contrast, a sharpness proxy, grayscale
detection — are added. None of this is diagnostic; it just characterizes the image technically.
"""

from __future__ import annotations

import io

from app.schemas.imaging import ImageQuality


def analyze_quality(data: bytes) -> ImageQuality:
    fmt, w, h = _header_dims(data)
    q = ImageQuality(
        format=fmt,
        width=w,
        height=h,
        megapixels=round(w * h / 1e6, 3) if (w and h) else None,
    )
    try:
        from PIL import Image, ImageFilter, ImageStat

        img = Image.open(io.BytesIO(data))
        img.load()
        q.width, q.height = img.size
        q.megapixels = round(img.size[0] * img.size[1] / 1e6, 3)
        q.mode = img.mode
        q.format = img.format or fmt
        gray = img.convert("L")
        st = ImageStat.Stat(gray)
        q.mean_brightness = round(st.mean[0], 1)
        q.contrast = round(st.stddev[0], 1)
        edges = gray.filter(ImageFilter.FIND_EDGES)
        q.sharpness = round(ImageStat.Stat(edges).stddev[0], 1)
        q.is_grayscale = _is_grayscale(img)
    except ImportError:
        q.notes.append(
            "Pillow not installed — header metrics only. Install the `imaging` extra for full "
            "brightness/contrast/sharpness metrics."
        )
    except Exception as exc:  # undecodable / truncated
        q.notes.append(f"could not decode image for detailed metrics: {exc}")
    return q


def _is_grayscale(img) -> bool:  # pragma: no cover - needs Pillow
    if img.mode in ("L", "1", "I", "F"):
        return True
    small = img.convert("RGB").resize((16, 16))
    return all(abs(r - g) <= 6 and abs(g - b) <= 6 for r, g, b in small.getdata())


def _header_dims(data: bytes) -> tuple[str | None, int | None, int | None]:
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return "PNG", int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:2] == b"\xff\xd8":
        return ("JPEG", *_jpeg_dims(data))
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return "GIF", int.from_bytes(data[6:8], "little"), int.from_bytes(data[8:10], "little")
    if data[:2] == b"BM" and len(data) >= 26:
        return "BMP", int.from_bytes(data[18:22], "little"), int.from_bytes(data[22:26], "little")
    return None, None, None


def _jpeg_dims(data: bytes) -> tuple[int | None, int | None]:
    i, n = 2, len(data)
    while i < n - 1:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        # Start-Of-Frame markers carry the dimensions (exclude DHT/DAC/RSTn).
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if i + 9 <= n:
                h = int.from_bytes(data[i + 5 : i + 7], "big")
                w = int.from_bytes(data[i + 7 : i + 9], "big")
                return w, h
            return None, None
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 4 > n:
            break
        i += 2 + int.from_bytes(data[i + 2 : i + 4], "big")
    return None, None
