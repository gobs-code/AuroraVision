"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import {
  Upload, X, Sparkles, Image, FileText, Loader2,
  CheckCircle2, Zap, Monitor, Camera, Clock,
  LayoutGrid, Type, Film, Plus, ArrowRight,
  Layers, Play, Music, Mic, SlidersHorizontal,
  LayoutList, Hash, Palette, Target, FileImage,
  ImagePlus, Wand2, Video,
} from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { cn, STYLES, PLATFORMS, GENERATE_COST } from "@auroravision/shared/utils";
import type { OutputType } from "@auroravision/shared/types";
import toast from "react-hot-toast";

interface UploadedImage {
  file: File;
  preview: string;
  url: string;
  uploading: boolean;
}

/* ─── Tab Config ─── */
const TOOL_TABS: { key: OutputType; label: string; icon: any; gradient: string; bgGradient: string; desc: string; color: string; lightBg: string; ring: string; activeText: string }[] = [
  {
    key: "main_image", label: "商品主图", icon: Image,
    gradient: "from-blue-600 to-cyan-500",
    bgGradient: "from-blue-500/5 via-cyan-500/5 to-transparent",
    desc: "AI 一键生成 3 套电商主图方案",
    color: "blue", lightBg: "bg-blue-50", ring: "ring-blue-500", activeText: "text-blue-600",
  },
  {
    key: "detail_page", label: "商品详情页", icon: FileText,
    gradient: "from-violet-600 to-purple-500",
    bgGradient: "from-violet-500/5 via-purple-500/5 to-transparent",
    desc: "AI 智能生成详情页模块",
    color: "violet", lightBg: "bg-violet-50", ring: "ring-violet-500", activeText: "text-violet-600",
  },
  {
    key: "video", label: "短视频", icon: Film,
    gradient: "from-orange-500 to-rose-500",
    bgGradient: "from-orange-500/5 via-rose-500/5 to-transparent",
    desc: "AI 生成产品展示短视频",
    color: "orange", lightBg: "bg-orange-50", ring: "ring-orange-500", activeText: "text-orange-600",
  },
];

/* ─── Style Config ─── */
const STYLE_PRESETS = [
  { name: "简约白底", icon: "🤍", desc: "干净专业，突出商品", colors: ["#f8fafc", "#e2e8f0", "#ffffff"] },
  { name: "场景化", icon: "🌿", desc: "生活氛围，增强代入", colors: ["#fef3c7", "#d97706", "#92400e"] },
  { name: "促销风", icon: "🔥", desc: "醒目吸睛，提升点击", colors: ["#fee2e2", "#ef4444", "#dc2626"] },
  { name: "轻奢感", icon: "✨", desc: "高端质感，凸显品质", colors: ["#1e1b4b", "#4338ca", "#818cf8"] },
];

/* ─── Detail Page Module Config ─── */
const DETAIL_MODULES = [
  { id: "hero", label: "首屏大图", icon: FileImage, desc: "吸引眼球的首屏设计", default: true },
  { id: "selling_point", label: "核心卖点", icon: Target, desc: "2-3 个卖点模块", default: true },
  { id: "params", label: "参数规格", icon: Hash, desc: "产品参数表格", default: true },
  { id: "scene", label: "使用场景", icon: Layers, desc: "场景化展示", default: true },
];

/* ─── Video Config ─── */
const DURATION_OPTIONS = [
  { value: 15, label: "15s", desc: "快节奏种草" },
  { value: 30, label: "30s", desc: "标准推荐" },
  { value: 60, label: "60s", desc: "深度展示" },
];

const VIDEO_STYLES = [
  { id: "dynamic", label: "快节奏", icon: "⚡", desc: "快速剪辑，吸引注意力" },
  { id: "smooth", label: "舒缓", icon: "🌊", desc: "平滑转场，品质展示" },
  { id: "story", label: "故事型", icon: "📖", desc: "情景带入，情感共鸣" },
];

const VOICE_OPTIONS = [
  { id: "male_pro", label: "专业男声", icon: Mic },
  { id: "female_warm", label: "温暖女声", icon: Mic },
  { id: "no_voice", label: "仅配乐", icon: Music },
];

/* ─── Quick Tags ─── */
const QUICK_TAGS = [
  { label: "材质工艺", emoji: "🔧" },
  { label: "核心功能", emoji: "⚡" },
  { label: "使用场景", emoji: "🏠" },
  { label: "目标人群", emoji: "👥" },
  { label: "规格参数", emoji: "📐" },
];

export default function GeneratePage() {
  const router = useRouter();
  const { user, updateCredits } = useAuthStore();
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [sellingPoints, setSellingPoints] = useState("");
  const [style, setStyle] = useState<string>(STYLES[0]);
  const [platform, setPlatform] = useState<string>(PLATFORMS[0]);
  const [customWidth, setCustomWidth] = useState("800");
  const [customHeight, setCustomHeight] = useState("800");
  const [activeTab, setActiveTab] = useState<OutputType>("main_image");
  const [generating, setGenerating] = useState(false);

  // Detail page specific
  const [detailModules, setDetailModules] = useState<string[]>(DETAIL_MODULES.map(m => m.id));
  const [detailStyle, setDetailStyle] = useState("modern");

  // Video specific
  const [videoDuration, setVideoDuration] = useState(30);
  const [videoStyle, setVideoStyle] = useState("dynamic");
  const [voiceOption, setVoiceOption] = useState("female_warm");
  const [sceneCount, setSceneCount] = useState(6);

  /* ─── Upload ─── */
  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const remaining = 5 - images.length;
    const files = acceptedFiles.slice(0, remaining);
    for (const file of files) {
      const preview = URL.createObjectURL(file);
      const newImg: UploadedImage = { file, preview, url: "", uploading: true };
      setImages((prev) => [...prev, newImg]);
      try {
        const data = await api.upload(file, file.name);
        setImages((prev) => prev.map((img) => img.file === file ? { ...img, url: data.url, uploading: false } : img));
      } catch {
        toast.error("上传失败");
        setImages((prev) => prev.filter((img) => img.file !== file));
      }
    }
  }, [images.length]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".heic", ".heif", ".avif"] }, maxFiles: 5, disabled: images.length >= 5,
  });

  const removeImage = (index: number) => {
    setImages((prev) => { const u = [...prev]; URL.revokeObjectURL(u[index].preview); u.splice(index, 1); return u; });
  };

  const actualPlatform = platform === "自定义" ? `自定义${customWidth}×${customHeight}` : platform;

  /* ─── Generate ─── */
  const handleGenerate = async () => {
    if (!user) { router.push("/login"); return; }
    if (images.length === 0) { toast.error("请先上传商品图片"); return; }
    if (!sellingPoints.trim()) { toast.error("请输入商品卖点描述"); return; }
    if (images.some((img) => img.uploading)) { toast.error("请等待图片上传完成"); return; }

    setGenerating(true);
    try {
      const data = await api.createTask({
        images: images.map((i) => i.url),
        selling_points: sellingPoints,
        style,
        platform: actualPlatform,
        output_types: [activeTab],
      });
      updateCredits(user.credits - GENERATE_COST);
      toast.success("生成任务已创建");
      router.push(`/result/${data.task_id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "创建失败");
    } finally { setGenerating(false); }
  };

  const canGenerate = images.length > 0 && sellingPoints.trim().length > 0 && !images.some(i => i.uploading);

  const toggleModule = (id: string) => {
    setDetailModules(prev =>
      prev.includes(id) ? prev.filter(m => m !== id) : [...prev, id]
    );
  };

  const currentTab = TOOL_TABS.find(t => t.key === activeTab)!;

  /* ═══════════════════ RENDER ═══════════════════ */
  return (
    <div className="min-h-[calc(100vh-64px)] bg-gradient-to-b from-slate-50 to-slate-100/80">
      {/* ─── Hero Header with Tab Selector ─── */}
      <div className={cn("relative overflow-hidden border-b border-slate-200/60")}>
        {/* Animated gradient background */}
        <div className={cn("absolute inset-0 bg-gradient-to-br opacity-60 transition-all duration-700", currentTab.bgGradient)} />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-white/80 via-transparent to-transparent" />

        <div className="relative max-w-[1200px] mx-auto px-6 pt-6 pb-0">
          {/* Title Row */}
          <div className="flex items-center justify-between mb-5">
            <div className="flex items-center gap-3">
              <div className={cn("w-10 h-10 rounded-xl bg-gradient-to-br flex items-center justify-center shadow-lg", currentTab.gradient)}>
                <Wand2 className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-slate-800">AI 创作工坊</h1>
                <p className="text-xs text-slate-500 mt-0.5">{currentTab.desc}</p>
              </div>
            </div>
            {user && (
              <div className="flex items-center gap-2 bg-white/80 backdrop-blur-sm px-4 py-2 rounded-full shadow-sm ring-1 ring-slate-200/60">
                <div className="w-6 h-6 rounded-full bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center">
                  <Zap className="w-3.5 h-3.5 text-white" />
                </div>
                <span className="text-sm font-bold text-slate-700">{user.credits}</span>
                <span className="text-xs text-slate-400">积分</span>
              </div>
            )}
          </div>

          {/* Tab Selector - Card Style */}
          <div className="flex gap-2">
            {TOOL_TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className={cn(
                    "relative flex items-center gap-2.5 px-5 py-3 rounded-t-xl text-sm font-semibold transition-all duration-300",
                    active
                      ? "bg-white text-slate-800 shadow-[0_-2px_10px_rgba(0,0,0,0.06)]"
                      : "bg-white/40 text-slate-500 hover:bg-white/60 hover:text-slate-700"
                  )}
                >
                  <div className={cn(
                    "w-7 h-7 rounded-lg flex items-center justify-center transition-all",
                    active
                      ? `bg-gradient-to-br ${tab.gradient} shadow-sm`
                      : "bg-slate-100"
                  )}>
                    <Icon className={cn("w-3.5 h-3.5", active ? "text-white" : "text-slate-400")} />
                  </div>
                  {tab.label}
                  {active && (
                    <div className={cn("absolute bottom-0 left-4 right-4 h-0.5 rounded-full bg-gradient-to-r", tab.gradient)} />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* ─── Content Area ─── */}
      <div className="max-w-[1200px] mx-auto px-6 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

          {/* ═══ Left Column - Upload + Selling Points ═══ */}
          <div className="lg:col-span-7 space-y-5">
            {/* Upload Card */}
            <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className={cn("w-7 h-7 rounded-lg bg-gradient-to-br flex items-center justify-center", currentTab.gradient)}>
                    <Camera className="w-3.5 h-3.5 text-white" />
                  </div>
                  <div>
                    <span className="text-sm font-semibold text-slate-700">商品图片</span>
                    <span className="text-[11px] text-slate-400 ml-2">支持 jpg/png/webp 等格式</span>
                  </div>
                </div>
                <span className={cn(
                  "text-xs font-bold px-2.5 py-1 rounded-full",
                  images.length > 0 ? `bg-gradient-to-r ${currentTab.gradient} text-white` : "bg-slate-100 text-slate-400"
                )}>{images.length}/5</span>
              </div>

              <div className="p-5">
                {images.length === 0 ? (
                  <div
                    {...getRootProps()}
                    className={cn(
                      "border-2 border-dashed rounded-2xl cursor-pointer group transition-all duration-300",
                      "h-52 flex flex-col items-center justify-center",
                      isDragActive
                        ? "border-blue-400 bg-gradient-to-br from-blue-50 to-cyan-50 scale-[1.01]"
                        : "border-slate-200 hover:border-blue-300 hover:bg-gradient-to-br hover:from-blue-50/30 hover:to-cyan-50/30"
                    )}
                  >
                    <input {...getInputProps()} />
                    <div className={cn(
                      "w-16 h-16 rounded-2xl flex items-center justify-center mb-4 transition-all",
                      isDragActive
                        ? `bg-gradient-to-br ${currentTab.gradient} shadow-lg`
                        : "bg-slate-100 group-hover:bg-gradient-to-br group-hover:from-blue-100 group-hover:to-cyan-100"
                    )}>
                      <ImagePlus className={cn("w-7 h-7 transition-colors", isDragActive ? "text-white" : "text-slate-400 group-hover:text-blue-500")} />
                    </div>
                    <p className="text-sm font-semibold text-slate-600 mb-1">
                      {isDragActive ? "松开即可上传" : "点击或拖拽上传商品图片"}
                    </p>
                    <p className="text-xs text-slate-400">最多上传 5 张，建议使用高清白底图效果更佳</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-5 gap-3">
                    {images.map((img, i) => (
                      <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-slate-200 bg-slate-50 shadow-sm hover:shadow-md transition-shadow">
                        <img src={img.preview} alt="" className="w-full h-full object-cover" />
                        {img.uploading ? (
                          <div className="absolute inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center">
                            <Loader2 className="w-5 h-5 text-white animate-spin" />
                          </div>
                        ) : (
                          <div className="absolute top-1.5 right-1.5 w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center shadow-sm">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        )}
                        <button onClick={() => removeImage(i)} className="absolute inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all">
                          <X className="w-5 h-5 text-white" />
                        </button>
                      </div>
                    ))}
                    {images.length < 5 && (
                      <div {...getRootProps()} className="aspect-square rounded-xl border-2 border-dashed border-slate-200 hover:border-blue-300 hover:bg-blue-50/30 flex flex-col items-center justify-center cursor-pointer transition-all group">
                        <input {...getInputProps()} />
                        <Plus className="w-5 h-5 text-slate-400 group-hover:text-blue-500 transition-colors" />
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Selling Points Card */}
            <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                <div className={cn("w-7 h-7 rounded-lg bg-gradient-to-br flex items-center justify-center", currentTab.gradient)}>
                  <Type className="w-3.5 h-3.5 text-white" />
                </div>
                <span className="text-sm font-semibold text-slate-700">
                  {activeTab === "video" ? "视频文案要点" : "商品卖点"}
                </span>
              </div>
              <div className="p-5 space-y-3">
                <textarea
                  value={sellingPoints}
                  onChange={(e) => setSellingPoints(e.target.value)}
                  placeholder={
                    activeTab === "video"
                      ? "描述视频要突出的卖点，如：轻量化设计仅280g，缓震回弹GEL技术，透气网面..."
                      : "请输入商品核心卖点，如：304不锈钢材质，大容量1.5L，12小时长效保温..."
                  }
                  className="w-full h-32 rounded-xl border border-slate-200 px-4 py-3 text-sm text-slate-700 placeholder:text-slate-300 focus:border-blue-400 focus:ring-2 focus:ring-blue-100 outline-none resize-none transition-all bg-slate-50/50 focus:bg-white leading-relaxed"
                />
                <div className="flex flex-wrap gap-2">
                  {QUICK_TAGS.map(({ label, emoji }) => (
                    <button
                      key={label}
                      onClick={() => setSellingPoints((s) => s + (s ? "，" : "") + label + "：")}
                      className="text-xs text-slate-500 bg-slate-50 hover:bg-blue-50 hover:text-blue-600 px-3 py-1.5 rounded-lg transition-all border border-slate-100 hover:border-blue-200 hover:shadow-sm"
                    >
                      {emoji} {label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* ═══ Right Column - Tab-specific Settings ═══ */}
          <div className="lg:col-span-5 space-y-5">
            {activeTab === "main_image" && (
              <>
                {/* Style Selection */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-600 to-cyan-500 flex items-center justify-center">
                      <Palette className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">主图风格</span>
                  </div>
                  <div className="p-4 grid grid-cols-2 gap-3">
                    {STYLE_PRESETS.map(({ name, icon, desc, colors }) => (
                      <button
                        key={name}
                        onClick={() => setStyle(name)}
                        className={cn(
                          "relative rounded-xl p-3.5 text-left transition-all duration-200 group overflow-hidden",
                          style === name
                            ? "ring-2 ring-blue-500 bg-blue-50/50 shadow-md shadow-blue-500/10"
                            : "bg-slate-50/80 hover:bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200 hover:shadow-sm"
                        )}
                      >
                        {/* Color swatches */}
                        <div className="flex gap-1.5 mb-2.5">
                          {colors.map((c, i) => (
                            <div key={i} className="w-7 h-7 rounded-lg shadow-inner ring-1 ring-black/5" style={{ backgroundColor: c }} />
                          ))}
                        </div>
                        <p className={cn("text-xs font-bold", style === name ? "text-blue-600" : "text-slate-700")}>{icon} {name}</p>
                        <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
                        {style === name && (
                          <div className="absolute top-2.5 right-2.5 w-5 h-5 rounded-full bg-blue-500 flex items-center justify-center">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        )}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Platform */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-600 to-cyan-500 flex items-center justify-center">
                      <Monitor className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">投放平台</span>
                  </div>
                  <div className="p-4">
                    <div className="flex flex-wrap gap-2">
                      {PLATFORMS.map((p) => (
                        <button
                          key={p}
                          onClick={() => setPlatform(p)}
                          className={cn(
                            "px-4 py-2 rounded-lg text-xs font-semibold transition-all",
                            platform === p
                              ? "bg-gradient-to-r from-blue-600 to-cyan-500 text-white shadow-md shadow-blue-500/20"
                              : "bg-slate-50 text-slate-600 hover:bg-slate-100 ring-1 ring-slate-100 hover:ring-slate-200"
                          )}
                        >
                          {p}
                        </button>
                      ))}
                    </div>
                    {platform === "自定义" && (
                      <div className="mt-3 flex items-center gap-2 p-3 bg-slate-50 rounded-xl">
                        <input type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)} className="w-20 px-3 py-1.5 rounded-lg border border-slate-200 text-xs text-center outline-none focus:border-blue-400 bg-white" placeholder="宽" />
                        <span className="text-slate-400 text-sm font-bold">×</span>
                        <input type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)} className="w-20 px-3 py-1.5 rounded-lg border border-slate-200 text-xs text-center outline-none focus:border-blue-400 bg-white" placeholder="高" />
                        <span className="text-xs text-slate-400">px</span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Generate Button */}
                <GenerateButton
                  generating={generating}
                  canGenerate={canGenerate}
                  onClick={handleGenerate}
                  gradient={currentTab.gradient}
                  color="blue"
                />

                {/* Info Box */}
                <div className="bg-gradient-to-br from-blue-50 to-cyan-50 rounded-xl p-4 ring-1 ring-blue-100/60">
                  <div className="flex items-center gap-2 mb-2.5">
                    <Sparkles className="w-3.5 h-3.5 text-blue-600" />
                    <p className="text-xs font-bold text-blue-700">将为你生成</p>
                  </div>
                  <div className="space-y-1.5 text-xs text-blue-600/80">
                    <p>3 套不同风格的电商主图方案</p>
                    <p>每套含促销文案 + 构图建议</p>
                    <p>可在编辑器中二次调整文案</p>
                  </div>
                </div>
              </>
            )}

            {activeTab === "detail_page" && (
              <>
                {/* Module Selection */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-600 to-purple-500 flex items-center justify-center">
                      <LayoutList className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">详情页模块</span>
                    <span className="ml-auto text-xs text-violet-600 font-bold bg-violet-50 px-2 py-0.5 rounded-full">{detailModules.length} 个已选</span>
                  </div>
                  <div className="p-4 space-y-2">
                    {DETAIL_MODULES.map(({ id, label, icon: Icon, desc }) => (
                      <button
                        key={id}
                        onClick={() => toggleModule(id)}
                        className={cn(
                          "w-full flex items-center gap-3 p-3.5 rounded-xl text-left transition-all",
                          detailModules.includes(id)
                            ? "bg-gradient-to-r from-violet-50 to-purple-50 ring-1 ring-violet-200 shadow-sm"
                            : "bg-slate-50/50 ring-1 ring-slate-100 hover:ring-slate-200"
                        )}
                      >
                        <div className={cn(
                          "w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 transition-all",
                          detailModules.includes(id) ? "bg-gradient-to-br from-violet-500 to-purple-500 shadow-sm" : "bg-slate-100"
                        )}>
                          <Icon className={cn("w-4 h-4", detailModules.includes(id) ? "text-white" : "text-slate-400")} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className={cn("text-xs font-bold", detailModules.includes(id) ? "text-violet-700" : "text-slate-600")}>{label}</p>
                          <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
                        </div>
                        <div className={cn(
                          "w-5 h-5 rounded-md flex items-center justify-center flex-shrink-0 transition-all",
                          detailModules.includes(id) ? "bg-violet-500" : "bg-slate-200"
                        )}>
                          {detailModules.includes(id) && <CheckCircle2 className="w-3 h-3 text-white" />}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Detail Style */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-600 to-purple-500 flex items-center justify-center">
                      <Palette className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">页面风格</span>
                  </div>
                  <div className="p-4 grid grid-cols-2 gap-2.5">
                    {[
                      { id: "modern", label: "现代简约", desc: "清爽专业", emoji: "🎨" },
                      { id: "creative", label: "创意排版", desc: "丰富多变", emoji: "🌈" },
                      { id: "premium", label: "高端大气", desc: "品牌质感", emoji: "💎" },
                      { id: "cute", label: "活泼可爱", desc: "年轻潮流", emoji: "🌸" },
                    ].map(({ id, label, desc, emoji }) => (
                      <button
                        key={id}
                        onClick={() => setDetailStyle(id)}
                        className={cn(
                          "rounded-xl p-3.5 text-left transition-all",
                          detailStyle === id
                            ? "ring-2 ring-violet-500 bg-violet-50 shadow-md shadow-violet-500/10"
                            : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200 hover:shadow-sm"
                        )}
                      >
                        <span className="text-lg">{emoji}</span>
                        <p className={cn("text-xs font-bold mt-1.5", detailStyle === id ? "text-violet-600" : "text-slate-700")}>{label}</p>
                        <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>

                <GenerateButton
                  generating={generating}
                  canGenerate={canGenerate}
                  onClick={handleGenerate}
                  gradient={currentTab.gradient}
                  color="violet"
                />

                <div className="bg-gradient-to-br from-violet-50 to-purple-50 rounded-xl p-4 ring-1 ring-violet-100/60">
                  <div className="flex items-center gap-2 mb-2.5">
                    <Sparkles className="w-3.5 h-3.5 text-violet-600" />
                    <p className="text-xs font-bold text-violet-700">将为你生成</p>
                  </div>
                  <div className="space-y-1.5 text-xs text-violet-600/80">
                    <p>{detailModules.length} 个详情页模块（可自由组合）</p>
                    <p>每个模块含配图 + 文案</p>
                    <p>自动生成参数表格</p>
                  </div>
                </div>
              </>
            )}

            {activeTab === "video" && (
              <>
                {/* Duration */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-orange-500 to-rose-500 flex items-center justify-center">
                      <Clock className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">视频时长</span>
                  </div>
                  <div className="p-4 flex gap-2.5">
                    {DURATION_OPTIONS.map(({ value, label, desc }) => (
                      <button
                        key={value}
                        onClick={() => setVideoDuration(value)}
                        className={cn(
                          "flex-1 rounded-xl p-3.5 text-center transition-all",
                          videoDuration === value
                            ? "ring-2 ring-orange-500 bg-gradient-to-br from-orange-50 to-rose-50 shadow-md shadow-orange-500/10"
                            : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200 hover:shadow-sm"
                        )}
                      >
                        <p className={cn("text-xl font-extrabold", videoDuration === value ? "text-orange-600" : "text-slate-600")}>{label}</p>
                        <p className="text-[10px] text-slate-400 mt-1">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>

                {/* Scene Count */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-orange-500 to-rose-500 flex items-center justify-center">
                      <Layers className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">分镜数量</span>
                    <span className="ml-auto text-xs text-orange-600 font-extrabold bg-orange-50 px-2.5 py-0.5 rounded-full">{sceneCount} 个场景</span>
                  </div>
                  <div className="p-4 pt-3">
                    <input
                      type="range" min={3} max={10} value={sceneCount}
                      onChange={(e) => setSceneCount(Number(e.target.value))}
                      className="w-full h-2 bg-slate-100 rounded-full appearance-none cursor-pointer accent-orange-500"
                    />
                    <div className="flex justify-between mt-2 text-[10px] text-slate-400 font-medium">
                      <span>3 场景</span><span>10 场景</span>
                    </div>
                  </div>
                </div>

                {/* Video Style */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-orange-500 to-rose-500 flex items-center justify-center">
                      <Play className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">视频节奏</span>
                  </div>
                  <div className="p-4 space-y-2">
                    {VIDEO_STYLES.map(({ id, label, icon, desc }) => (
                      <button
                        key={id}
                        onClick={() => setVideoStyle(id)}
                        className={cn(
                          "w-full flex items-center gap-3 p-3.5 rounded-xl text-left transition-all",
                          videoStyle === id
                            ? "bg-gradient-to-r from-orange-50 to-rose-50 ring-1 ring-orange-200 shadow-sm"
                            : "bg-slate-50/50 ring-1 ring-slate-100 hover:ring-slate-200"
                        )}
                      >
                        <span className="text-xl">{icon}</span>
                        <div className="flex-1">
                          <p className={cn("text-xs font-bold", videoStyle === id ? "text-orange-700" : "text-slate-600")}>{label}</p>
                          <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
                        </div>
                        {videoStyle === id && <CheckCircle2 className="w-4 h-4 text-orange-500 flex-shrink-0" />}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Voice */}
                <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
                  <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-orange-500 to-rose-500 flex items-center justify-center">
                      <Mic className="w-3.5 h-3.5 text-white" />
                    </div>
                    <span className="text-sm font-semibold text-slate-700">配音方式</span>
                  </div>
                  <div className="p-4 flex gap-2.5">
                    {VOICE_OPTIONS.map(({ id, label, icon: VIcon }) => (
                      <button
                        key={id}
                        onClick={() => setVoiceOption(id)}
                        className={cn(
                          "flex-1 flex flex-col items-center gap-2 p-3.5 rounded-xl transition-all",
                          voiceOption === id
                            ? "ring-2 ring-orange-500 bg-gradient-to-br from-orange-50 to-rose-50 shadow-md shadow-orange-500/10"
                            : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200 hover:shadow-sm"
                        )}
                      >
                        <VIcon className={cn("w-5 h-5", voiceOption === id ? "text-orange-600" : "text-slate-400")} />
                        <p className={cn("text-[11px] font-semibold", voiceOption === id ? "text-orange-700" : "text-slate-600")}>{label}</p>
                      </button>
                    ))}
                  </div>
                </div>

                <GenerateButton
                  generating={generating}
                  canGenerate={canGenerate}
                  onClick={handleGenerate}
                  gradient={currentTab.gradient}
                  color="orange"
                />

                <div className="bg-gradient-to-br from-orange-50 to-rose-50 rounded-xl p-4 ring-1 ring-orange-100/60">
                  <div className="flex items-center gap-2 mb-2.5">
                    <Sparkles className="w-3.5 h-3.5 text-orange-600" />
                    <p className="text-xs font-bold text-orange-700">将为你生成</p>
                  </div>
                  <div className="space-y-1.5 text-xs text-orange-600/80">
                    <p>{sceneCount} 个分镜场景（{videoDuration}s 视频）</p>
                    <p>每个分镜含画面描述 + 转场效果</p>
                    <p>完整配音文案 + 配乐建议</p>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════════════ Generate Button Component ═══════════════════ */
function GenerateButton({ generating, canGenerate, onClick, gradient, color }: {
  generating: boolean;
  canGenerate: boolean;
  onClick: () => void;
  gradient: string;
  color: string;
}) {
  const shadowColor = color === "blue" ? "shadow-blue-500/25" : color === "violet" ? "shadow-violet-500/25" : "shadow-orange-500/25";
  return (
    <div className="space-y-3">
      <button
        onClick={onClick}
        disabled={generating || !canGenerate}
        className={cn(
          "w-full py-4 rounded-xl text-sm font-bold transition-all duration-300 flex items-center justify-center gap-2.5",
          generating || !canGenerate
            ? "bg-slate-100 text-slate-400 cursor-not-allowed"
            : `bg-gradient-to-r ${gradient} text-white hover:shadow-xl ${shadowColor} hover:-translate-y-0.5 active:translate-y-0`
        )}
      >
        {generating ? (
          <><Loader2 className="w-4 h-4 animate-spin" />AI 生成中...</>
        ) : (
          <><Sparkles className="w-4 h-4" />开始生成<ArrowRight className="w-4 h-4 ml-0.5" /></>
        )}
      </button>
      <div className="flex items-center justify-center gap-2 text-xs text-slate-400">
        <Zap className="w-3 h-3" />消耗 {GENERATE_COST} 积分
      </div>
    </div>
  );
}
