import json
import logging
import asyncio
import os
import base64
import httpx
import uuid
from typing import Optional
from google import genai
from google.genai import types
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("gemini_provider")

settings = get_settings()


class GeminiProvider(AIProvider):
    """Implementation using Google Gemini (text/vision) + Imagen 3 (image gen)."""

    def __init__(self):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.vision_model = settings.GEMINI_VISION_MODEL  # gemini-2.5-flash
        self.text_model = settings.GEMINI_TEXT_MODEL       # gemini-2.5-flash
        self.image_model = settings.GEMINI_IMAGE_MODEL     # imagen-3.0-generate-002

    def _load_image_bytes(self, url_or_path: str) -> Optional[tuple[bytes, str]]:
        """Load image bytes from file:// URL or /api/files/ path. Returns (bytes, mime_type)."""
        local_path = None
        if url_or_path.startswith("file://"):
            local_path = url_or_path[7:]
        elif url_or_path.startswith("/api/files/"):
            upload_dir = os.path.abspath(settings.UPLOAD_DIR)
            relative = url_or_path[len("/api/files/"):]
            local_path = os.path.join(upload_dir, relative)

        if local_path and os.path.exists(local_path):
            ext = os.path.splitext(local_path)[1].lower()
            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                        ".webp": "image/webp", ".gif": "image/gif", ".bmp": "image/bmp"}
            mime = mime_map.get(ext, "image/jpeg")
            with open(local_path, "rb") as f:
                return f.read(), mime
        return None

    async def understand_product(self, image_urls: list[str], selling_points: str) -> dict:
        """Use Gemini vision to analyze product."""
        logger.warning(f"[GEMINI-V] understand_product called with {len(image_urls)} images")

        # Build content parts with images
        parts = []
        for url in image_urls[:3]:
            img_data = self._load_image_bytes(url)
            if img_data:
                data_bytes, mime = img_data
                parts.append(types.Part.from_bytes(data=data_bytes, mime_type=mime))

        prompt_text = f"""分析图中商品，然后为它设计6套不同风格的电商主图背景方案。

商品卖点：{selling_points}

⚠️ 重要说明：
- 商品图片会自动抠图（去除背景），然后合成到AI生成的背景上
- 所以每个scheme的 bg_prompt 只需要描述【背景场景】，不要描述商品本身！
- 背景必须和商品品类匹配，保持真实电商质感

⚠️⚠️ 严格禁止以下元素出现在 bg_prompt 中：
- 禁止：天空、云彩、星空、宇宙、光粒子、光晕、彩虹、极光、闪电
- 禁止：科幻、魔幻、梦幻、超现实、赛博朋克、未来感
- 禁止：烟雾、雾气、光束、光线放射、体积光
- 禁止：任何 CG/3D渲染/游戏风格
- 所有背景必须是【真实可拍摄的实景】，像真正的商业摄影棚或实际场景

⚠️⚠️ 品类自适应规则（非常重要）：
- 服装/鞋帽/箱包 → 背景必须是：纯色影棚、木桌/大理石台面、衣架/展示架、简约室内空间。绝对禁止天空云彩等自然景观！
- 食品/饮料 → 背景可以是：餐桌、厨房台面、木质砧板、简约餐具摆放
- 数码/电子 → 背景可以是：极简办公桌、纯色磨砂台面、几何线条背景
- 美妆/护肤 → 背景可以是：大理石台面、花瓣点缀（少量）、丝绒布、玻璃质感台面
- 家居/家电 → 背景可以是：简约客厅一角、木质桌面、干净台面
- 通用 → 优先使用纯色/渐变影棚背景，绝不用户外自然景观

请输出JSON格式（不要输出其他内容，不要用```包裹）：
{{
  "category": "商品具体品类",
  "product_name": "商品名称或品牌（如果可见）",
  "appearance": "商品外观描述",
  "style_analysis": "整体风格分析",
  "colors": ["主色调1", "主色调2"],
  "features": ["核心特征1", "核心特征2", "核心特征3"],
  "schemes": [
    {{
      "name": "方案名称",
      "style": "风格描述",
      "description": "方案详细描述",
      "bg_prompt": "英文prompt，只描述背景场景，不要包含商品！必须是真实可拍摄的场景。例如 'Clean pure white studio background with soft gradient shadow, product placed on white surface, professional studio lighting from above, minimalist commercial photography'",
      "text_overlay": "图片上的中文促销文案，10字以内"
    }}
  ]
}}

6套方案的背景风格（必须保持真实商业摄影感，禁止任何幻想/科幻元素）：
1. 简约白底：纯白/浅灰渐变影棚背景，产品放在白色平面上，柔和阴影，专业摄影灯光
2. 场景化：与商品品类相关的【室内真实场景】（服装→简约衣柜旁/木桌上折叠，食品→餐桌上，数码→办公桌上）
3. 轻奢感：深色大理石台面/丝绒布/金属质感台面，暗调影棚灯光，高端静物摄影
4. 渐变色：与商品主色调搭配的纯色渐变影棚背景（像摄影棚打光），柔和过渡，简洁现代
5. 质感台面：木纹桌面/亚麻布/水泥台面等真实材质桌面，自然窗光，生活感但不浮夸
6. 色彩对比：与商品形成互补色或对比色的纯色背景（如暖色商品配冷色背景），视觉冲击力强，吸引眼球"""

        parts.append(types.Part.from_text(text=prompt_text))

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.vision_model,
                contents=[types.Content(role="user", parts=parts)],
                config=types.GenerateContentConfig(
                    system_instruction="你是一个资深电商商业摄影师。分析商品图片，为商品主图设计不同风格的背景方案。注意：商品会单独抠图合成到背景上，所以你只需要设计背景即可。所有背景必须是真实商业摄影风格，像淘宝天猫京东上的专业产品图，严禁任何科幻、魔幻、梦幻、CG渲染风格。",
                    temperature=0.7,
                ),
            )

            content = response.text.strip()
            # Clean markdown fences
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]

            result = json.loads(content.strip())
            logger.warning(f"[GEMINI-V] ✅ Product analysis SUCCESS: category={result.get('category')}, "
                          f"schemes={len(result.get('schemes', []))}")
            return result

        except json.JSONDecodeError as e:
            logger.error(f"[GEMINI-V] JSON parse error: {e}")
            return self._fallback_analysis(selling_points)
        except Exception as e:
            logger.error(f"[GEMINI-V] understand error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return self._fallback_analysis(selling_points)

    async def generate_image(self, prompt: str, ref_image_url: Optional[str] = None, size: str = "1024*1024") -> str:
        """Use Imagen 3 to generate an image with retry logic. Returns a URL to the generated image."""
        MAX_RETRIES = 3

        # Imagen 3 accepts aspect ratio, not pixel sizes
        w, h = size.split("*")
        w, h = int(w), int(h)
        if w == h:
            aspect_ratio = "1:1"
        elif w > h:
            aspect_ratio = "16:9"
        else:
            aspect_ratio = "9:16"

        for attempt in range(MAX_RETRIES):
            try:
                logger.info(f"[IMAGEN] Generating image (attempt {attempt+1}/{MAX_RETRIES}): prompt={prompt[:80]}..., size={size}")

                response = await asyncio.to_thread(
                    self.client.models.generate_images,
                    model=self.image_model,
                    prompt=prompt,
                    config=types.GenerateImagesConfig(
                        number_of_images=1,
                        aspect_ratio=aspect_ratio,
                        negative_prompt="fantasy, sci-fi, particles, sparkles, golden dust, light rays, fog, mist, smoke, dreamy, magical, ethereal, surreal, CG rendering, 3D graphics, neon, holographic, cosmic, sunset glow, lens flare, bokeh orbs, volumetric lighting",
                    ),
                )

                if response and response.generated_images:
                    # Save image to local file and return file URL
                    img_bytes = response.generated_images[0].image.image_bytes
                    save_dir = os.path.join("./generated", "_temp_images")
                    os.makedirs(save_dir, exist_ok=True)
                    filename = f"{uuid.uuid4()}.png"
                    filepath = os.path.join(save_dir, filename)
                    with open(filepath, "wb") as f:
                        f.write(img_bytes)

                    logger.info(f"[IMAGEN] Generated image saved: {filepath}")
                    return f"file://{os.path.abspath(filepath)}"
                else:
                    logger.warning(f"[IMAGEN] No images in response (attempt {attempt+1})")
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(2 * (attempt + 1))  # 2s, 4s backoff
                        continue
                    return ""

            except Exception as e:
                logger.error(f"[IMAGEN] Generation error (attempt {attempt+1}): {e}")
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(2 * (attempt + 1))
                    continue
                import traceback
                logger.error(traceback.format_exc())
                return ""

        return ""

    async def generate_background(self, base_image_url: str, ref_prompt: str, n: int = 1, **kwargs) -> list[str]:
        """Generate product with new background.
        Gemini doesn't have a dedicated background-generation API like Alibaba Cloud,
        so we use Gemini 2.0 Flash's native image editing capability.
        Falls back to manual composite approach if editing is not available.
        """
        try:
            logger.info(f"[GEMINI-BG] Generating background: prompt={ref_prompt[:80]}...")

            # Load the RGBA product image
            img_data = self._load_image_bytes(base_image_url)
            if not img_data:
                logger.error(f"[GEMINI-BG] Cannot load base image: {base_image_url}")
                return []

            data_bytes, mime = img_data

            # Use Gemini 2.0 Flash for image editing/generation
            parts = [
                types.Part.from_bytes(data=data_bytes, mime_type=mime),
                types.Part.from_text(
                    text=f"Place this product onto a new background scene. "
                         f"The background should be: {ref_prompt}. "
                         f"CRITICAL: Keep the product ABSOLUTELY IDENTICAL to the input — same shape, proportions, colors, materials, every detail. "
                         f"Do NOT modify the product in any way — not the heel height, not the fabric pattern, not the silhouette, nothing. "
                         f"Only change the background. Add natural contact shadows. "
                         f"The result must look like a real commercial product photo for Tmall/JD.com — clean, professional, realistic. "
                         f"NO fantasy effects, NO particles, NO fog, NO dramatic lighting, NO sci-fi elements."
                ),
            ]

            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-2.0-flash-exp",
                contents=[types.Content(role="user", parts=parts)],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                    temperature=0.8,
                ),
            )

            urls = []
            if response and response.candidates:
                for part in response.candidates[0].content.parts:
                    if hasattr(part, 'inline_data') and part.inline_data:
                        # Save generated image
                        save_dir = os.path.join("./generated", "_temp_images")
                        os.makedirs(save_dir, exist_ok=True)
                        filename = f"bg_{uuid.uuid4()}.png"
                        filepath = os.path.join(save_dir, filename)
                        with open(filepath, "wb") as f:
                            f.write(part.inline_data.data)
                        urls.append(f"file://{os.path.abspath(filepath)}")
                        logger.info(f"[GEMINI-BG] Generated background image: {filepath}")

            if urls:
                return urls[:n]

            logger.warning("[GEMINI-BG] No images generated, will fall back to composite")
            return []

        except Exception as e:
            logger.error(f"[GEMINI-BG] Background generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []

    async def generate_text(self, prompt: str) -> str:
        """Use Gemini to generate text content."""
        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.text_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="你是一个资深电商文案专家，擅长写吸引人的商品文案。",
                    temperature=0.7,
                ),
            )
            return response.text if response else ""
        except Exception as e:
            logger.error(f"[GEMINI-TEXT] Generation error: {e}")
            return ""

    async def plan_detail_page(self, product_info: dict, selling_points: str,
                               modules: list[str] = None, style: str = "modern") -> dict:
        """Use Gemini to plan detail page structure."""
        if modules is None:
            modules = ["hero", "selling_point", "params", "scene"]

        style_desc_map = {
            "modern": "现代简约风格，干净利落，留白多，大字标题，扁平设计",
            "creative": "创意排版风格，不拘一格的布局，大胆配色，视觉冲击力强",
            "premium": "高端大气风格，深色系或金色点缀，质感强，奢华氛围",
            "cute": "活泼可爱风格，圆角多，粉嫩色系，卡通元素，轻松愉快",
        }
        style_desc = style_desc_map.get(style, style_desc_map["modern"])

        module_instructions = []
        if "hero" in modules:
            module_instructions.append("- 1个首屏大图模块（type: hero）：震撼的首屏设计，突出品牌/产品核心卖点")
        if "selling_point" in modules:
            module_instructions.append("- 2-3个卖点模块（type: selling_point）：每个卖点配图文，详细阐述核心优势")
        if "params" in modules:
            module_instructions.append("- 1个参数规格模块（type: params）：列出产品关键参数")
        if "scene" in modules:
            module_instructions.append("- 1-2个使用场景模块（type: scene）：展示真实使用场景")

        modules_text = "\n".join(module_instructions)

        prompt = f"""基于以下商品信息，规划一个电商详情页结构：

商品品类：{product_info.get('category', '未知')}
风格分析：{product_info.get('style_analysis', '')}
商品卖点：{selling_points}
核心特征：{', '.join(product_info.get('features', []))}

设计风格要求：{style_desc}

需要包含以下模块：
{modules_text}

⚠️⚠️⚠️ 最重要的规则——每张图的构图必须完全不同！！！
详情页最大忌讳就是每张图看起来都一样。每个模块的 prompt 必须指定完全不同的：
1. 拍摄角度（正面/45度俯拍/侧面特写/低角度仰拍/俯视平铺/微距细节）
2. 景别（全景/中景/近景/特写/微距）
3. 产品在画面中的位置和大小（居中大图/左侧留白/右侧留白/角落/铺满）
4. 背景场景（纯色影棚/木桌生活场景/大理石台面/织物面料/使用场景/手持展示）
5. 灯光风格（柔光棚拍/侧光质感/逆光轮廓/自然窗光/暖光氛围）

每个 prompt 必须在开头明确写出拍摄角度和景别，例如：
- "Top-down flat lay overhead shot, ..."
- "Close-up 45-degree angle macro shot focusing on texture, ..."
- "Low angle hero shot looking up at the product, ..."
- "Side profile view with dramatic side lighting, ..."
- "Lifestyle scene with human hand reaching for the product, ..."
- "Wide establishing shot with product small in elegant environment, ..."

禁止出现的情况：
- 两张图的角度一样（比如都是正面居中）
- 两张图的景别一样（比如都是中景）
- 两张图的背景类型一样（比如都是白色背景）

请输出JSON格式（不要输出其他内容，不要用```包裹）：
{{
  "modules": [
    {{
      "type": "hero",
      "title": "首屏大图标题",
      "subtitle": "副标题（一句话卖点）",
      "description": "首屏描述",
      "prompt": "英文prompt，必须以拍摄角度+景别开头，风格要{style_desc}",
      "text_content": "首屏文案"
    }},
    {{
      "type": "selling_point",
      "title": "卖点模块标题",
      "subtitle": "副标题",
      "description": "卖点描述",
      "prompt": "英文prompt，必须以拍摄角度+景别开头，且与其他模块完全不同",
      "text_content": "卖点详细文案"
    }},
    {{
      "type": "params",
      "title": "参数规格",
      "params": [{{"name": "参数名", "value": "参数值"}}]
    }},
    {{
      "type": "scene",
      "title": "使用场景",
      "subtitle": "副标题",
      "description": "场景描述",
      "prompt": "英文prompt，必须以拍摄角度+景别开头，展示真实使用环境",
      "text_content": "场景文案"
    }}
  ]
}}

只生成用户选择的模块类型，总共5-8个模块。
重复提醒：每个模块的 prompt 必须有完全不同的拍摄角度、景别、构图和背景，绝对不能重复！"""

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.text_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="你是一个电商详情页设计专家。请严格输出JSON格式。",
                    temperature=0.7,
                ),
            )

            content = response.text.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[GEMINI-TEXT] Detail page planning error: {e}")
            return {"modules": []}

    async def generate_video_script(self, product_info: dict, images: list[str], video_duration: int = 30) -> dict:
        """Generate video storyboard script."""
        # 根据总时长计算分镜数量和每镜时长
        if video_duration <= 15:
            scene_count = "3-5"
            avg_duration = 3
        elif video_duration >= 60:
            scene_count = "10-15"
            avg_duration = 5
        else:
            scene_count = "6-8"
            avg_duration = 4

        prompt = f"""基于以下商品信息，生成一个严格{video_duration}秒的商品短视频分镜脚本：

商品品类：{product_info.get('category', '未知')}
商品特征：{', '.join(product_info.get('features', []))}
可用素材数量：{len(images)}张图片

⚠️ 重要：所有分镜的 duration 之和必须精确等于 {video_duration} 秒！

请输出JSON格式（不要输出其他内容，不要用```包裹）：
{{
  "total_duration": {video_duration},
  "scenes": [
    {{
      "scene_id": 1,
      "image_index": 0,
      "effect": "zoom_in",
      "text": "画面上的文字",
      "voiceover": "配音文本",
      "duration": {avg_duration}
    }}
  ]
}}

请生成{scene_count}个分镜，每个分镜的duration合理分配，所有duration之和必须精确等于{video_duration}秒。
动效可选：zoom_in, zoom_out, pan_left, pan_right, fade_in, fade_out"""

        try:
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.text_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction="你是一个短视频创意专家。请严格输出JSON格式。",
                    temperature=0.7,
                ),
            )

            content = response.text.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[GEMINI-TEXT] Video script generation error: {e}")
            return {"total_duration": video_duration, "scenes": []}

    def _fallback_analysis(self, selling_points: str) -> dict:
        """Fallback when vision model fails."""
        logger.warning("[GEMINI-V] ⚠️ Using fallback analysis")
        return {
            "category": "通用商品",
            "product_name": "",
            "appearance": selling_points or "商品",
            "style_analysis": "现代简约风格",
            "colors": ["白色", "灰色"],
            "features": selling_points.split("，")[:3] if selling_points else ["品质优良"],
            "schemes": [
                {
                    "name": "电商首图",
                    "style": "首图",
                    "description": "正面居中，干净背景，突出产品",
                    "bg_prompt": "Eye-level front-facing shot, product centered occupying 65 percent of frame, clean solid light gray to white gradient background, product placed on clean white surface, soft even studio lighting from above and both sides eliminating harsh shadows, product fully visible with every detail sharp, clean commercial e-commerce product photography, NO human NO model NO mannequin, product displayed as physical item, no text no characters no words no watermark no logo",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景展示",
                    "style": "场景",
                    "description": "45°俯拍，真实生活场景搭配道具",
                    "bg_prompt": "45-degree elevated angle, product placed as physical item on left side occupying 40 percent of frame, realistic everyday setting with warm wooden desk surface, coffee cup and notebook nearby, warm natural window light from left side, shallow depth of field blurring background slightly, product in sharp focus, realistic lifestyle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "细节展示",
                    "style": "细节",
                    "description": "近景展示材质工艺细节",
                    "bg_prompt": "Close-up three-quarter angle shot, product fully visible as physical item occupying 55 percent of frame, camera focused on key product detail area showing texture and craftsmanship, shallow depth of field f/2.8 with background softly blurred, neutral light background, clean bright studio lighting highlighting surface texture and material quality, professional product detail photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "多角度",
                    "style": "角度",
                    "description": "侧面/3/4角度展示产品全貌",
                    "bg_prompt": "Three-quarter side view shot, product fully visible as physical item occupying 60 percent of frame showing side design details not visible from front, clean pure white or very light gray background, even soft studio lighting from multiple directions, product on simple clean surface, standard e-commerce multi-angle product photography, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "全方位展示",
                },
                {
                    "name": "白底图",
                    "style": "白底",
                    "description": "纯白底，平台推荐抓取专用",
                    "bg_prompt": "Eye-level front-facing shot, product perfectly centered as physical item occupying 75 percent of frame, pure solid white background, absolutely no shadow no reflection no surface visible, flat even lighting from all sides eliminating all shadows completely, ultra-clean white background product photo required by Tmall and JD platform standards, NO human NO model NO mannequin, no text no characters no words no watermark no logo",
                    "text_overlay": "",
                },
                {
                    "name": "色彩对比",
                    "style": "对比",
                    "description": "对比色背景，视觉冲击力强",
                    "bg_prompt": "Eye-level shot, product centered as physical item occupying 60 percent of frame, bold contrasting solid color background complementary to product colors, clean studio setup, strong visual impact, modern commercial aesthetic, professional studio lighting with subtle gradient, no text no characters no words no watermark no logo",
                    "text_overlay": "不容错过",
                },
            ],
        }

    async def generate_product_video(self, image_path: str, prompt: str,
                                       save_path: str, video_duration: int = 30) -> str:
        """Use Google Veo to generate a product video from image + prompt.

        Uses native Gemini API with Veo model for image-to-video generation.
        Returns saved MP4 path or empty string.
        """
        import time

        if not settings.GEMINI_API_KEY:
            logger.warning("[VEO] No GEMINI_API_KEY configured, skipping")
            return ""

        try:
            # 加载并压缩图片
            local_path = image_path
            if local_path.startswith("file://"):
                local_path = local_path[7:]

            from PIL import Image as PILImage
            import io

            with PILImage.open(local_path) as img:
                if img.mode in ("RGBA", "P", "LA"):
                    img = img.convert("RGB")
                # 缩到最大 720p
                max_dim = 720
                if max(img.size) > max_dim:
                    ratio = max_dim / max(img.size)
                    new_size = (int(img.width * ratio), int(img.height * ratio))
                    img = img.resize(new_size, PILImage.LANCZOS)

                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=85)
                image_bytes = buf.getvalue()

            logger.info(f"[VEO] Image prepared: {len(image_bytes) // 1024}KB, prompt: {prompt[:80]}...")

            # 构建图片对象
            image_obj = types.Image(image_bytes=image_bytes, mime_type="image/jpeg")

            # 选择 Veo 模型（优先 veo-2.0，也支持 veo-3.1）
            veo_model = getattr(settings, 'VEO_MODEL', 'veo-2.0-generate-001')

            # 调用 Veo 视频生成 API
            logger.info(f"[VEO] Generating video with model={veo_model}...")
            operation = await asyncio.to_thread(
                self.client.models.generate_videos,
                model=veo_model,
                prompt=prompt,
                image=image_obj,
                config=types.GenerateVideosConfig(
                    aspect_ratio="9:16",  # 竖屏短视频
                    number_of_videos=1,
                ),
            )

            # 轮询等待生成完成（Veo 生成通常需要 60-180 秒）
            max_wait = 300  # 最多等 5 分钟
            poll_interval = 10
            elapsed = 0

            while not operation.done and elapsed < max_wait:
                logger.info(f"[VEO] Waiting... ({elapsed}s elapsed)")
                await asyncio.sleep(poll_interval)
                elapsed += poll_interval
                operation = await asyncio.to_thread(
                    self.client.operations.get,
                    operation,
                )

            if not operation.done:
                logger.error(f"[VEO] Timed out after {max_wait}s")
                return ""

            # 检查结果
            if not operation.result or not operation.result.generated_videos:
                logger.warning(f"[VEO] No video generated. Result: {operation.result}")
                return ""

            # 下载并保存视频
            generated_video = operation.result.generated_videos[0]
            logger.info(f"[VEO] Video generated, downloading...")

            await asyncio.to_thread(
                self.client.files.download,
                file=generated_video.video,
            )

            await asyncio.to_thread(
                generated_video.video.save,
                save_path,
            )

            if os.path.exists(save_path) and os.path.getsize(save_path) > 1024:
                logger.info(f"[VEO] Video saved: {save_path} ({os.path.getsize(save_path) // 1024}KB)")
                return save_path
            else:
                logger.warning("[VEO] Saved file is empty or too small")
                return ""

        except Exception as e:
            logger.error(f"[VEO] Video generation error: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return ""
