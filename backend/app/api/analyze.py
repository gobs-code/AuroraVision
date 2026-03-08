"""
快速图片分析接口 - 用于上传商品图片后自动生成卖点文案
使用 Gemini Flash 或 Qwen-VL 进行轻量级视觉分析
"""
import json
import logging
import asyncio
import os
import base64
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.auth import get_current_user
from app.models import User
from app.config import get_settings

logger = logging.getLogger("analyze")
router = APIRouter(prefix="/api", tags=["analyze"])
settings = get_settings()


class AnalyzeRequest(BaseModel):
    image_urls: list[str]  # 图片路径列表，如 ["/api/files/uid/xxx.jpg"]
    mode: Optional[str] = None  # 可选模式: "presenter_script" 返回讲解脚本分段


class AnalyzeResponse(BaseModel):
    selling_points: str   # 格式化的卖点文案
    category: str         # 商品品类
    product_name: str     # 商品名称
    script_segments: Optional[dict] = None  # 讲解脚本分段（仅 mode=presenter_script 时返回）


def _load_image_bytes(url_or_path: str) -> Optional[tuple[bytes, str]]:
    """从本地路径加载图片字节。"""
    local_path = None
    if url_or_path.startswith("file://"):
        local_path = url_or_path[7:]
    elif url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        local_path = os.path.join(upload_dir, relative)

    if local_path and os.path.exists(local_path):
        ext = os.path.splitext(local_path)[1].lower()
        mime_map = {
            ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".png": "image/png", ".webp": "image/webp",
        }
        mime = mime_map.get(ext, "image/jpeg")
        with open(local_path, "rb") as f:
            return f.read(), mime
    return None


ANALYZE_PROMPT = """你是电商文案专家。请快速分析图中商品，提取卖点信息。

请输出JSON格式（不要其他内容，不要用```包裹）：
{
  "category": "商品品类",
  "product_name": "商品名称",
  "material": "材质工艺描述（简洁，10字内）",
  "function": "核心功能（简洁，15字内）",
  "scene": "使用场景（简洁，10字内）",
  "audience": "目标人群（简洁，10字内）",
  "specs": "规格参数亮点（简洁，10字内）"
}

要求：
- 根据图片内容真实描述，不要编造
- 每项都要简洁有力，突出卖点
- 如果某项无法从图片判断，留空字符串""
- 直接输出JSON，不要任何多余文字"""


async def _analyze_with_gemini(image_urls: list[str]) -> dict:
    """使用 Gemini Flash 分析（快速）"""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    parts = []
    for url in image_urls[:3]:
        img_data = _load_image_bytes(url)
        if img_data:
            data_bytes, mime = img_data
            parts.append(types.Part.from_bytes(data=data_bytes, mime_type=mime))

    if not parts:
        raise HTTPException(status_code=400, detail="无法读取图片文件")

    parts.append(types.Part.from_text(text=ANALYZE_PROMPT))

    response = await asyncio.to_thread(
        client.models.generate_content,
        model=settings.GEMINI_VISION_MODEL,
        contents=[types.Content(role="user", parts=parts)],
        config=types.GenerateContentConfig(
            temperature=0.3,  # 低温度，更快更稳定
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


async def _analyze_with_qwen(image_urls: list[str]) -> dict:
    """使用 Qwen-VL 分析"""
    import dashscope
    from dashscope import MultiModalConversation

    dashscope.api_key = settings.QWEN_API_KEY

    msgs = [{
        "role": "user",
        "content": []
    }]
    for url in image_urls[:3]:
        # 读取本地图片转 base64 data URI，避免 file:// 触发 OSS 上传鉴权问题
        img_data = _load_image_bytes(url)
        if img_data:
            data_bytes, mime = img_data
            b64 = base64.b64encode(data_bytes).decode("utf-8")
            msgs[0]["content"].append({"image": f"data:{mime};base64,{b64}"})

    if not msgs[0]["content"]:
        raise HTTPException(status_code=400, detail="无法读取图片文件")

    msgs[0]["content"].append({"text": ANALYZE_PROMPT})

    response = await asyncio.to_thread(
        MultiModalConversation.call,
        model=settings.QWEN_VL_MODEL,
        messages=msgs,
    )

    content = response.output.choices[0].message.content[0]["text"].strip()
    if content.startswith("```json"):
        content = content[7:]
    if content.startswith("```"):
        content = content[3:]
    if content.endswith("```"):
        content = content[:-3]

    return json.loads(content.strip())


def _generate_script_segments(data: dict) -> dict:
    """将分析结果转化为讲解脚本分段"""
    product_name = data.get("product_name", "这款产品")
    material = data.get("material", "")
    function_ = data.get("function", "")
    scene = data.get("scene", "")
    audience = data.get("audience", "")
    specs = data.get("specs", "")

    segments = {}

    # 开场白
    segments["opening"] = f"嗨，大家好！今天给大家推荐一款超实用的{product_name}"

    # 产品介绍
    intro_parts = []
    if material:
        intro_parts.append(f"它采用了{material}")
    if specs:
        intro_parts.append(f"规格方面{specs}")
    segments["intro"] = "，".join(intro_parts) if intro_parts else f"这是一款非常不错的{product_name}"

    # 卖点讲解
    highlights = []
    if function_:
        highlights.append(f"1. 核心亮点：{function_}")
    if material:
        highlights.append(f"2. 材质优势：{material}")
    if scene:
        highlights.append(f"3. 适用场景：{scene}")
    segments["highlights"] = "\n".join(highlights) if highlights else ""

    # 结尾引导
    closing_parts = [f"这款{product_name}真的非常推荐"]
    if audience:
        closing_parts.append(f"特别适合{audience}")
    closing_parts.append("喜欢的朋友赶紧下单，今天还有优惠哦")
    segments["closing"] = "，".join(closing_parts)

    return segments


def _format_selling_points(data: dict) -> str:
    """将分析结果格式化为卖点文案字符串"""
    parts = []
    field_map = [
        ("material", "材质工艺"),
        ("function", "核心功能"),
        ("scene", "使用场景"),
        ("audience", "目标人群"),
        ("specs", "规格参数"),
    ]
    for key, label in field_map:
        val = data.get(key, "").strip()
        if val:
            parts.append(f"{label}：{val}")

    return "，".join(parts)


@router.post("/analyze-image", response_model=AnalyzeResponse)
async def analyze_image(
    req: AnalyzeRequest,
    user: User = Depends(get_current_user),
):
    """快速分析商品图片，自动生成卖点文案。"""
    if not req.image_urls:
        raise HTTPException(status_code=400, detail="请提供图片")

    logger.info(f"[ANALYZE] User {user.id} analyzing {len(req.image_urls)} images")

    try:
        provider = settings.AI_PROVIDER.lower()
        if provider == "gemini" and settings.GEMINI_API_KEY:
            data = await _analyze_with_gemini(req.image_urls)
        elif settings.QWEN_API_KEY:
            data = await _analyze_with_qwen(req.image_urls)
        elif settings.GEMINI_API_KEY:
            data = await _analyze_with_gemini(req.image_urls)
        else:
            raise HTTPException(status_code=500, detail="未配置AI服务")

        selling_points = _format_selling_points(data)

        # 如果是讲解脚本模式，额外生成分段脚本
        script_segments = None
        if req.mode == "presenter_script":
            script_segments = _generate_script_segments(data)

        return AnalyzeResponse(
            selling_points=selling_points,
            category=data.get("category", ""),
            product_name=data.get("product_name", ""),
            script_segments=script_segments,
        )

    except json.JSONDecodeError as e:
        logger.error(f"[ANALYZE] JSON parse error: {e}")
        raise HTTPException(status_code=500, detail="图片分析返回格式异常")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[ANALYZE] Error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"图片分析失败：{str(e)[:100]}")
