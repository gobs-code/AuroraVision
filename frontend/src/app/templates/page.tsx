"use client";

import Link from "next/link";
import { Sparkles, ArrowRight } from "lucide-react";

const TEMPLATES = [
  {
    id: 1,
    name: "简约白底",
    description: "干净利落的白色背景，突出商品本身质感",
    style: "简约白底",
    gradient: "from-gray-100 to-white",
    textColor: "text-gray-800",
    tags: ["通用", "3C数码", "家居"],
  },
  {
    id: 2,
    name: "场景化生活",
    description: "将商品融入生活场景，营造沉浸式购买体验",
    style: "场景化",
    gradient: "from-amber-100 to-orange-50",
    textColor: "text-amber-800",
    tags: ["食品", "家居", "母婴"],
  },
  {
    id: 3,
    name: "促销爆款",
    description: "醒目的促销设计风格，适合大促活动",
    style: "促销风",
    gradient: "from-red-100 to-pink-50",
    textColor: "text-red-700",
    tags: ["活动", "双十一", "直播"],
  },
  {
    id: 4,
    name: "轻奢质感",
    description: "高端大气的暗色调设计，凸显品牌格调",
    style: "轻奢感",
    gradient: "from-gray-800 to-gray-900",
    textColor: "text-amber-300",
    tags: ["美妆", "珠宝", "礼品"],
  },
  {
    id: 5,
    name: "清新文艺",
    description: "温柔治愈系色调，适合女性向商品",
    style: "场景化",
    gradient: "from-pink-50 to-purple-50",
    textColor: "text-pink-700",
    tags: ["服饰", "美妆", "饰品"],
  },
  {
    id: 6,
    name: "科技未来",
    description: "科技感十足的蓝紫色调，适合智能产品",
    style: "简约白底",
    gradient: "from-blue-900 to-purple-900",
    textColor: "text-blue-300",
    tags: ["3C", "智能", "电子"],
  },
];

export default function TemplatesPage() {
  return (
    <div className="max-w-7xl mx-auto px-4 py-12">
      <div className="text-center mb-12">
        <h1 className="text-3xl font-bold mb-3">模板市场</h1>
        <p className="text-gray-500">选择一个风格模板，快速开始生成</p>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {TEMPLATES.map((tpl) => (
          <Link
            key={tpl.id}
            href={`/generate?style=${encodeURIComponent(tpl.style)}`}
            className="group card overflow-hidden hover:shadow-lg transition-all duration-300"
          >
            <div className={`h-48 bg-gradient-to-br ${tpl.gradient} flex items-center justify-center relative`}>
              <Sparkles className={`w-16 h-16 ${tpl.textColor} opacity-20 group-hover:opacity-40 transition-opacity`} />
              <div className="absolute inset-0 bg-black/0 group-hover:bg-black/5 transition-colors" />
            </div>
            <div className="p-6">
              <h3 className="text-lg font-bold mb-1">{tpl.name}</h3>
              <p className="text-sm text-gray-500 mb-3">{tpl.description}</p>
              <div className="flex items-center justify-between">
                <div className="flex gap-2">
                  {tpl.tags.map((tag) => (
                    <span key={tag} className="text-xs px-2 py-1 bg-gray-100 text-gray-500 rounded">
                      {tag}
                    </span>
                  ))}
                </div>
                <ArrowRight className="w-4 h-4 text-gray-400 group-hover:text-blue-500 transition-colors" />
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
