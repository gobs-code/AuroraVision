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


def _trim_transparent(product: Image.Image) -> Image.Image:
    """Crop away transparent padding around the actual product content."""
    if product.mode != "RGBA":
        return product
    alpha = product.split()[3]
    bbox = alpha.getbbox()
    if bbox:
        # Add a tiny margin (2%) to avoid clipping edges
        margin = max(4, int(min(product.size) * 0.02))
        x1 = max(0, bbox[0] - margin)
        y1 = max(0, bbox[1] - margin)
        x2 = min(product.width, bbox[2] + margin)
        y2 = min(product.height, bbox[3] + margin)
        cropped = product.crop((x1, y1, x2, y2))
        logger.info(f"[COMPOSITOR] Trimmed transparent padding: {product.size} → {cropped.size}")
        return cropped
    return product


def _clean_alpha_for_white_bg(product: Image.Image) -> Image.Image:
    """Clean up semi-transparent pixels for white background compositing.

    Removes shadow/reflection artifacts that rembg leaves behind:
    - Pixels with alpha < 30 → fully transparent (removes faint shadows)
    - Pixels with alpha > 200 → fully opaque (sharpens product edges)
    - In-between → sharpened to reduce ghosting
    """
    if product.mode != "RGBA":
        return product

    import numpy as np
    arr = np.array(product)
    alpha = arr[:, :, 3].copy()

    # Remove faint shadows/reflections (low alpha = ghost artifacts)
    alpha[alpha < 30] = 0
    # Sharpen edges (high alpha = solid product)
    alpha[alpha > 200] = 255

    arr[:, :, 3] = alpha
    result = Image.fromarray(arr, "RGBA")
    logger.info("[COMPOSITOR] Cleaned alpha channel for white bg composite")
    return result


def resize_product_to_fit(product: Image.Image, canvas_size: tuple[int, int],
                          padding_ratio: float = 0.06,
                          scale_factor: float = 1.0) -> Image.Image:
    """Resize product image to fit within canvas with padding.
    First trims transparent padding, then scales to fill ~85-90% of canvas.

    scale_factor: additional multiplier (0.5 = half size, 1.0 = default, 1.1 = 10% bigger)
    """
    # Step 1: Trim transparent padding so the actual product content fills the bbox
    product = _trim_transparent(product)

    cw, ch = canvas_size
    # Available area after padding
    max_w = int(cw * (1 - 2 * padding_ratio))
    max_h = int(ch * (1 - 2 * padding_ratio))

    pw, ph = product.size
    ratio = min(max_w / pw, max_h / ph) * scale_factor
    new_w = max(1, int(pw * ratio))
    new_h = max(1, int(ph * ratio))
    return product.resize((new_w, new_h), Image.LANCZOS)


def composite_product_on_background(
    product: Image.Image,
    background: Image.Image,
    position: str = "center",
    rotation: float = 0.0,
    no_shadow: bool = False,
) -> Image.Image:
    """Place product (with transparent bg) onto background.

    Supports positions: center, center-bottom, left, right,
    top-left, top-right, bottom-left, bottom-right, lower-center.
    Optional rotation in degrees (counter-clockwise).
    no_shadow: skip shadow for clean white-background composites.
    """
    bg = background.copy().convert("RGBA")
    bw, bh = bg.size

    # Apply rotation if needed
    prod = product
    if rotation and abs(rotation) > 0.5:
        prod = product.rotate(rotation, expand=True, resample=Image.BICUBIC)

    pw, ph = prod.size

    # Position mapping
    _positions = {
        "center":        lambda: ((bw - pw) // 2, (bh - ph) // 2),
        "center-bottom": lambda: ((bw - pw) // 2, bh - ph - int(bh * 0.06)),
        "lower-center":  lambda: ((bw - pw) // 2, int(bh * 0.55) - ph // 2),
        "left":          lambda: (int(bw * 0.06), (bh - ph) // 2),
        "right":         lambda: (bw - pw - int(bw * 0.06), (bh - ph) // 2),
        "top-left":      lambda: (int(bw * 0.08), int(bh * 0.08)),
        "top-right":     lambda: (bw - pw - int(bw * 0.08), int(bh * 0.08)),
        "bottom-left":   lambda: (int(bw * 0.08), bh - ph - int(bh * 0.08)),
        "bottom-right":  lambda: (bw - pw - int(bw * 0.08), bh - ph - int(bh * 0.08)),
    }
    x, y = _positions.get(position, _positions["center"])()

    # Add subtle shadow under product (skip for pure white bg)
    if not no_shadow:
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
    bg.paste(prod, (x, y), prod)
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


def _detect_region_brightness(image: Image.Image, region: tuple) -> float:
    """Detect average brightness of a region (0-255)."""
    x1, y1, x2, y2 = region
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(image.width, x2), min(image.height, y2)
    if x2 <= x1 or y2 <= y1:
        return 128.0
    crop = image.crop((x1, y1, x2, y2)).convert("L")
    import numpy as np
    return float(np.mean(np.array(crop)))


def add_text_overlay(
    image: Image.Image,
    text: str,
    style: str = "",
    position: str = "",
) -> Image.Image:
    """Add clean, premium text overlay — pure typography, NO background box.

    Design references: Apple product pages, Nike hero images, MUJI catalog.
    Rules from industry best practices:
    1. NO background rectangle/pill/badge/frosted glass — just raw text
    2. Bold, confident font size — text is a design element, not a label
    3. Pure white text (default) with multi-layer shadow for readability
    4. Bottom-left position, away from product center
    5. Letter-spacing via character-by-character rendering for premium feel
    """
    if not text or not text.strip():
        return image

    img = image.copy().convert("RGBA")
    w, h = img.size

    # ── Typography: bold, large, confident ──
    font_size = max(int(w * 0.06), 36)
    font = _load_font(font_size, bold=True)

    # Measure text
    temp_draw = ImageDraw.Draw(img)
    bbox = temp_draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    # ── Position: bottom-left, generous margin ──
    margin_x = int(w * 0.06)
    margin_y = int(h * 0.06)
    tx = margin_x
    ty = h - th - margin_y

    # ── Detect brightness to choose text color ──
    # Sample a wider region around text for better detection
    sample_region = (
        max(0, tx - 20),
        max(0, ty - 20),
        min(w, tx + tw + 20),
        min(h, ty + th + 20),
    )
    brightness = _detect_region_brightness(img, sample_region)

    # Default: white text (works on most product photos)
    # Only use dark text on very light backgrounds
    if brightness > 185:
        text_rgb = (20, 20, 25)
        shadow_rgb = (255, 255, 255)
        shadow_base_alpha = 60
    else:
        text_rgb = (255, 255, 255)
        shadow_rgb = (0, 0, 0)
        shadow_base_alpha = 150

    # ── Multi-layer shadow for readability without background box ──
    # Layer 1: Wide soft glow (ensures readability on any background)
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.text(
        (tx, ty), text, font=font,
        fill=(*shadow_rgb, shadow_base_alpha),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=int(font_size * 0.25)))
    img = Image.alpha_composite(img, glow)

    # Layer 2: Tighter shadow for depth
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    offset = max(2, int(font_size * 0.03))
    shadow_draw.text(
        (tx + offset, ty + offset), text, font=font,
        fill=(*shadow_rgb, min(255, shadow_base_alpha + 40)),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=int(font_size * 0.08)))
    img = Image.alpha_composite(img, shadow)

    # ── Main text: crisp, full opacity ──
    text_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_layer)
    text_draw.text((tx, ty), text, font=font, fill=(*text_rgb, 255))
    img = Image.alpha_composite(img, text_layer)

    return img.convert("RGB")


def compose_detail_banner(
    product_image: Image.Image,
    title: str,
    subtitle: str = "",
    text_content: str = "",
    module_type: str = "selling_point",
    banner_width: int = 1024,
) -> Image.Image:
    """Create a complete detail page banner with product image + integrated text.

    Produces a self-contained banner image where the product photo and text
    are artistically merged, like professional Tmall/JD detail pages.

    Layout varies by module_type:
    - hero: product image fills most space, text overlay on image
    - selling_point: image top (60%), text bottom (40%) with styled background
    - scene: similar to selling_point but with different text styling
    """
    # 确保输入图片是 RGB 模式（去除透明通道，避免棋盘格）
    if product_image.mode == "RGBA":
        bg = Image.new("RGB", product_image.size, (255, 255, 255))
        bg.paste(product_image, mask=product_image.split()[3])
        product_image = bg
    elif product_image.mode != "RGB":
        product_image = product_image.convert("RGB")

    if not title:
        return product_image

    # Resize product image to banner width
    img = product_image.copy()
    aspect = img.height / img.width
    img_h = int(banner_width * aspect)
    img = img.resize((banner_width, img_h), Image.LANCZOS)

    # Calculate text area height
    title_font_size = max(int(banner_width * 0.055), 32)
    subtitle_font_size = max(int(banner_width * 0.035), 20)
    body_font_size = max(int(banner_width * 0.028), 16)

    title_font = _load_font(title_font_size, bold=True)
    subtitle_font = _load_font(subtitle_font_size, bold=True)
    body_font = _load_font(body_font_size, bold=False)

    # Measure text heights
    temp_img = Image.new("RGB", (banner_width, 100))
    temp_draw = ImageDraw.Draw(temp_img)

    pad_x = int(banner_width * 0.06)
    text_area_w = banner_width - pad_x * 2

    # Calculate wrapped text lines for body
    body_lines = _wrap_text(text_content, body_font, text_area_w, temp_draw) if text_content else []

    # Text area height calculation
    line_spacing = int(body_font_size * 0.5)
    text_block_h = 0
    text_block_h += title_font_size + int(title_font_size * 0.3)  # title
    if subtitle:
        text_block_h += subtitle_font_size + int(subtitle_font_size * 0.4)  # subtitle
    text_block_h += int(title_font_size * 0.3)  # gap
    text_block_h += len(body_lines) * (body_font_size + line_spacing)  # body lines
    text_area_h = text_block_h + int(banner_width * 0.08)  # padding

    # Color schemes per module type
    COLOR_SCHEMES = {
        "hero": {
            "bg_color": (18, 18, 24),
            "title_color": (255, 255, 255),
            "subtitle_color": (200, 180, 130),
            "body_color": (180, 180, 190),
            "accent_color": (212, 175, 55),
            "divider": True,
        },
        "selling_point": {
            "bg_color": (252, 252, 254),
            "title_color": (30, 30, 40),
            "subtitle_color": (100, 100, 120),
            "body_color": (80, 80, 95),
            "accent_color": (66, 103, 178),
            "divider": True,
        },
        "scene": {
            "bg_color": (245, 243, 238),
            "title_color": (40, 40, 35),
            "subtitle_color": (120, 110, 90),
            "body_color": (90, 85, 70),
            "accent_color": (76, 145, 80),
            "divider": True,
        },
    }
    scheme = COLOR_SCHEMES.get(module_type, COLOR_SCHEMES["selling_point"])

    # Create final banner
    total_h = img_h + text_area_h
    banner = Image.new("RGB", (banner_width, total_h), scheme["bg_color"])

    # Paste product image at top
    banner.paste(img, (0, 0))

    # Draw text area
    draw = ImageDraw.Draw(banner)
    text_y = img_h + int(banner_width * 0.04)

    # Accent line / divider
    if scheme["divider"]:
        accent_w = int(banner_width * 0.08)
        accent_h = max(3, int(title_font_size * 0.08))
        draw.rectangle(
            [pad_x, text_y, pad_x + accent_w, text_y + accent_h],
            fill=scheme["accent_color"],
        )
        text_y += accent_h + int(title_font_size * 0.4)

    # Title
    draw.text((pad_x, text_y), title, font=title_font, fill=scheme["title_color"])
    text_y += title_font_size + int(title_font_size * 0.3)

    # Subtitle
    if subtitle:
        draw.text((pad_x, text_y), subtitle, font=subtitle_font, fill=scheme["subtitle_color"])
        text_y += subtitle_font_size + int(subtitle_font_size * 0.5)

    # Body text
    text_y += int(body_font_size * 0.3)
    for line in body_lines:
        draw.text((pad_x, text_y), line, font=body_font, fill=scheme["body_color"])
        text_y += body_font_size + line_spacing

    return banner


def _wrap_text(text: str, font, max_width: int, draw: ImageDraw.Draw) -> list[str]:
    """Wrap text to fit within max_width pixels."""
    if not text:
        return []

    lines = []
    for paragraph in text.split("\n"):
        if not paragraph.strip():
            lines.append("")
            continue

        current_line = ""
        for char in paragraph:
            test_line = current_line + char
            bbox = draw.textbbox((0, 0), test_line, font=font)
            if bbox[2] - bbox[0] > max_width and current_line:
                lines.append(current_line)
                current_line = char
            else:
                current_line = test_line
        if current_line:
            lines.append(current_line)

    return lines


def composite_with_product(
    product_rgba: Image.Image,
    background_image: Image.Image,
    text_overlay: str = "",
    target_size: tuple[int, int] = (1024, 1024),
    position: str = "center",
    scale_factor: float = 1.0,
    rotation: float = 0.0,
    no_shadow: bool = False,
) -> Image.Image:
    """Composite a pre-processed product (already bg-removed) onto a background.
    This is the fast path that skips rembg since it was already done once.

    scale_factor: product size multiplier (0.5 = half, 1.0 = default)
    rotation: rotation in degrees (counter-clockwise)
    no_shadow: skip shadow for clean white-background composites
    """
    # Resize background to target size
    bg = background_image.resize(target_size, Image.LANCZOS)

    # Resize product to fit (with optional scale adjustment)
    product = resize_product_to_fit(product_rgba, target_size, scale_factor=scale_factor)

    # Composite with position and optional rotation
    result = composite_product_on_background(product, bg, position, rotation=rotation, no_shadow=no_shadow)

    # Text overlay
    if text_overlay:
        result = add_text_overlay(result, text_overlay)

    return result
