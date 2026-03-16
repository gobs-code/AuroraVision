"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Sparkles, ArrowRight, Zap, TrendingUp, ImageIcon, FileText } from "lucide-react";
import { cn } from "@auroravision/shared/utils";
import type { SceneType } from "@auroravision/shared/types";

export default function GeneratePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"short_video" | "main_image" | "detail_page">("short_video");

  const navigateToForm = (scene: string) => {
    router.push(`/generate/form?scene=${scene}`);
  };

  const TABS = [
    { key: "short_video" as const, label: "短视频", icon: Zap, badge: "热门", desc: "AI 智能生成电商短视频" },
    { key: "main_image" as const, label: "商品主图", icon: ImageIcon, desc: "AI 一键生成 5 套电商主图" },
    { key: "detail_page" as const, label: "详情页", icon: FileText, desc: "AI 智能生成详情页模块" },
  ];

  const SCENE_CARDS: Record<string, Array<{
    key: SceneType; icon: string; title: string; desc: string;
    tags: string[]; gradient: string; iconBg: string; accent: string; badge?: string;
  }>> = {
    short_video: [
      {
        key: "product_video" as SceneType, icon: "📷", title: "产品展示",
        desc: "AI 自动生成环绕拍摄·产品特写视频",
        tags: ["多角度展示", "场景自选", "智能配音"],
        gradient: "from-blue-500/10 via-blue-400/5 to-cyan-500/10",
        iconBg: "bg-blue-50", accent: "text-blue-600",
      },
      {
        key: "talking_head" as SceneType, icon: "🎤", title: "人物讲解",
        desc: "AI 生成真人模特手持展示讲解视频",
        tags: ["自动脚本", "多种人设", "展示方式"],
        gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10",
        iconBg: "bg-orange-50", accent: "text-orange-600",
      },
      {
        key: "oral_broadcast" as SceneType, icon: "🎙️", title: "口播视频",
        desc: "AI 配音+字幕·纯语音讲解产品视频",
        tags: ["智能配音", "自动字幕", "多语言"],
        gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10",
        iconBg: "bg-emerald-50", accent: "text-emerald-600",
      },
      {
        key: "viral_clone" as SceneType, icon: "✨", title: "爆款复刻",
        desc: "分析爆款视频结构·AI 一键复刻同款效果",
        tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT",
        gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10",
        iconBg: "bg-pink-50", accent: "text-pink-600",
      },
    ],
    main_image: [
      {
        key: "main_image" as SceneType, icon: "🖼️", title: "智能主图",
        desc: "上传商品图·AI 一键生成 5 套电商主图方案",
        tags: ["5 套方案", "30 秒出图", "多平台适配"],
        gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10",
        iconBg: "bg-violet-50", accent: "text-violet-600",
      },
      {
        key: "main_image" as SceneType, icon: "🎨", title: "场景换背景",
        desc: "AI 智能抠图·自动匹配场景背景",
        tags: ["智能抠图", "场景模板", "批量处理"],
        gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10",
        iconBg: "bg-amber-50", accent: "text-amber-600",
      },
      {
        key: "main_image" as SceneType, icon: "✂️", title: "尺寸适配",
        desc: "一键适配淘宝·京东·拼多多等平台尺寸",
        tags: ["多平台", "一键裁剪", "智能填充"],
        gradient: "from-teal-500/10 via-emerald-400/5 to-green-500/10",
        iconBg: "bg-teal-50", accent: "text-teal-600",
      },
      {
        key: "main_image" as SceneType, icon: "💎", title: "高级精修",
        desc: "AI 自动美化·提升商品图质感与专业度",
        tags: ["智能美化", "光影优化", "质感提升"],
        gradient: "from-rose-500/10 via-pink-400/5 to-fuchsia-500/10",
        iconBg: "bg-rose-50", accent: "text-rose-600",
      },
    ],
    detail_page: [
      {
        key: "detail_page" as SceneType, icon: "📄", title: "智能详情页",
        desc: "AI 智能生成详情页·自动排版多种模块",
        tags: ["自动排版", "多种模块", "一键生成"],
        gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10",
        iconBg: "bg-cyan-50", accent: "text-cyan-600",
      },
      {
        key: "detail_page" as SceneType, icon: "📊", title: "参数对比页",
        desc: "自动生成产品参数表·规格对比模块",
        tags: ["参数提取", "对比表格", "自动排版"],
        gradient: "from-indigo-500/10 via-blue-400/5 to-violet-500/10",
        iconBg: "bg-indigo-50", accent: "text-indigo-600",
      },
      {
        key: "detail_page" as SceneType, icon: "⭐", title: "卖点图文页",
        desc: "AI 提炼核心卖点·图文混排详情模块",
        tags: ["卖点提炼", "图文混排", "视觉引导"],
        gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10",
        iconBg: "bg-orange-50", accent: "text-orange-600",
      },
      {
        key: "detail_page" as SceneType, icon: "🛡️", title: "信任背书页",
        desc: "品牌故事·资质证书·售后保障模块",
        tags: ["品牌故事", "资质展示", "售后保障"],
        gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10",
        iconBg: "bg-emerald-50", accent: "text-emerald-600",
      },
    ],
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

        {/* Scene Cards */}
        <div key={activeTab} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {(SCENE_CARDS[activeTab] || []).map((card, i) => (
            <button
              key={`${activeTab}-${i}`}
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
