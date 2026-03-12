"""
AI 脚本生成 API
支持口播脚本生成、文案洗稿等功能
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.models import User
from app.auth import get_current_user
from app.ai import get_ai_provider

logger = logging.getLogger("script")
router = APIRouter(prefix="/api", tags=["script"])


class GenerateScriptRequest(BaseModel):
    product_info: str
    style: str = "selling"  # selling/storytelling/urgent/educational
    duration: int = 30
    language: str = "zh"
    image_urls: list[str] = []


class ScriptSegment(BaseModel):
    key: str
    label: str
    content: str


class GenerateScriptResponse(BaseModel):
    segments: list[ScriptSegment]
    full_text: str
    selling_points: str = ""


SCRIPT_STYLE_PROMPTS = {
    "selling": "直播带货风格：语气热情有感染力，开头用钩子吸引注意力，中间展示卖点，结尾催促下单",
    "storytelling": "故事叙述风格：用讲故事的方式介绍产品，注重场景代入感和情感共鸣",
    "urgent": "限时紧迫风格：营造紧迫感，强调限时优惠、库存有限，快速推动购买决策",
    "educational": "知识科普风格：专业权威地介绍产品原理和优势，建立信任感",
}


@router.post("/generate-script", response_model=GenerateScriptResponse)
async def generate_script(
    req: GenerateScriptRequest,
    user: User = Depends(get_current_user),
):
    """生成口播/带货脚本"""
    provider = get_ai_provider()

    style_hint = SCRIPT_STYLE_PROMPTS.get(req.style, SCRIPT_STYLE_PROMPTS["selling"])

    prompt = f"""你是一个专业的电商短视频文案策划师。请根据以下信息生成一段{req.duration}秒的口播脚本。

商品信息：{req.product_info}
风格要求：{style_hint}
语言：{"中文" if req.language == "zh" else req.language}

请严格按以下JSON格式输出，不要加任何其他内容：
{{
  "segments": [
    {{"key": "opening", "label": "开场白", "content": "开场钩子文案，3-5秒"}},
    {{"key": "intro", "label": "产品介绍", "content": "产品基本介绍，5-8秒"}},
    {{"key": "highlights", "label": "卖点讲解", "content": "核心卖点展开，10-15秒"}},
    {{"key": "demo", "label": "使用演示", "content": "使用场景描述，5-8秒"}},
    {{"key": "closing", "label": "结尾引导", "content": "促销信息+购买引导，3-5秒"}}
  ],
  "selling_points": "提取的核心卖点，用逗号分隔"
}}"""

    try:
        result = await provider.generate_text(prompt)

        import json
        # 尝试解析 JSON
        result_clean = result.strip()
        if result_clean.startswith("```"):
            result_clean = result_clean.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        data = json.loads(result_clean)
        segments = [
            ScriptSegment(key=s["key"], label=s["label"], content=s["content"])
            for s in data.get("segments", [])
        ]
        full_text = "\n".join(s.content for s in segments)
        selling_points = data.get("selling_points", "")

        return GenerateScriptResponse(
            segments=segments,
            full_text=full_text,
            selling_points=selling_points,
        )
    except Exception as e:
        logger.error(f"[SCRIPT] Generation failed: {e}")
        # Fallback: return basic structure
        return GenerateScriptResponse(
            segments=[
                ScriptSegment(key="opening", label="开场白", content=f"大家好，今天给大家推荐一款好物"),
                ScriptSegment(key="intro", label="产品介绍", content=req.product_info[:100]),
                ScriptSegment(key="highlights", label="卖点讲解", content="它的最大亮点是品质好、性价比高"),
                ScriptSegment(key="closing", label="结尾引导", content="喜欢的朋友赶紧下单，优惠有限"),
            ],
            full_text=req.product_info,
            selling_points=req.product_info[:200],
        )


class ParseLinkRequest(BaseModel):
    url: str


class ParseLinkResponse(BaseModel):
    title: str = ""
    images: list[str] = []
    description: str = ""
    price: str = ""
    video_url: str = ""


@router.post("/parse-link", response_model=ParseLinkResponse)
async def parse_link(
    req: ParseLinkRequest,
    user: User = Depends(get_current_user),
):
    """解析电商/视频链接，提取商品信息"""
    url = req.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="链接不能为空")

    # 简单的链接解析 - 后续可扩展为真实的爬虫
    try:
        import re
        # 提取平台信息
        platform = "unknown"
        if "taobao" in url or "tmall" in url:
            platform = "淘宝/天猫"
        elif "jd.com" in url:
            platform = "京东"
        elif "pinduoduo" in url or "yangkeduo" in url:
            platform = "拼多多"
        elif "douyin" in url or "tiktok" in url:
            platform = "抖音/TikTok"
        elif "xiaohongshu" in url or "xhslink" in url:
            platform = "小红书"

        return ParseLinkResponse(
            title=f"来自{platform}的商品",
            description=f"已识别到{platform}链接，请上传商品图片以获得更精准的生成效果",
        )
    except Exception as e:
        logger.error(f"[PARSE_LINK] Failed: {e}")
        raise HTTPException(status_code=400, detail="链接解析失败，请检查链接格式")
