import json
import logging
import asyncio
import dashscope
from dashscope import ImageSynthesis, Generation, MultiModalConversation
from typing import Optional
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("qwen_provider")

settings = get_settings()
dashscope.api_key = settings.QWEN_API_KEY


class QwenProvider(AIProvider):
    """Implementation using Alibaba Cloud DashScope (Qwen + Wanx)."""

    async def understand_product(self, image_urls: list[str], selling_points: str) -> dict:
        """Use Qwen-VL to analyze product and generate scheme descriptions."""
        logger.warning(f"[QWEN-VL] understand_product called with {len(image_urls)} images: {image_urls}")

        messages = [
            {
                "role": "system",
                "content": [{"text": "你是一个电商视觉设计专家。仔细观察商品图片的每一个细节（形状、颜色、材质、纹理、品牌标志等），分析商品并输出JSON格式的分析结果。你的prompt必须精确描述商品的外观特征。"}],
            },
            {
                "role": "user",
                "content": [
                    *[{"image": url} for url in image_urls[:3]],
                    {
                        "text": f"""请仔细观察图片中的商品，分析它的外观细节（形状、颜色、材质、尺寸、品牌等），然后生成3套不同风格的电商主图方案。

商品卖点：{selling_points}

⚠️ 重要：每个scheme的prompt必须精确描述图中商品的真实外观！包括：
- 商品的具体类型和名称（如"白色运动鞋"而非"商品"）
- 商品的颜色、材质、形状
- 品牌标志或文字（如果可见）
- 商品的独特设计特征

请输出JSON格式（不要输出其他内容）：
{{
  "category": "商品具体品类（如：男士白色网面跑鞋）",
  "product_name": "商品名称或品牌（如果可见）",
  "appearance": "商品外观的详细描述，包括颜色、材质、形状、大小等",
  "style_analysis": "整体风格分析",
  "colors": ["主色调1", "主色调2"],
  "features": ["核心特征1", "核心特征2", "核心特征3"],
  "schemes": [
    {{
      "name": "方案名称（如：简约白底）",
      "style": "风格描述",
      "description": "方案详细描述",
      "prompt": "英文prompt，必须以商品的精确外观描述开头（如 'A pair of white mesh running shoes with blue accents and ASICS logo'），然后描述构图、背景、光影。300字以内。",
      "text_overlay": "图片上要显示的中文促销文案，10字以内"
    }}
  ]
}}

3套方案风格分别为：简约白底、场景化、轻奢感"""
                    },
                ],
            },
        ]

        try:
            # MultiModalConversation.call() is synchronous, run in thread
            response = await asyncio.to_thread(
                MultiModalConversation.call,
                model=settings.QWEN_VL_MODEL,
                messages=messages,
            )

            # Check if response is valid
            if response is None:
                logger.error("[QWEN-VL] API returned None response")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            # Check response status
            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-VL] API error: code={getattr(response, 'code', '?')}, "
                             f"message={getattr(response, 'message', '?')}, "
                             f"status_code={response.status_code}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            # Check output structure
            if not hasattr(response, 'output') or response.output is None:
                logger.error(f"[QWEN-VL] No output in response: {response}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            if not hasattr(response.output, 'choices') or not response.output.choices:
                logger.error(f"[QWEN-VL] No choices in output: {response.output}")
                logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - images won't match product")
                return self._fallback_analysis(selling_points)

            content = response.output.choices[0].message.content[0]["text"]
            logger.info(f"[QWEN-VL] Got response, length={len(content)}")

            # Extract JSON from response
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            result = json.loads(content.strip())
            logger.warning(f"[QWEN-VL] ✅ Product analysis SUCCESS: category={result.get('category')}, "
                          f"product_name={result.get('product_name', 'N/A')}, "
                          f"schemes={len(result.get('schemes', []))}")
            # Log first scheme prompt for debugging
            if result.get("schemes"):
                logger.info(f"[QWEN-VL] First scheme prompt: {result['schemes'][0].get('prompt', '')[:200]}")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"[QWEN-VL] JSON parse error: {e}, content={content[:500] if 'content' in dir() else '?'}")
            logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - VL model failed, generated images will be GENERIC")
            return self._fallback_analysis(selling_points)
        except Exception as e:
            logger.error(f"[QWEN-VL] understand error: {e}")
            logger.warning("[QWEN-VL] ⚠️ USING FALLBACK - VL model failed, generated images will be GENERIC")
            return self._fallback_analysis(selling_points)

    async def generate_image(self, prompt: str, ref_image_url: Optional[str] = None, size: str = "1024*1024") -> str:
        """Use Wanx to generate an image."""
        try:
            logger.info(f"[WANX] Generating image: prompt={prompt[:80]}..., size={size}, ref={ref_image_url is not None}")

            # ImageSynthesis.call(model, prompt, ...) - prompt is a positional/keyword arg
            # NOT nested inside an 'input' dict
            kwargs = {
                "n": 1,
                "size": size,
            }

            # ImageSynthesis.call() is synchronous, run in thread
            response = await asyncio.to_thread(
                ImageSynthesis.call,
                model=settings.WANX_MODEL,
                prompt=prompt,
                **kwargs,
            )

            if response is None:
                logger.error("[WANX] API returned None response")
                return ""

            if hasattr(response, 'status_code') and response.status_code == 200 and response.output:
                url = response.output.results[0].url
                logger.info(f"[WANX] Generated image: {url[:80]}...")
                return url
            else:
                code = getattr(response, 'code', '?')
                msg = getattr(response, 'message', '?')
                status = getattr(response, 'status_code', '?')
                logger.error(f"[WANX] Generation failed: status={status}, code={code}, message={msg}")
                return ""
        except Exception as e:
            logger.error(f"[WANX] Generation error: {e}")
            return ""

    async def generate_text(self, prompt: str) -> str:
        """Use Qwen-max to generate text content."""
        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个资深电商文案专家，擅长写吸引人的商品文案。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] API returned None response")
                return ""

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] API error: code={getattr(response, 'code', '?')}, "
                             f"message={getattr(response, 'message', '?')}")
                return ""

            return response.output.choices[0].message.content
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Generation error: {e}")
            return ""

    async def plan_detail_page(self, product_info: dict, selling_points: str) -> dict:
        """Use Qwen to plan detail page structure."""
        prompt = f"""基于以下商品信息，规划一个电商详情页结构：

商品品类：{product_info.get('category', '未知')}
风格分析：{product_info.get('style_analysis', '')}
商品卖点：{selling_points}
核心特征：{', '.join(product_info.get('features', []))}

请输出JSON格式（不要输出其他内容）：
{{
  "modules": [
    {{
      "type": "hero",
      "title": "首屏大图标题",
      "description": "首屏描述",
      "prompt": "用于AI生图的英文prompt",
      "text_content": "首屏文案"
    }},
    {{
      "type": "selling_point",
      "title": "卖点模块标题",
      "description": "卖点描述",
      "prompt": "用于AI生图的英文prompt",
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
      "description": "场景描述",
      "prompt": "用于AI生图的英文prompt",
      "text_content": "场景文案"
    }}
  ]
}}

请生成5-8个模块，包含1个首屏、2-3个卖点、1个参数、1-2个场景模块。"""

        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个电商详情页设计专家。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] Detail page planning returned None")
                return {"modules": []}

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] Detail page planning error: {getattr(response, 'code', '?')}")
                return {"modules": []}

            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Detail page planning error: {e}")
            return {"modules": []}

    async def generate_video_script(self, product_info: dict, images: list[str]) -> dict:
        """Generate video storyboard script."""
        prompt = f"""基于以下商品信息，生成一个15-30秒的商品短视频分镜脚本：

商品品类：{product_info.get('category', '未知')}
商品特征：{', '.join(product_info.get('features', []))}
可用素材数量：{len(images)}张图片

请输出JSON格式（不要输出其他内容）：
{{
  "total_duration": 20,
  "scenes": [
    {{
      "scene_id": 1,
      "image_index": 0,
      "effect": "zoom_in",
      "text": "画面上的文字",
      "voiceover": "配音文本",
      "duration": 3
    }}
  ]
}}

请生成5-8个分镜，动效可选：zoom_in, zoom_out, pan_left, pan_right, fade_in, fade_out"""

        try:
            response = await asyncio.to_thread(
                Generation.call,
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个短视频创意专家。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
                result_format="message",
            )

            if response is None:
                logger.error("[QWEN-TEXT] Video script generation returned None")
                return {"total_duration": 15, "scenes": []}

            if hasattr(response, 'status_code') and response.status_code != 200:
                logger.error(f"[QWEN-TEXT] Video script error: {getattr(response, 'code', '?')}")
                return {"total_duration": 15, "scenes": []}

            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            logger.error(f"[QWEN-TEXT] Video script generation error: {e}")
            return {"total_duration": 15, "scenes": []}

    def _fallback_analysis(self, selling_points: str) -> dict:
        """Fallback when VL model fails. Results will be generic."""
        logger.warning("[QWEN-VL] ⚠️ _fallback_analysis called - generated images will NOT match uploaded product!")
        return {
            "category": "通用商品",
            "product_name": "",
            "appearance": selling_points or "商品",
            "style_analysis": "现代简约风格",
            "colors": ["白色", "灰色"],
            "features": selling_points.split("，")[:3] if selling_points else ["品质优良"],
            "schemes": [
                {
                    "name": "简约白底",
                    "style": "简约",
                    "description": "白色背景，突出商品本身",
                    "prompt": f"Product photography on pure white background, clean minimal style, professional studio lighting, high resolution, e-commerce product photo, {selling_points}",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景化",
                    "style": "场景",
                    "description": "生活场景中的商品展示",
                    "prompt": f"Product in lifestyle setting, warm ambient lighting, cozy home environment, natural daylight, product placement photography, {selling_points}",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "轻奢感",
                    "style": "轻奢",
                    "description": "高端大气的轻奢风格",
                    "prompt": f"Luxury product photography, dark elegant marble background, golden accents, premium feel, high-end commercial photography, {selling_points}",
                    "text_overlay": "匠心品质",
                },
            ],
        }
