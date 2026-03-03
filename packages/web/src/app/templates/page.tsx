"use client";

import Link from "next/link";
import { Sparkles, ArrowRight } from "lucide-react";

const TEMPLATES = [
  { id: 1, name: "简约白底", description: "干净利落的白色背景，突出商品本身质感", style: "简约白底", gradient: "from-gray-50 to-white", textColor: "text-gray-700", tags: ["通用", "3C", "家居"] },
  { id: 2, name: "场景化生活", description: "将商品融入温馨生活场景，营造沉浸式购买体验", style: "场景化", gradient: "from-amber-50 to-orange-50", textColor: "text-amber-700", tags: ["食品", "家居", "母婴"] },
  { id: 3, name: "促销爆款", description: "醒目的红色促销设计风格，适合大促活动冲击力", style: "促销风", gradient: "from-red-50 to-pink-50", textColor: "text-red-600", tags: ["活动", "双十一", "直播"] },
  { id: 4, name: "轻奢质感", description: "高端暗色调设计，凸显品牌格调与品质感", style: "轻奢感", gradient: "from-gray-800 to-gray-900", textColor: "text-amber-300", tags: ["美妆", "珠宝", "礼品"] },
  { id: 5, name: "清新文艺", description: "柔和治愈系色调，温暖的视觉体验", style: "场景化", gradient: "from-pink-50 to-purple-50", textColor: "text-pink-600", tags: ["服饰", "美妆", "饰品"] },
  { id: 6, name: "科技未来", description: "科技感蓝紫色调，适合智能电子产品", style: "简约白底", gradient: "from-indigo-900 to-purple-900", textColor: "text-blue-300", tags: ["3C", "智能", "电子"] },
];

export default function TemplatesPage() {
  return (
    <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12 md:py-16">
      <div className="text-center mb-10 sm:mb-12 md:mb-16">
        <span className="text-xs sm:text-sm font-semibold text-purple-600 tracking-wider uppercase">风格模板</span>
        <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold mt-2 sm:mt-3 mb-2 sm:mb-3">模板市场</h1>
        <p className="text-sm sm:text-base text-gray-500">选择一个风格，快速开始 AI 生成</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
        {TEMPLATES.map((tpl) => (
          <Link key={tpl.id} href={`/generate?style=${encodeURIComponent(tpl.style)}`}
            className="group card-static overflow-hidden hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
            <div className={`h-40 sm:h-48 bg-gradient-to-br ${tpl.gradient} flex items-center justify-center relative`}>
              <Sparkles className={`w-14 sm:w-16 h-14 sm:h-16 ${tpl.textColor} opacity-15 group-hover:opacity-30 group-hover:scale-110 transition-all duration-300`} />
            </div>
            <div className="p-4 sm:p-6">
              <h3 className="text-base sm:text-lg font-bold mb-1 sm:mb-1.5">{tpl.name}</h3>
              <p className="text-xs sm:text-sm text-gray-500 mb-3 sm:mb-4">{tpl.description}</p>
              <div className="flex items-center justify-between gap-2">
                <div className="flex gap-1 sm:gap-2 flex-wrap">{tpl.tags.map((t) => <span key={t} className="text-xs px-2 sm:px-2.5 py-0.5 sm:py-1 bg-gray-50 text-gray-400 rounded-lg">{t}</span>)}</div>
                <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-purple-500 group-hover:translate-x-1 transition-all flex-shrink-0" />
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
