import json
import httpx
import dashscope
from dashscope import ImageSynthesis, Generation, MultiModalConversation
from typing import Optional
from app.services.ai_provider import AIProvider
from app.config import get_settings

import os

settings = get_settings()
dashscope.api_key = settings.QWEN_API_KEY
os.environ["DASHSCOPE_API_KEY"] = settings.QWEN_API_KEY


class QwenProvider(AIProvider):
    """Implementation using Alibaba Cloud DashScope (Qwen + Wanx)."""

    async def understand_product(self, image_urls: list[str], selling_points: str) -> dict:
        """Use Qwen-VL to analyze product and generate 5 scheme descriptions."""
        messages = [
            {
                "role": "system",
                "content": [{"text": "你是一个电商视觉设计专家。分析商品图片和卖点，输出JSON格式的分析结果。"}],
            },
            {
                "role": "user",
                "content": [
                    *[{"image": url} for url in image_urls[:3]],
                    {
                        "text": f"""请分析这个商品，并生成5套不同风格的电商主图方案。

商品卖点：{selling_points}

请输出JSON格式（不要输出其他内容）：
{{
  "category": "商品品类",
  "style_analysis": "整体风格分析",
  "colors": ["主色调1", "主色调2"],
  "features": ["核心特征1", "核心特征2", "核心特征3"],
  "schemes": [
    {{
      "name": "方案名称（如：简约白底）",
      "style": "风格描述",
      "description": "方案详细描述",
      "prompt": "用于AI生图的英文prompt，描述画面构图、风格、光影、背景等，200字以内",
      "text_overlay": "图片上要显示的中文促销文案，10字以内"
    }}
  ]
}}

5套方案风格分别为：简约白底、场景化、促销风、轻奢感、情感化"""
                    },
                ],
            },
        ]

        try:
            response = MultiModalConversation.call(
                model=settings.QWEN_VL_MODEL,
                messages=messages,
            )
            content = response.output.choices[0].message.content[0]["text"]
            # Extract JSON from response
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            print(f"Qwen-VL understand error: {e}")
            # Return a fallback analysis
            return self._fallback_analysis(selling_points)

    async def generate_image(self, prompt: str, ref_image_url: Optional[str] = None, size: str = "1024*1024") -> str:
        """Use Wanx to generate an image."""
        try:
            params = {
                "model": settings.WANX_MODEL,
                "input": {"prompt": prompt},
                "parameters": {"size": size, "n": 1},
            }
            if ref_image_url:
                params["input"]["ref_img"] = ref_image_url

            response = ImageSynthesis.call(**params)

            if response.status_code == 200 and response.output:
                return response.output.results[0].url
            else:
                print(f"Wanx generation failed: {response.code} - {response.message}")
                return ""
        except Exception as e:
            print(f"Wanx generation error: {e}")
            return ""

    async def generate_text(self, prompt: str) -> str:
        """Use Qwen-max to generate text content."""
        try:
            response = Generation.call(
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个资深电商文案专家，擅长写吸引人的商品文案。"},
                    {"role": "user", "content": prompt},
                ],
            )
            return response.output.choices[0].message.content
        except Exception as e:
            print(f"Qwen text generation error: {e}")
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
            response = Generation.call(
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个电商详情页设计专家。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
            )
            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            print(f"Detail page planning error: {e}")
            return {"modules": []}

    async def generate_video_script(self, product_info: dict, images: list[str], video_duration: int = 30) -> dict:
        """Generate video storyboard script."""
        if video_duration <= 15:
            scene_count = "3-5"
        elif video_duration >= 60:
            scene_count = "10-15"
        else:
            scene_count = "6-8"

        prompt = f"""基于以下商品信息，生成一个严格{video_duration}秒的商品短视频分镜脚本：

商品品类：{product_info.get('category', '未知')}
商品特征：{', '.join(product_info.get('features', []))}
可用素材数量：{len(images)}张图片

⚠️ 重要：所有分镜的 duration 之和必须精确等于 {video_duration} 秒！

请输出JSON格式（不要输出其他内容）：
{{
  "total_duration": {video_duration},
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

请生成{scene_count}个分镜，所有duration之和必须精确等于{video_duration}秒。动效可选：zoom_in, zoom_out, pan_left, pan_right, fade_in, fade_out"""

        try:
            response = Generation.call(
                model=settings.QWEN_TEXT_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个短视频创意专家。请严格输出JSON格式。"},
                    {"role": "user", "content": prompt},
                ],
            )
            content = response.output.choices[0].message.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            return json.loads(content.strip())
        except Exception as e:
            print(f"Video script generation error: {e}")
            return {"total_duration": video_duration, "scenes": []}

    def _fallback_analysis(self, selling_points: str) -> dict:
        """Fallback when VL model fails."""
        return {
            "category": "通用商品",
            "style_analysis": "现代简约风格",
            "colors": ["白色", "灰色"],
            "features": selling_points.split("，")[:3] if selling_points else ["品质优良"],
            "schemes": [
                {
                    "name": "简约白底",
                    "style": "简约",
                    "description": "白色背景，突出商品本身",
                    "prompt": f"Product photography on white background, clean minimal style, professional lighting, {selling_points}",
                    "text_overlay": "品质之选",
                },
                {
                    "name": "场景化",
                    "style": "场景",
                    "description": "生活场景中的商品展示",
                    "prompt": f"Product in lifestyle setting, warm ambient lighting, cozy environment, {selling_points}",
                    "text_overlay": "生活好物",
                },
                {
                    "name": "促销风",
                    "style": "促销",
                    "description": "鲜明的促销设计风格",
                    "prompt": f"E-commerce promotional style, bold colors red and yellow, eye-catching design, {selling_points}",
                    "text_overlay": "限时特惠",
                },
                {
                    "name": "轻奢感",
                    "style": "轻奢",
                    "description": "高端大气的轻奢风格",
                    "prompt": f"Luxury product photography, dark elegant background, golden accents, premium feel, {selling_points}",
                    "text_overlay": "匠心品质",
                },
                {
                    "name": "情感化",
                    "style": "情感",
                    "description": "温馨走心的情感风格",
                    "prompt": f"Emotional storytelling product photo, soft warm tones, heartfelt atmosphere, gift giving scene, {selling_points}",
                    "text_overlay": "用心之选",
                },
            ],
        }
