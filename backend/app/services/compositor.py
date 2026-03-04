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


def add_text_overlay(
    image: Image.Image,
    text: str,
    position: str = "bottom",
    font_size: int = 48,
    text_color: tuple = (255, 255, 255),
    bg_color: tuple = (0, 0, 0, 140),
) -> Image.Image:
    """Add promotional text overlay to image."""
    if not text or not text.strip():
        return image

    img = image.copy().convert("RGBA")
    draw = ImageDraw.Draw(img)
    w, h = img.size

    # Try to load a Chinese-capable font
    font = None
    font_paths = [
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                font = ImageFont.truetype(fp, font_size)
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    # Measure text
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # Position
    padding = 16
    if position == "bottom":
        tx = (w - tw) // 2
        ty = h - th - padding * 3
    elif position == "top":
        tx = (w - tw) // 2
        ty = padding * 2
    else:
        tx = (w - tw) // 2
        ty = h - th - padding * 3

    # Draw semi-transparent background pill
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    margin = padding
    overlay_draw.rounded_rectangle(
        [tx - margin, ty - margin // 2, tx + tw + margin, ty + th + margin // 2],
        radius=12,
        fill=bg_color,
    )
    img = Image.alpha_composite(img, overlay)

    # Draw text
    draw2 = ImageDraw.Draw(img)
    draw2.text((tx, ty), text, font=font, fill=text_color)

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
