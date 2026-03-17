"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import { Upload, X, Sparkles, Image, FileText, Video, Loader2, ChevronDown, ChevronUp } from "lucide-react";
import { uploadAPI, generateAPI } from "@/lib/api";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";
import { cn } from "@/lib/utils";

const STYLES = ["简约白底", "场景化", "促销风", "轻奢感"];
const PLATFORMS = ["淘宝800×800", "拼多多750×1000", "自定义"];
const OUTPUT_TYPES = [
  { key: "video", label: "短视频", icon: Video },
  { key: "main_image", label: "电商主图(5张)", icon: Image },
  { key: "detail_page", label: "详情页", icon: FileText },
];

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
  const [style, setStyle] = useState("简约白底");
  const [platform, setPlatform] = useState("淘宝800×800");
  const [outputTypes, setOutputTypes] = useState(["video"]);
  const [showMore, setShowMore] = useState(false);
  const [generating, setGenerating] = useState(false);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const remaining = 5 - images.length;
    const files = acceptedFiles.slice(0, remaining);

    for (const file of files) {
      const preview = URL.createObjectURL(file);
      const newImg: UploadedImage = { file, preview, url: "", uploading: true };
      setImages((prev) => [...prev, newImg]);

      try {
        const res = await uploadAPI.upload(file);
        setImages((prev) =>
          prev.map((img) =>
            img.file === file
              ? { ...img, url: res.data.url, uploading: false }
              : img
          )
        );
      } catch {
        toast.error(`上传 ${file.name} 失败`);
        setImages((prev) => prev.filter((img) => img.file !== file));
      }
    }
  }, [images.length]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp"] },
    maxFiles: 5,
    disabled: images.length >= 5,
  });

  const removeImage = (index: number) => {
    setImages((prev) => {
      const updated = [...prev];
      URL.revokeObjectURL(updated[index].preview);
      updated.splice(index, 1);
      return updated;
    });
  };

  const toggleOutput = (key: string) => {
    setOutputTypes((prev) =>
      prev.includes(key)
        ? prev.filter((t) => t !== key)
        : [...prev, key]
    );
  };

  const handleGenerate = async () => {
    if (!user) {
      router.push("/login");
      return;
    }
    if (images.length === 0) {
      toast.error("请先上传商品图片");
      return;
    }
    if (!sellingPoints.trim()) {
      toast.error("请输入商品卖点描述");
      return;
    }
    if (outputTypes.length === 0) {
      toast.error("请选择至少一种生成内容");
      return;
    }
    if (images.some((img) => img.uploading)) {
      toast.error("请等待图片上传完成");
      return;
    }

    setGenerating(true);
    try {
      const res = await generateAPI.create({
        images: images.map((img) => img.url),
        selling_points: sellingPoints,
        style,
        platform,
        output_types: outputTypes,
      });
      updateCredits(user.credits - 5);
      toast.success("生成任务已创建");
      router.push(`/result/${res.data.task_id}`);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "创建任务失败");
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8">
      <div className="card p-8">
        {/* Title */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold">AI 生成电商素材</h1>
            <p className="text-gray-500 mt-1">上传商品图片，AI 一键生成</p>
          </div>
          {user && (
            <div className="text-sm text-gray-500">
              积分余额：<span className="font-bold text-amber-600">{user.credits}</span>
            </div>
          )}
        </div>

        {/* Step 1: Upload images */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-3">① 上传商品图片</h2>
          <div className="flex flex-wrap gap-4">
            {images.map((img, i) => (
              <div key={i} className="relative w-28 h-28 rounded-xl overflow-hidden border-2 border-gray-100">
                <img src={img.preview} alt="" className="w-full h-full object-cover" />
                {img.uploading && (
                  <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
                    <Loader2 className="w-6 h-6 text-white animate-spin" />
                  </div>
                )}
                <button
                  onClick={() => removeImage(i)}
                  className="absolute top-1 right-1 w-6 h-6 bg-black/60 rounded-full flex items-center justify-center text-white hover:bg-black/80"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            ))}
            {images.length < 5 && (
              <div
                {...getRootProps()}
                className={cn(
                  "w-28 h-28 rounded-xl border-2 border-dashed flex flex-col items-center justify-center cursor-pointer transition-colors",
                  isDragActive
                    ? "border-blue-500 bg-blue-50"
                    : "border-gray-200 hover:border-blue-400 hover:bg-blue-50/50"
                )}
              >
                <input {...getInputProps()} />
                <Upload className="w-6 h-6 text-gray-400 mb-1" />
                <span className="text-xs text-gray-400">添加图片</span>
              </div>
            )}
          </div>
          <p className="text-xs text-gray-400 mt-2">
            支持拖拽上传，JPG/PNG/WebP，最多 5 张
          </p>
        </div>

        {/* Step 2: Selling points */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-3">② 描述商品卖点</h2>
          <textarea
            value={sellingPoints}
            onChange={(e) => setSellingPoints(e.target.value)}
            placeholder="例如：304不锈钢材质，大容量1.5L，12小时长效保温，一键弹盖设计，食品级内胆，送礼首选"
            className="input-field h-28 resize-none"
          />
        </div>

        {/* Step 3: Options */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-3">③ 生成选项</h2>
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium text-gray-600 mb-2 block">风格</label>
              <div className="flex flex-wrap gap-2">
                {STYLES.map((s) => (
                  <button
                    key={s}
                    onClick={() => setStyle(s)}
                    className={cn(
                      "px-4 py-2 rounded-lg text-sm font-medium transition-all",
                      style === s
                        ? "bg-blue-500 text-white shadow-md"
                        : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                    )}
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="text-sm font-medium text-gray-600 mb-2 block">平台尺寸</label>
              <div className="flex flex-wrap gap-2">
                {PLATFORMS.map((p) => (
                  <button
                    key={p}
                    onClick={() => setPlatform(p)}
                    className={cn(
                      "px-4 py-2 rounded-lg text-sm font-medium transition-all",
                      platform === p
                        ? "bg-blue-500 text-white shadow-md"
                        : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                    )}
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Step 4: Output types */}
        <div className="mb-8">
          <h2 className="text-lg font-semibold mb-3">④ 生成内容</h2>
          {/* Video option - always visible and prominent */}
          <div className="mb-3">
            <button
              onClick={() => toggleOutput("video")}
              className={cn(
                "flex items-center gap-2 px-5 py-4 rounded-xl text-base font-semibold transition-all border-2 w-full justify-center",
                outputTypes.includes("video")
                  ? "bg-purple-50 text-purple-700 border-purple-400 ring-2 ring-purple-200"
                  : "bg-white text-gray-500 border-gray-200 hover:border-gray-300"
              )}
            >
              <Video className="w-6 h-6" />
              短视频
            </button>
          </div>
          {/* Collapsible additional options */}
          <button
            onClick={() => setShowMore(!showMore)}
            className="flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 transition-colors mb-2"
          >
            {showMore ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            附加选项
          </button>
          {showMore && (
            <div className="flex flex-wrap gap-3">
              {OUTPUT_TYPES.filter(({ key }) => key !== "video").map(({ key, label, icon: Icon }) => (
                <button
                  key={key}
                  onClick={() => toggleOutput(key)}
                  className={cn(
                    "flex items-center gap-2 px-4 py-3 rounded-xl text-sm font-medium transition-all border",
                    outputTypes.includes(key)
                      ? "bg-blue-50 text-blue-700 border-blue-200"
                      : "bg-white text-gray-500 border-gray-200 hover:border-gray-300"
                  )}
                >
                  <Icon className="w-5 h-5" />
                  {label}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Generate button */}
        <button
          onClick={handleGenerate}
          disabled={generating}
          className="btn-primary w-full text-lg py-4 disabled:opacity-50"
        >
          {generating ? (
            <>
              <Loader2 className="w-5 h-5 mr-2 animate-spin" />
              生成中...
            </>
          ) : (
            <>
              <Sparkles className="w-5 h-5 mr-2" />
              开始生成（消耗 5 积分）
            </>
          )}
        </button>
      </div>
    </div>
  );
}
