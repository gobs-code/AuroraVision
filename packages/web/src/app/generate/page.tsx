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
const TOOL_TABS: { key: OutputType; label: string; icon: any; gradient: string; desc: string }[] = [
  { key: "main_image", label: "商品主图", icon: Image, gradient: "from-blue-500 to-cyan-500", desc: "AI 一键生成 5 套电商主图方案" },
  { key: "detail_page", label: "商品详情页", icon: FileText, gradient: "from-violet-500 to-purple-500", desc: "AI 智能生成详情页模块" },
  { key: "video", label: "短视频脚本", icon: Film, gradient: "from-orange-500 to-rose-500", desc: "AI 生成分镜脚本 + 配音文案" },
];

/* ─── Style Config ─── */
const STYLE_PRESETS = [
  { name: "简约白底", icon: "🤍", desc: "干净专业，突出商品", gradient: "from-gray-100 to-white" },
  { name: "场景化", icon: "🌿", desc: "生活氛围，增强代入", gradient: "from-amber-50 to-orange-50" },
  { name: "促销风", icon: "🔥", desc: "醒目吸睛，提升点击", gradient: "from-red-50 to-pink-50" },
  { name: "轻奢感", icon: "✨", desc: "高端质感，凸显品质", gradient: "from-slate-100 to-indigo-50" },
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

  /* ═══════════════════ Shared Upload Component ═══════════════════ */
  const UploadSection = () => (
    <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
      <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Camera className="w-4 h-4 text-slate-500" />
          <span className="text-[13px] font-semibold text-slate-700">商品图片</span>
        </div>
        <span className="text-[11px] text-slate-400 bg-slate-50 px-2 py-0.5 rounded-full font-medium">{images.length}/5</span>
      </div>
      <div className="p-4">
        {images.length === 0 ? (
          <div
            {...getRootProps()}
            className={cn(
              "border-2 border-dashed rounded-xl cursor-pointer group transition-all duration-300",
              "h-44 flex flex-col items-center justify-center",
              isDragActive ? "border-blue-400 bg-blue-50/50" : "border-slate-200 hover:border-blue-300 hover:bg-slate-50/50"
            )}
          >
            <input {...getInputProps()} />
            <div className={cn("w-12 h-12 rounded-xl flex items-center justify-center mb-3 transition-all", isDragActive ? "bg-blue-100" : "bg-slate-100 group-hover:bg-blue-50")}>
              <Upload className={cn("w-5 h-5 transition-colors", isDragActive ? "text-blue-500" : "text-slate-400 group-hover:text-blue-500")} />
            </div>
            <p className="text-[13px] font-medium text-slate-600 mb-0.5">{isDragActive ? "松开上传" : "点击或拖拽上传"}</p>
            <p className="text-[11px] text-slate-400">支持所有主流图片格式，最多 5 张</p>
          </div>
        ) : (
          <div className="grid grid-cols-5 gap-2.5">
            {images.map((img, i) => (
              <div key={i} className="relative aspect-square rounded-lg overflow-hidden group ring-1 ring-slate-200 bg-slate-50">
                <img src={img.preview} alt="" className="w-full h-full object-cover" />
                {img.uploading ? (
                  <div className="absolute inset-0 bg-black/40 flex items-center justify-center"><Loader2 className="w-4 h-4 text-white animate-spin" /></div>
                ) : (
                  <div className="absolute top-1 right-1 w-4 h-4 rounded-full bg-emerald-500 flex items-center justify-center"><CheckCircle2 className="w-2.5 h-2.5 text-white" /></div>
                )}
                <button onClick={() => removeImage(i)} className="absolute inset-0 bg-black/50 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                  <X className="w-4 h-4 text-white" />
                </button>
              </div>
            ))}
            {images.length < 5 && (
              <div {...getRootProps()} className="aspect-square rounded-lg border-2 border-dashed border-slate-200 hover:border-blue-300 flex flex-col items-center justify-center cursor-pointer transition-colors">
                <input {...getInputProps()} />
                <Plus className="w-4 h-4 text-slate-400" />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );

  /* ═══════════════════ Shared Selling Points ═══════════════════ */
  const SellingPointsSection = () => (
    <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
      <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
        <Type className="w-4 h-4 text-slate-500" />
        <span className="text-[13px] font-semibold text-slate-700">
          {activeTab === "video" ? "视频文案要点" : "商品卖点"}
        </span>
      </div>
      <div className="p-4 space-y-2.5">
        <textarea
          value={sellingPoints}
          onChange={(e) => setSellingPoints(e.target.value)}
          placeholder={
            activeTab === "video"
              ? "描述视频要突出的卖点，如：轻量化设计仅280g，缓震回弹GEL技术，透气网面..."
              : "请输入商品核心卖点，如：304不锈钢材质，大容量1.5L，12小时长效保温..."
          }
          className="w-full h-28 rounded-lg border border-slate-200 px-3.5 py-2.5 text-sm text-slate-700 placeholder:text-slate-300 focus:border-blue-400 focus:ring-2 focus:ring-blue-50 outline-none resize-none transition-all bg-slate-50/50 focus:bg-white"
        />
        <div className="flex flex-wrap gap-1.5">
          {QUICK_TAGS.map(({ label, emoji }) => (
            <button
              key={label}
              onClick={() => setSellingPoints((s) => s + (s ? "，" : "") + label + "：")}
              className="text-[11px] text-slate-500 bg-slate-50 hover:bg-blue-50 hover:text-blue-600 px-2.5 py-1 rounded-md transition-colors border border-slate-100 hover:border-blue-200"
            >
              {emoji} {label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );

  /* ═══════════════════ Generate Button ═══════════════════ */
  const GenerateButton = () => (
    <div className="space-y-3">
      <button
        onClick={handleGenerate}
        disabled={generating || !canGenerate}
        className={cn(
          "w-full py-3.5 rounded-xl text-sm font-bold transition-all duration-300 flex items-center justify-center gap-2",
          generating || !canGenerate
            ? "bg-slate-100 text-slate-400 cursor-not-allowed"
            : `bg-gradient-to-r ${currentTab.gradient} text-white hover:shadow-lg hover:shadow-blue-500/20 hover:-translate-y-0.5 active:translate-y-0`
        )}
      >
        {generating ? (
          <><Loader2 className="w-4 h-4 animate-spin" />AI 生成中...</>
        ) : (
          <><Sparkles className="w-4 h-4" />开始生成<ArrowRight className="w-3.5 h-3.5 ml-0.5" /></>
        )}
      </button>
      <div className="flex items-center justify-center gap-2 text-[11px] text-slate-400">
        <Zap className="w-3 h-3" />消耗 {GENERATE_COST} 积分
      </div>
    </div>
  );

  /* ═══════════════════ MAIN IMAGE Settings ═══════════════════ */
  const MainImageSettings = () => (
    <div className="space-y-4">
      {/* Style */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Palette className="w-4 h-4 text-blue-500" />
          <span className="text-[13px] font-semibold text-slate-700">主图风格</span>
        </div>
        <div className="p-4 grid grid-cols-2 gap-2">
          {STYLE_PRESETS.map(({ name, icon, desc, gradient }) => (
            <button
              key={name}
              onClick={() => setStyle(name)}
              className={cn(
                "relative rounded-xl p-3 text-left transition-all duration-200 group",
                style === name ? "ring-2 ring-blue-500 bg-blue-50/50" : "bg-slate-50/80 hover:bg-slate-100 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <div className={cn("w-full h-10 rounded-lg mb-2 bg-gradient-to-br", gradient)} />
              <p className={cn("text-xs font-semibold", style === name ? "text-blue-600" : "text-slate-700")}>{icon} {name}</p>
              <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
              {style === name && <CheckCircle2 className="absolute top-2 right-2 w-4 h-4 text-blue-500" />}
            </button>
          ))}
        </div>
      </div>

      {/* Platform */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Monitor className="w-4 h-4 text-blue-500" />
          <span className="text-[13px] font-semibold text-slate-700">投放平台</span>
        </div>
        <div className="p-4">
          <div className="flex flex-wrap gap-1.5">
            {PLATFORMS.map((p) => (
              <button
                key={p}
                onClick={() => setPlatform(p)}
                className={cn(
                  "px-3 py-1.5 rounded-lg text-[11px] font-medium transition-all",
                  platform === p ? "bg-blue-600 text-white shadow-sm" : "bg-slate-50 text-slate-600 hover:bg-slate-100 ring-1 ring-slate-100"
                )}
              >
                {p}
              </button>
            ))}
          </div>
          {platform === "自定义" && (
            <div className="mt-3 flex items-center gap-2 p-2.5 bg-slate-50 rounded-lg">
              <input type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)} className="w-16 px-2 py-1 rounded border border-slate-200 text-xs text-center outline-none focus:border-blue-400 bg-white" placeholder="宽" />
              <span className="text-slate-400 text-xs">×</span>
              <input type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)} className="w-16 px-2 py-1 rounded border border-slate-200 text-xs text-center outline-none focus:border-blue-400 bg-white" placeholder="高" />
              <span className="text-[11px] text-slate-400">px</span>
            </div>
          )}
        </div>
      </div>

      <GenerateButton />

      {/* Info */}
      <div className="bg-blue-50/60 rounded-xl p-4 ring-1 ring-blue-100/50">
        <p className="text-[11px] font-semibold text-blue-700 mb-2">将为你生成</p>
        <div className="space-y-1.5 text-[11px] text-blue-600/80">
          <p>• 5 套不同风格的电商主图方案</p>
          <p>• 每套含促销文案 + 构图建议</p>
          <p>• 可在编辑器中二次调整文案</p>
        </div>
      </div>
    </div>
  );

  /* ═══════════════════ DETAIL PAGE Settings ═══════════════════ */
  const DetailPageSettings = () => (
    <div className="space-y-4">
      {/* Module Selection */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <LayoutList className="w-4 h-4 text-violet-500" />
          <span className="text-[13px] font-semibold text-slate-700">详情页模块</span>
        </div>
        <div className="p-4 space-y-2">
          {DETAIL_MODULES.map(({ id, label, icon: Icon, desc }) => (
            <button
              key={id}
              onClick={() => toggleModule(id)}
              className={cn(
                "w-full flex items-center gap-3 p-3 rounded-xl text-left transition-all",
                detailModules.includes(id)
                  ? "bg-violet-50 ring-1 ring-violet-200"
                  : "bg-slate-50/50 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <div className={cn(
                "w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-colors",
                detailModules.includes(id) ? "bg-violet-100" : "bg-slate-100"
              )}>
                <Icon className={cn("w-4 h-4", detailModules.includes(id) ? "text-violet-600" : "text-slate-400")} />
              </div>
              <div className="flex-1 min-w-0">
                <p className={cn("text-xs font-semibold", detailModules.includes(id) ? "text-violet-700" : "text-slate-600")}>{label}</p>
                <p className="text-[10px] text-slate-400">{desc}</p>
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
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Palette className="w-4 h-4 text-violet-500" />
          <span className="text-[13px] font-semibold text-slate-700">页面风格</span>
        </div>
        <div className="p-4 grid grid-cols-2 gap-2">
          {[
            { id: "modern", label: "现代简约", desc: "清爽专业" },
            { id: "creative", label: "创意排版", desc: "丰富多变" },
            { id: "premium", label: "高端大气", desc: "品牌质感" },
            { id: "cute", label: "活泼可爱", desc: "年轻潮流" },
          ].map(({ id, label, desc }) => (
            <button
              key={id}
              onClick={() => setDetailStyle(id)}
              className={cn(
                "rounded-xl p-3 text-left transition-all",
                detailStyle === id ? "ring-2 ring-violet-500 bg-violet-50" : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <p className={cn("text-xs font-semibold", detailStyle === id ? "text-violet-600" : "text-slate-700")}>{label}</p>
              <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
            </button>
          ))}
        </div>
      </div>

      <GenerateButton />

      <div className="bg-violet-50/60 rounded-xl p-4 ring-1 ring-violet-100/50">
        <p className="text-[11px] font-semibold text-violet-700 mb-2">将为你生成</p>
        <div className="space-y-1.5 text-[11px] text-violet-600/80">
          <p>• {detailModules.length} 个详情页模块（可自由组合）</p>
          <p>• 每个模块含配图 + 文案</p>
          <p>• 自动生成参数表格</p>
        </div>
      </div>
    </div>
  );

  /* ═══════════════════ VIDEO Settings ═══════════════════ */
  const VideoSettings = () => (
    <div className="space-y-4">
      {/* Duration */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Clock className="w-4 h-4 text-orange-500" />
          <span className="text-[13px] font-semibold text-slate-700">视频时长</span>
        </div>
        <div className="p-4 flex gap-2">
          {DURATION_OPTIONS.map(({ value, label, desc }) => (
            <button
              key={value}
              onClick={() => setVideoDuration(value)}
              className={cn(
                "flex-1 rounded-xl p-3 text-center transition-all",
                videoDuration === value
                  ? "ring-2 ring-orange-500 bg-orange-50"
                  : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <p className={cn("text-lg font-bold", videoDuration === value ? "text-orange-600" : "text-slate-700")}>{label}</p>
              <p className="text-[10px] text-slate-400 mt-0.5">{desc}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Scene Count */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Layers className="w-4 h-4 text-orange-500" />
          <span className="text-[13px] font-semibold text-slate-700">分镜数量</span>
          <span className="text-xs text-orange-600 font-bold ml-auto">{sceneCount} 个场景</span>
        </div>
        <div className="p-4">
          <input
            type="range" min={3} max={10} value={sceneCount}
            onChange={(e) => setSceneCount(Number(e.target.value))}
            className="w-full h-2 bg-slate-100 rounded-full appearance-none cursor-pointer accent-orange-500"
          />
          <div className="flex justify-between mt-1.5 text-[10px] text-slate-400">
            <span>3 场景</span><span>10 场景</span>
          </div>
        </div>
      </div>

      {/* Video Style */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Play className="w-4 h-4 text-orange-500" />
          <span className="text-[13px] font-semibold text-slate-700">视频节奏</span>
        </div>
        <div className="p-4 space-y-2">
          {VIDEO_STYLES.map(({ id, label, icon, desc }) => (
            <button
              key={id}
              onClick={() => setVideoStyle(id)}
              className={cn(
                "w-full flex items-center gap-3 p-3 rounded-xl text-left transition-all",
                videoStyle === id ? "bg-orange-50 ring-1 ring-orange-200" : "bg-slate-50/50 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <span className="text-lg">{icon}</span>
              <div className="flex-1">
                <p className={cn("text-xs font-semibold", videoStyle === id ? "text-orange-700" : "text-slate-600")}>{label}</p>
                <p className="text-[10px] text-slate-400">{desc}</p>
              </div>
              {videoStyle === id && <CheckCircle2 className="w-4 h-4 text-orange-500 flex-shrink-0" />}
            </button>
          ))}
        </div>
      </div>

      {/* Voice */}
      <div className="bg-white rounded-2xl shadow-sm ring-1 ring-slate-200/60 overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center gap-2">
          <Mic className="w-4 h-4 text-orange-500" />
          <span className="text-[13px] font-semibold text-slate-700">配音方式</span>
        </div>
        <div className="p-4 flex gap-2">
          {VOICE_OPTIONS.map(({ id, label, icon: VIcon }) => (
            <button
              key={id}
              onClick={() => setVoiceOption(id)}
              className={cn(
                "flex-1 flex flex-col items-center gap-1.5 p-3 rounded-xl transition-all",
                voiceOption === id ? "ring-2 ring-orange-500 bg-orange-50" : "bg-slate-50 ring-1 ring-slate-100 hover:ring-slate-200"
              )}
            >
              <VIcon className={cn("w-4 h-4", voiceOption === id ? "text-orange-600" : "text-slate-400")} />
              <p className={cn("text-[11px] font-medium", voiceOption === id ? "text-orange-700" : "text-slate-600")}>{label}</p>
            </button>
          ))}
        </div>
      </div>

      <GenerateButton />

      <div className="bg-orange-50/60 rounded-xl p-4 ring-1 ring-orange-100/50">
        <p className="text-[11px] font-semibold text-orange-700 mb-2">将为你生成</p>
        <div className="space-y-1.5 text-[11px] text-orange-600/80">
          <p>• {sceneCount} 个分镜场景（{videoDuration}s 视频）</p>
          <p>• 每个分镜含画面描述 + 转场效果</p>
          <p>• 完整配音文案 + 配乐建议</p>
        </div>
      </div>
    </div>
  );

  /* ═══════════════════ RENDER ═══════════════════ */
  return (
    <div className="min-h-[calc(100vh-64px)] bg-slate-50/80">
      {/* Tab Bar */}
      <div className="bg-white border-b border-slate-200/80 sticky top-[64px] z-30">
        <div className="max-w-[1120px] mx-auto px-5">
          <div className="flex items-center h-12 gap-6">
            <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded-lg">
              {TOOL_TABS.map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.key;
                return (
                  <button
                    key={tab.key}
                    onClick={() => setActiveTab(tab.key)}
                    className={cn(
                      "flex items-center gap-1.5 px-3.5 py-1.5 rounded-md text-[12px] font-medium transition-all",
                      active ? "bg-white text-slate-800 shadow-sm" : "text-slate-500 hover:text-slate-700"
                    )}
                  >
                    <Icon className="w-3.5 h-3.5" />{tab.label}
                  </button>
                );
              })}
            </div>
            <p className="text-[11px] text-slate-400 hidden sm:block">{currentTab.desc}</p>
            <div className="ml-auto">
              {user && (
                <div className="flex items-center gap-1.5 text-[12px] font-medium text-amber-700 bg-amber-50 px-2.5 py-1 rounded-full">
                  <Zap className="w-3 h-3" />{user.credits}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-[1120px] mx-auto px-5 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left - Upload + Selling Points (shared) */}
          <div className="lg:col-span-7 space-y-4">
            <UploadSection />
            <SellingPointsSection />
          </div>

          {/* Right - Tab-specific settings */}
          <div className="lg:col-span-5">
            {activeTab === "main_image" && <MainImageSettings />}
            {activeTab === "detail_page" && <DetailPageSettings />}
            {activeTab === "video" && <VideoSettings />}
          </div>
        </div>
      </div>
    </div>
  );
}
