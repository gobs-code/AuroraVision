"""
风格提示词引擎 (Prompt Engine)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
将前端的 style / platform / category 映射为精确的生成提示词。
让同一产品在不同风格下呈现完全不同的视觉效果。
"""

import logging
from typing import Optional

logger = logging.getLogger("prompt_engine")


# ═══════════════════════════════════════════
# 风格档案 (Style Profiles)
# ═══════════════════════════════════════════

STYLE_PROFILES: dict[str, dict] = {
    "简约白底": {
        "bg_keywords": "pure white background, clean white studio, seamless white",
        "lighting": "bright even studio lighting, soft diffused light, no shadows",
        "mood": "clean, minimal, professional, product-focused",
        "color_palette": "white, light gray, neutral",
        "composition": "product centered, generous white space, 80% product fill",
        "forbidden": "colorful backgrounds, patterns, props, scenery",
    },
    "场景化": {
        "bg_keywords": "real-world lifestyle scene, natural environment, in-context",
        "lighting": "warm natural daylight, soft window light, golden hour",
        "mood": "lifestyle, relatable, aspirational, storytelling",
        "color_palette": "warm earth tones, natural colors, wood and greenery",
        "composition": "product in real setting, 60% product 40% environment, slight angle",
        "forbidden": "studio backdrop, plain backgrounds, isolated product",
    },
    "轻奢感": {
        "bg_keywords": "premium marble surface, dark luxury backdrop, silk fabric",
        "lighting": "dramatic side lighting, soft spotlight, rim light accent",
        "mood": "luxurious, elegant, sophisticated, premium",
        "color_palette": "black, gold, deep navy, champagne, dark marble",
        "composition": "product hero shot, dramatic angles, reflective surfaces",
        "forbidden": "cheap backgrounds, bright colors, casual settings",
    },
    "渐变色": {
        "bg_keywords": "smooth gradient background, soft color transition, modern gradient",
        "lighting": "even soft lighting, no harsh shadows, uniform illumination",
        "mood": "modern, trendy, digital-native, eye-catching",
        "color_palette": "pastel gradients, soft pink-to-blue, lavender-to-peach",
        "composition": "product floating on gradient, clean edges, centered",
        "forbidden": "real surfaces, textures, environmental elements",
    },
    "自然清新": {
        "bg_keywords": "fresh green plants, natural wood surface, soft linen fabric",
        "lighting": "bright airy daylight, soft morning light, dappled sunlight",
        "mood": "fresh, organic, healthy, nature-inspired",
        "color_palette": "sage green, cream, light wood, soft white, leaf green",
        "composition": "product with natural props, botanical accents, overhead or 45-degree",
        "forbidden": "artificial colors, dark moody lighting, urban settings",
    },
}

# 默认风格（无匹配时使用）
DEFAULT_STYLE = {
    "bg_keywords": "clean professional background, simple surface",
    "lighting": "soft even studio lighting",
    "mood": "commercial, professional",
    "color_palette": "neutral tones",
    "composition": "product centered, clean layout",
    "forbidden": "fantasy, particles, fog",
}


# ═══════════════════════════════════════════
# 平台规则 (Platform Rules)
# ═══════════════════════════════════════════

PLATFORM_RULES: dict[str, dict] = {
    "淘宝800×800": {
        "aspect": "1:1",
        "notes": "product must be large and prominent, white bg for first image",
        "style_bias": "clean, commercial",
    },
    "天猫800×800": {
        "aspect": "1:1",
        "notes": "premium feel, brand-focused, product hero shot",
        "style_bias": "premium, polished",
    },
    "京东800×800": {
        "aspect": "1:1",
        "notes": "clear product presentation, tech-focused feel",
        "style_bias": "clean, technological",
    },
    "拼多多750×1000": {
        "aspect": "3:4",
        "notes": "eye-catching, value-oriented, bright colors attract clicks",
        "style_bias": "vibrant, attention-grabbing",
    },
    "抖音800×800": {
        "aspect": "1:1",
        "notes": "trendy, youthful, social-media aesthetic",
        "style_bias": "trendy, lifestyle",
    },
    "小红书1242×1660": {
        "aspect": "3:4",
        "notes": "editorial lifestyle, aspirational, magazine-like quality",
        "style_bias": "editorial, lifestyle, aspirational",
    },
    "快手800×800": {
        "aspect": "1:1",
        "notes": "relatable, down-to-earth, authentic feel",
        "style_bias": "authentic, relatable",
    },
    "1688 750×1000": {
        "aspect": "3:4",
        "notes": "B2B wholesale, clear product specs, professional",
        "style_bias": "professional, informative",
    },
    "亚马逊1600×1600": {
        "aspect": "1:1",
        "notes": "Amazon requires pure white bg (RGB 255,255,255) for main image",
        "style_bias": "clean white, Amazon-compliant",
    },
}


# ═══════════════════════════════════════════
# 品类特化 (Category Specializations)
# ═══════════════════════════════════════════

CATEGORY_HINTS: dict[str, dict] = {
    "美妆": {
        "surface": "marble countertop, frosted glass, rose petals",
        "props": "mirror, cotton pads, flower petals, water droplets",
        "angle": "45-degree overhead, slight tilt",
        "texture_focus": "product texture, cream swirl, liquid shimmer",
    },
    "数码": {
        "surface": "dark desk, brushed metal, clean workspace",
        "props": "keyboard, mouse, coffee cup, cable management",
        "angle": "straight-on or slight perspective",
        "texture_focus": "screen display, surface finish, port details",
    },
    "食品": {
        "surface": "wooden cutting board, ceramic plate, rustic table",
        "props": "ingredients, utensils, fresh herbs, napkin",
        "angle": "top-down flat-lay or 45-degree",
        "texture_focus": "food texture, freshness, steam, moisture",
    },
    "服装": {
        "surface": "hanging display, flat-lay on fabric, mannequin",
        "props": "accessories, hangers, folded items",
        "angle": "full garment view, detail close-up",
        "texture_focus": "fabric texture, stitching, drape",
    },
    "家居": {
        "surface": "room setting, shelf display, table vignette",
        "props": "books, plants, candles, decor items",
        "angle": "room perspective, styled vignette",
        "texture_focus": "material quality, craft details",
    },
    "珠宝": {
        "surface": "velvet display, dark slate, reflective surface",
        "props": "jewelry box, silk ribbon",
        "angle": "macro close-up, dramatic lighting",
        "texture_focus": "sparkle, facets, metal luster, gemstone clarity",
    },
}


# ═══════════════════════════════════════════
# 场景变化模板 (Scheme Variation Templates)
# ═══════════════════════════════════════════

SCHEME_VARIATIONS = [
    {
        "name": "正面主图",
        "angle": "front-facing eye-level hero shot",
        "composition": "product centered, occupying 70-80% of frame",
        "lighting_extra": "key light from 45 degrees",
    },
    {
        "name": "场景展示",
        "angle": "45-degree overhead lifestyle perspective",
        "composition": "product on surface with contextual props",
        "lighting_extra": "warm ambient with natural fill",
    },
    {
        "name": "细节特写",
        "angle": "macro close-up at 30-degree angle",
        "composition": "extreme detail focus, shallow depth of field",
        "lighting_extra": "soft directional light highlighting texture",
    },
    {
        "name": "多角度",
        "angle": "three-quarter view from slight side angle",
        "composition": "product showing depth and dimension",
        "lighting_extra": "dual light setup, key and fill",
    },
    {
        "name": "色彩对比",
        "angle": "straight-on eye-level with bold background",
        "composition": "product against contrasting color backdrop",
        "lighting_extra": "even illumination, vibrant color rendition",
    },
]


class PromptEngine:
    """
    将前端设置（style, platform, category）转化为精确的图片/视频生成提示词。
    """

    def refine_prompt(
        self,
        raw_bg_prompt: str,
        style: str,
        platform: str = "",
        category: str = "",
        scheme_index: int = 0,
    ) -> str:
        """
        将 Qwen-VL 返回的原始 bg_prompt 按风格/平台/品类精修。

        Args:
            raw_bg_prompt: Qwen-VL 生成的背景描述
            style: 前端选择的风格 ("简约白底", "场景化", "轻奢感" 等)
            platform: 平台 ("淘宝800×800", "小红书1242×1660" 等)
            category: 产品品类 ("美妆", "数码", "食品" 等)
            scheme_index: 方案序号 (0-4)，用于变化构图

        Returns:
            精修后的 prompt
        """
        profile = STYLE_PROFILES.get(style, DEFAULT_STYLE)
        platform_rule = PLATFORM_RULES.get(platform, {})
        category_hint = CATEGORY_HINTS.get(category, {})
        variation = SCHEME_VARIATIONS[scheme_index % len(SCHEME_VARIATIONS)]

        # 构建精修后的 prompt
        parts = []

        # 1. 构图角度（来自变化模板）
        parts.append(f"CAMERA: {variation['angle']}")

        # 2. 背景环境（融合风格 + 原始 prompt + 品类）
        bg = profile["bg_keywords"]
        if category_hint.get("surface"):
            bg += f", {category_hint['surface']}"
        parts.append(f"BACKGROUND: {bg}")

        # 3. 保留原始 prompt 的精华（去掉重复元素）
        if raw_bg_prompt and len(raw_bg_prompt) > 20:
            # 提取原始 prompt 中的有用信息
            parts.append(f"SCENE: {raw_bg_prompt[:200]}")

        # 4. 光影（风格 + 变化 + 品类）
        lighting = profile["lighting"]
        if variation.get("lighting_extra"):
            lighting += f", {variation['lighting_extra']}"
        parts.append(f"LIGHTING: {lighting}")

        # 5. 构图
        comp = variation["composition"]
        if profile.get("composition"):
            comp += f", {profile['composition']}"
        parts.append(f"COMPOSITION: {comp}")

        # 6. 色调氛围
        parts.append(f"MOOD: {profile['mood']}")
        parts.append(f"COLORS: {profile['color_palette']}")

        # 7. 平台特殊要求
        if platform_rule.get("notes"):
            parts.append(f"PLATFORM: {platform_rule['notes']}")

        # 8. 质量要求
        parts.append(
            "QUALITY: realistic commercial product photography, "
            "8K resolution, sharp focus on product, professional retouching"
        )

        # 9. 禁止元素
        forbidden = profile.get("forbidden", "")
        parts.append(
            f"FORBIDDEN: {forbidden}, fantasy, particles, fog, glow, "
            "text, watermarks, logos, distorted product"
        )

        prompt = ". ".join(parts)
        logger.info(
            f"[PROMPT_ENGINE] style={style}, platform={platform}, "
            f"category={category}, scheme={scheme_index} → {len(prompt)} chars"
        )
        return prompt

    def get_style_for_white_bg(self, platform: str = "") -> str:
        """为白底图生成特殊的精修 prompt。"""
        base = (
            "Pure white background (RGB 255,255,255), product centered, "
            "professional studio lighting, soft even illumination, "
            "no shadows, no reflections, product occupying 80% of frame, "
            "clean edges, commercial product photography"
        )
        platform_rule = PLATFORM_RULES.get(platform, {})
        if "Amazon" in platform or "亚马逊" in platform:
            base += ", Amazon-compliant white background, infographic-ready"
        return base

    def get_quality_threshold(self, category: str = "", style: str = "") -> float:
        """根据品类和风格返回质量阈值。"""
        # 高端品类要求更高
        high_bar = {"美妆", "珠宝", "轻奢感"}
        if category in high_bar or style in high_bar:
            return 0.75
        return 0.65

    def build_video_system_prompt(
        self,
        product_info: dict,
        video_style: str,
        video_duration: int = 10,
    ) -> str:
        """
        构建视频提示词的系统指令。
        让 Qwen-Max 为特定产品生成定制化的视频 prompt。
        """
        category = product_info.get("category", "商品")
        product_name = product_info.get("product_name", "")
        appearance = product_info.get("appearance", "")
        selling_points = product_info.get("selling_points", "")

        style_instructions = {
            "product": (
                "Create a cinematic product showcase video prompt. "
                "Camera should: slowly orbit the product → zoom into key details → "
                "pull back for hero shot. Emphasize product material and craftsmanship."
            ),
            "presenter": (
                "Create a presenter-style video prompt. "
                "A real person demonstrates the product: picks it up → shows features → "
                "demonstrates usage. Natural hand movements, warm lighting."
            ),
            "oral_broadcast": (
                "Create a lifestyle voice-over video prompt. "
                "Product in real-world setting: morning routine / desk setup / kitchen. "
                "Slow camera movements, cozy atmosphere, natural lighting."
            ),
        }

        instruction = style_instructions.get(video_style, style_instructions["product"])

        return f"""You are an expert e-commerce video director.

Product: {category} — {product_name}
Appearance: {appearance}
Selling points: {selling_points}
Duration: {video_duration} seconds
Style: {video_style}

{instruction}

Generate a detailed image-to-video prompt (in English) for this specific product.
The prompt should describe:
1. Camera movement (orbit, zoom, pan, dolly)
2. Product interaction and feature highlights
3. Lighting atmosphere
4. The exact sequence of shots within {video_duration} seconds

Output ONLY the prompt text, no explanation.
Keep product exactly as shown — no modifications to shape, color, or branding.
Continuous smooth motion, NO static frames, NO jump cuts.
"""


# 单例
prompt_engine = PromptEngine()
