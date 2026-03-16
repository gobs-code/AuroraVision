"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Zap, TrendingUp, ImageIcon, FileText } from "lucide-react";
import { cn } from "@auroravision/shared/utils";
import type { SceneType } from "@auroravision/shared/types";

type CardItem = {
  key: SceneType; icon: string; title: string; desc: string;
  tags: string[]; gradient: string; iconBg: string; badge?: string;
};

/* ─── All tabs: flat, no nesting ─── */
const ALL_TABS = [
  // 短视频
  { key: "short_video", label: "短视频", icon: "⚡", badge: "热门", group: "video" },
  // 商品主图 — 按产品类型
  { key: "img_beauty", label: "美妆主图", icon: "💄", group: "image" },
  { key: "img_digital", label: "数码主图", icon: "📱", group: "image" },
  { key: "img_food", label: "食品主图", icon: "🍜", group: "image" },
  { key: "img_fashion", label: "服饰主图", icon: "👗", group: "image" },
  // 详情页 — 按风格
  { key: "dp_minimal", label: "简约详情", icon: "⬜", group: "detail" },
  { key: "dp_scene", label: "场景详情", icon: "🏞️", group: "detail" },
  { key: "dp_creative", label: "创意详情", icon: "🎨", group: "detail" },
  { key: "dp_brand", label: "品牌详情", icon: "📖", group: "detail" },
];

/* ─── Cards for each tab (6 per category) ─── */
const TAB_CARDS: Record<string, CardItem[]> = {
  short_video: [
    { key: "product_video" as SceneType, icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], gradient: "from-blue-500/10 via-blue-400/5 to-cyan-500/10", iconBg: "bg-blue-50" },
    { key: "talking_head" as SceneType, icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50" },
    { key: "oral_broadcast" as SceneType, icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50" },
    { key: "viral_clone" as SceneType, icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50" },
    { key: "short_video" as SceneType, icon: "🎬", title: "图文混剪", desc: "产品图片+文字自动合成短视频", tags: ["图文混排", "节奏卡点", "转场特效"], gradient: "from-violet-500/10 via-purple-400/5 to-indigo-500/10", iconBg: "bg-violet-50" },
    { key: "short_video" as SceneType, icon: "📱", title: "开箱测评", desc: "AI 模拟真实开箱·沉浸式产品体验", tags: ["开箱流程", "产品对比", "真实感"], gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10", iconBg: "bg-cyan-50" },
  ],
  img_beauty: [
    { key: "main_image" as SceneType, icon: "💄", title: "美妆产品主图", desc: "精致光影·突出产品质感与色彩", tags: ["柔光效果", "色彩还原", "高级质感"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50" },
    { key: "main_image" as SceneType, icon: "🌸", title: "护肤品氛围图", desc: "自然植物元素·清新护肤场景", tags: ["自然元素", "成分可视化", "清新感"], gradient: "from-green-500/10 via-emerald-400/5 to-teal-500/10", iconBg: "bg-green-50" },
    { key: "main_image" as SceneType, icon: "✨", title: "彩妆试色图", desc: "多色号展示·真实上妆效果", tags: ["色号对比", "上妆效果", "肤色适配"], gradient: "from-rose-500/10 via-pink-400/5 to-red-500/10", iconBg: "bg-rose-50" },
    { key: "main_image" as SceneType, icon: "🎁", title: "礼盒套装图", desc: "精美包装展示·送礼场景营造", tags: ["套装展示", "礼盒包装", "节日氛围"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50" },
    { key: "main_image" as SceneType, icon: "💅", title: "美甲美睫图", desc: "微距细节展示·精致工艺呈现", tags: ["微距特写", "工艺展示", "色彩搭配"], gradient: "from-fuchsia-500/10 via-pink-400/5 to-purple-500/10", iconBg: "bg-fuchsia-50" },
    { key: "main_image" as SceneType, icon: "🧴", title: "个护洗护图", desc: "清洁力可视化·成分安心展示", tags: ["泡沫质感", "成分安心", "使用场景"], gradient: "from-sky-500/10 via-cyan-400/5 to-blue-500/10", iconBg: "bg-sky-50" },
  ],
  img_digital: [
    { key: "main_image" as SceneType, icon: "📱", title: "手机数码主图", desc: "科技感场景·突出产品性能卖点", tags: ["科技风", "参数可视化", "性能展示"], gradient: "from-blue-500/10 via-indigo-400/5 to-violet-500/10", iconBg: "bg-blue-50" },
    { key: "main_image" as SceneType, icon: "💻", title: "电脑配件图", desc: "专业场景·展示产品使用效果", tags: ["办公场景", "游戏场景", "专业感"], gradient: "from-gray-500/10 via-slate-400/5 to-zinc-500/10", iconBg: "bg-gray-100" },
    { key: "main_image" as SceneType, icon: "🎧", title: "穿戴设备图", desc: "运动/日常佩戴场景·真人展示", tags: ["佩戴效果", "运动场景", "生活场景"], gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10", iconBg: "bg-cyan-50" },
    { key: "main_image" as SceneType, icon: "🔌", title: "智能家居图", desc: "家居环境融合·智能生活场景", tags: ["家居融合", "智能场景", "生活美学"], gradient: "from-teal-500/10 via-emerald-400/5 to-green-500/10", iconBg: "bg-teal-50" },
    { key: "main_image" as SceneType, icon: "📷", title: "摄影器材图", desc: "专业感呈现·拍摄效果对比展示", tags: ["专业器材", "样片对比", "性能参数"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50" },
    { key: "main_image" as SceneType, icon: "🎮", title: "游戏外设图", desc: "电竞氛围·RGB 灯效酷炫展示", tags: ["电竞风格", "灯效展示", "操控体验"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50" },
  ],
  img_food: [
    { key: "main_image" as SceneType, icon: "🍜", title: "美食主图", desc: "食欲感拉满·暖色调美食摄影风格", tags: ["食欲感", "暖色调", "特写镜头"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50" },
    { key: "main_image" as SceneType, icon: "🥤", title: "饮品茶饮图", desc: "清爽透亮·冰感/暖感氛围营造", tags: ["冰感效果", "倒流瞬间", "清爽感"], gradient: "from-sky-500/10 via-cyan-400/5 to-blue-500/10", iconBg: "bg-sky-50" },
    { key: "main_image" as SceneType, icon: "🍰", title: "烘焙甜品图", desc: "精致摆盘·甜蜜氛围感染力", tags: ["精致摆盘", "甜蜜氛围", "手作感"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50" },
    { key: "main_image" as SceneType, icon: "🌿", title: "健康食品图", desc: "天然有机·绿色健康概念呈现", tags: ["天然有机", "成分展示", "健康感"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50" },
    { key: "main_image" as SceneType, icon: "🍱", title: "预制菜品图", desc: "便捷料理·还原餐厅级出品效果", tags: ["便捷烹饪", "成品展示", "食材溯源"], gradient: "from-red-500/10 via-orange-400/5 to-amber-500/10", iconBg: "bg-red-50" },
    { key: "main_image" as SceneType, icon: "🥜", title: "零食坚果图", desc: "休闲零食·酥脆口感可视化呈现", tags: ["口感可视化", "份量展示", "趣味包装"], gradient: "from-yellow-500/10 via-amber-400/5 to-orange-500/10", iconBg: "bg-yellow-50" },
  ],
  img_fashion: [
    { key: "main_image" as SceneType, icon: "👗", title: "女装主图", desc: "模特上身效果·多场景穿搭展示", tags: ["模特展示", "场景穿搭", "细节特写"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50" },
    { key: "main_image" as SceneType, icon: "👔", title: "男装主图", desc: "简约商务/休闲风格·质感呈现", tags: ["商务风", "休闲风", "面料质感"], gradient: "from-slate-500/10 via-gray-400/5 to-zinc-500/10", iconBg: "bg-slate-50" },
    { key: "main_image" as SceneType, icon: "👟", title: "鞋靴箱包图", desc: "多角度展示·材质细节特写", tags: ["多角度", "材质细节", "搭配展示"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50" },
    { key: "main_image" as SceneType, icon: "💍", title: "配饰珠宝图", desc: "微距质感·光泽与细节完美呈现", tags: ["微距特写", "光泽效果", "佩戴展示"], gradient: "from-yellow-500/10 via-amber-400/5 to-orange-500/10", iconBg: "bg-yellow-50" },
    { key: "main_image" as SceneType, icon: "👶", title: "童装母婴图", desc: "温馨可爱风格·安全材质展示", tags: ["萌趣风格", "安全材质", "亲子场景"], gradient: "from-pink-500/10 via-rose-400/5 to-red-500/10", iconBg: "bg-pink-50" },
    { key: "main_image" as SceneType, icon: "🧣", title: "内衣家居服图", desc: "舒适质感·亲肤面料近距展示", tags: ["面料质感", "舒适体验", "穿着效果"], gradient: "from-rose-500/10 via-pink-400/5 to-fuchsia-500/10", iconBg: "bg-rose-50" },
  ],
  dp_minimal: [
    { key: "detail_page" as SceneType, icon: "⬜", title: "纯白底详情页", desc: "干净简约·突出产品本身", tags: ["纯白背景", "产品聚焦", "高级简约"], gradient: "from-gray-500/10 via-slate-400/5 to-zinc-500/10", iconBg: "bg-gray-100" },
    { key: "detail_page" as SceneType, icon: "📐", title: "参数规格页", desc: "清晰的产品参数·规格对比表", tags: ["参数表格", "规格对比", "数据可视化"], gradient: "from-blue-500/10 via-indigo-400/5 to-violet-500/10", iconBg: "bg-blue-50" },
    { key: "detail_page" as SceneType, icon: "🔍", title: "细节放大页", desc: "产品细节微距展示·工艺解析", tags: ["细节特写", "工艺说明", "材质展示"], gradient: "from-cyan-500/10 via-sky-400/5 to-blue-500/10", iconBg: "bg-cyan-50" },
    { key: "detail_page" as SceneType, icon: "📦", title: "包装清单页", desc: "包装内容展示·配件一览", tags: ["开箱展示", "配件清单", "包装设计"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50" },
    { key: "detail_page" as SceneType, icon: "📏", title: "尺寸对照页", desc: "尺码表·真人试穿·选码指南", tags: ["尺码指南", "真人对照", "选码建议"], gradient: "from-indigo-500/10 via-blue-400/5 to-cyan-500/10", iconBg: "bg-indigo-50" },
    { key: "detail_page" as SceneType, icon: "🔲", title: "极简图文页", desc: "大留白排版·高端品牌感呈现", tags: ["大留白", "高端排版", "品牌调性"], gradient: "from-slate-500/10 via-gray-400/5 to-zinc-500/10", iconBg: "bg-slate-100" },
  ],
  dp_scene: [
    { key: "detail_page" as SceneType, icon: "🏞️", title: "场景化详情页", desc: "真实使用场景·沉浸式体验展示", tags: ["真实场景", "使用演示", "沉浸体验"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50" },
    { key: "detail_page" as SceneType, icon: "👤", title: "模特展示页", desc: "真人使用效果·多角度展示", tags: ["真人展示", "使用效果", "多角度"], gradient: "from-pink-500/10 via-rose-400/5 to-fuchsia-500/10", iconBg: "bg-pink-50" },
    { key: "detail_page" as SceneType, icon: "🏠", title: "家居场景页", desc: "家居环境搭配·空间效果展示", tags: ["家居搭配", "空间效果", "氛围营造"], gradient: "from-orange-500/10 via-amber-400/5 to-yellow-500/10", iconBg: "bg-orange-50" },
    { key: "detail_page" as SceneType, icon: "🌄", title: "户外场景页", desc: "户外运动/旅行场景·展示产品性能", tags: ["户外场景", "运动展示", "环境融合"], gradient: "from-sky-500/10 via-cyan-400/5 to-blue-500/10", iconBg: "bg-sky-50" },
    { key: "detail_page" as SceneType, icon: "🏢", title: "办公场景页", desc: "商务办公环境·职场使用展示", tags: ["办公环境", "商务场景", "效率提升"], gradient: "from-blue-500/10 via-indigo-400/5 to-violet-500/10", iconBg: "bg-blue-50" },
    { key: "detail_page" as SceneType, icon: "🎉", title: "节日主题页", desc: "节日氛围场景·限定款式展示", tags: ["节日氛围", "限定款式", "送礼场景"], gradient: "from-red-500/10 via-rose-400/5 to-pink-500/10", iconBg: "bg-red-50" },
  ],
  dp_creative: [
    { key: "detail_page" as SceneType, icon: "🎨", title: "创意合成页", desc: "AI 创意合成·独特视觉冲击力", tags: ["创意合成", "视觉冲击", "独特风格"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50" },
    { key: "detail_page" as SceneType, icon: "🔬", title: "成分解析页", desc: "成分/技术原理可视化·科技感呈现", tags: ["成分可视化", "技术解析", "科技感"], gradient: "from-indigo-500/10 via-blue-400/5 to-violet-500/10", iconBg: "bg-indigo-50" },
    { key: "detail_page" as SceneType, icon: "📊", title: "数据对比页", desc: "使用前后对比·效果数据可视化", tags: ["前后对比", "效果展示", "数据图表"], gradient: "from-teal-500/10 via-emerald-400/5 to-green-500/10", iconBg: "bg-teal-50" },
    { key: "detail_page" as SceneType, icon: "🌈", title: "色彩风格页", desc: "多配色方案·视觉风格化展示", tags: ["多配色", "风格化", "视觉美学"], gradient: "from-rose-500/10 via-pink-400/5 to-red-500/10", iconBg: "bg-rose-50" },
    { key: "detail_page" as SceneType, icon: "🎭", title: "动态交互页", desc: "动效展示·滑动交互式产品呈现", tags: ["动态效果", "交互展示", "沉浸感"], gradient: "from-purple-500/10 via-violet-400/5 to-indigo-500/10", iconBg: "bg-purple-50" },
    { key: "detail_page" as SceneType, icon: "🌀", title: "3D 展示页", desc: "产品 3D 旋转·全方位立体展示", tags: ["3D旋转", "立体展示", "全方位"], gradient: "from-cyan-500/10 via-blue-400/5 to-indigo-500/10", iconBg: "bg-cyan-50" },
  ],
  dp_brand: [
    { key: "detail_page" as SceneType, icon: "📖", title: "品牌故事页", desc: "品牌理念·发展历程·创始人故事", tags: ["品牌理念", "发展历程", "情感共鸣"], gradient: "from-amber-500/10 via-orange-400/5 to-yellow-500/10", iconBg: "bg-amber-50" },
    { key: "detail_page" as SceneType, icon: "🛡️", title: "资质认证页", desc: "品牌资质·检测报告·权威认证", tags: ["资质展示", "检测报告", "权威认证"], gradient: "from-blue-500/10 via-indigo-400/5 to-cyan-500/10", iconBg: "bg-blue-50" },
    { key: "detail_page" as SceneType, icon: "⭐", title: "用户好评页", desc: "真实评价·使用反馈·口碑展示", tags: ["用户评价", "使用反馈", "口碑展示"], gradient: "from-yellow-500/10 via-amber-400/5 to-orange-500/10", iconBg: "bg-yellow-50" },
    { key: "detail_page" as SceneType, icon: "🚚", title: "售后保障页", desc: "退换政策·质保承诺·客服服务", tags: ["售后保障", "质保承诺", "无忧购物"], gradient: "from-emerald-500/10 via-green-400/5 to-teal-500/10", iconBg: "bg-emerald-50" },
    { key: "detail_page" as SceneType, icon: "🏭", title: "工厂溯源页", desc: "生产流程·品控标准·源头直供", tags: ["工厂实拍", "品控流程", "源头直供"], gradient: "from-gray-500/10 via-slate-400/5 to-zinc-500/10", iconBg: "bg-gray-100" },
    { key: "detail_page" as SceneType, icon: "🤝", title: "合作背书页", desc: "明星代言·KOL 推荐·媒体报道", tags: ["明星代言", "KOL推荐", "媒体报道"], gradient: "from-violet-500/10 via-purple-400/5 to-fuchsia-500/10", iconBg: "bg-violet-50" },
  ],
};

/* ─── Group labels for dividers ─── */
const GROUP_LABELS: Record<string, { label: string; icon: typeof Zap }> = {
  video: { label: "短视频", icon: Zap },
  image: { label: "商品主图", icon: ImageIcon },
  detail: { label: "详情页", icon: FileText },
};

export default function GeneratePage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState("short_video");

  const navigateToForm = (scene: string) => {
    router.push(`/generate/form?scene=${scene}`);
  };

  const cards = TAB_CARDS[activeTab] || [];

  // Group tabs for rendering with dividers
  let lastGroup = "";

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

      {/* ═══ Tabs — all flat, with group dividers ═══ */}
      <div className="sticky top-0 z-30 bg-white/80 backdrop-blur-xl border-b border-gray-100/80">
        <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex items-center gap-1.5 py-2.5 overflow-x-auto no-scrollbar">
            {ALL_TABS.map((tab, idx) => {
              const isActive = activeTab === tab.key;
              const isNewGroup = idx === 0 || tab.group !== ALL_TABS[idx - 1].group;
              const groupMeta = GROUP_LABELS[tab.group];
              const GroupIcon = groupMeta?.icon;
              return (
                <div key={tab.key} className="flex items-center flex-shrink-0">
                  {isNewGroup && (
                    <>
                      {idx > 0 && <div className="w-px h-6 bg-gray-200/80 mx-2" />}
                      <span className="flex items-center gap-1 text-[11px] text-gray-400 font-medium mr-1.5 whitespace-nowrap">
                        {GroupIcon && <GroupIcon className="w-3 h-3" />}
                        {groupMeta?.label}
                      </span>
                    </>
                  )}
                  <button
                    onClick={() => setActiveTab(tab.key)}
                    className={cn(
                      "flex items-center gap-1.5 px-4 py-2 rounded-xl text-sm font-medium whitespace-nowrap transition-all duration-200",
                      isActive
                        ? "bg-violet-600 text-white shadow-lg shadow-violet-600/20"
                        : "text-gray-500 hover:bg-gray-50 hover:text-gray-700"
                    )}
                  >
                    <span>{tab.icon}</span>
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
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* ═══ Main Content ═══ */}
      <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-8">
        {/* Scene Cards */}
        <div key={activeTab} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cards.map((card, i) => (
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
