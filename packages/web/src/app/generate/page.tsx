"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, ArrowRight, Zap, TrendingUp, ImageIcon, FileText } from "lucide-react";
import { cn } from "@auroravision/shared/utils";
import type { SceneType } from "@auroravision/shared/types";

/* ─── Sub-category tabs for main_image / detail_page ─── */
const SUB_TABS: Record<string, Array<{ key: string; label: string; icon: string }>> = {
  main_image: [
    { key: "beauty", label: "美妆护肤", icon: "💄" },
    { key: "digital", label: "数码3C", icon: "📱" },
    { key: "food", label: "食品饮料", icon: "🍜" },
    { key: "fashion", label: "服饰鞋包", icon: "👗" },
  ],
  detail_page: [
    { key: "minimal", label: "简约白底", icon: "⬜" },
    { key: "scene", label: "场景实拍", icon: "🏞️" },
    { key: "creative", label: "创意合成", icon: "🎨" },
    { key: "brand", label: "品牌故事", icon: "📖" },
  ],
};

/* ─── Cards per sub-category ─── */
type CardItem = {
  key: SceneType; icon: string; title: string; desc: string;
  tags: string[]; gradient: string; iconBg: string; accent: string; badge?: string;
};

const MAIN_IMAGE_CARDS: Record<string, CardItem[]> = {
  beauty: [
    { key: "main_image" as SceneType, icon: "💄", title: "美妆产品主图", desc: "精致光影·突出产品质感与色彩", tags: ["柔光效果", "色彩还原", "高级质感"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50", accent: "text-pink-600" },
    { key: "main_image" as SceneType, icon: "🌸", title: "护肤品氛围图", desc: "自然植物元素·清新护肤场景", tags: ["自然元素", "成分可视化", "清新感"], gradient: "from-green-500/10 via-emerald-400/5 to-teal-500/10", iconBg: "bg-green-50", accent: "text-green-600" },
    { key: "main_image" as SceneType, icon: "✨", title: "彩妆试色图", desc: "多色号展示·真实上妆效果", tags: ["色号对比", "上妆效果", "肤色适配"], gradient: "from-rose-500/10 via-pink-400/5 to-red-500/10", iconBg: "bg-rose-50", accent: "text-rose-600" },
    { key: "main_image" as SceneType, icon: "🎁", title: "礼盒套装图", desc: "精美包装展示·送礼场景营造", tags: ["套装展示", "礼盒包装", "节日氛围"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50", accent: "text-amber-600" },
  ],
  digital: [
    { key: "main_image" as SceneType, icon: "📱", title: "手机数码主图", desc: "科技感场景·突出产品性能卖点", tags: ["科技风", "参数可视化", "性能展示"], gradient: "from-blue-500/10 via-indigo-400/5 to-violet-500/10", iconBg: "bg-blue-50", accent: "text-blue-600" },
    { key: "main_image" as SceneType, icon: "💻", title: "电脑配件图", desc: "专业场景·展示产品使用效果", tags: ["办公场景", "游戏场景", "专业感"], gradient: "from-gray-500/10 via-slate-400/5 to-zinc-500/10", iconBg: "bg-gray-100", accent: "text-gray-600" },
    { key: "main_image" as SceneType, icon: "🎧", title: "穿戴设备图", desc: "运动/日常佩戴场景·真人展示", tags: ["佩戴效果", "运动场景", "生活场景"], gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10", iconBg: "bg-cyan-50", accent: "text-cyan-600" },
    { key: "main_image" as SceneType, icon: "🔌", title: "智能家居图", desc: "家居环境融合·智能生活场景", tags: ["家居融合", "智能场景", "生活美学"], gradient: "from-teal-500/10 via-emerald-400/5 to-green-500/10", iconBg: "bg-teal-50", accent: "text-teal-600" },
  ],
  food: [
    { key: "main_image" as SceneType, icon: "🍜", title: "美食主图", desc: "食欲感拉满·暖色调美食摄影风格", tags: ["食欲感", "暖色调", "特写镜头"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50", accent: "text-orange-600" },
    { key: "main_image" as SceneType, icon: "🥤", title: "饮品茶饮图", desc: "清爽透亮·冰感/暖感氛围营造", tags: ["冰感效果", "倒流瞬间", "清爽感"], gradient: "from-sky-500/10 via-cyan-400/5 to-blue-500/10", iconBg: "bg-sky-50", accent: "text-sky-600" },
    { key: "main_image" as SceneType, icon: "🍰", title: "烘焙甜品图", desc: "精致摆盘·甜蜜氛围感染力", tags: ["精致摆盘", "甜蜜氛围", "手作感"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50", accent: "text-pink-600" },
    { key: "main_image" as SceneType, icon: "🌿", title: "健康食品图", desc: "天然有机·绿色健康概念呈现", tags: ["天然有机", "成分展示", "健康感"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50", accent: "text-emerald-600" },
  ],
  fashion: [
    { key: "main_image" as SceneType, icon: "👗", title: "女装主图", desc: "模特上身效果·多场景穿搭展示", tags: ["模特展示", "场景穿搭", "细节特写"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50", accent: "text-violet-600" },
    { key: "main_image" as SceneType, icon: "👔", title: "男装主图", desc: "简约商务/休闲风格·质感呈现", tags: ["商务风", "休闲风", "面料质感"], gradient: "from-slate-500/10 via-gray-400/5 to-zinc-500/10", iconBg: "bg-slate-50", accent: "text-slate-600" },
    { key: "main_image" as SceneType, icon: "👟", title: "鞋靴箱包图", desc: "多角度展示·材质细节特写", tags: ["多角度", "材质细节", "搭配展示"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50", accent: "text-amber-600" },
    { key: "main_image" as SceneType, icon: "💍", title: "配饰珠宝图", desc: "微距质感·光泽与细节完美呈现", tags: ["微距特写", "光泽效果", "佩戴展示"], gradient: "from-yellow-500/10 via-amber-400/5 to-orange-500/10", iconBg: "bg-yellow-50", accent: "text-yellow-600" },
  ],
};

const DETAIL_PAGE_CARDS: Record<string, CardItem[]> = {
  minimal: [
    { key: "detail_page" as SceneType, icon: "⬜", title: "纯白底详情页", desc: "干净简约·突出产品本身", tags: ["纯白背景", "产品聚焦", "高级简约"], gradient: "from-gray-500/10 via-slate-400/5 to-zinc-500/10", iconBg: "bg-gray-100", accent: "text-gray-600" },
    { key: "detail_page" as SceneType, icon: "📐", title: "参数规格页", desc: "清晰的产品参数·规格对比表", tags: ["参数表格", "规格对比", "数据可视化"], gradient: "from-blue-500/10 via-indigo-400/5 to-violet-500/10", iconBg: "bg-blue-50", accent: "text-blue-600" },
    { key: "detail_page" as SceneType, icon: "🔍", title: "细节放大页", desc: "产品细节微距展示·工艺解析", tags: ["细节特写", "工艺说明", "材质展示"], gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10", iconBg: "bg-cyan-50", accent: "text-cyan-600" },
    { key: "detail_page" as SceneType, icon: "📦", title: "包装清单页", desc: "包装内容展示·配件一览", tags: ["开箱展示", "配件清单", "包装设计"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50", accent: "text-amber-600" },
  ],
  scene: [
    { key: "detail_page" as SceneType, icon: "🏞️", title: "场景化详情页", desc: "真实使用场景·沉浸式体验展示", tags: ["真实场景", "使用演示", "沉浸体验"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50", accent: "text-emerald-600" },
    { key: "detail_page" as SceneType, icon: "👤", title: "模特展示页", desc: "真人使用效果·多角度展示", tags: ["真人展示", "使用效果", "多角度"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50", accent: "text-pink-600" },
    { key: "detail_page" as SceneType, icon: "🏠", title: "家居场景页", desc: "家居环境搭配·空间效果展示", tags: ["家居搭配", "空间效果", "氛围营造"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50", accent: "text-orange-600" },
    { key: "detail_page" as SceneType, icon: "🌄", title: "户外场景页", desc: "户外运动/旅行场景·展示产品性能", tags: ["户外场景", "运动展示", "环境融合"], gradient: "from-sky-500/10 via-cyan-400/5 to-blue-500/10", iconBg: "bg-sky-50", accent: "text-sky-600" },
  ],
  creative: [
    { key: "detail_page" as SceneType, icon: "🎨", title: "创意合成页", desc: "AI 创意合成·独特视觉冲击力", tags: ["创意合成", "视觉冲击", "独特风格"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50", accent: "text-violet-600" },
    { key: "detail_page" as SceneType, icon: "🔬", title: "成分解析页", desc: "成分/技术原理可视化·科技感呈现", tags: ["成分可视化", "技术解析", "科技感"], gradient: "from-indigo-500/10 via-blue-400/5 to-violet-500/10", iconBg: "bg-indigo-50", accent: "text-indigo-600" },
    { key: "detail_page" as SceneType, icon: "📊", title: "数据对比页", desc: "使用前后对比·效果数据可视化", tags: ["前后对比", "效果展示", "数据图表"], gradient: "from-teal-500/10 via-emerald-400/5 to-green-500/10", iconBg: "bg-teal-50", accent: "text-teal-600" },
    { key: "detail_page" as SceneType, icon: "🌈", title: "色彩风格页", desc: "多配色方案·视觉风格化展示", tags: ["多配色", "风格化", "视觉美学"], gradient: "from-rose-500/10 via-pink-400/5 to-red-500/10", iconBg: "bg-rose-50", accent: "text-rose-600" },
  ],
  brand: [
    { key: "detail_page" as SceneType, icon: "📖", title: "品牌故事页", desc: "品牌理念·发展历程·创始人故事", tags: ["品牌理念", "发展历程", "情感共鸣"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50", accent: "text-amber-600" },
    { key: "detail_page" as SceneType, icon: "🛡️", title: "资质认证页", desc: "品牌资质·检测报告·权威认证", tags: ["资质展示", "检测报告", "权威认证"], gradient: "from-blue-500/10 via-indigo-400/5 to-cyan-500/10", iconBg: "bg-blue-50", accent: "text-blue-600" },
    { key: "detail_page" as SceneType, icon: "⭐", title: "用户好评页", desc: "真实评价·使用反馈·口碑展示", tags: ["用户评价", "使用反馈", "口碑展示"], gradient: "from-yellow-500/10 via-amber-400/5 to-orange-500/10", iconBg: "bg-yellow-50", accent: "text-yellow-600" },
    { key: "detail_page" as SceneType, icon: "🚚", title: "售后保障页", desc: "退换政策·质保承诺·客服服务", tags: ["售后保障", "质保承诺", "无忧购物"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50", accent: "text-emerald-600" },
  ],
};

/* ─── Short video cards ─── */
const SHORT_VIDEO_CARDS: CardItem[] = [
  { key: "product_video" as SceneType, icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], gradient: "from-blue-500/10 via-blue-400/5 to-cyan-500/10", iconBg: "bg-blue-50", accent: "text-blue-600" },
  { key: "talking_head" as SceneType, icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50", accent: "text-orange-600" },
  { key: "oral_broadcast" as SceneType, icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50", accent: "text-emerald-600" },
  { key: "viral_clone" as SceneType, icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50", accent: "text-pink-600" },
];

export default function GeneratePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"short_video" | "main_image" | "detail_page">("short_video");
  const [activeSubTab, setActiveSubTab] = useState<Record<string, string>>({
    main_image: "beauty",
    detail_page: "minimal",
  });

  const navigateToForm = (scene: string) => {
    router.push(`/generate/form?scene=${scene}`);
  };

  const TABS = [
    { key: "short_video" as const, label: "短视频", icon: Zap, badge: "热门" },
    { key: "main_image" as const, label: "商品主图", icon: ImageIcon },
    { key: "detail_page" as const, label: "详情页", icon: FileText },
  ];

  // Get current cards based on active tab + sub tab
  const getCurrentCards = (): CardItem[] => {
    if (activeTab === "short_video") return SHORT_VIDEO_CARDS;
    const sub = activeSubTab[activeTab] || "";
    if (activeTab === "main_image") return MAIN_IMAGE_CARDS[sub] || [];
    if (activeTab === "detail_page") return DETAIL_PAGE_CARDS[sub] || [];
    return [];
  };

  return (
    <div className="min-h-screen bg-[#f8f9fc]">
      {/* ═══ Hero Section ═══ */}
      <div className="bg-white border-b border-gray-100">
        <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-8 md:py-10">
          <div className="mb-8">
            <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight">
              <span className="bg-gradient-to-r from-violet-600 via-purple-600 to-violet-800 bg-clip-text text-transparent">AI 电商内容工厂</span>
            </h1>
            <p className="text-sm text-gray-400 mt-2 tracking-wide">从文案到成片，分钟级产出，成本降低 98%</p>
          </div>
          {/* Stats Strip */}
          <div className="flex items-center gap-0">
            {[
              { label: "生成速度", value: "~30s" },
              { label: "图片/次", value: "6+" },
              { label: "智能生成", value: "AI" },
            ].map((stat, i) => (
              <div key={stat.label} className="flex items-center gap-2">
                {i > 0 && <div className="w-px h-5 bg-gray-200 mr-6" />}
                <span className="text-2xl font-black text-gray-900">{stat.value}</span>
                <span className="text-xs text-gray-400 tracking-wide">{stat.label}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ═══ Scene Tabs ═══ */}
      <div className="sticky top-0 z-30 bg-white/80 backdrop-blur-xl border-b border-gray-100/80">
        <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex items-center gap-1 py-2">
            {TABS.map(tab => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className={cn(
                    "flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-all duration-200",
                    isActive
                      ? "bg-violet-600 text-white shadow-lg shadow-violet-600/20"
                      : "text-gray-500 hover:bg-gray-50 hover:text-gray-700"
                  )}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                  {tab.badge && (
                    <span className={cn(
                      "text-[10px] px-1.5 py-0.5 rounded-full font-bold",
                      isActive ? "bg-white/20 text-white" : "bg-gradient-to-r from-red-500 to-pink-500 text-white"
                    )}>
                      {tab.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* ═══ Main Content ═══ */}
      <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-8">

        {/* Sub Tabs (only for main_image / detail_page) */}
        {SUB_TABS[activeTab] && (
          <div className="flex items-center gap-2 mb-6 flex-wrap">
            {SUB_TABS[activeTab].map(sub => {
              const isActive = activeSubTab[activeTab] === sub.key;
              return (
                <button
                  key={sub.key}
                  onClick={() => setActiveSubTab(prev => ({ ...prev, [activeTab]: sub.key }))}
                  className={cn(
                    "flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200",
                    isActive
                      ? "bg-violet-50 text-violet-700 ring-1 ring-violet-600/20"
                      : "bg-white text-gray-500 hover:bg-gray-50 hover:text-gray-700 ring-1 ring-gray-100"
                  )}
                >
                  <span>{sub.icon}</span>
                  <span>{sub.label}</span>
                </button>
              );
            })}
          </div>
        )}

        {/* Scene Cards */}
        <div key={`${activeTab}-${activeSubTab[activeTab] || ""}`} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {getCurrentCards().map((card, i) => (
            <button
              key={`${activeTab}-${activeSubTab[activeTab] || ""}-${i}`}
              onClick={() => navigateToForm(card.key)}
              className={cn(
                "group relative flex items-start gap-4 p-6 rounded-2xl border border-gray-100/80",
                "bg-white hover:shadow-xl hover:shadow-gray-200/50 hover:-translate-y-0.5",
                "transition-all duration-300 text-left animate-fade-in",
                `stagger-${i + 1}`
              )}
            >
              {/* Subtle gradient overlay */}
              <div className={cn("absolute inset-0 rounded-2xl bg-gradient-to-br opacity-0 group-hover:opacity-100 transition-opacity duration-300", card.gradient)} />

              <div className={cn("relative w-14 h-14 rounded-2xl flex items-center justify-center text-3xl flex-shrink-0 transition-transform duration-300 group-hover:scale-110", card.iconBg)}>
                {card.icon}
              </div>
              <div className="relative flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="font-bold text-gray-800 text-base">{card.title}</span>
                  {card.badge && (
                    <span className="text-[10px] px-2 py-0.5 rounded-full font-bold bg-gradient-to-r from-red-500 to-pink-500 text-white">
                      {card.badge}
                    </span>
                  )}
                </div>
                <p className="text-sm text-gray-500 mb-3 leading-relaxed">{card.desc}</p>
                <div className="flex flex-wrap gap-1.5">
                  {card.tags.map(tag => (
                    <span key={tag} className="text-[11px] px-2.5 py-0.5 rounded-lg bg-gray-50 text-gray-500 group-hover:bg-gray-100 group-hover:text-gray-600 transition-colors">
                      {tag}
                    </span>
                  ))}
                </div>
              </div>
              <ArrowRight className="relative w-5 h-5 text-gray-300 flex-shrink-0 mt-1 group-hover:text-gray-500 group-hover:translate-x-1 transition-all" />
            </button>
          ))}
        </div>

        {/* Bottom tip */}
        <div className="flex items-center justify-center gap-2 mt-10 text-xs text-gray-400">
          <TrendingUp className="w-3.5 h-3.5" />
          <span>已帮助 10,000+ 商家提升内容生产效率</span>
        </div>
      </div>
    </div>
  );
}
