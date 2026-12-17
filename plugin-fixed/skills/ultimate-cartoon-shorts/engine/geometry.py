"""Output frame size (V13.4). Pure Python, no Skia, so it is unit-tested offline.

V13.3 and earlier picked 1280x720 for RES=720 and 1920x1080 for everything else in landscape, so `--res 360`
silently rendered a full 1080p video into a folder named for 360p (the 'known bug' in the old SKILL.md), and an odd
portrait height such as RES=480 (853 px) would have made libx264/yuv420p fail. Every size is now derived from RES and
forced to even numbers. 720 and 1080 give exactly the sizes they always gave, so existing cached segments stay valid.
"""
from __future__ import annotations

MIN_RES, MAX_RES = 144, 2160


def _even(n: float) -> int:
    return max(2, int(round(n / 2.0)) * 2)


def output_size(res: int, fmt: str = "landscape") -> tuple[int, int]:
    """-> (width, height) in pixels. portrait: width = res, 9:16. landscape: height = res, 16:9."""
    res = int(res)
    if not MIN_RES <= res <= MAX_RES:
        raise ValueError(f"--res must be between {MIN_RES} and {MAX_RES} (got {res}); use 720 for a draft and 1080 for the final")
    fmt = str(fmt).strip().lower()
    if fmt == "portrait":
        return _even(res), _even(res * 16 / 9)
    if fmt == "landscape":
        return _even(res * 16 / 9), _even(res)
    raise ValueError("format must be 'landscape' or 'portrait'")


FIT_NAMES = ("fit", "portrait-fit", "portrait_fit", "portraitfit")


def is_fit(fmt) -> bool:
    """V13.5: 'portrait-fit' = render the normal 16:9 picture (nothing cropped) and place it whole inside a 9:16 frame."""
    return str(fmt).strip().lower() in FIT_NAMES


def fit_filter(landscape_h: int) -> tuple[str, int, int]:
    """-> (ffmpeg -filter_complex string, width, height) that puts a 16:9 video of height `landscape_h` whole inside a
    9:16 frame of width == landscape_h (1080x1920 for a 1080p render, 720x1280 for a 720p draft). The bars above and below
    show the same picture, enlarged, darkened and blurred (cheap: blurred at 1/16 size), so nothing is cropped from the scene."""
    w, h = output_size(landscape_h, "portrait"); sw, sh = max(2, w // 16), max(2, h // 16)
    f = (f"[0:v]split=2[a][b];"
         f"[a]scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh},boxblur=4:4,scale={w}:{h}:flags=bicubic,eq=brightness=-0.30:saturation=0.75[bg];"
         f"[b]scale={w}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]")
    return f, w, h
