"use client";

import Link from "next/link";
import { Sparkles, ArrowRight, Palette, TrendingUp, Crown, Heart, Zap, Leaf, Video, Play, Film, Mic, ShoppingBag, PackageOpen } from "lucide-react";

/* ═══ Video Templates ═══ */
const VIDEO_TEMPLATES = [
  {
    id: "v1", name: "产品展示", description: "360° 全方位展示产品外观与细节，突出质感与工艺",
    scene: "product_video", gradient: "from-violet-500 to-indigo-600",
    tags: ["通用", "3C", "家居"],
  },
  {
    id: "v2", name: "场景化叙事", description: "将产品融入真实使用场景，讲述品牌故事",
    scene: "scene_video", gradient: "from-amber-500 to-orange-600",
    tags: ["食品", "家居", "服饰"],
  },
  {
    id: "v3", name: "促销快节奏", description: "高节奏剪辑 + 大字幕，适合大促直播引流",
    scene: "promo_video", gradient: "from-red-500 to-pink-600",
    tags: ["活动", "双十一", "直播"],
  },
  {
    id: "v4", name: "口播种草", description: "AI 数字人口播 + 产品特写，种草转化一条龙",
    scene: "talking_head", gradient: "from-cyan-500 to-teal-600",
    tags: ["美妆", "食品", "个护"],
  },
  {
    id: "v5", name: "开箱测评", description: "模拟开箱体验，从包装到产品逐步揭示",
    scene: "unbox_video", gradient: "from-emerald-500 to-green-600",
    tags: ["3C", "礼品", "潮玩"],
  },
];

/* ═══ Image Style Templates ═══ */
const IMAGE_TEMPLATES = [
  {
    id: 1, name: "简约白底", description: "干净利落的白色背景，突出商品本身质感",
    style: "简约白底", gradient: "from-gray-50 to-white", textColor: "text-gray-700",
    icon: Sparkles, iconBg: "from-gray-400 to-gray-600",
    tags: ["通用", "3C", "家居"],
    preview: "专业产品摄影风格，让商品成为焦点",
  },
  {
    id: 2, name: "场景化生活", description: "将商品融入温馨生活场景，营造沉浸式购买体验",
    style: "场景化", gradient: "from-amber-50 to-orange-50", textColor: "text-amber-700",
    icon: Leaf, iconBg: "from-amber-400 to-orange-500",
    tags: ["食品", "家居", "母婴"],
    preview: "真实生活场景，唤起情感共鸣",
  },
  {
    id: 3, name: "促销爆款", description: "醒目的红色促销设计风格，适合大促活动冲击力",
    style: "促销风", gradient: "from-red-50 to-pink-50", textColor: "text-red-600",
    icon: TrendingUp, iconBg: "from-red-500 to-pink-500",
    tags: ["活动", "双十一", "直播"],
    preview: "大促必备，销量飙升利器",
  },
  {
    id: 4, name: "轻奢质感", description: "高端暗色调设计，凸显品牌格调与品质感",
    style: "轻奢感", gradient: "from-gray-800 to-gray-900", textColor: "text-amber-300",
    icon: Crown, iconBg: "from-amber-400 to-yellow-500",
    tags: ["美妆", "珠宝", "礼品"],
    preview: "高端品质感，提升客单价",
  },
  {
    id: 5, name: "清新文艺", description: "柔和治愈系色调，温暖的视觉体验",
    style: "场景化", gradient: "from-pink-50 to-rose-50", textColor: "text-pink-600",
    icon: Heart, iconBg: "from-pink-400 to-rose-500",
    tags: ["服饰", "美妆", "饰品"],
    preview: "温柔配色，打动女性消费者",
  },
  {
    id: 6, name: "科技未来", description: "科技感蓝紫色调，适合智能电子产品",
    style: "简约白底", gradient: "from-gray-800 to-gray-900", textColor: "text-blue-300",
    icon: Zap, iconBg: "from-blue-500 to-cyan-600",
    tags: ["3C", "智能", "电子"],
    preview: "科技感满满，未来已来",
  },
];

export default function TemplatesPage() {
  return (
    <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12 md:py-16">
      {/* Hero section */}
      <div className="text-center mb-12 sm:mb-16 relative">
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-gray-100/30 rounded-full blur-3xl -z-10" />
        <div className="inline-flex items-center gap-2 text-sm font-semibold text-gray-700 bg-gray-100 px-4 py-1.5 rounded-full mb-4">
          <Palette className="w-4 h-4" />
          风格模板
        </div>
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold mt-2 mb-3">
          选择你的<span className="bg-gradient-to-r from-violet-600 to-cyan-600 bg-clip-text text-transparent">创作风格</span>
        </h1>
        <p className="text-sm sm:text-base text-gray-500 max-w-md mx-auto">
          一键应用专业模板，让 AI 为你生成高转化率的视频和电商视觉
        </p>
      </div>

      {/* ═══ Video Templates Section ═══ */}
      <div className="mb-12 sm:mb-16">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-violet-600 to-cyan-600 flex items-center justify-center">
            <Video className="w-4 h-4 text-white" />
          </div>
          <h2 className="text-lg sm:text-xl font-bold">视频风格模板</h2>
          <span className="px-2 py-0.5 rounded-full bg-violet-100 text-violet-700 text-xs font-semibold">热门</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-5">
          {VIDEO_TEMPLATES.map((tpl) => (
            <Link key={tpl.id} href={`/generate?scene=${tpl.scene}`}
              className="group relative rounded-2xl overflow-hidden border border-gray-100 hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
              {/* Gradient header */}
              <div className={`h-28 sm:h-32 bg-gradient-to-br ${tpl.gradient} flex items-center justify-center relative`}>
                <div className="absolute inset-0 bg-black/5 group-hover:bg-black/0 transition-colors" />
                <div className="w-14 h-14 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
                  <Play className="w-7 h-7 text-white ml-0.5" />
                </div>
              </div>
              {/* Info */}
              <div className="p-5 bg-white">
                <h3 className="text-base font-bold mb-1.5">{tpl.name}</h3>
                <p className="text-xs text-gray-500 mb-3 leading-relaxed">{tpl.description}</p>
                <div className="flex items-center justify-between">
                  <div className="flex gap-1.5">
                    {tpl.tags.map((t) => (
                      <span key={t} className="text-xs px-2 py-0.5 bg-gray-50 text-gray-400 rounded-md border border-gray-100">{t}</span>
                    ))}
                  </div>
                  <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-gray-700 group-hover:translate-x-0.5 transition-all" />
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* ═══ Image Templates Section ═══ */}
      <div>
        <div className="flex items-center gap-3 mb-6">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gray-600 to-gray-800 flex items-center justify-center">
            <Sparkles className="w-4 h-4 text-white" />
          </div>
          <h2 className="text-lg sm:text-xl font-bold text-gray-600">主图风格模板</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 sm:gap-6">
          {IMAGE_TEMPLATES.map((tpl) => {
            const Icon = tpl.icon;
            return (
              <Link key={tpl.id} href={`/generate?style=${encodeURIComponent(tpl.style)}`}
                className="group bg-white rounded-2xl border border-gray-100 overflow-hidden hover:shadow-xl hover:-translate-y-1.5 transition-all duration-300">
                <div className={`h-40 sm:h-44 bg-gradient-to-br ${tpl.gradient} flex flex-col items-center justify-center relative overflow-hidden`}>
                  <div className="absolute inset-0 opacity-5">
                    <div className="absolute top-4 left-4 w-32 h-32 border-2 border-current rounded-full" />
                    <div className="absolute bottom-4 right-4 w-24 h-24 border-2 border-current rounded-full" />
                  </div>
                  <div className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${tpl.iconBg} flex items-center justify-center shadow-lg mb-3 group-hover:scale-110 transition-transform duration-300`}>
                    <Icon className="w-7 h-7 text-white" />
                  </div>
                  <span className={`text-xs font-medium ${tpl.textColor} opacity-70`}>{tpl.preview}</span>
                </div>
                <div className="p-5">
                  <h3 className="text-base font-bold mb-1.5">{tpl.name}</h3>
                  <p className="text-xs text-gray-500 mb-3 leading-relaxed">{tpl.description}</p>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex gap-1.5 flex-wrap">
                      {tpl.tags.map((t) => (
                        <span key={t} className="text-xs px-2 py-0.5 bg-gray-50 text-gray-400 rounded-md border border-gray-100">{t}</span>
                      ))}
                    </div>
                    <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-gray-700 group-hover:translate-x-0.5 transition-all flex-shrink-0" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>

      {/* CTA */}
      <div className="text-center mt-12 sm:mt-16">
        <p className="text-sm text-gray-400 mb-4">不确定哪种风格？</p>
        <Link href="/generate" className="btn-primary text-sm px-8 py-3">
          <Video className="w-4 h-4 mr-2" />
          直接开始，AI 智能推荐
        </Link>
      </div>
    </div>
  );
}
