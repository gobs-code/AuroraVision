"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { Upload, X, Sparkles, Image, FileText, Video, Loader2 } from "lucide-react";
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
  const [outputTypes, setOutputTypes] = useState<OutputType[]>(["main_image", "detail_page", "video"]);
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

  const handleGenerate = async () => {
    if (!user) { router.push("/login"); return; }
    if (images.length === 0) { toast.error("请先上传商品图片"); return; }
    if (!sellingPoints.trim()) { toast.error("请输入商品卖点描述"); return; }
    if (outputTypes.length === 0) { toast.error("请至少选一种生成内容"); return; }
    if (images.some((img) => img.uploading)) { toast.error("请等待图片上传完成"); return; }

    setGenerating(true);
    try {
      const data = await api.createTask({ images: images.map((i) => i.url), selling_points: sellingPoints, style, platform, output_types: outputTypes });
      updateCredits(user.credits - GENERATE_COST);
      toast.success("生成任务已创建");
      router.push(`/result/${data.task_id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "创建失败");
    } finally { setGenerating(false); }
  };

  const ICONS: Record<string, any> = { main_image: Image, detail_page: FileText, video: Video };

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-6 lg:px-8 py-6 sm:py-8 md:py-12">
      <div className="card-static p-6 sm:p-8 md:p-10">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-8 sm:mb-10 gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl md:text-3xl font-bold bg-clip-text text-transparent bg-aurora-gradient">AI 生成电商素材</h1>
            <p className="text-sm sm:text-base text-gray-400 mt-1.5">上传商品图片，AI 一键生成多套方案</p>
          </div>
          {user && (
            <div className="text-xs sm:text-sm text-gray-400 bg-gray-50 px-3 sm:px-4 py-2 rounded-xl whitespace-nowrap">
              积分：<span className="font-bold text-amber-600">{user.credits}</span>
            </div>
          )}
        </div>

        {/* Upload */}
        <div className="mb-8 sm:mb-10">
          <h2 className="text-base sm:text-lg font-semibold mb-3 sm:mb-4 flex items-center gap-2">
            <span className="w-6 sm:w-7 h-6 sm:h-7 rounded-lg bg-purple-100 text-purple-600 flex items-center justify-center text-xs sm:text-sm font-bold">1</span>
            上传商品图片
          </h2>
          <div className="flex flex-wrap gap-2 sm:gap-4">
            {images.map((img, i) => (
              <div key={i} className="relative w-20 sm:w-28 h-20 sm:h-28 rounded-2xl overflow-hidden border-2 border-gray-100 group">
                <img src={img.preview} alt="" className="w-full h-full object-cover" />
                {img.uploading && <div className="absolute inset-0 bg-black/40 flex items-center justify-center"><Loader2 className="w-5 sm:w-6 h-5 sm:h-6 text-white animate-spin" /></div>}
                <button onClick={() => removeImage(i)} className="absolute top-1 sm:top-1.5 right-1 sm:right-1.5 w-5 sm:w-6 h-5 sm:h-6 bg-black/60 rounded-full flex items-center justify-center text-white opacity-0 group-hover:opacity-100 transition-opacity">
                  <X className="w-3 sm:w-3.5 h-3 sm:h-3.5" />
                </button>
              </div>
            ))}
            {images.length < 5 && (
              <div {...getRootProps()} className={cn(
                "w-20 sm:w-28 h-20 sm:h-28 rounded-2xl border-2 border-dashed flex flex-col items-center justify-center cursor-pointer transition-all",
                isDragActive ? "border-blue-500 bg-blue-50 scale-105" : "border-gray-200 hover:border-purple-400 hover:bg-purple-50/50"
              )}>
                <input {...getInputProps()} />
                <Upload className="w-5 sm:w-6 h-5 sm:h-6 text-gray-400 mb-1" />
                <span className="text-xs text-gray-400">添加</span>
              </div>
            )}
          </div>
          <p className="text-xs text-gray-400 mt-2 sm:mt-3">拖拽或点击上传，JPG/PNG/WebP，最多 5 张</p>
        </div>

        {/* Selling points */}
        <div className="mb-8 sm:mb-10">
          <h2 className="text-base sm:text-lg font-semibold mb-3 sm:mb-4 flex items-center gap-2">
            <span className="w-6 sm:w-7 h-6 sm:h-7 rounded-lg bg-blue-100 text-blue-600 flex items-center justify-center text-xs sm:text-sm font-bold">2</span>
            描述商品卖点
          </h2>
          <textarea value={sellingPoints} onChange={(e) => setSellingPoints(e.target.value)}
            placeholder="例如：304不锈钢材质，大容量1.5L，12小时长效保温，一键弹盖设计，食品级内胆，送礼首选"
            className="input-field h-24 sm:h-28 resize-none text-sm" />
        </div>

        {/* Options */}
        <div className="mb-8 sm:mb-10">
          <h2 className="text-base sm:text-lg font-semibold mb-3 sm:mb-4 flex items-center gap-2">
            <span className="w-6 sm:w-7 h-6 sm:h-7 rounded-lg bg-cyan-100 text-cyan-600 flex items-center justify-center text-xs sm:text-sm font-bold">3</span>
            生成选项
          </h2>
          <div className="space-y-4 sm:space-y-5">
            <div>
              <label className="text-xs sm:text-sm font-medium text-gray-500 mb-2 sm:mb-2.5 block">风格</label>
              <div className="flex flex-wrap gap-2">
                {STYLES.map((s) => (
                  <button key={s} onClick={() => setStyle(s)}
                    className={cn("px-3 sm:px-5 py-2 sm:py-2.5 rounded-xl text-xs sm:text-sm font-medium transition-all", style === s ? "bg-aurora-gradient text-white shadow-md shadow-purple-500/20" : "bg-gray-100 text-gray-600 hover:bg-gray-200")}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="text-xs sm:text-sm font-medium text-gray-500 mb-2 sm:mb-2.5 block">平台尺寸</label>
              <div className="flex flex-wrap gap-2">
                {PLATFORMS.map((p) => (
                  <button key={p} onClick={() => setPlatform(p)}
                    className={cn("px-3 sm:px-5 py-2 sm:py-2.5 rounded-xl text-xs sm:text-sm font-medium transition-all", platform === p ? "bg-aurora-gradient text-white shadow-md shadow-purple-500/20" : "bg-gray-100 text-gray-600 hover:bg-gray-200")}>
                    {p}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Output types */}
        <div className="mb-8 sm:mb-10">
          <h2 className="text-base sm:text-lg font-semibold mb-3 sm:mb-4 flex items-center gap-2">
            <span className="w-6 sm:w-7 h-6 sm:h-7 rounded-lg bg-green-100 text-green-600 flex items-center justify-center text-xs sm:text-sm font-bold">4</span>
            生成内容
          </h2>
          <div className="flex flex-wrap gap-2 sm:gap-3">
            {OUTPUT_TYPES.map(({ key, label }) => {
              const Icon = ICONS[key];
              return (
                <button key={key} onClick={() => toggleOutput(key as OutputType)}
                  className={cn("flex items-center gap-2 sm:gap-2.5 px-3 sm:px-5 py-2.5 sm:py-3.5 rounded-xl text-xs sm:text-sm font-medium border transition-all duration-200 transform active:scale-95",
                    outputTypes.includes(key as OutputType)
                      ? "bg-blue-50 text-blue-700 border-blue-300 shadow-md shadow-blue-500/10 ring-1 ring-blue-200"
                      : "bg-gray-50 text-gray-400 border-gray-200 hover:bg-gray-100 hover:text-gray-600 hover:border-gray-300")}>
                  <Icon className={cn("w-4 sm:w-5 h-4 sm:h-5 transition-transform duration-200", outputTypes.includes(key as OutputType) && "scale-110")} />{label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Generate */}
        <button onClick={handleGenerate} disabled={generating}
          className="btn-primary w-full text-base sm:text-lg py-3 sm:py-4 disabled:opacity-50 group">
          {generating ? <><Loader2 className="w-4 sm:w-5 h-4 sm:h-5 mr-2 animate-spin" />生成中...</> : <><Sparkles className="w-4 sm:w-5 h-4 sm:h-5 mr-2 group-hover:rotate-12 transition-transform" />开始生成（消耗 {GENERATE_COST} 积分）</>}
        </button>
      </div>
    </div>
  );
}
