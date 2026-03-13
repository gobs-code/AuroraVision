"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Sparkles, Image, FileText, ChevronRight, ArrowRight,
} from "lucide-react";
import { cn } from "@auroravision/shared/utils";
import type { SceneType } from "@auroravision/shared/types";

export default function GeneratePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"short_video" | "main_image" | "detail_page">("short_video");

  const navigateToForm = (scene: string) => {
    router.push(`/generate/form?scene=${scene}`);
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* ═══ Top Hero ═══ */}
      <div className="bg-gradient-to-r from-violet-600 via-purple-600 to-indigo-600 text-white">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-6">
          <div className="flex items-center gap-3 mb-1">
            <Sparkles className="w-6 h-6" />
            <h1 className="text-xl font-bold">AI 电商内容工厂</h1>
          </div>
          <p className="text-sm text-white/70">从文案到成片，分钟级产出，成本降低 98%</p>
        </div>
      </div>

      {/* ═══ Scene Tabs (3 parent tabs: 短视频 | 商品主图 | 详情页) ═══ */}
      <div className="sticky top-0 z-30 bg-white border-b border-gray-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex justify-center gap-2 py-2">
            {([
              { key: "short_video" as const, label: "短视频", badge: "热门", desc: "AI 智能生成电商短视频" },
              { key: "main_image" as const, label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
              { key: "detail_page" as const, label: "详情页", desc: "AI 智能生成详情页模块" },
            ]).map(tab => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={cn(
                  "flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-all duration-200",
                  activeTab === tab.key
                    ? "bg-gradient-to-r from-violet-500 to-purple-600 text-white shadow-lg shadow-violet-500/20"
                    : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                )}
              >
                <span>{tab.label}</span>
                {tab.badge && (
                  <span className={cn(
                    "text-[10px] px-1.5 py-0.5 rounded-full font-bold",
                    activeTab === tab.key ? "bg-white/20" : "bg-red-100 text-red-600"
                  )}>
                    {tab.badge}
                  </span>
                )}
              </button>
            ))}
          </div>
          <p className="text-xs text-gray-400 pb-2 text-center">
            {activeTab === "short_video" ? "AI 智能生成电商短视频" :
             activeTab === "main_image" ? "AI 一键生成 5 套电商主图" : "AI 智能生成详情页模块"}
          </p>
        </div>
      </div>

      {/* ═══ Main Content ═══ */}
      <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-6">

        {/* Video Type Cards (shown when 短视频 tab is active) */}
        {activeTab === "short_video" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {([
              { key: "product_video" as SceneType, icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], gradient: "from-blue-50 to-blue-100/50", borderColor: "border-blue-200", activeBorder: "ring-blue-500" },
              { key: "talking_head" as SceneType, icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], gradient: "from-orange-50 to-orange-100/50", borderColor: "border-orange-200", activeBorder: "ring-orange-500" },
              { key: "oral_broadcast" as SceneType, icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], gradient: "from-emerald-50 to-emerald-100/50", borderColor: "border-emerald-200", activeBorder: "ring-emerald-500" },
              { key: "viral_clone" as SceneType, icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", gradient: "from-pink-50 to-pink-100/50", borderColor: "border-pink-200", activeBorder: "ring-pink-500" },
            ]).map(card => (
              <button
                key={card.key}
                onClick={() => navigateToForm(card.key)}
                className={cn(
                  "flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left hover:shadow-md",
                  `bg-gradient-to-r ${card.gradient}`,
                  card.borderColor,
                )}
              >
                <div className="w-14 h-14 rounded-xl bg-white/70 flex items-center justify-center text-3xl flex-shrink-0">
                  {card.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-bold text-gray-800">{card.title}</span>
                    {card.badge && <span className="text-[10px] px-1.5 py-0.5 rounded-full font-bold bg-red-100 text-red-600">{card.badge}</span>}
                  </div>
                  <p className="text-xs text-gray-500 mb-2">{card.desc}</p>
                  <div className="flex flex-wrap gap-1">
                    {card.tags.map(tag => (
                      <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-violet-50 text-violet-600">{tag}</span>
                    ))}
                  </div>
                </div>
                <ArrowRight className="w-5 h-5 text-gray-400 flex-shrink-0" />
              </button>
            ))}
          </div>
        )}

        {/* 商品主图 entry card */}
        {activeTab === "main_image" && (
          <div className="max-w-lg mx-auto">
            <button
              onClick={() => navigateToForm("main_image")}
              className="w-full flex items-center gap-4 p-6 rounded-2xl border-2 border-violet-200 bg-gradient-to-r from-violet-50 to-purple-50 hover:shadow-md transition-all text-left"
            >
              <div className="w-16 h-16 rounded-xl bg-white/70 flex items-center justify-center flex-shrink-0">
                <Image className="w-8 h-8 text-violet-500" />
              </div>
              <div className="flex-1 min-w-0">
                <span className="font-bold text-gray-800 text-lg">商品主图生成</span>
                <p className="text-sm text-gray-500 mt-1">上传商品图片，AI 一键生成 5 套电商主图，支持多平台尺寸</p>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {["多风格", "多平台", "品类优化"].map(tag => (
                    <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-violet-50 text-violet-600">{tag}</span>
                  ))}
                </div>
              </div>
              <ArrowRight className="w-5 h-5 text-gray-400 flex-shrink-0" />
            </button>
          </div>
        )}

        {/* 详情页 entry card */}
        {activeTab === "detail_page" && (
          <div className="max-w-lg mx-auto">
            <button
              onClick={() => navigateToForm("detail_page")}
              className="w-full flex items-center gap-4 p-6 rounded-2xl border-2 border-indigo-200 bg-gradient-to-r from-indigo-50 to-blue-50 hover:shadow-md transition-all text-left"
            >
              <div className="w-16 h-16 rounded-xl bg-white/70 flex items-center justify-center flex-shrink-0">
                <FileText className="w-8 h-8 text-indigo-500" />
              </div>
              <div className="flex-1 min-w-0">
                <span className="font-bold text-gray-800 text-lg">详情页生成</span>
                <p className="text-sm text-gray-500 mt-1">AI 智能生成详情页模块，首屏大图、卖点、参数、场景一键搞定</p>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {["多模块", "多风格", "多平台"].map(tag => (
                    <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-indigo-50 text-indigo-600">{tag}</span>
                  ))}
                </div>
              </div>
              <ArrowRight className="w-5 h-5 text-gray-400 flex-shrink-0" />
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
