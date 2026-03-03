"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import {
  Upload, X, Sparkles, Image, FileText, Loader2,
  CheckCircle2, Zap, Monitor, Camera,
  LayoutGrid, Type, Film, Plus, Info, ArrowRight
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

/* ─── Tool Tabs ─── */
const TOOL_TABS = [
  { key: "main_image" as const, label: "商品主图", icon: Image, color: "from-blue-500 to-cyan-500" },
  { key: "detail_page" as const, label: "详情页", icon: FileText, color: "from-violet-500 to-purple-500" },
  { key: "video" as const, label: "视频", icon: Film, color: "from-orange-500 to-red-500" },
] as const;

/* ─── Style Presets ─── */
const STYLE_PRESETS = [
  { name: "简约白底", icon: "🤍", desc: "干净专业，突出商品" },
  { name: "场景化", icon: "🌿", desc: "生活场景，增强代入感" },
  { name: "促销风", icon: "🔥", desc: "醒目促销，提升点击率" },
  { name: "轻奢感", icon: "✨", desc: "高级质感，凸显品质" },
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
  const uploadedCount = images.filter(i => !i.uploading).length;

  return (
    <div className="min-h-[calc(100vh-64px)] bg-gradient-to-b from-slate-50 via-white to-slate-50">
      {/* ═══ Top Bar ═══ */}
      <div className="border-b border-slate-200/70 bg-white/80 backdrop-blur-sm sticky top-[64px] z-30">
        <div className="max-w-[1200px] mx-auto px-6">
          <div className="flex items-center h-14">
            {/* Tab Pills */}
            <div className="flex items-center gap-1.5 bg-slate-100 p-1 rounded-lg">
              {TOOL_TABS.map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.key;
                return (
                  <button
                    key={tab.key}
                    onClick={() => setActiveTab(tab.key)}
                    className={cn(
                      "flex items-center gap-1.5 px-4 py-1.5 rounded-md text-xs font-medium transition-all duration-200",
                      active
                        ? "bg-white text-slate-900 shadow-sm"
                        : "text-slate-500 hover:text-slate-700"
                    )}
                  >
                    <Icon className="w-3.5 h-3.5" />
                    {tab.label}
                  </button>
                );
              })}
            </div>
            {/* Credits */}
            <div className="ml-auto">
              {user && (
                <div className="flex items-center gap-1.5 bg-amber-50 text-amber-700 px-3 py-1.5 rounded-full text-xs font-medium">
                  <Zap className="w-3.5 h-3.5" />
                  {user.credits} 积分
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ═══ Main Content ═══ */}
      <div className="max-w-[1200px] mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">

          {/* ─── Left Column: Upload + Selling Points ─── */}
          <div className="lg:col-span-7 space-y-6">

            {/* Upload Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200/60 overflow-hidden">
              <div className="px-6 py-4 flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="w-8 h-8 rounded-lg bg-blue-50 flex items-center justify-center">
                    <Camera className="w-4 h-4 text-blue-600" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-slate-800">商品图片</h3>
                    <p className="text-[11px] text-slate-400">上传商品图片，支持所有主流格式</p>
                  </div>
                </div>
                <span className="text-xs font-medium text-slate-400 bg-slate-50 px-2.5 py-1 rounded-full">
                  {images.length} / 5
                </span>
              </div>

              <div className="px-6 pb-6">
                {images.length === 0 ? (
                  <div
                    {...getRootProps()}
                    className={cn(
                      "relative border-2 border-dashed rounded-xl transition-all duration-300 cursor-pointer group",
                      "h-[220px] flex flex-col items-center justify-center",
                      isDragActive
                        ? "border-blue-400 bg-blue-50/60 scale-[1.01]"
                        : "border-slate-200 hover:border-blue-300 hover:bg-slate-50/50"
                    )}
                  >
                    <input {...getInputProps()} />
                    <div className={cn(
                      "w-14 h-14 rounded-2xl flex items-center justify-center mb-4 transition-all duration-300",
                      isDragActive
                        ? "bg-blue-100 scale-110"
                        : "bg-slate-100 group-hover:bg-blue-50 group-hover:scale-105"
                    )}>
                      <Upload className={cn(
                        "w-6 h-6 transition-colors",
                        isDragActive ? "text-blue-500" : "text-slate-400 group-hover:text-blue-500"
                      )} />
                    </div>
                    <p className="text-sm font-medium text-slate-600 mb-1">
                      {isDragActive ? "松开鼠标上传" : "点击上传或拖拽图片到此处"}
                    </p>
                    <p className="text-xs text-slate-400">
                      JPG / PNG / WebP / HEIC / GIF 等，最多 5 张
                    </p>
                  </div>
                ) : (
                  <div className="grid grid-cols-5 gap-3">
                    {images.map((img, i) => (
                      <div key={i} className="relative aspect-square rounded-xl overflow-hidden group border border-slate-200/80 bg-slate-50 shadow-sm">
                        <img src={img.preview} alt="" className="w-full h-full object-cover" />
                        {img.uploading ? (
                          <div className="absolute inset-0 bg-black/40 backdrop-blur-[2px] flex items-center justify-center">
                            <Loader2 className="w-5 h-5 text-white animate-spin" />
                          </div>
                        ) : (
                          <div className="absolute top-1.5 right-1.5 w-5 h-5 rounded-full bg-green-500 flex items-center justify-center shadow-sm">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        )}
                        <button
                          onClick={() => removeImage(i)}
                          className="absolute inset-0 bg-black/50 backdrop-blur-[2px] flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all duration-200"
                        >
                          <div className="w-8 h-8 rounded-full bg-white/20 flex items-center justify-center">
                            <X className="w-4 h-4 text-white" />
                          </div>
                        </button>
                      </div>
                    ))}
                    {images.length < 5 && (
                      <div
                        {...getRootProps()}
                        className={cn(
                          "aspect-square rounded-xl border-2 border-dashed flex flex-col items-center justify-center cursor-pointer transition-all duration-200",
                          isDragActive
                            ? "border-blue-400 bg-blue-50"
                            : "border-slate-200 hover:border-blue-300 hover:bg-blue-50/40"
                        )}
                      >
                        <input {...getInputProps()} />
                        <Plus className="w-5 h-5 text-slate-400 mb-0.5" />
                        <span className="text-[10px] text-slate-400">添加</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Selling Points Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200/60 overflow-hidden">
              <div className="px-6 py-4 flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-violet-50 flex items-center justify-center">
                  <Type className="w-4 h-4 text-violet-600" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-slate-800">商品卖点</h3>
                  <p className="text-[11px] text-slate-400">描述越详细，AI 生成效果越好</p>
                </div>
              </div>
              <div className="px-6 pb-6 space-y-3">
                <textarea
                  value={sellingPoints}
                  onChange={(e) => setSellingPoints(e.target.value)}
                  placeholder="请输入商品核心卖点，如：304不锈钢材质，大容量1.5L，12小时长效保温，一键弹盖设计，食品级内胆..."
                  className="w-full h-32 rounded-xl border border-slate-200 px-4 py-3 text-sm text-slate-700 placeholder:text-slate-300 focus:border-blue-400 focus:ring-2 focus:ring-blue-100 outline-none resize-none transition-all bg-slate-50/60 focus:bg-white leading-relaxed"
                />
                <div className="flex flex-wrap gap-2">
                  {QUICK_TAGS.map(({ label, emoji }) => (
                    <button
                      key={label}
                      onClick={() => setSellingPoints((s) => s + (s ? "，" : "") + label + "：")}
                      className="flex items-center gap-1 text-xs text-slate-600 bg-slate-50 hover:bg-slate-100 px-3 py-1.5 rounded-lg transition-colors border border-slate-200/60 hover:border-slate-300"
                    >
                      <span>{emoji}</span>
                      {label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* ─── Right Column: Settings + Action ─── */}
          <div className="lg:col-span-5 space-y-6">

            {/* Style Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200/60 overflow-hidden">
              <div className="px-6 py-4 flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-amber-50 flex items-center justify-center">
                  <LayoutGrid className="w-4 h-4 text-amber-600" />
                </div>
                <h3 className="text-sm font-semibold text-slate-800">风格选择</h3>
              </div>
              <div className="px-6 pb-5">
                <div className="grid grid-cols-2 gap-2.5">
                  {STYLE_PRESETS.map(({ name, icon, desc }) => (
                    <button
                      key={name}
                      onClick={() => setStyle(name)}
                      className={cn(
                        "relative rounded-xl p-3.5 text-left transition-all duration-200",
                        style === name
                          ? "bg-blue-50 ring-2 ring-blue-500/80"
                          : "bg-slate-50 hover:bg-slate-100 border border-transparent hover:border-slate-200"
                      )}
                    >
                      <div className="text-xl mb-2">{icon}</div>
                      <p className={cn(
                        "text-xs font-semibold mb-0.5",
                        style === name ? "text-blue-700" : "text-slate-700"
                      )}>{name}</p>
                      <p className="text-[10px] text-slate-400 leading-tight">{desc}</p>
                      {style === name && (
                        <div className="absolute top-2.5 right-2.5 w-5 h-5 rounded-full bg-blue-500 flex items-center justify-center">
                          <CheckCircle2 className="w-3 h-3 text-white" />
                        </div>
                      )}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Platform Card */}
            <div className="bg-white rounded-2xl shadow-sm border border-slate-200/60 overflow-hidden">
              <div className="px-6 py-4 flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-green-50 flex items-center justify-center">
                  <Monitor className="w-4 h-4 text-green-600" />
                </div>
                <h3 className="text-sm font-semibold text-slate-800">投放平台</h3>
              </div>
              <div className="px-6 pb-5">
                <div className="flex flex-wrap gap-2">
                  {PLATFORMS.map((p) => (
                    <button
                      key={p}
                      onClick={() => setPlatform(p)}
                      className={cn(
                        "px-3.5 py-2 rounded-lg text-xs font-medium transition-all duration-200",
                        platform === p
                          ? "bg-slate-800 text-white shadow-sm"
                          : "bg-slate-50 text-slate-600 hover:bg-slate-100 border border-slate-200/60"
                      )}
                    >
                      {p}
                    </button>
                  ))}
                </div>
                {platform === "自定义" && (
                  <div className="mt-3 flex items-center gap-2 p-3 bg-slate-50 rounded-lg">
                    <input
                      type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)}
                      className="w-20 px-2.5 py-1.5 rounded-md border border-slate-200 text-sm text-center focus:border-blue-400 focus:ring-1 focus:ring-blue-100 outline-none bg-white"
                      placeholder="宽"
                    />
                    <span className="text-slate-400 text-xs">×</span>
                    <input
                      type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)}
                      className="w-20 px-2.5 py-1.5 rounded-md border border-slate-200 text-sm text-center focus:border-blue-400 focus:ring-1 focus:ring-blue-100 outline-none bg-white"
                      placeholder="高"
                    />
                    <span className="text-xs text-slate-400">px</span>
                  </div>
                )}
              </div>
            </div>

            {/* ═══ Generate CTA ═══ */}
            <div className="space-y-4">
              <button
                onClick={handleGenerate}
                disabled={generating || !canGenerate}
                className={cn(
                  "w-full py-4 rounded-2xl text-sm font-bold transition-all duration-300 flex items-center justify-center gap-2.5",
                  generating || !canGenerate
                    ? "bg-slate-100 text-slate-400 cursor-not-allowed"
                    : "bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:shadow-lg hover:shadow-blue-500/25 hover:-translate-y-0.5 active:translate-y-0"
                )}
              >
                {generating ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    AI 正在生成中...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    开始智能生成
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>

              {/* Cost + Status */}
              <div className="flex items-center justify-center gap-3 text-xs text-slate-400">
                <span className="flex items-center gap-1">
                  <Zap className="w-3 h-3" />
                  消耗 {GENERATE_COST} 积分
                </span>
                <span className="w-1 h-1 rounded-full bg-slate-300" />
                <span>{uploadedCount} 张图片</span>
                <span className="w-1 h-1 rounded-full bg-slate-300" />
                <span>{sellingPoints.length} 字描述</span>
              </div>

              {!canGenerate && !generating && (
                <div className="bg-amber-50/80 border border-amber-200/50 rounded-xl px-4 py-3 flex items-start gap-2">
                  <Info className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" />
                  <div className="text-xs text-amber-600 space-y-0.5">
                    {images.length === 0 && <p>请先上传至少一张商品图片</p>}
                    {!sellingPoints.trim() && <p>请输入商品卖点描述</p>}
                  </div>
                </div>
              )}
            </div>

            {/* Tips */}
            <div className="rounded-2xl bg-gradient-to-br from-slate-50 to-slate-100/50 p-5 border border-slate-200/40">
              <p className="text-xs font-semibold text-slate-600 mb-3">使用技巧</p>
              <div className="space-y-2.5">
                {[
                  { text: "上传白底或场景商品图效果最佳", color: "bg-blue-500" },
                  { text: "卖点描述越详细，AI 生成质量越高", color: "bg-violet-500" },
                  { text: "多角度图片可提升画面丰富度", color: "bg-emerald-500" },
                ].map(({ text, color }) => (
                  <div key={text} className="flex items-center gap-2.5 text-xs text-slate-500">
                    <span className={cn("w-1.5 h-1.5 rounded-full flex-shrink-0", color)} />
                    {text}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
