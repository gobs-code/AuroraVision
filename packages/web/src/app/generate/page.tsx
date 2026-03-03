"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { Upload, X, Sparkles, Image, FileText, Video, Loader2, CheckCircle2, Zap, Palette, Monitor, Package } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { cn, STYLES, PLATFORMS, OUTPUT_TYPES, GENERATE_COST } from "@auroravision/shared/utils";
import type { OutputType } from "@auroravision/shared/types";
import toast from "react-hot-toast";

interface UploadedImage {
  file: File;
  preview: string;
  url: string;
  uploading: boolean;
}

export default function GeneratePage() {
  const router = useRouter();
  const { user, updateCredits } = useAuthStore();
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [sellingPoints, setSellingPoints] = useState("");
  const [style, setStyle] = useState<string>(STYLES[0]);
  const [platform, setPlatform] = useState<string>(PLATFORMS[0]);
  const [customWidth, setCustomWidth] = useState("800");
  const [customHeight, setCustomHeight] = useState("800");
  const [outputTypes, setOutputTypes] = useState<OutputType[]>([]);
  const [generating, setGenerating] = useState(false);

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
    onDrop, accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp"] }, maxFiles: 5, disabled: images.length >= 5,
  });

  const removeImage = (index: number) => {
    setImages((prev) => { const u = [...prev]; URL.revokeObjectURL(u[index].preview); u.splice(index, 1); return u; });
  };

  const toggleOutput = (key: OutputType) => {
    setOutputTypes((prev) => prev.includes(key) ? prev.filter((t) => t !== key) : [...prev, key]);
  };

  const actualPlatform = platform === "自定义" ? `自定义${customWidth}×${customHeight}` : platform;

  const handleGenerate = async () => {
    if (!user) { router.push("/login"); return; }
    if (images.length === 0) { toast.error("请先上传商品图片"); return; }
    if (!sellingPoints.trim()) { toast.error("请输入商品卖点描述"); return; }
    if (outputTypes.length === 0) { toast.error("请至少选一种生成内容"); return; }
    if (images.some((img) => img.uploading)) { toast.error("请等待图片上传完成"); return; }

    setGenerating(true);
    try {
      const data = await api.createTask({ images: images.map((i) => i.url), selling_points: sellingPoints, style, platform: actualPlatform, output_types: outputTypes });
      updateCredits(user.credits - GENERATE_COST);
      toast.success("生成任务已创建");
      router.push(`/result/${data.task_id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "创建失败");
    } finally { setGenerating(false); }
  };

  const OUTPUT_CONFIG = [
    { key: "main_image" as const, label: "电商主图", desc: "5 套不同风格方案", icon: Image, color: "purple" },
    { key: "detail_page" as const, label: "商品详情页", desc: "结构化卖点长图", icon: FileText, color: "blue" },
    { key: "video" as const, label: "短视频脚本", desc: "带分镜和文案", icon: Video, color: "cyan" },
  ];

  const STYLE_CONFIG = [
    { name: "简约白底", desc: "干净纯粹", emoji: "✨" },
    { name: "场景化", desc: "生活场景", emoji: "🏠" },
    { name: "促销风", desc: "活动促销", emoji: "🔥" },
    { name: "轻奢感", desc: "高端质感", emoji: "💎" },
  ];

  const completedSteps = [
    images.length > 0,
    sellingPoints.trim().length > 0,
    true, // options always has default
    outputTypes.length > 0,
  ].filter(Boolean).length;

  return (
    <div className="min-h-[calc(100vh-64px)] bg-gradient-to-br from-gray-50 via-white to-purple-50/30">
      {/* Top progress bar */}
      <div className="sticky top-16 z-10 bg-white/80 backdrop-blur-md border-b border-gray-100">
        <div className="max-w-5xl mx-auto px-4 md:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="flex gap-1.5">
              {[1,2,3,4].map((step) => (
                <div key={step} className={cn("h-1.5 rounded-full transition-all duration-300",
                  step <= completedSteps ? "w-8 bg-gradient-to-r from-purple-500 to-cyan-500" : "w-4 bg-gray-200"
                )} />
              ))}
            </div>
            <span className="text-xs text-gray-400 hidden sm:inline">{completedSteps}/4 已完成</span>
          </div>
          {user && (
            <div className="flex items-center gap-1.5 text-sm">
              <Zap className="w-4 h-4 text-amber-500" />
              <span className="text-gray-400">积分</span>
              <span className="font-bold text-amber-600">{user.credits}</span>
            </div>
          )}
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-4 md:px-6 py-6 sm:py-8 md:py-10">
        {/* Header */}
        <div className="text-center mb-8 sm:mb-10">
          <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold">
            <span className="bg-clip-text text-transparent bg-gradient-to-r from-purple-600 via-blue-600 to-cyan-500">AI 智能创作</span>
          </h1>
          <p className="text-gray-400 mt-2 text-sm sm:text-base">上传商品图片 → 描述卖点 → 选择风格 → 一键生成</p>
        </div>

        {/* Two column layout on desktop */}
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          {/* Left: Steps 1-2 */}
          <div className="lg:col-span-3 space-y-6">
            {/* Step 1: Upload */}
            <div className="bg-white rounded-2xl p-5 sm:p-7 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
              <h2 className="text-base sm:text-lg font-semibold mb-4 flex items-center gap-2.5">
                <span className="w-7 h-7 rounded-full bg-gradient-to-br from-purple-500 to-purple-600 text-white flex items-center justify-center text-xs font-bold shadow-sm">1</span>
                上传商品图片
                <span className="text-xs text-gray-300 font-normal ml-auto">{images.length}/5</span>
              </h2>

              <div className="grid grid-cols-3 sm:grid-cols-5 gap-3">
                {images.map((img, i) => (
                  <div key={i} className="relative aspect-square rounded-xl overflow-hidden border-2 border-gray-100 group shadow-sm">
                    <img src={img.preview} alt="" className="w-full h-full object-cover" />
                    {img.uploading ? (
                      <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
                        <Loader2 className="w-5 h-5 text-white animate-spin" />
                      </div>
                    ) : (
                      <div className="absolute top-1 right-1">
                        <CheckCircle2 className="w-4 h-4 text-green-500 drop-shadow" />
                      </div>
                    )}
                    <button onClick={() => removeImage(i)} className="absolute inset-0 bg-black/50 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                      <X className="w-5 h-5 text-white" />
                    </button>
                  </div>
                ))}
                {images.length < 5 && (
                  <div {...getRootProps()} className={cn(
                    "aspect-square rounded-xl border-2 border-dashed flex flex-col items-center justify-center cursor-pointer transition-all",
                    isDragActive ? "border-purple-500 bg-purple-50 scale-105" : "border-gray-200 hover:border-purple-400 hover:bg-purple-50/30"
                  )}>
                    <input {...getInputProps()} />
                    <Upload className="w-5 h-5 text-gray-300 mb-1" />
                    <span className="text-[10px] text-gray-400">点击添加</span>
                  </div>
                )}
              </div>
              <p className="text-[11px] text-gray-300 mt-3">支持 JPG / PNG / WebP，单张不超过 10MB</p>
            </div>

            {/* Step 2: Selling Points */}
            <div className="bg-white rounded-2xl p-5 sm:p-7 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
              <h2 className="text-base sm:text-lg font-semibold mb-4 flex items-center gap-2.5">
                <span className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 text-white flex items-center justify-center text-xs font-bold shadow-sm">2</span>
                描述商品卖点
              </h2>
              <textarea value={sellingPoints} onChange={(e) => setSellingPoints(e.target.value)}
                placeholder="例如：304不锈钢材质，大容量1.5L，12小时长效保温，一键弹盖设计，食品级内胆，送礼首选..."
                className="w-full h-28 sm:h-32 rounded-xl border border-gray-200 px-4 py-3 text-sm placeholder:text-gray-300 focus:border-blue-400 focus:ring-2 focus:ring-blue-100 outline-none resize-none transition-all" />
              <div className="flex flex-wrap gap-2 mt-3">
                {["材质工艺", "核心功能", "使用场景", "目标人群"].map((tag) => (
                  <span key={tag} className="text-[11px] text-gray-400 bg-gray-50 px-2.5 py-1 rounded-full">💡 {tag}</span>
                ))}
              </div>
            </div>
          </div>

          {/* Right: Steps 3-4 */}
          <div className="lg:col-span-2 space-y-6">
            {/* Step 3: Style */}
            <div className="bg-white rounded-2xl p-5 sm:p-7 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
              <h2 className="text-base sm:text-lg font-semibold mb-4 flex items-center gap-2.5">
                <span className="w-7 h-7 rounded-full bg-gradient-to-br from-cyan-500 to-cyan-600 text-white flex items-center justify-center text-xs font-bold shadow-sm">3</span>
                选择风格
              </h2>
              <div className="grid grid-cols-2 gap-2.5">
                {STYLE_CONFIG.map(({ name, desc, emoji }) => (
                  <button key={name} onClick={() => setStyle(name)}
                    className={cn("relative p-3 rounded-xl text-left transition-all duration-200 transform active:scale-95",
                      style === name
                        ? "bg-gradient-to-br from-purple-50 to-blue-50 border-2 border-purple-300 shadow-md shadow-purple-500/10"
                        : "bg-gray-50 border-2 border-transparent hover:bg-gray-100 hover:border-gray-200"
                    )}>
                    <div className="text-lg mb-0.5">{emoji}</div>
                    <div className={cn("text-sm font-medium", style === name ? "text-purple-700" : "text-gray-700")}>{name}</div>
                    <div className="text-[11px] text-gray-400">{desc}</div>
                    {style === name && <CheckCircle2 className="absolute top-2 right-2 w-4 h-4 text-purple-500" />}
                  </button>
                ))}
              </div>
            </div>

            {/* Platform */}
            <div className="bg-white rounded-2xl p-5 sm:p-7 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
              <h2 className="text-sm font-semibold mb-3 flex items-center gap-2">
                <Monitor className="w-4 h-4 text-gray-400" />
                平台尺寸
              </h2>
              <div className="flex flex-wrap gap-1.5">
                {PLATFORMS.map((p) => (
                  <button key={p} onClick={() => setPlatform(p)}
                    className={cn("px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 active:scale-95",
                      platform === p
                        ? "bg-gradient-to-r from-purple-500 to-blue-500 text-white shadow-sm"
                        : "bg-gray-50 text-gray-500 hover:bg-gray-100 hover:text-gray-700"
                    )}>
                    {p}
                  </button>
                ))}
              </div>
              {/* Custom size inputs */}
              {platform === "自定义" && (
                <div className="mt-3 flex items-center gap-2 p-3 bg-purple-50/50 rounded-xl border border-purple-100">
                  <input type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)}
                    className="w-20 px-2.5 py-1.5 rounded-lg border border-purple-200 text-sm text-center focus:border-purple-400 focus:ring-1 focus:ring-purple-200 outline-none" placeholder="宽" />
                  <X className="w-3 h-3 text-gray-400" />
                  <input type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)}
                    className="w-20 px-2.5 py-1.5 rounded-lg border border-purple-200 text-sm text-center focus:border-purple-400 focus:ring-1 focus:ring-purple-200 outline-none" placeholder="高" />
                  <span className="text-xs text-gray-400">px</span>
                </div>
              )}
            </div>

            {/* Step 4: Output Types */}
            <div className="bg-white rounded-2xl p-5 sm:p-7 shadow-sm border border-gray-100 hover:shadow-md transition-shadow">
              <h2 className="text-base sm:text-lg font-semibold mb-4 flex items-center gap-2.5">
                <span className="w-7 h-7 rounded-full bg-gradient-to-br from-green-500 to-emerald-600 text-white flex items-center justify-center text-xs font-bold shadow-sm">4</span>
                生成内容
                <span className="text-[11px] text-gray-300 font-normal ml-auto">点击选择</span>
              </h2>
              <div className="space-y-2.5">
                {OUTPUT_CONFIG.map(({ key, label, desc, icon: Icon, color }) => {
                  const selected = outputTypes.includes(key);
                  return (
                    <button key={key} onClick={() => toggleOutput(key)}
                      className={cn(
                        "w-full flex items-center gap-3.5 p-3.5 rounded-xl text-left transition-all duration-200 transform active:scale-[0.98]",
                        selected
                          ? "bg-gradient-to-r from-blue-50 to-purple-50 border-2 border-blue-300 shadow-md shadow-blue-500/10"
                          : "bg-gray-50 border-2 border-transparent hover:bg-gray-100 hover:border-gray-200"
                      )}>
                      <div className={cn(
                        "w-10 h-10 rounded-xl flex items-center justify-center transition-all",
                        selected
                          ? "bg-gradient-to-br from-blue-500 to-purple-500 shadow-sm"
                          : "bg-gray-200"
                      )}>
                        <Icon className={cn("w-5 h-5", selected ? "text-white" : "text-gray-400")} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className={cn("text-sm font-medium", selected ? "text-blue-700" : "text-gray-600")}>{label}</div>
                        <div className="text-[11px] text-gray-400">{desc}</div>
                      </div>
                      <div className={cn(
                        "w-5 h-5 rounded-full border-2 flex items-center justify-center transition-all",
                        selected ? "border-blue-500 bg-blue-500" : "border-gray-300"
                      )}>
                        {selected && <CheckCircle2 className="w-4 h-4 text-white" />}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>

        {/* Generate button - sticky bottom on mobile */}
        <div className="mt-8 sm:mt-10">
          <button onClick={handleGenerate} disabled={generating || outputTypes.length === 0}
            className={cn(
              "w-full py-4 sm:py-5 rounded-2xl text-base sm:text-lg font-semibold transition-all duration-300 flex items-center justify-center gap-2",
              generating || outputTypes.length === 0
                ? "bg-gray-200 text-gray-400 cursor-not-allowed"
                : "bg-gradient-to-r from-purple-600 via-blue-600 to-cyan-500 text-white shadow-xl shadow-purple-500/20 hover:shadow-2xl hover:shadow-purple-500/30 hover:-translate-y-0.5 active:translate-y-0"
            )}>
            {generating ? (
              <><Loader2 className="w-5 h-5 animate-spin" />AI 正在创作中...</>
            ) : outputTypes.length === 0 ? (
              <><Package className="w-5 h-5" />请先选择生成内容</>
            ) : (
              <><Sparkles className="w-5 h-5" />开始生成（消耗 {GENERATE_COST} 积分）</>
            )}
          </button>
          {outputTypes.length > 0 && !generating && (
            <p className="text-center text-xs text-gray-300 mt-2.5">
              已选择 {outputTypes.length} 项内容 · 预计耗时 30-60 秒
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
