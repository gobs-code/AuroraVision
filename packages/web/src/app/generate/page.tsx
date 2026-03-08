"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import {
  Upload, X, Sparkles, Image, FileText, Loader2,
  CheckCircle2, Zap, Monitor, Camera,
  Type, Film, Plus, ArrowRight,
  Layers, Play, Music, Mic, Clock,
  LayoutList, Hash, Palette, Target, FileImage,
  ChevronRight, Crown, Wand2,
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
const TOOL_TABS: { key: OutputType; label: string; icon: any; desc: string; badge?: string }[] = [
  { key: "main_image", label: "商品主图", icon: Image, desc: "AI 一键生成 5 套电商主图" },
  { key: "detail_page", label: "详情页", icon: FileText, desc: "AI 智能生成详情页模块" },
  { key: "video", label: "短视频", icon: Film, desc: "AI 生成产品展示视频", badge: "热门" },
];

/* ─── Style Config (matches backend 5 schemes) ─── */
const STYLE_PRESETS = [
  { name: "简约白底", icon: "🤍", desc: "干净专业", gradient: "from-gray-100 via-white to-gray-50" },
  { name: "场景化", icon: "🌿", desc: "生活氛围", gradient: "from-amber-100 via-orange-50 to-yellow-100" },
  { name: "轻奢感", icon: "✨", desc: "高端质感", gradient: "from-slate-800 via-gray-900 to-slate-900", dark: true },
  { name: "渐变色", icon: "🎨", desc: "时尚现代", gradient: "from-violet-200 via-pink-100 to-sky-200" },
  { name: "自然清新", icon: "🍃", desc: "户外自然", gradient: "from-emerald-100 via-green-50 to-lime-100" },
];

const DETAIL_MODULES = [
  { id: "hero", label: "首屏大图", icon: FileImage, desc: "吸引眼球的首屏设计", default: true },
  { id: "selling_point", label: "核心卖点", icon: Target, desc: "2-3 个卖点模块", default: true },
  { id: "params", label: "参数规格", icon: Hash, desc: "产品参数表格", default: true },
  { id: "scene", label: "使用场景", icon: Layers, desc: "场景化展示", default: true },
];

const DURATION_OPTIONS = [
  { value: 15, label: "15s", desc: "快节奏种草" },
  { value: 30, label: "30s", desc: "标准推荐" },
  { value: 60, label: "60s", desc: "深度展示" },
];

const VIDEO_STYLES = [
  { id: "product", label: "产品展示", icon: "📸", desc: "AI 自动生成环绕拍摄·产品特写视频", features: ["多角度展示", "场景自选", "智能配音"], iconBg: "bg-indigo-50" },
  { id: "presenter", label: "人物讲解", icon: "🎙️", desc: "AI 生成真人模特手持展示讲解视频", features: ["自动脚本", "多种人设", "展示方式"], iconBg: "bg-orange-50" },
  { id: "clone", label: "克隆翻拍", icon: "✨", desc: "分析爆款视频结构·AI 一键复刻同款效果", features: ["智能分镜", "一键复刻", "风格迁移"], tag: "HOT", iconBg: "bg-violet-50" },
];

const VOICE_OPTIONS = [
  { id: "female_warm", label: "温柔女声", icon: Mic },
  { id: "male_deep", label: "磁性男声", icon: Mic },
  { id: "female_young", label: "活力少女", icon: Mic },
  { id: "bgm_only", label: "纯音乐", icon: Music },
];

const PRESENTER_STYLES = [
  { id: "handheld", label: "手持展示", icon: "🤳", desc: "手持产品近距离展示" },
  { id: "desktop", label: "桌面讲解", icon: "🖥️", desc: "桌面摆放正面讲解" },
  { id: "halfbody", label: "半身出镜", icon: "🧑", desc: "半身入镜自然展示" },
];

const PRESENTER_ROLES = [
  { id: "pro_female", label: "职业女性", icon: "👩‍💼", desc: "专业干练" },
  { id: "fashion", label: "时尚达人", icon: "💃", desc: "潮流种草" },
  { id: "girl_next_door", label: "邻家女生", icon: "👧", desc: "亲和真实" },
  { id: "pro_male", label: "专业男士", icon: "👨‍💼", desc: "稳重可靠" },
];

const SCRIPT_SEGMENTS_INIT = [
  { key: "opening", label: "开场白", icon: "👋", placeholder: "嗨～大家好，今天给大家分享一款超好用的...", content: "", enabled: true },
  { key: "intro", label: "产品介绍", icon: "📦", placeholder: "这是一款XXX材质的...", content: "", enabled: true },
  { key: "highlights", label: "卖点讲解", icon: "⭐", placeholder: "它最大的亮点就是...第二个优点是...", content: "", enabled: true },
  { key: "demo", label: "使用演示", icon: "🤲", placeholder: "我来给大家演示一下，你看这个...", content: "", enabled: false },
  { key: "closing", label: "结尾引导", icon: "🛒", placeholder: "喜欢的宝宝赶紧拍，今天还有优惠...", content: "", enabled: true },
];

const QUICK_TAGS = [
  { label: "材质工艺", emoji: "🔧" },
  { label: "核心功能", emoji: "⚡" },
  { label: "使用场景", emoji: "🏠" },
  { label: "目标人群", emoji: "👥" },
  { label: "规格参数", emoji: "📐" },
];

/* ─── Section Header ─── */
function SectionHeader({ icon: Icon, title, extra }: { icon: any; title: string; extra?: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center gap-2.5">
        <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-violet-500/10 to-indigo-500/10 flex items-center justify-center">
          <Icon className="w-3.5 h-3.5 text-violet-600" />
        </div>
        <h3 className="text-[13px] font-semibold text-gray-800 tracking-tight">{title}</h3>
      </div>
      {extra}
    </div>
  );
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
  const [activeTab, setActiveTab] = useState<OutputType>("main_image");
  const [detailModules, setDetailModules] = useState<string[]>(DETAIL_MODULES.map(m => m.id));
  const [detailStyle, setDetailStyle] = useState("modern");
  const [videoDuration, setVideoDuration] = useState(30);
  const [videoModeSelected, setVideoModeSelected] = useState(false);
  const [videoStyle, setVideoStyle] = useState("");
  const [voiceOption, setVoiceOption] = useState("female_warm");
  const [sceneCount, setSceneCount] = useState(6);
  const [presenterStyle, setPresenterStyle] = useState("handheld");
  const [presenterRole, setPresenterRole] = useState("pro_female");
  const [scriptSegments, setScriptSegments] = useState(SCRIPT_SEGMENTS_INIT.map(s => ({ ...s })));
  const [scriptFilling, setScriptFilling] = useState(false);
  const [scriptFilledIdx, setScriptFilledIdx] = useState(-1);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeProgress, setAnalyzeProgress] = useState(0);
  const analyzeAbortRef = useRef<AbortController | null>(null);
  const analyzeTimerRef = useRef<NodeJS.Timeout | null>(null);

  // Clone mode state
  const [cloneVideoUrl, setCloneVideoUrl] = useState("");
  const [cloneAnalyzing, setCloneAnalyzing] = useState(false);
  const [cloneAnalyzed, setCloneAnalyzed] = useState(false);
  const [cloneTaskId, setCloneTaskId] = useState("");
  const [cloneShots, setCloneShots] = useState<any[]>([]);
  const [cloneTotalShots, setCloneTotalShots] = useState(0);
  const [cloneEstimatedCredits, setCloneEstimatedCredits] = useState(0);
  const [cloneSceneStyle, setCloneSceneStyle] = useState("简约白底");

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (!user) {
      toast.error("请先登录后再上传图片");
      router.push("/login");
      return;
    }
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

  /* ─── Clone Mode Functions ─── */
  const startCloneAnalysis = async () => {
    if (!user) { router.push("/login"); return; }
    if (!cloneVideoUrl.trim()) { toast.error("请输入视频链接"); return; }
    const taskId = crypto.randomUUID();
    setCloneAnalyzing(true);
    setCloneAnalyzed(false);
    setCloneTaskId(taskId);
    setCloneShots([]);
    try {
      const res = await api.http.post("/api/video-clone/analyze", {
        task_id: taskId, video_url: cloneVideoUrl,
      });
      // Poll for analysis completion
      const poll = async () => {
        try {
          const { data } = await api.http.get(`/api/video-clone/analyze/${taskId}`);
          if (data.status === "analyzed") {
            setCloneAnalyzing(false);
            setCloneAnalyzed(true);
            setCloneShots(data.shots || []);
            setCloneTotalShots(data.total_shots || 0);
            setCloneEstimatedCredits(data.estimated_credits || 0);
          } else if (data.status === "failed") {
            setCloneAnalyzing(false);
            toast.error(data.message || "分析失败");
          } else {
            setTimeout(poll, 2000);
          }
        } catch { setTimeout(poll, 3000); }
      };
      poll();
    } catch (e: any) {
      setCloneAnalyzing(false);
      toast.error(e?.response?.data?.detail || "分析请求失败");
    }
  };

  const handleCloneGenerate = async () => {
    if (!user || !cloneAnalyzed || !cloneTaskId) return;
    setGenerating(true);
    updateCredits(user.credits - cloneEstimatedCredits);
    router.push(`/result/${cloneTaskId}`);
    try {
      await api.http.post("/api/video-clone/generate", {
        task_id: cloneTaskId,
        product_images: images.filter(i => i.url).map(i => i.url),
        product_info: sellingPoints,
        scene_style: cloneSceneStyle,
      });
    } catch {}
  };

  /* ─── Click → immediately redirect, fire API in background ─── */
  const [generating, setGenerating] = useState(false);
  const handleGenerate = () => {
    if (!user) { router.push("/login"); return; }
    if (images.length === 0) { toast.error("请先上传商品图片"); return; }
    if (images.some((img) => img.uploading)) { toast.error("请等待图片上传完成"); return; }
    setGenerating(true);

    const clientTaskId = crypto.randomUUID();
    updateCredits(user.credits - GENERATE_COST);
    router.push(`/result/${clientTaskId}`);

    api.createTask({
      task_id: clientTaskId,
      images: images.map((i) => i.url),
      selling_points: sellingPoints, style,
      platform: actualPlatform,
      output_types: [activeTab],
      ...(activeTab === "detail_page" && {
        detail_modules: detailModules,
        detail_style: detailStyle,
      }),
      ...(activeTab === "video" && {
        video_duration: videoDuration,
        video_style: videoStyle,
        voice_option: voiceOption,
        scene_count: sceneCount,
        ...(videoStyle === "presenter" && {
          presenter_style: presenterStyle,
          presenter_role: presenterRole,
          script_segments: scriptSegments.filter(s => s.enabled && s.content).map(s => ({ key: s.key, label: s.label, content: s.content })),
          selling_points: scriptSegments.filter(s => s.enabled && s.content).map(s => `【${s.label}】${s.content}`).join("\n"),
        }),
      }),
    }).catch(() => {});
  };

  const canGenerate = images.length > 0 && !images.some(i => i.uploading);
  const toggleModule = (id: string) => setDetailModules(prev => prev.includes(id) ? prev.filter(m => m !== id) : [...prev, id]);

  const startAnalyze = useCallback(() => {
    const urls = images.filter(i => i.url && !i.uploading).map(i => i.url);
    if (!urls.length || !user || sellingPoints.trim()) return;

    // Abort previous
    if (analyzeAbortRef.current) analyzeAbortRef.current.abort();
    if (analyzeTimerRef.current) clearInterval(analyzeTimerRef.current);

    const abort = new AbortController();
    analyzeAbortRef.current = abort;
    setAnalyzing(true);
    setAnalyzeProgress(0);

    // Fake progress animation
    let p = 0;
    analyzeTimerRef.current = setInterval(() => {
      if (p < 60) p += 8;
      else if (p < 85) p += 2;
      else if (p < 92) p += 0.5;
      if (p > 92) p = 92;
      setAnalyzeProgress(Math.round(p));
    }, 300);

    api.analyzeImage(urls).then(data => {
      if (!abort.signal.aborted && data.selling_points) {
        setAnalyzeProgress(100);
        setTimeout(() => {
          setSellingPoints(prev => prev.trim() ? prev : data.selling_points);
        }, 200);
      }
    }).catch(() => {}).finally(() => {
      if (analyzeTimerRef.current) clearInterval(analyzeTimerRef.current);
      analyzeTimerRef.current = null;
      analyzeAbortRef.current = null;
      setAnalyzing(false);
      setAnalyzeProgress(0);
    });
  }, [images, user, sellingPoints]);

  // ── AI 自动分析 → 生成讲解脚本（逐段填充动画）──
  const fillTimersRef = useRef<NodeJS.Timeout[]>([]);
  const startAnalyzeScript = useCallback(() => {
    const urls = images.filter(i => i.url && !i.uploading).map(i => i.url);
    if (!urls.length || !user) return;
    const hasContent = scriptSegments.some(s => s.content);
    if (hasContent) return;

    if (analyzeAbortRef.current) analyzeAbortRef.current.abort();
    if (analyzeTimerRef.current) clearInterval(analyzeTimerRef.current);
    fillTimersRef.current.forEach(t => clearTimeout(t));
    fillTimersRef.current = [];

    const abort = new AbortController();
    analyzeAbortRef.current = abort;
    setAnalyzing(true);
    setAnalyzeProgress(0);
    setScriptFilling(false);
    setScriptFilledIdx(-1);

    let p = 0;
    analyzeTimerRef.current = setInterval(() => {
      if (p < 60) p += 8;
      else if (p < 85) p += 2;
      else if (p < 92) p += 0.5;
      if (p > 92) p = 92;
      setAnalyzeProgress(Math.round(p));
    }, 300);

    api.analyzeImage(urls, "presenter_script").then(data => {
      if (abort.signal.aborted) return;
      setAnalyzeProgress(100);
      if (analyzeTimerRef.current) clearInterval(analyzeTimerRef.current);

      const sp = data.selling_points || "";
      const scriptData = data.script_segments || null;

      // 生成填充内容
      let fillMap: Record<string, string> = {};
      if (scriptData && typeof scriptData === "object") {
        fillMap = scriptData;
      } else if (sp) {
        const points = sp.split(/[,，;；\n]+/).filter(Boolean);
        fillMap = {
          opening: "大家好，今天给大家推荐一款好物",
          intro: points.slice(0, 2).join("，"),
          highlights: points.slice(2, -1).map((pt: string, i: number) => `${i + 1}. ${pt.trim()}`).join("\n") || points.join("，"),
          closing: "喜欢的朋友赶紧下单，数量有限",
        };
      }

      setTimeout(() => {
        setAnalyzing(false);
        setAnalyzeProgress(0);
        setScriptFilling(true);
        setScriptFilledIdx(-1);

        const segs = scriptSegments.filter(s => s.enabled);
        let delay = 0;
        segs.forEach((seg, i) => {
          const content = fillMap[seg.key] || "";
          if (!content) return;
          delay += 400;
          const timer = setTimeout(() => {
            setScriptFilledIdx(i);
            // 打字机效果
            const chars = content.split("");
            let charIdx = 0;
            const typeInterval = setInterval(() => {
              charIdx += 2;
              if (charIdx >= chars.length) {
                clearInterval(typeInterval);
                setScriptSegments(prev => prev.map(s => s.key === seg.key ? { ...s, content } : s));
                if (i === segs.length - 1) {
                  setTimeout(() => {
                    setScriptFilling(false);
                    setScriptFilledIdx(-1);
                  }, 300);
                }
              } else {
                const partial = chars.slice(0, charIdx).join("");
                setScriptSegments(prev => prev.map(s => s.key === seg.key ? { ...s, content: partial } : s));
              }
            }, 30);
          }, delay);
          fillTimersRef.current.push(timer);
        });
        if (delay === 0) {
          setScriptFilling(false);
          setScriptFilledIdx(-1);
        }
      }, 300);
    }).catch(() => {}).finally(() => {
      analyzeAbortRef.current = null;
      if (!scriptFilling) {
        if (analyzeTimerRef.current) clearInterval(analyzeTimerRef.current);
        analyzeTimerRef.current = null;
      }
    });
  }, [images, user, scriptSegments, scriptFilling]);

  useEffect(() => {
    const allDone = images.length > 0 && images.every(i => i.url && !i.uploading);
    if (allDone && !analyzing) {
      if (videoStyle === "presenter") {
        const hasContent = scriptSegments.some(s => s.content);
        if (!hasContent && !scriptFilling) startAnalyzeScript();
      } else if (!sellingPoints.trim()) {
        startAnalyze();
      }
    }
  }, [images.map(i => i.url + i.uploading).join(','), analyzing, sellingPoints, videoStyle, startAnalyze, startAnalyzeScript, scriptFilling]);

  /* ═══════════════════ RENDER ═══════════════════ */
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-gray-50/80 to-violet-50/30">

      {/* ─── Tab Header ─── */}
      <div className="bg-gradient-to-b from-violet-50/40 to-transparent">
        <div className="max-w-6xl mx-auto px-4 sm:px-8 pt-3 sm:pt-8 pb-1 sm:pb-2">
          {/* Tabs - 更紧凑 */}
          <div className="flex items-center gap-0.5 sm:gap-3 overflow-x-auto no-scrollbar">
            {TOOL_TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => {
                    setActiveTab(tab.key);
                    if (tab.key === "video") {
                      setVideoModeSelected(false);
                      setVideoStyle("");
                    }
                    const allDone = images.length > 0 && images.every(i => i.url && !i.uploading);
                    if (allDone && !analyzing && !sellingPoints.trim()) {
                      setTimeout(() => startAnalyze(), 100);
                    }
                  }}
                  className={cn(
                    "flex items-center gap-1.5 px-3 sm:px-5 py-2 sm:py-3 rounded-xl sm:rounded-2xl text-xs sm:text-sm font-medium transition-all duration-200 flex-shrink-0 whitespace-nowrap",
                    active
                      ? "bg-white text-gray-900 shadow-md ring-1 ring-black/[0.04]"
                      : "text-gray-400 hover:text-gray-600 hover:bg-white/50"
                  )}
                >
                  <Icon className={cn("w-3.5 h-3.5 sm:w-[18px] sm:h-[18px]", active ? "text-violet-600" : "")} />
                  <span>{tab.label}</span>
                  {tab.badge && (
                    <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-gradient-to-r from-orange-400 to-rose-400 text-white">{tab.badge}</span>
                  )}
                </button>
              );
            })}
          </div>

          {/* Subtitle */}
          <p className="text-[11px] sm:text-xs text-gray-400 mt-1.5 sm:mt-3 ml-1">
            {TOOL_TABS.find(t => t.key === activeTab)?.desc}
          </p>
        </div>
      </div>

      {/* ─── Main Content ─── */}
      <div className="max-w-6xl mx-auto px-4 sm:px-8 py-4 sm:py-6 space-y-4 sm:space-y-5">

        {/* ═══ Video: Mode Indicator (top, full width) ═══ */}
        {activeTab === "video" && videoModeSelected && (
          <div
            onClick={() => { setVideoModeSelected(false); setVideoStyle(""); }}
            className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm px-5 py-3.5 flex items-center cursor-pointer hover:bg-gray-50/80 transition-colors"
          >
            <span className="text-xl mr-2.5">{VIDEO_STYLES.find(v => v.id === videoStyle)?.icon}</span>
            <span className="text-sm font-semibold text-gray-900 flex-1">{VIDEO_STYLES.find(v => v.id === videoStyle)?.label}</span>
            <span className="text-xs text-violet-500 font-medium">切换模式</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">

          {/* ═══ Left Column: Upload + Selling Points (3/5) ═══ */}
          {(activeTab !== "video" || (videoModeSelected && videoStyle !== "clone")) && (
          <div className="lg:col-span-3 flex flex-col gap-5">

            {/* Upload Card */}
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-4 sm:p-5">
              <SectionHeader
                icon={Camera}
                title="商品图片"
                extra={
                  <div className={cn(
                    "text-[11px] font-bold px-2.5 py-1 rounded-lg tracking-wide",
                    images.length > 0
                      ? "bg-gradient-to-r from-violet-500 to-indigo-500 text-white"
                      : "bg-gray-100 text-gray-400"
                  )}>
                    {images.length} / 5
                  </div>
                }
              />

              {images.length === 0 ? (
                <div
                  {...getRootProps()}
                  className={cn(
                    "relative border-2 border-dashed rounded-2xl cursor-pointer transition-all duration-300 group overflow-hidden",
                    "py-10 sm:py-14 flex flex-col items-center justify-center",
                    isDragActive
                      ? "border-violet-400 bg-violet-50/50"
                      : "border-gray-200/80 hover:border-violet-300 hover:bg-violet-50/20"
                  )}
                >
                  <input {...getInputProps()} />
                  <div className={cn(
                    "w-16 h-16 rounded-2xl flex items-center justify-center mb-4 transition-all duration-300",
                    isDragActive
                      ? "bg-gradient-to-br from-violet-100 to-indigo-100 shadow-lg shadow-violet-200/50"
                      : "bg-gradient-to-br from-gray-50 to-gray-100 group-hover:from-violet-50 group-hover:to-indigo-50 group-hover:shadow-lg group-hover:shadow-violet-200/30"
                  )}>
                    <Upload className={cn(
                      "w-7 h-7 transition-all duration-300",
                      isDragActive ? "text-violet-500 scale-110" : "text-gray-300 group-hover:text-violet-400"
                    )} />
                  </div>
                  <p className="text-sm font-medium text-gray-600 mb-1">
                    {isDragActive ? "松开上传" : "点击或拖拽上传商品图片"}
                  </p>
                  <p className="text-xs text-gray-400">
                    最多 5 张，建议高清白底图效果更佳
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-5 gap-3">
                  {images.map((img, i) => (
                    <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-black/[0.04] shadow-sm">
                      <img src={img.preview} alt="" className="w-full h-full object-cover" />
                      {img.uploading ? (
                        <div className="absolute inset-0 bg-black/30 backdrop-blur-[3px] flex items-center justify-center">
                          <Loader2 className="w-5 h-5 text-white animate-spin" />
                        </div>
                      ) : (
                        <div className="absolute top-1.5 right-1.5">
                          <div className="w-5 h-5 rounded-full bg-gradient-to-br from-emerald-400 to-green-500 flex items-center justify-center shadow-sm shadow-emerald-200">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        </div>
                      )}
                      <button
                        onClick={() => removeImage(i)}
                        className="absolute inset-0 bg-gradient-to-t from-black/50 via-black/20 to-transparent flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all duration-200"
                      >
                        <div className="w-8 h-8 rounded-full bg-white/20 backdrop-blur-sm flex items-center justify-center">
                          <X className="w-4 h-4 text-white" />
                        </div>
                      </button>
                    </div>
                  ))}
                  {images.length < 5 && (
                    <div
                      {...getRootProps()}
                      className="aspect-square rounded-xl border-2 border-dashed border-gray-200 hover:border-violet-300 hover:bg-violet-50/30 flex items-center justify-center cursor-pointer transition-all duration-200 group"
                    >
                      <input {...getInputProps()} />
                      <Plus className="w-5 h-5 text-gray-300 group-hover:text-violet-400 transition-colors" />
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* ── 人物讲解：分段式脚本编辑器 ── */}
            {activeTab === "video" && videoStyle === "presenter" && (
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-4 sm:p-5 flex-1 flex flex-col">
              <SectionHeader
                icon={Type}
                title="讲解脚本"
                extra={<span className="text-[11px] text-gray-400 bg-gray-50 px-2.5 py-1 rounded-lg">按段落组织</span>}
              />

              {/* AI 脚本生成进度条 */}
              {analyzing && (
                <div className="mb-3 p-3 bg-gradient-to-r from-violet-50 to-indigo-50 rounded-xl">
                  <div className="flex items-center justify-between mb-1.5">
                    <div className="flex items-center gap-2">
                      <div className="w-2.5 h-2.5 rounded-full bg-violet-500 animate-pulse" />
                      <span className="text-xs text-violet-600 font-medium">AI 正在生成讲解脚本...</span>
                    </div>
                    <span className="text-xs text-violet-400 font-semibold">{analyzeProgress}%</span>
                  </div>
                  <div className="h-1.5 bg-violet-100 rounded-full overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-violet-500 to-indigo-500 rounded-full transition-all duration-300" style={{ width: `${analyzeProgress}%` }} />
                  </div>
                </div>
              )}

              <div className="flex flex-col gap-2.5 flex-1">
                {scriptSegments.map((seg, idx) => {
                  const enabledSegs = scriptSegments.filter(s => s.enabled);
                  const enabledIdx = enabledSegs.findIndex(s => s.key === seg.key);
                  const isActiveFill = scriptFilling && scriptFilledIdx === enabledIdx;
                  const isFilled = scriptFilling && scriptFilledIdx >= enabledIdx && enabledIdx >= 0;
                  return (
                  <div
                    key={seg.key}
                    className={cn(
                      "rounded-xl border transition-all duration-300",
                      seg.enabled ? "border-violet-100 bg-white" : "border-gray-100 bg-gray-50/60 opacity-50",
                      isActiveFill && "border-violet-400 ring-2 ring-violet-200/50 shadow-md shadow-violet-100/30",
                      isFilled && !isActiveFill && "border-violet-200"
                    )}
                    style={isFilled ? { animation: "segSlideIn 0.4s ease forwards" } : undefined}
                  >
                    <div
                      className="flex items-center justify-between px-3.5 py-2.5 cursor-pointer"
                      onClick={() => {
                        if (scriptFilling) return;
                        const next = [...scriptSegments];
                        next[idx] = { ...next[idx], enabled: !next[idx].enabled, content: next[idx].enabled ? "" : next[idx].content };
                        setScriptSegments(next);
                      }}
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-base">{seg.icon}</span>
                        <span className={cn("text-sm font-semibold", seg.enabled ? "text-gray-800" : "text-gray-400")}>{seg.label}</span>
                        {isActiveFill && <span className="text-sm animate-bounce">✍️</span>}
                        {isFilled && !isActiveFill && seg.content && <span className="text-xs text-emerald-500 font-semibold">✓</span>}
                      </div>
                      {!scriptFilling ? (
                        <div className={cn("w-8 h-4 rounded-full relative transition-all", seg.enabled ? "bg-violet-500" : "bg-gray-300")}>
                          <div className={cn("w-3.5 h-3.5 rounded-full bg-white absolute top-[1px] transition-all", seg.enabled ? "left-[17px]" : "left-[1px]")} />
                        </div>
                      ) : null}
                    </div>
                    {seg.enabled && (
                      <div className="px-3.5 pb-3">
                        <textarea
                          value={seg.content}
                          onChange={(e) => {
                            if (scriptFilling) return;
                            const next = [...scriptSegments];
                            next[idx] = { ...next[idx], content: e.target.value };
                            setScriptSegments(next);
                          }}
                          placeholder={seg.placeholder}
                          disabled={scriptFilling}
                          className={cn(
                            "w-full min-h-[3.5rem] rounded-lg border px-3 py-2.5 text-sm text-gray-700 placeholder:text-gray-300 outline-none resize-none transition-all",
                            isActiveFill
                              ? "bg-violet-50/60 border-violet-200 ring-1 ring-violet-100"
                              : "bg-violet-50/40 border-violet-100/50 focus:border-violet-200 focus:ring-1 focus:ring-violet-100"
                          )}
                          rows={2}
                        />
                      </div>
                    )}
                  </div>
                  );
                })}
              </div>
              <div className="flex items-center gap-1.5 mt-3 px-1">
                <span className="text-xs">💡</span>
                <span className="text-[11px] text-gray-400">{scriptFilling ? "AI 正在填充脚本，请稍候..." : "关闭不需要的段落，AI会自动跳过"}</span>
              </div>
            </div>
            )}

            {/* ── 卖点/文案（非讲解模式）── */}
            {(activeTab !== "video" || videoStyle !== "presenter") && (
            <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-4 sm:p-5 flex-1 flex flex-col">
              <SectionHeader
                icon={Type}
                title={activeTab === "video" ? "视频文案要点" : "商品卖点"}
                extra={<span className="text-[11px] text-gray-400 bg-gray-50 px-2.5 py-1 rounded-lg">选填</span>}
              />

              {analyzing && (
                <div className="mb-3">
                  <div className="flex items-center gap-2 mb-1.5">
                    <div className="w-4 h-4 rounded-full bg-violet-100 flex items-center justify-center">
                      <Sparkles className="w-2.5 h-2.5 text-violet-500 animate-pulse" />
                    </div>
                    <span className="text-xs text-violet-600 font-medium">AI 正在分析商品特征...</span>
                    <span className="text-xs text-violet-400 ml-auto">{analyzeProgress}%</span>
                  </div>
                  <div className="h-1.5 bg-violet-100 rounded-full overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-violet-500 to-indigo-500 rounded-full transition-all duration-300" style={{ width: `${analyzeProgress}%` }} />
                  </div>
                </div>
              )}

              <textarea
                value={sellingPoints}
                onChange={(e) => {
                  setSellingPoints(e.target.value);
                  if (analyzing && analyzeAbortRef.current) {
                    analyzeAbortRef.current.abort();
                  }
                }}
                placeholder={activeTab === "video"
                  ? "描述视频要突出的卖点，如：轻量化设计仅280g，缓震回弹GEL技术..."
                  : "输入商品核心卖点，如：304不锈钢材质，大容量1.5L，12小时保温..."
                }
                className="w-full flex-1 min-h-[7rem] rounded-xl border border-gray-100 bg-gray-50/50 px-4 py-3.5 text-sm text-gray-700 placeholder:text-gray-300 focus:border-violet-200 focus:ring-2 focus:ring-violet-100 focus:bg-white outline-none resize-none transition-all duration-200"
              />

              <div className="flex flex-wrap gap-1.5 mt-3">
                {QUICK_TAGS.map(({ label, emoji }) => (
                  <button
                    key={label}
                    onClick={() => setSellingPoints((s) => s + (s ? "，" : "") + label + "：")}
                    className="text-[11px] text-gray-500 bg-gray-50/80 hover:bg-violet-50 hover:text-violet-600 px-3 py-1.5 rounded-lg transition-all duration-200 ring-1 ring-gray-100/80 hover:ring-violet-200/60"
                  >
                    {emoji} {label}
                  </button>
                ))}
              </div>
            </div>
            )}

          </div>
          )}

          {/* ═══ Right Column: Settings (2/5) ═══ */}
          <div className={cn(
            "flex flex-col gap-5",
            (activeTab === "video" && !videoModeSelected) || (activeTab === "video" && videoStyle === "clone") ? "lg:col-span-5" : "lg:col-span-2"
          )}>

            {/* ── Main Image Settings ── */}
            {activeTab === "main_image" && (
              <>
                {/* Style */}
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Palette} title="主图风格" />
                  <div className="grid grid-cols-2 gap-2.5">
                    {STYLE_PRESETS.map((s) => (
                      <button
                        key={s.name}
                        onClick={() => setStyle(s.name)}
                        className={cn(
                          "relative rounded-xl overflow-hidden text-left transition-all duration-200 group",
                          style === s.name
                            ? "ring-2 ring-violet-500 shadow-md shadow-violet-500/10"
                            : "ring-1 ring-gray-100/80 hover:ring-gray-200 hover:shadow-sm"
                        )}
                      >
                        <div className={cn("h-14 w-full bg-gradient-to-br", s.gradient)} />
                        <div className="px-3 py-2.5 bg-white">
                          <p className="text-xs font-semibold text-gray-700">{s.icon} {s.name}</p>
                          <p className="text-[10px] text-gray-400 mt-0.5">{s.desc}</p>
                        </div>
                        {style === s.name && (
                          <div className="absolute top-2 right-2 w-5 h-5 rounded-full bg-gradient-to-br from-violet-500 to-indigo-500 flex items-center justify-center shadow-sm">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        )}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Platform - grows to fill remaining height */}
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5 flex-1">
                  <SectionHeader icon={Monitor} title="投放平台" />
                  <div className="flex flex-wrap gap-2">
                    {PLATFORMS.map((p) => (
                      <button
                        key={p}
                        onClick={() => setPlatform(p)}
                        className={cn(
                          "px-3.5 py-2 rounded-xl text-[11px] font-medium transition-all duration-200",
                          platform === p
                            ? "bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-sm shadow-violet-500/20"
                            : "bg-gray-50/80 text-gray-600 hover:bg-violet-50 hover:text-violet-600 ring-1 ring-gray-100/80 hover:ring-violet-200/60"
                        )}
                      >
                        {p}
                      </button>
                    ))}
                  </div>
                  {platform === "自定义" && (
                    <div className="mt-3 flex items-center gap-2.5 p-3 bg-gray-50/80 rounded-xl ring-1 ring-gray-100/60">
                      <input type="number" value={customWidth} onChange={(e) => setCustomWidth(e.target.value)} className="w-20 px-2.5 py-1.5 rounded-lg border border-gray-200 text-xs text-center outline-none focus:border-violet-400 focus:ring-1 focus:ring-violet-100 bg-white" />
                      <span className="text-gray-300 text-xs font-medium">×</span>
                      <input type="number" value={customHeight} onChange={(e) => setCustomHeight(e.target.value)} className="w-20 px-2.5 py-1.5 rounded-lg border border-gray-200 text-xs text-center outline-none focus:border-violet-400 focus:ring-1 focus:ring-violet-100 bg-white" />
                      <span className="text-[11px] text-gray-400 font-medium">px</span>
                    </div>
                  )}
                </div>
              </>
            )}

            {/* ── Detail Page Settings ── */}
            {activeTab === "detail_page" && (
              <>
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader
                    icon={LayoutList}
                    title="详情页模块"
                    extra={
                      <span className="text-[11px] font-bold text-violet-600 bg-violet-50 px-2.5 py-1 rounded-lg">
                        {detailModules.length} 已选
                      </span>
                    }
                  />
                  <div className="space-y-2">
                    {DETAIL_MODULES.map(({ id, label, icon: Icon, desc }) => {
                      const active = detailModules.includes(id);
                      return (
                        <button
                          key={id}
                          onClick={() => toggleModule(id)}
                          className={cn(
                            "w-full flex items-center gap-3 p-3 rounded-xl text-left transition-all duration-200",
                            active
                              ? "bg-violet-50/70 ring-1 ring-violet-200/80"
                              : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80 hover:bg-gray-50"
                          )}
                        >
                          <div className={cn(
                            "w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-all",
                            active
                              ? "bg-gradient-to-br from-violet-500 to-indigo-500 shadow-sm shadow-violet-300/40"
                              : "bg-gray-200/80"
                          )}>
                            <Icon className={cn("w-3.5 h-3.5", active ? "text-white" : "text-gray-400")} />
                          </div>
                          <div className="flex-1 min-w-0">
                            <p className={cn("text-xs font-semibold", active ? "text-violet-700" : "text-gray-600")}>{label}</p>
                            <p className="text-[10px] text-gray-400 mt-0.5">{desc}</p>
                          </div>
                          <div className={cn(
                            "w-5 h-5 rounded-md flex items-center justify-center transition-all",
                            active ? "bg-gradient-to-br from-violet-500 to-indigo-500" : "bg-gray-200/60 ring-1 ring-gray-200/80"
                          )}>
                            {active && <CheckCircle2 className="w-3 h-3 text-white" />}
                          </div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Palette} title="页面风格" />
                  <div className="grid grid-cols-2 gap-2">
                    {[
                      { id: "modern", label: "现代简约", emoji: "🎨" },
                      { id: "creative", label: "创意排版", emoji: "🌈" },
                      { id: "premium", label: "高端大气", emoji: "💎" },
                      { id: "cute", label: "活泼可爱", emoji: "🌸" },
                      { id: "tech", label: "科技感", emoji: "🔮" },
                      { id: "natural", label: "自然清新", emoji: "🍃" },
                    ].map(({ id, label, emoji }) => (
                      <button
                        key={id}
                        onClick={() => setDetailStyle(id)}
                        className={cn(
                          "rounded-xl p-3 text-left transition-all duration-200",
                          detailStyle === id
                            ? "ring-2 ring-violet-500 bg-violet-50/80 shadow-sm shadow-violet-500/10"
                            : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80 hover:bg-gray-50"
                        )}
                      >
                        <span className="text-lg">{emoji}</span>
                        <p className={cn("text-xs font-semibold mt-1.5", detailStyle === id ? "text-violet-600" : "text-gray-700")}>{label}</p>
                      </button>
                    ))}
                  </div>
                </div>
              </>
            )}

            {/* ── Video Settings ── */}
            {activeTab === "video" && !videoModeSelected && (
              <div className="lg:col-span-2 flex flex-col gap-3">
                {VIDEO_STYLES.map((vs) => (
                  <button
                    key={vs.id}
                    onClick={() => { setVideoStyle(vs.id); setVideoModeSelected(true); }}
                    className={cn(
                      "flex items-center gap-4 rounded-2xl p-5 text-left transition-all duration-150 active:scale-[0.98]",
                      vs.id === "product" && "bg-gradient-to-r from-indigo-50/60 via-violet-50/30 to-white",
                      vs.id === "presenter" && "bg-gradient-to-r from-amber-50/60 via-orange-50/30 to-white",
                      vs.id === "clone" && "bg-gradient-to-r from-violet-50/60 via-purple-50/30 to-white",
                    )}
                  >
                    <div className="w-12 h-12 rounded-xl bg-white/70 flex items-center justify-center text-2xl flex-shrink-0">
                      {vs.icon}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-0.5">
                        <span className="text-sm font-bold text-gray-800">{vs.label}</span>
                        {vs.tag && (
                          <span className="text-[9px] font-bold text-white bg-gradient-to-r from-rose-500 to-pink-500 px-1.5 py-0.5 rounded-md">{vs.tag}</span>
                        )}
                      </div>
                      <p className="text-[11px] text-gray-400 mb-1.5 leading-relaxed">{vs.desc}</p>
                      <div className="flex gap-1.5 flex-wrap">
                        {vs.features.map((f) => (
                          <span key={f} className="text-[10px] text-gray-500 bg-white/60 px-2 py-0.5 rounded-md">{f}</span>
                        ))}
                      </div>
                    </div>
                    <ChevronRight className="w-4 h-4 text-gray-300 flex-shrink-0" />
                  </button>
                ))}
              </div>
            )}

            {activeTab === "video" && videoModeSelected && (
              <>
                {/* Product Mode: Scene Style */}
                {videoStyle === "product" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Palette} title="场景风格" />
                  <div className="grid grid-cols-2 gap-2.5">
                    {STYLE_PRESETS.map((s) => (
                      <button
                        key={s.name}
                        onClick={() => setStyle(s.name)}
                        className={cn(
                          "relative rounded-xl overflow-hidden text-left transition-all duration-200 group",
                          style === s.name
                            ? "ring-2 ring-violet-500 shadow-md shadow-violet-500/10"
                            : "ring-1 ring-gray-100/80 hover:ring-gray-200 hover:shadow-sm"
                        )}
                      >
                        <div className={cn("h-10 w-full bg-gradient-to-br", s.gradient)} />
                        <div className="px-3 py-2 bg-white">
                          <p className="text-xs font-semibold text-gray-700">{s.icon} {s.name}</p>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
                )}

                {/* Presenter Mode: Display Style */}
                {videoStyle === "presenter" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Camera} title="展示方式" />
                  <div className="flex gap-2">
                    {PRESENTER_STYLES.map(({ id, label, icon, desc }) => (
                      <button
                        key={id}
                        onClick={() => setPresenterStyle(id)}
                        className={cn(
                          "flex-1 rounded-xl p-3 text-center transition-all duration-200",
                          presenterStyle === id
                            ? "ring-2 ring-violet-500 bg-violet-50/80 shadow-sm shadow-violet-500/10"
                            : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80"
                        )}
                      >
                        <span className="text-xl block">{icon}</span>
                        <p className={cn("text-[11px] font-semibold mt-1.5", presenterStyle === id ? "text-violet-600" : "text-gray-600")}>{label}</p>
                        <p className="text-[10px] text-gray-400">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>
                )}

                {/* Presenter Mode: Character Role */}
                {videoStyle === "presenter" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Crown} title="人物形象" />
                  <div className="grid grid-cols-2 gap-2">
                    {PRESENTER_ROLES.map(({ id, label, icon, desc }) => (
                      <button
                        key={id}
                        onClick={() => setPresenterRole(id)}
                        className={cn(
                          "flex items-center gap-2.5 p-3 rounded-xl text-left transition-all duration-200",
                          presenterRole === id
                            ? "ring-2 ring-violet-500 bg-violet-50/80 shadow-sm shadow-violet-500/10"
                            : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80"
                        )}
                      >
                        <span className="text-xl flex-shrink-0">{icon}</span>
                        <div>
                          <p className={cn("text-[11px] font-semibold", presenterRole === id ? "text-violet-600" : "text-gray-600")}>{label}</p>
                          <p className="text-[10px] text-gray-400">{desc}</p>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
                )}

                {/* Duration (non-clone) */}
                {videoStyle !== "clone" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Clock} title="视频时长" />
                  <div className="flex gap-2">
                    {DURATION_OPTIONS.map(({ value, label, desc }) => (
                      <button
                        key={value}
                        onClick={() => setVideoDuration(value)}
                        className={cn(
                          "flex-1 rounded-xl p-3.5 text-center transition-all duration-200",
                          videoDuration === value
                            ? "ring-2 ring-violet-500 bg-violet-50/80 shadow-sm shadow-violet-500/10"
                            : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80"
                        )}
                      >
                        <p className={cn("text-lg font-bold", videoDuration === value ? "text-violet-600" : "text-gray-600")}>{label}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{desc}</p>
                      </button>
                    ))}
                  </div>
                </div>
                )}

                {/* Scene Count (non-clone) */}
                {videoStyle !== "clone" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader
                    icon={Layers}
                    title="分镜数量"
                    extra={<span className="text-xs font-bold text-violet-600">{sceneCount} 个场景</span>}
                  />
                  <input
                    type="range" min={3} max={10} value={sceneCount}
                    onChange={(e) => setSceneCount(Number(e.target.value))}
                    className="w-full h-1.5 bg-gray-100 rounded-full appearance-none cursor-pointer accent-violet-500"
                  />
                  <div className="flex justify-between mt-2 text-[10px] text-gray-400">
                    <span>3</span><span>10</span>
                  </div>
                </div>
                )}

                {/* Voice (hide in clone mode) */}
                {videoStyle !== "clone" && (
                <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                  <SectionHeader icon={Mic} title="配音方式" />
                  <div className="flex gap-2">
                    {VOICE_OPTIONS.map(({ id, label, icon: VIcon }) => (
                      <button
                        key={id}
                        onClick={() => setVoiceOption(id)}
                        className={cn(
                          "flex-1 flex flex-col items-center gap-1.5 p-3 rounded-xl transition-all duration-200",
                          voiceOption === id
                            ? "ring-2 ring-violet-500 bg-violet-50/80 shadow-sm shadow-violet-500/10"
                            : "bg-gray-50/50 ring-1 ring-gray-100/60 hover:ring-gray-200/80"
                        )}
                      >
                        <VIcon className={cn("w-4 h-4", voiceOption === id ? "text-violet-500" : "text-gray-400")} />
                        <p className={cn("text-[11px] font-medium", voiceOption === id ? "text-violet-600" : "text-gray-600")}>{label}</p>
                      </button>
                    ))}
                  </div>
                </div>
                )}

                {/* ── Clone Mode UI ── */}
                {videoStyle === "clone" && (
                  <>
                    {/* Video Input */}
                    <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                      <SectionHeader icon={Film} title="视频来源" />
                      <div className="flex gap-2">
                        <input
                          type="text"
                          placeholder="粘贴电商视频链接（淘宝/抖音/快手...）"
                          value={cloneVideoUrl}
                          onChange={(e) => setCloneVideoUrl(e.target.value)}
                          className="flex-1 px-4 py-3 rounded-xl bg-gray-50 ring-1 ring-gray-100 text-sm focus:ring-2 focus:ring-violet-500 focus:outline-none transition-all"
                        />
                        {cloneVideoUrl && (
                          <button onClick={() => { setCloneVideoUrl(""); setCloneAnalyzed(false); setCloneShots([]); }}
                            className="px-3 rounded-xl bg-gray-100 hover:bg-gray-200 transition-colors">
                            <X className="w-4 h-4 text-gray-400" />
                          </button>
                        )}
                      </div>
                      {!cloneAnalyzed && (
                        <button
                          onClick={startCloneAnalysis}
                          disabled={!cloneVideoUrl.trim() || cloneAnalyzing}
                          className={cn(
                            "w-full mt-3 py-3 rounded-xl text-sm font-semibold transition-all",
                            cloneAnalyzing
                              ? "bg-gray-200 text-gray-500 cursor-wait"
                              : cloneVideoUrl.trim()
                              ? "bg-gray-900 text-white hover:bg-gray-800"
                              : "bg-gray-100 text-gray-400 cursor-not-allowed"
                          )}
                        >
                          {cloneAnalyzing ? (
                            <span className="flex items-center justify-center gap-2">
                              <Loader2 className="w-4 h-4 animate-spin" /> 分析中...
                            </span>
                          ) : "开始分析视频"}
                        </button>
                      )}
                    </div>

                    {/* Shot Preview */}
                    {cloneAnalyzed && cloneShots.length > 0 && (
                      <div className="bg-white/80 backdrop-blur-sm rounded-2xl ring-1 ring-black/[0.03] shadow-sm shadow-violet-500/[0.02] p-5">
                        <SectionHeader icon={Layers} title="分镜预览"
                          extra={<span className="text-xs font-bold text-violet-600">{cloneTotalShots} 个镜头</span>}
                        />
                        <div className="flex gap-3 overflow-x-auto pb-2 no-scrollbar">
                          {cloneShots.map((shot: any) => (
                            <div key={shot.shot_id} className="flex-shrink-0 w-32">
                              <div className="w-32 h-44 rounded-xl bg-gray-100 overflow-hidden">
                                {shot.frame_url && (
                                  <img src={`${api.http.defaults.baseURL}${shot.frame_url}`} alt={`Shot ${shot.shot_id}`}
                                    className="w-full h-full object-cover" />
                                )}
                              </div>
                              <p className="text-[10px] text-gray-600 mt-1.5 truncate">
                                {shot.analysis?.description || `镜头${shot.shot_id}`}
                              </p>
                              <p className="text-[10px] text-gray-400">
                                {shot.duration}s · {shot.analysis?.framing || ""}
                              </p>
                            </div>
                          ))}
                        </div>

                        {/* Scene style for clone */}
                        <div className="mt-4">
                          <p className="text-[11px] font-semibold text-gray-700 mb-2">场景风格</p>
                          <div className="flex flex-wrap gap-2">
                            {STYLE_PRESETS.map(({ name, icon, desc }) => (
                              <button key={name}
                                onClick={() => setCloneSceneStyle(name)}
                                className={cn(
                                  "px-3 py-1.5 rounded-lg text-[11px] font-medium transition-all",
                                  cloneSceneStyle === name
                                    ? "ring-2 ring-violet-500 bg-violet-50 text-violet-600"
                                    : "bg-gray-50 text-gray-600 hover:bg-gray-100"
                                )}
                              >{icon} {name}</button>
                            ))}
                          </div>
                        </div>

                        <div className="mt-4 text-center text-sm text-gray-500">
                          预计消耗 <span className="font-bold text-violet-600">{cloneEstimatedCredits}</span> 积分
                        </div>
                      </div>
                    )}
                  </>
                )}
              </>
            )}

          </div>
        </div>

        {/* ═══ Generate Button (full width below grid) ═══ */}
        {(activeTab !== "video" || (videoModeSelected)) && (
        <div>
          {activeTab === "video" && videoStyle === "clone" ? (
            /* Clone Mode Button */
            <>
              <button
                onClick={handleCloneGenerate}
                disabled={generating || !cloneAnalyzed}
                className={cn(
                  "w-full py-4 rounded-2xl text-[15px] font-bold transition-all duration-300 flex items-center justify-center gap-2.5 relative overflow-hidden",
                  generating || !cloneAnalyzed
                    ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                    : "bg-gradient-to-r from-violet-600 via-indigo-600 to-purple-600 text-white shadow-xl shadow-violet-500/25 hover:shadow-violet-500/40 hover:brightness-110 active:scale-[0.98]"
                )}
              >
                <span className="relative flex items-center gap-2.5">
                  {generating ? (
                    <><Loader2 className="w-5 h-5 animate-spin" />正在跳转...</>
                  ) : (
                    <><Wand2 className="w-5 h-5" />开始克隆翻拍<ArrowRight className="w-4 h-4" /></>
                  )}
                </span>
              </button>
              <div className="flex items-center justify-center gap-3 mt-3">
                <p className="text-xs text-gray-400 flex items-center gap-1">
                  <Zap className="w-3 h-3" />消耗 {cloneEstimatedCredits} 积分
                </p>
                <span className="text-gray-200">|</span>
                <p className="text-xs text-gray-400 flex items-center gap-1">
                  <Clock className="w-3 h-3" />约 {cloneTotalShots * 30} 秒
                </p>
              </div>
            </>
          ) : (
            /* Normal Mode Button */
            <>
              <button
                onClick={handleGenerate}
                disabled={generating || !canGenerate}
                className={cn(
                  "w-full py-4 rounded-2xl text-[15px] font-bold transition-all duration-300 flex items-center justify-center gap-2.5 relative overflow-hidden",
                  generating || !canGenerate
                    ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                    : "bg-gradient-to-r from-violet-600 via-indigo-600 to-purple-600 text-white shadow-xl shadow-violet-500/25 hover:shadow-violet-500/40 hover:brightness-110 active:scale-[0.98]"
                )}
              >
                {!generating && canGenerate && (
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent animate-[shimmer_3s_infinite] -skew-x-12" />
                )}
                <span className="relative flex items-center gap-2.5">
                  {generating ? (
                    <><Loader2 className="w-5 h-5 animate-spin" />正在跳转...</>
                  ) : (
                    <><Wand2 className="w-5 h-5" />立即生成<ArrowRight className="w-4 h-4" /></>
                  )}
                </span>
              </button>
              <div className="flex items-center justify-center gap-3 mt-3">
                <p className="text-xs text-gray-400 flex items-center gap-1">
                  <Zap className="w-3 h-3" />消耗 {GENERATE_COST} 积分
                </p>
                <span className="text-gray-200">|</span>
                <p className="text-xs text-gray-400 flex items-center gap-1">
                  <Clock className="w-3 h-3" />约 30 秒出结果
                </p>
              </div>
            </>
          )}
        </div>
        )}
      </div>

      {/* Global shimmer animation */}
      <style jsx global>{`
        @keyframes shimmer {
          0% { transform: translateX(-200%) skewX(-12deg); }
          100% { transform: translateX(200%) skewX(-12deg); }
        }
      `}</style>
    </div>
  );
}
