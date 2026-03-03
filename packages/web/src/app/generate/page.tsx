"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import {
  Upload, X, Sparkles, Image, FileText, Loader2,
  CheckCircle2, Zap, Monitor, ChevronRight, Camera,
  LayoutGrid, Type, Film, Plus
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
  { key: "main_image" as const, label: "商品主图", icon: Image, desc: "AI 生成电商主图" },
  { key: "detail_page" as const, label: "商品详情页", icon: FileText, desc: "AI 生成详情长图" },
  { key: "video" as const, label: "短视频脚本", icon: Film, desc: "AI 生成视频分镜" },
] as const;

/* ─── Style Presets ─── */
const STYLE_PRESETS = [
  { name: "简约白底", preview: "bg-gradient-to-br from-gray-50 to-white", tag: "热门" },
  { name: "场景化", preview: "bg-gradient-to-br from-amber-50 to-orange-50", tag: "" },
  { name: "促销风", preview: "bg-gradient-to-br from-red-50 to-pink-50", tag: "" },
  { name: "轻奢感", preview: "bg-gradient-to-br from-slate-100 to-gray-50", tag: "推荐" },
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

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#f7f8fa]">
      {/* ═══ Tool Tabs ═══ */}
      <div className="bg-white border-b border-gray-200/80">
        <div className="max-w-6xl mx-auto px-4 sm:px-6">
          <div className="flex items-center gap-0 overflow-x-auto scrollbar-hide">
            {TOOL_TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className={cn(
                    "relative flex items-center gap-2 px-5 py-4 text-sm font-medium whitespace-nowrap transition-colors",
                    active
                      ? "text-blue-600"
                      : "text-gray-500 hover:text-gray-700"
                  )}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}
                  {active && (
                    <span className="absolute bottom-0 left-0 right-0 h-[2px] bg-blue-600 rounded-t-full" />
                  )}
                </button>
              );
            })}
            <div className="ml-auto flex items-center gap-2 py-3">
              {user && (
                <div className="flex items-center gap-1.5 text-sm text-gray-500">
                  <Zap className="w-4 h-4 text-amber-500" />
                  <span className="font-semibold text-amber-600">{user.credits}</span>
                  <span className="text-gray-400">积分</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ═══ Workspace ═══ */}
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6">
        <div className="flex flex-col lg:flex-row gap-6">

          {/* ─── Left: Upload + Selling Points (Main Area) ─── */}
          <div className="flex-1 min-w-0 space-y-5">
            {/* Upload Zone */}
            <div className="bg-white rounded-xl border border-gray-200/80 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-gray-100 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Camera className="w-4 h-4 text-gray-400" />
                  <span className="text-sm font-medium text-gray-700">商品图片</span>
                  <span className="text-xs text-gray-400 bg-gray-50 px-2 py-0.5 rounded-full">{images.length}/5</span>
                </div>
                <span className="text-xs text-gray-400">支持常见图片格式（JPG / PNG / WebP / GIF / HEIC 等）</span>
              </div>

              <div className="p-5">
                {images.length === 0 ? (
                  /* Empty state - large drop zone */
                  <div
                    {...getRootProps()}
                    className={cn(
                      "border-2 border-dashed rounded-xl p-10 sm:p-16 flex flex-col items-center justify-center cursor-pointer transition-all",
                      isDragActive
                        ? "border-blue-400 bg-blue-50/50"
                        : "border-gray-200 hover:border-blue-300 hover:bg-gray-50/50"
                    )}
                  >
                    <input {...getInputProps()} />
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-50 to-blue-100 flex items-center justify-center mb-4">
                      <Upload className="w-7 h-7 text-blue-500" />
                    </div>
                    <p className="text-sm font-medium text-gray-700 mb-1">
                      点击上传或拖拽图片到此处
                    </p>
                    <p className="text-xs text-gray-400">
                      建议上传白底或场景商品图，效果更佳
                    </p>
                  </div>
                ) : (
                  /* Image grid with add button */
                  <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-3">
                    {images.map((img, i) => (
                      <div key={i} className="relative aspect-square rounded-lg overflow-hidden border border-gray-200 group bg-gray-50">
                        <img src={img.preview} alt="" className="w-full h-full object-cover" />
                        {img.uploading ? (
                          <div className="absolute inset-0 bg-black/30 flex items-center justify-center">
                            <Loader2 className="w-5 h-5 text-white animate-spin" />
                          </div>
                        ) : (
                          <div className="absolute top-1.5 right-1.5">
                            <CheckCircle2 className="w-4 h-4 text-green-500 drop-shadow" />
                          </div>
                        )}
                        <button
                          onClick={() => removeImage(i)}
                          className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                        >
                          <X className="w-5 h-5 text-white" />
                        </button>
                      </div>
                    ))}
                    {images.length < 5 && (
                      <div
                        {...getRootProps()}
                        className={cn(
                          "aspect-square rounded-lg border-2 border-dashed flex flex-col items-center justify-center cursor-pointer transition-all",
                          isDragActive
                            ? "border-blue-400 bg-blue-50"
                            : "border-gray-200 hover:border-blue-300 hover:bg-blue-50/30"
                        )}
                      >
                        <input {...getInputProps()} />
                        <Plus className="w-5 h-5 text-gray-400 mb-1" />
                        <span className="text-[10px] text-gray-400">添加</span>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Selling Points */}
            <div className="bg-white rounded-xl border border-gray-200/80 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-gray-100 flex items-center gap-2">
                <Type className="w-4 h-4 text-gray-400" />
                <span className="text-sm font-medium text-gray-700">商品卖点</span>
              </div>
              <div className="p-5">
                <textarea
                  value={sellingPoints}
                  onChange={(e) => setSellingPoints(e.target.value)}
                  placeholder="请输入商品核心卖点，如：304不锈钢材质，大容量1.5L，12小时长效保温，一键弹盖设计，食品级内胆..."
                  className="w-full h-28 sm:h-32 rounded-lg border border-gray-200 px-4 py-3 text-sm placeholder:text-gray-300 focus:border-blue-400 focus:ring-2 focus:ring-blue-50 outline-none resize-none transition-all bg-gray-50/50 focus:bg-white"
                />
                <div className="flex flex-wrap gap-2 mt-3">
                  {["材质工艺", "核心功能", "使用场景", "目标人群", "规格参数"].map((tag) => (
                    <button
                      key={tag}
                      onClick={() => setSellingPoints((s) => s + (s ? "，" : "") + tag + "：")}
                      className="text-xs text-blue-600 bg-blue-50 hover:bg-blue-100 px-3 py-1.5 rounded-full transition-colors cursor-pointer"
                    >
                      + {tag}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* ─── Right: Settings Panel ─── */}
          <div className="w-full lg:w-80 xl:w-96 space-y-5 flex-shrink-0">
            {/* Style Selection */}
            <div className="bg-white rounded-xl border border-gray-200/80 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-gray-100 flex items-center gap-2">
                <LayoutGrid className="w-4 h-4 text-gray-400" />
                <span className="text-sm font-medium text-gray-700">风格选择</span>
              </div>
              <div className="p-4">
                <div className="grid grid-cols-2 gap-2.5">
                  {STYLE_PRESETS.map(({ name, preview, tag }) => (
                    <button
                      key={name}
                      onClick={() => setStyle(name)}
                      className={cn(
                        "relative rounded-lg p-3 text-left transition-all duration-200",
                        style === name
                          ? "ring-2 ring-blue-500 bg-blue-50/50"
                          : "border border-gray-100 hover:border-gray-200 hover:shadow-sm"
                      )}
                    >
                      <div className={cn("w-full h-12 rounded-md mb-2", preview)} />
                      <p className={cn(
                        "text-xs font-medium",
                        style === name ? "text-blue-600" : "text-gray-700"
                      )}>{name}</p>
                      {tag && (
                        <span className={cn(
                          "absolute top-2 right-2 text-[10px] px-1.5 py-0.5 rounded-sm font-medium",
                          tag === "热门" ? "bg-red-50 text-red-500" : "bg-blue-50 text-blue-500"
                        )}>{tag}</span>
                      )}
                      {style === name && (
                        <CheckCircle2 className="absolute bottom-2.5 right-2.5 w-4 h-4 text-blue-500" />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Platform */}
            <div className="bg-white rounded-xl border border-gray-200/80 overflow-hidden">
              <div className="px-5 py-3.5 border-b border-gray-100 flex items-center gap-2">
                <Monitor className="w-4 h-4 text-gray-400" />
                <span className="text-sm font-medium text-gray-700">投放平台</span>
              </div>
              <div className="p-4">
                <div className="flex flex-wrap gap-2">
                  {PLATFORMS.map((p) => (
                    <button
                      key={p}
                      onClick={() => setPlatform(p)}
                      className={cn(
                        "px-3 py-1.5 rounded-md text-xs font-medium transition-all duration-150",
                        platform === p
                          ? "bg-blue-600 text-white shadow-sm"
                          : "bg-gray-50 text-gray-600 hover:bg-gray-100 border border-gray-100"
                      )}
                    >
                      {p}
                    </button>
                  ))}
                </div>
                {platform === "自定义" && (
                  <div className="mt-3 flex items-center gap-2 p-3 bg-gray-50 rounded-lg">
                    <input
                      type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)}
                      className="w-20 px-2.5 py-1.5 rounded-md border border-gray-200 text-sm text-center focus:border-blue-400 focus:ring-1 focus:ring-blue-100 outline-none bg-white"
                      placeholder="宽"
                    />
                    <span className="text-gray-400 text-xs">×</span>
                    <input
                      type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)}
                      className="w-20 px-2.5 py-1.5 rounded-md border border-gray-200 text-sm text-center focus:border-blue-400 focus:ring-1 focus:ring-blue-100 outline-none bg-white"
                      placeholder="高"
                    />
                    <span className="text-xs text-gray-400">px</span>
                  </div>
                )}
              </div>
            </div>

            {/* Generate Button */}
            <button
              onClick={handleGenerate}
              disabled={generating || !canGenerate}
              className={cn(
                "w-full py-3.5 rounded-xl text-sm font-semibold transition-all duration-200 flex items-center justify-center gap-2",
                generating || !canGenerate
                  ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                  : "bg-blue-600 text-white hover:bg-blue-700 active:bg-blue-800 shadow-sm hover:shadow-md"
              )}
            >
              {generating ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  AI 生成中...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  开始生成
                  <span className="text-blue-200 text-xs ml-1">({GENERATE_COST} 积分)</span>
                </>
              )}
            </button>

            {!canGenerate && !generating && (
              <div className="text-xs text-gray-400 text-center space-y-1">
                {images.length === 0 && <p>· 请先上传商品图片</p>}
                {!sellingPoints.trim() && <p>· 请输入商品卖点</p>}
              </div>
            )}

            {/* Tips */}
            <div className="bg-gradient-to-br from-blue-50/80 to-indigo-50/50 rounded-xl p-4 border border-blue-100/50">
              <p className="text-xs font-medium text-blue-700 mb-2">使用技巧</p>
              <ul className="space-y-1.5 text-xs text-blue-600/70">
                <li className="flex items-start gap-1.5">
                  <ChevronRight className="w-3 h-3 mt-0.5 flex-shrink-0" />
                  上传白底商品图效果最佳
                </li>
                <li className="flex items-start gap-1.5">
                  <ChevronRight className="w-3 h-3 mt-0.5 flex-shrink-0" />
                  卖点描述越详细，生成质量越高
                </li>
                <li className="flex items-start gap-1.5">
                  <ChevronRight className="w-3 h-3 mt-0.5 flex-shrink-0" />
                  可上传多角度图片提升效果
                </li>
              </ul>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
