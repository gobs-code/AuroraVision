"""
Video Renderer Service
Uses Pillow to generate per-frame images with Ken Burns effects and text overlays,
then FFmpeg to encode them into an MP4 video.
"""
import os
import logging
import asyncio
import subprocess
import uuid
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from typing import Optional

logger = logging.getLogger("video_renderer")

# Video settings
FPS = 24
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920  # 9:16 vertical video for short-video platforms


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    """Load a Chinese-capable font."""
    font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _load_and_fit_image(image_path: str) -> Image.Image:
    """Load an image and resize/crop to fill the video frame."""
    img = Image.open(image_path).convert("RGB")
    iw, ih = img.size
    target_ratio = VIDEO_WIDTH / VIDEO_HEIGHT
    img_ratio = iw / ih

    if img_ratio > target_ratio:
        # Image is wider, crop sides
        new_w = int(ih * target_ratio)
        left = (iw - new_w) // 2
        img = img.crop((left, 0, left + new_w, ih))
    else:
        # Image is taller, crop top/bottom
        new_h = int(iw / target_ratio)
        top = (ih - new_h) // 2
        img = img.crop((0, top, iw, top + new_h))

    # Scale up to 130% so we have room for Ken Burns effects
    scale = 1.3
    big_w = int(VIDEO_WIDTH * scale)
    big_h = int(VIDEO_HEIGHT * scale)
    img = img.resize((big_w, big_h), Image.LANCZOS)
    return img


def _apply_effect(img: Image.Image, effect: str, progress: float) -> Image.Image:
    """Apply a Ken Burns effect to a frame.

    Args:
        img: Source image (larger than video frame for zoom/pan room)
        effect: Effect type (zoom_in, zoom_out, pan_left, pan_right, fade_in, fade_out)
        progress: 0.0 to 1.0 through the scene
    """
    iw, ih = img.size
    vw, vh = VIDEO_WIDTH, VIDEO_HEIGHT

    if effect == "zoom_in":
        # Start zoomed out, end zoomed in
        scale = 1.0 - 0.2 * progress  # 1.0 → 0.8
        crop_w = int(vw / (iw * (1.0 / (iw * scale))) * iw * scale) if False else int(iw * scale)
        crop_h = int(ih * scale)
        left = (iw - crop_w) // 2
        top = (ih - crop_h) // 2
        frame = img.crop((left, top, left + crop_w, top + crop_h))

    elif effect == "zoom_out":
        scale = 0.8 + 0.2 * progress  # 0.8 → 1.0
        crop_w = int(iw * scale)
        crop_h = int(ih * scale)
        left = (iw - crop_w) // 2
        top = (ih - crop_h) // 2
        frame = img.crop((left, top, left + crop_w, top + crop_h))

    elif effect == "pan_left":
        max_pan = iw - vw
        if max_pan <= 0:
            max_pan = 1
        left = int(max_pan * (1 - progress))
        top = (ih - vh) // 2
        frame = img.crop((left, top, left + vw, top + vh))
        return frame.resize((vw, vh), Image.LANCZOS)

    elif effect == "pan_right":
        max_pan = iw - vw
        if max_pan <= 0:
            max_pan = 1
        left = int(max_pan * progress)
        top = (ih - vh) // 2
        frame = img.crop((left, top, left + vw, top + vh))
        return frame.resize((vw, vh), Image.LANCZOS)

    elif effect in ("fade_in", "fade_out"):
        # Just center crop, fade handled separately
        left = (iw - vw) // 2 if iw > vw else 0
        top = (ih - vh) // 2 if ih > vh else 0
        right = min(left + vw, iw)
        bottom = min(top + vh, ih)
        frame = img.crop((left, top, right, bottom))
    else:
        # Default: slight zoom in
        scale = 1.0 - 0.1 * progress
        crop_w = int(iw * scale)
        crop_h = int(ih * scale)
        left = (iw - crop_w) // 2
        top = (ih - crop_h) // 2
        frame = img.crop((left, top, left + crop_w, top + crop_h))

    return frame.resize((vw, vh), Image.LANCZOS)


def _add_text_to_frame(frame: Image.Image, text: str, voiceover: str = "") -> Image.Image:
    """Add text overlay and voiceover subtitle to a video frame."""
    if not text and not voiceover:
        return frame

    img = frame.copy().convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = img.size

    if text:
        font = _get_font(56)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (w - tw) // 2
        ty = int(h * 0.35)

        # Semi-transparent background
        pad = 20
        draw.rounded_rectangle(
            [tx - pad, ty - pad // 2, tx + tw + pad, ty + th + pad],
            radius=16, fill=(0, 0, 0, 160)
        )
        draw.text((tx, ty), text, font=font, fill=(255, 255, 255, 255))

    if voiceover:
        font_small = _get_font(32)
        # Wrap long text
        max_chars = 20
        lines = []
        for i in range(0, len(voiceover), max_chars):
            lines.append(voiceover[i:i + max_chars])
        vo_text = "\n".join(lines)

        bbox = draw.multiline_textbbox((0, 0), vo_text, font=font_small)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (w - tw) // 2
        ty = int(h * 0.78)

        pad = 16
        draw.rounded_rectangle(
            [tx - pad, ty - pad, tx + tw + pad, ty + th + pad],
            radius=12, fill=(0, 0, 0, 120)
        )
        draw.multiline_text((tx, ty), vo_text, font=font_small,
                            fill=(255, 255, 200, 240), align="center")

    result = Image.alpha_composite(img, overlay)
    return result.convert("RGB")


def _apply_fade(frame: Image.Image, effect: str, progress: float) -> Image.Image:
    """Apply fade in/out effect."""
    if effect == "fade_in" and progress < 0.3:
        alpha = progress / 0.3
        black = Image.new("RGB", frame.size, (0, 0, 0))
        return Image.blend(black, frame, alpha)
    elif effect == "fade_out" and progress > 0.7:
        alpha = (1.0 - progress) / 0.3
        black = Image.new("RGB", frame.size, (0, 0, 0))
        return Image.blend(black, frame, alpha)
    return frame


async def render_video(
    script: dict,
    image_paths: list[str],
    output_dir: str,
) -> str:
    """Render a video from script and images.

    Args:
        script: Video script with scenes
        image_paths: List of local image file paths
        output_dir: Directory to save the output video

    Returns:
        Filename of the rendered video (or empty string on failure)
    """
    os.makedirs(output_dir, exist_ok=True)
    scenes = script.get("scenes", [])

    if not scenes:
        logger.error("[VIDEO] No scenes in script")
        return ""

    if not image_paths:
        logger.error("[VIDEO] No images provided")
        return ""

    # Load all source images
    source_images = []
    for p in image_paths:
        if p and os.path.exists(p):
            try:
                source_images.append(_load_and_fit_image(p))
            except Exception as e:
                logger.warning(f"[VIDEO] Failed to load image {p}: {e}")

    if not source_images:
        logger.error("[VIDEO] No valid images loaded")
        return ""

    logger.info(f"[VIDEO] Rendering {len(scenes)} scenes with {len(source_images)} images")

    # Create temporary frame directory
    frames_dir = os.path.join(output_dir, "_frames")
    os.makedirs(frames_dir, exist_ok=True)

    frame_idx = 0

    # Generate frames for each scene (in a thread to not block event loop)
    def _generate_all_frames():
        nonlocal frame_idx
        for scene in scenes:
            duration = scene.get("duration", 3)
            effect = scene.get("effect", "zoom_in")
            text = scene.get("text", "")
            voiceover = scene.get("voiceover", "")
            img_index = scene.get("image_index", 0)

            # Pick source image (cycle if needed)
            src_img = source_images[img_index % len(source_images)]
            num_frames = int(duration * FPS)

            for f in range(num_frames):
                progress = f / max(num_frames - 1, 1)

                # Apply Ken Burns effect
                frame = _apply_effect(src_img, effect, progress)

                # Apply fade
                frame = _apply_fade(frame, effect, progress)

                # Add text overlay (only show during middle 80% of scene)
                if 0.1 < progress < 0.9:
                    frame = _add_text_to_frame(frame, text, voiceover)

                # Save frame
                frame_path = os.path.join(frames_dir, f"frame_{frame_idx:06d}.jpg")
                frame.save(frame_path, "JPEG", quality=85)
                frame_idx += 1

        return frame_idx

    total_frames = await asyncio.to_thread(_generate_all_frames)
    logger.info(f"[VIDEO] Generated {total_frames} frames")

    # Encode with FFmpeg
    video_filename = f"{uuid.uuid4()}.mp4"
    video_path = os.path.join(output_dir, video_filename)

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(frames_dir, "frame_%06d.jpg"),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        video_path,
    ]

    logger.info(f"[VIDEO] Encoding with FFmpeg: {' '.join(ffmpeg_cmd)}")

    try:
        result = await asyncio.to_thread(
            subprocess.run, ffmpeg_cmd,
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            logger.error(f"[VIDEO] FFmpeg failed: {result.stderr[:500]}")
            return ""
        logger.info(f"[VIDEO] Video encoded: {video_path}")
    except subprocess.TimeoutExpired:
        logger.error("[VIDEO] FFmpeg timed out")
        return ""
    except Exception as e:
        logger.error(f"[VIDEO] FFmpeg error: {e}")
        return ""

    # Clean up frames
    try:
        import shutil
        shutil.rmtree(frames_dir, ignore_errors=True)
    except Exception:
        pass

    return video_filename
