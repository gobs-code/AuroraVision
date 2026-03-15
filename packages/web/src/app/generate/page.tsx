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

  const VIDEO_CARDS = [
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
  ];

  return (
    <div className="min-h-screen bg-[#f8f9fc]">
      {/* ═══ Hero Section ═══ */}
      <div className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-violet-600 via-purple-600 to-indigo-700" />
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAiIGhlaWdodD0iNDAiIHZpZXdCb3g9IjAgMCA0MCA0MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48Y2lyY2xlIGN4PSIyMCIgY3k9IjIwIiByPSIxIiBmaWxsPSJyZ2JhKDI1NSwyNTUsMjU1LDAuMDUpIi8+PC9zdmc+')] opacity-60" />
        <div className="relative max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-10 md:py-14">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-2xl bg-white/15 backdrop-blur-sm flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">AI 电商内容工厂</h1>
              <p className="text-sm text-white/60 mt-0.5">从文案到成片，分钟级产出，成本降低 98%</p>
            </div>
          </div>
          {/* Stats */}
          <div className="flex items-center gap-6 mt-6">
            {[
              { label: "生成速度", value: "30s" },
              { label: "成本降低", value: "98%" },
              { label: "专业品质", value: "AI+" },
            ].map(stat => (
              <div key={stat.label} className="flex items-center gap-2">
                <span className="text-xl font-bold text-white">{stat.value}</span>
                <span className="text-xs text-white/50">{stat.label}</span>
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
                  onClick={() => {
                    if (tab.key === "main_image" || tab.key === "detail_page") {
                      navigateToForm(tab.key);
                    } else {
                      setActiveTab(tab.key);
                    }
                  }}
                  className={cn(
                    "flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-all duration-200",
                    isActive
                      ? "bg-gray-900 text-white shadow-lg shadow-gray-900/10"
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

        {/* Video Type Cards */}
        {activeTab === "short_video" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {VIDEO_CARDS.map((card, i) => (
              <button
                key={card.key}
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
                      <span key={tag} className="text-[11px] px-2.5 py-0.5 rounded-lg bg-gray-50 text-gray-500 group-hover:bg-violet-50 group-hover:text-violet-600 transition-colors">
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
                <ArrowRight className="relative w-5 h-5 text-gray-300 flex-shrink-0 mt-1 group-hover:text-violet-500 group-hover:translate-x-1 transition-all" />
              </button>
            ))}
          </div>
        )}

        {/* Bottom tip */}
        <div className="flex items-center justify-center gap-2 mt-10 text-xs text-gray-400">
          <TrendingUp className="w-3.5 h-3.5" />
          <span>已帮助 10,000+ 商家提升内容生产效率</span>
        </div>
      </div>
    </div>
  );
}
