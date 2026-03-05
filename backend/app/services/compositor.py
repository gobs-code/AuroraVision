"""
Image Compositor Service
- Remove background from product images (rembg)
- Generate AI backgrounds (Wanx)
- Composite product onto new background
- Add text overlays
"""
import os
import io
import logging
import asyncio
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from rembg import remove

logger = logging.getLogger("compositor")

# Register pillow-heif for AVIF/HEIF support if available
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    logger.info("[COMPOSITOR] pillow-heif registered for AVIF/HEIF support")
except ImportError:
    logger.warning("[COMPOSITOR] pillow-heif not installed, AVIF/HEIF may not be supported")


def _ensure_pil_compatible(image_path: str) -> bytes:
    """Read image file and convert to PNG bytes if PIL can't handle the format.
    Handles AVIF, HEIF, and other exotic formats by converting via ffmpeg.
    """
    # First try PIL directly
    try:
        img = Image.open(image_path)
        img.load()  # Force load to detect errors early
        with open(image_path, "rb") as f:
            return f.read()
    except Exception:
        pass

    # Fallback: convert to PNG using ffmpeg
    logger.info(f"[COMPOSITOR] Converting {image_path} to PNG via ffmpeg")
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", image_path, "-f", "image2", "-c:v", "png", "pipe:1"],
            capture_output=True, timeout=30,
        )
        if result.returncode == 0 and len(result.stdout) > 0:
            # Verify the converted data is valid
            Image.open(io.BytesIO(result.stdout)).load()
            logger.info(f"[COMPOSITOR] Converted to PNG, size={len(result.stdout)} bytes")
            return result.stdout
        else:
            logger.error(f"[COMPOSITOR] ffmpeg conversion failed: {result.stderr[:200]}")
    except Exception as e:
        logger.error(f"[COMPOSITOR] ffmpeg conversion error: {e}")

    # Last resort: read raw bytes and hope for the best
    with open(image_path, "rb") as f:
        return f.read()


async def remove_background(image_path: str) -> Image.Image:
    """Remove background from product image using rembg.
    Returns RGBA image with transparent background.
    Falls back to original image if rembg fails.
    """
    logger.info(f"[COMPOSITOR] Removing background from: {image_path}")
    try:
        input_data = await asyncio.to_thread(_ensure_pil_compatible, image_path)

        # rembg is CPU-bound, run in thread to not block event loop
        output_data = await asyncio.to_thread(remove, input_data)
        img = Image.open(io.BytesIO(output_data)).convert("RGBA")
        logger.info(f"[COMPOSITOR] Background removed, size={img.size}")
        return img
    except Exception as e:
        logger.error(f"[COMPOSITOR] rembg failed: {e}, using original image")
        # Fallback: return original image as RGBA
        try:
            input_data = await asyncio.to_thread(_ensure_pil_compatible, image_path)
            img = Image.open(io.BytesIO(input_data)).convert("RGBA")
            return img
        except Exception as e2:
            logger.error(f"[COMPOSITOR] Fallback also failed: {e2}")
            raise


def resize_product_to_fit(product: Image.Image, canvas_size: tuple[int, int],
                          padding_ratio: float = 0.12) -> Image.Image:
    """Resize product image to fit within canvas with padding.
    The product takes up ~70-80% of the canvas area.
    """
    cw, ch = canvas_size
    # Available area after padding
    max_w = int(cw * (1 - 2 * padding_ratio))
    max_h = int(ch * (1 - 2 * padding_ratio))

    pw, ph = product.size
    ratio = min(max_w / pw, max_h / ph)
    new_w = int(pw * ratio)
    new_h = int(ph * ratio)
    return product.resize((new_w, new_h), Image.LANCZOS)


def composite_product_on_background(
    product: Image.Image,
    background: Image.Image,
    position: str = "center",
) -> Image.Image:
    """Place product (with transparent bg) onto background."""
    bg = background.copy().convert("RGBA")
    bw, bh = bg.size
    pw, ph = product.size

    if position == "center":
        x = (bw - pw) // 2
        y = (bh - ph) // 2
    elif position == "center-bottom":
        x = (bw - pw) // 2
        y = bh - ph - int(bh * 0.08)
    elif position == "left":
        x = int(bw * 0.08)
        y = (bh - ph) // 2
    elif position == "right":
        x = bw - pw - int(bw * 0.08)
        y = (bh - ph) // 2
    else:
        x = (bw - pw) // 2
        y = (bh - ph) // 2

    # Add subtle shadow under product
    shadow = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_offset = 8
    shadow_draw.ellipse(
        [x + pw * 0.15, y + ph - 10 + shadow_offset,
         x + pw * 0.85, y + ph + 20 + shadow_offset],
        fill=(0, 0, 0, 40)
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=15))
    bg = Image.alpha_composite(bg, shadow)

    # Paste product
    bg.paste(product, (x, y), product)
    return bg.convert("RGB")


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    """Load the best available Chinese font."""
    if bold:
        bold_paths = [
            "/usr/share/fonts/custom/AlibabaPuHuiTi-Bold.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        ]
        for fp in bold_paths:
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, size)
                except Exception:
                    continue

    regular_paths = [
        "/usr/share/fonts/custom/AlibabaPuHuiTi-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for fp in regular_paths:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


# Style-specific text design presets (Tmall/JD inspired)
TEXT_STYLE_PRESETS = {
    "简约": {
        "text_color": (50, 50, 50),
        "shadow_color": (255, 255, 255, 120),
        "accent_color": (230, 57, 70),
        "bg_style": "pill_light",
        "position": "bottom-left",
    },
    "场景": {
        "text_color": (255, 255, 255),
        "shadow_color": (0, 0, 0, 160),
        "accent_color": (255, 183, 77),
        "bg_style": "gradient_dark",
        "position": "bottom-left",
    },
    "轻奢": {
        "text_color": (232, 203, 150),
        "shadow_color": (0, 0, 0, 180),
        "accent_color": (212, 175, 55),
        "bg_style": "luxury_badge",
        "position": "bottom-center",
    },
    "渐变": {
        "text_color": (255, 255, 255),
        "shadow_color": (80, 60, 120, 140),
        "accent_color": (162, 89, 255),
        "bg_style": "pill_vibrant",
        "position": "bottom-center",
    },
    "自然": {
        "text_color": (255, 255, 255),
        "shadow_color": (40, 60, 20, 160),
        "accent_color": (76, 175, 80),
        "bg_style": "gradient_dark",
        "position": "bottom-left",
    },
}


def add_text_overlay(
    image: Image.Image,
    text: str,
    style: str = "",
    position: str = "",
) -> Image.Image:
    """Add professional e-commerce promotional text overlay.

    Creates Tmall/JD-quality text overlays with:
    - Bold Chinese typography
    - Style-specific color schemes
    - Drop shadows and glow effects
    - Decorative accent elements
    - Professional badge/pill backgrounds
    """
    if not text or not text.strip():
        return image

    img = image.copy().convert("RGBA")
    w, h = img.size

    # Get style preset
    preset = TEXT_STYLE_PRESETS.get(style, TEXT_STYLE_PRESETS.get("简约"))
    text_color = preset["text_color"]
    shadow_color = preset["shadow_color"]
    accent_color = preset["accent_color"]
    bg_style = preset["bg_style"]
    pos = position or preset["position"]

    # Calculate font size relative to image (adaptive)
    base_font_size = max(int(w * 0.045), 28)
    font = _load_font(base_font_size, bold=True)

    # Measure text
    temp_draw = ImageDraw.Draw(img)
    bbox = temp_draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # Calculate position
    pad_x = int(w * 0.04)
    pad_y = int(h * 0.03)
    inner_pad_x = int(base_font_size * 0.7)
    inner_pad_y = int(base_font_size * 0.4)

    if pos == "bottom-left":
        tx = pad_x + inner_pad_x
        ty = h - th - pad_y - inner_pad_y
    elif pos == "bottom-center":
        tx = (w - tw) // 2
        ty = h - th - pad_y - inner_pad_y
    elif pos == "top-left":
        tx = pad_x + inner_pad_x
        ty = pad_y + inner_pad_y
    elif pos == "top-center":
        tx = (w - tw) // 2
        ty = pad_y + inner_pad_y
    else:
        tx = (w - tw) // 2
        ty = h - th - pad_y - inner_pad_y

    # ── Draw background style ──
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    badge_x1 = tx - inner_pad_x
    badge_y1 = ty - inner_pad_y
    badge_x2 = tx + tw + inner_pad_x
    badge_y2 = ty + th + inner_pad_y
    badge_radius = int(base_font_size * 0.3)

    if bg_style == "pill_light":
        # Frosted glass effect - light semi-transparent with blur
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y2],
            radius=badge_radius,
            fill=(255, 255, 255, 180),
        )
        # Accent line on left
        accent_line_w = max(4, int(base_font_size * 0.1))
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x1 + accent_line_w, badge_y2],
            radius=accent_line_w // 2,
            fill=(*accent_color, 240),
        )

    elif bg_style == "gradient_dark":
        # Dark gradient badge
        badge_h = badge_y2 - badge_y1
        for i in range(badge_h):
            alpha = int(160 + 40 * (i / badge_h))
            alpha = min(alpha, 200)
            overlay_draw.rounded_rectangle(
                [badge_x1, badge_y1 + i, badge_x2, badge_y1 + i + 1],
                radius=0,
                fill=(20, 20, 30, alpha),
            )
        # Re-draw rounded corners by masking
        mask = Image.new("L", img.size, 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y2],
            radius=badge_radius,
            fill=255,
        )
        overlay.putalpha(Image.composite(overlay.split()[3], Image.new("L", img.size, 0), mask))
        # Accent dot
        dot_r = max(5, int(base_font_size * 0.15))
        dot_x = badge_x1 + inner_pad_x // 2
        dot_y = (badge_y1 + badge_y2) // 2
        overlay_draw = ImageDraw.Draw(overlay)
        overlay_draw.ellipse(
            [dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r],
            fill=(*accent_color, 230),
        )

    elif bg_style == "luxury_badge":
        # Gold-bordered luxury badge
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y2],
            radius=badge_radius,
            fill=(15, 15, 20, 190),
        )
        # Gold border
        border_w = max(2, int(base_font_size * 0.06))
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y2],
            radius=badge_radius,
            outline=(*accent_color, 200),
            width=border_w,
        )
        # Inner glow line
        overlay_draw.rounded_rectangle(
            [badge_x1 + border_w + 1, badge_y1 + border_w + 1,
             badge_x2 - border_w - 1, badge_y2 - border_w - 1],
            radius=max(1, badge_radius - border_w),
            outline=(accent_color[0], accent_color[1], accent_color[2], 60),
            width=1,
        )

    elif bg_style == "pill_vibrant":
        # Vibrant gradient pill
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y2],
            radius=badge_radius,
            fill=(accent_color[0], accent_color[1], accent_color[2], 160),
        )
        # Lighter top edge for 3D effect
        overlay_draw.rounded_rectangle(
            [badge_x1, badge_y1, badge_x2, badge_y1 + (badge_y2 - badge_y1) // 3],
            radius=badge_radius,
            fill=(255, 255, 255, 30),
        )

    img = Image.alpha_composite(img, overlay)

    # ── Draw text with shadow ──
    text_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))

    # Shadow (offset + blur)
    shadow_offset = max(2, int(base_font_size * 0.04))
    shadow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    shadow_draw.text(
        (tx + shadow_offset, ty + shadow_offset),
        text, font=font,
        fill=shadow_color,
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=max(2, shadow_offset)))
    img = Image.alpha_composite(img, shadow_layer)

    # Main text
    text_draw = ImageDraw.Draw(text_layer)
    text_draw.text((tx, ty), text, font=font, fill=(*text_color, 255))
    img = Image.alpha_composite(img, text_layer)

    return img.convert("RGB")


def composite_with_product(
    product_rgba: Image.Image,
    background_image: Image.Image,
    text_overlay: str = "",
    target_size: tuple[int, int] = (1024, 1024),
    position: str = "center",
) -> Image.Image:
    """Composite a pre-processed product (already bg-removed) onto a background.
    This is the fast path that skips rembg since it was already done once.
    """
    # Resize background to target size
    bg = background_image.resize(target_size, Image.LANCZOS)

    # Resize product to fit
    product = resize_product_to_fit(product_rgba, target_size)

    # Composite
    result = composite_product_on_background(product, bg, position)

    # Text overlay
    if text_overlay:
        result = add_text_overlay(result, text_overlay)

    return result
