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
  Copy, Globe, Video,
  RotateCw, ZoomIn, PlayCircle, Home, Package,
  Link as LinkIcon, Languages,
  RefreshCw, Eye,
} from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import {
  cn, STYLES, PLATFORMS, GENERATE_COST,
  EMOTION_OPTIONS, LANGUAGE_OPTIONS, AVATAR_OPTIONS,
  PRODUCT_VIDEO_MODES, CATEGORY_OPTIONS, VIDEO_PLATFORMS,
} from "@auroravision/shared/utils";
import type { SceneType, OutputType } from "@auroravision/shared/types";
import toast from "react-hot-toast";

interface UploadedImage {
  file: File;
  preview: string;
  url: string;
  uploading: boolean;
}

/* ─── Style Config ─── */
const STYLE_PRESETS = [
  { name: "简约白底", icon: "🤍", desc: "干净专业", gradient: "from-gray-100 via-white to-gray-50" },
  { name: "场景化", icon: "🌿", desc: "生活氛围", gradient: "from-amber-100 via-orange-50 to-yellow-100" },
  { name: "轻奢感", icon: "✨", desc: "高端质感", gradient: "from-slate-800 via-gray-900 to-slate-900", dark: true },
  { name: "渐变色", icon: "🎨", desc: "时尚现代", gradient: "from-violet-200 via-pink-100 to-sky-200" },
  { name: "自然清新", icon: "🌸", desc: "户外自然", gradient: "from-emerald-100 via-green-50 to-teal-100" },
];

/* ─── Platform Config ─── */
const PLATFORM_LIST = [
  { name: "淘宝", size: "800×800", color: "bg-orange-50 text-orange-600 border-orange-200" },
  { name: "天猫", size: "800×800", color: "bg-red-50 text-red-600 border-red-200" },
  { name: "京东", size: "800×800", color: "bg-red-50 text-red-500 border-red-200" },
  { name: "拼多多", size: "750×1000", color: "bg-red-50 text-red-600 border-red-200" },
  { name: "抖音", size: "800×800", color: "bg-gray-900 text-white border-gray-700" },
  { name: "小红书", size: "1242×1660", color: "bg-red-50 text-red-500 border-red-200" },
  { name: "快手", size: "800×800", color: "bg-orange-50 text-orange-500 border-orange-200" },
  { name: "1688", size: "750×1000", color: "bg-amber-50 text-amber-600 border-amber-200" },
  { name: "亚马逊", size: "1600×1600", color: "bg-blue-50 text-blue-600 border-blue-200" },
];

/* ─── Detail modules ─── */
const DETAIL_MODULES = [
  { key: "hero", label: "首屏大图", icon: FileImage },
  { key: "selling_point", label: "卖点模块", icon: Target },
  { key: "params", label: "参数规格", icon: Hash },
  { key: "scene", label: "场景展示", icon: Layers },
];

const DETAIL_STYLES = [
  { key: "modern", label: "现代简约", desc: "干净利落" },
  { key: "warm", label: "温暖亲和", desc: "柔和色调" },
  { key: "tech", label: "科技数码", desc: "冷色炫酷" },
  { key: "luxury", label: "轻奢高端", desc: "金属质感" },
  { key: "fresh", label: "清新文艺", desc: "自然恬静" },
  { key: "promo", label: "促销爆款", desc: "醒目热烈" },
];

/* ─── Voice options ─── */
const VOICE_OPTIONS = [
  { value: "female_warm", label: "温柔女声", icon: "🎤" },
  { value: "male_deep", label: "磁性男声", icon: "🎙️" },
  { value: "female_young", label: "活力少女", icon: "🎶" },
  { value: "bgm_only", label: "纯音乐", icon: "🎵" },
];

/* ─── Script segments ─── */
const DEFAULT_SEGMENTS = [
  { key: "opening", label: "开场白", icon: "👋", placeholder: "嗨～大家好，今天给大家分享一款超好用的...", enabled: true },
  { key: "intro", label: "产品介绍", icon: "📦", placeholder: "这是一款XXX材质的...", enabled: true },
  { key: "highlights", label: "卖点讲解", icon: "⭐", placeholder: "它最大的亮点就是...第二个优点是...", enabled: true },
  { key: "demo", label: "使用演示", icon: "🤲", placeholder: "我来给大家演示一下，你看这个...", enabled: false },
  { key: "closing", label: "结尾引导", icon: "🛒", placeholder: "喜欢的宝宝赶紧拍，今天还有优惠...", enabled: true },
];

/* ─── Presenter Styles ─── */
const PRESENTER_STYLES = [
  { value: "handheld", label: "手持展示", desc: "手持产品近距离展示", icon: "🤳" },
  { value: "desktop", label: "桌面讲解", desc: "桌面摆放正面讲解", icon: "🖥️" },
  { value: "halfbody", label: "半身出镜", desc: "半身入镜自然展示", icon: "🧑" },
];

const PRESENTER_ROLES = [
  { value: "pro_female", label: "职业女性", desc: "专业干练", icon: "👩‍💼" },
  { value: "fashion", label: "时尚达人", desc: "潮流种草", icon: "💃" },
  { value: "girl_next_door", label: "邻家女生", desc: "亲和真实", icon: "👧" },
  { value: "pro_male", label: "专业男士", desc: "稳重可靠", icon: "👨‍💼" },
];

/* ─── Product video mode icons ─── */
const MODE_ICONS: Record<string, any> = {
  "rotate-cw": RotateCw,
  "zoom-in": ZoomIn,
  "play-circle": PlayCircle,
  home: Home,
  package: Package,
};

export default function GeneratePage() {
  const router = useRouter();
  const { user } = useAuthStore();

  // ── Scene tab (3 parent tabs) ──
  const [activeTab, setActiveTab] = useState<"short_video" | "main_image" | "detail_page">("short_video");
  const [activeVideoType, setActiveVideoType] = useState<SceneType | "">("");

  // Derived: actual scene type for generation
  const activeScene: SceneType | "" = activeTab === "short_video" ? activeVideoType : activeTab as SceneType;

  // ── Common state ──
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [sellingPoints, setSellingPoints] = useState("");
  const [generating, setGenerating] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeProgress, setAnalyzeProgress] = useState(0);

  // ── Multi-modal inputs ──
  const [referenceVideoUrl, setReferenceVideoUrl] = useState("");
  const [referenceLink, setReferenceLink] = useState("");
  const [linkParsing, setLinkParsing] = useState(false);

  // ── Main image state ──
  const [style, setStyle] = useState("简约白底");
  const [platform, setPlatform] = useState("淘宝");
  const [customWidth, setCustomWidth] = useState("800");
  const [customHeight, setCustomHeight] = useState("800");

  // ── Detail page state ──
  const [detailModules, setDetailModules] = useState(["hero", "selling_point", "params", "scene"]);
  const [detailStyle, setDetailStyle] = useState("modern");

  // ── Video state ──
  const [videoDuration, setVideoDuration] = useState(30);
  const [voiceOption, setVoiceOption] = useState("female_warm");
  const [voiceEmotion, setVoiceEmotion] = useState("professional");
  const [productVideoMode, setProductVideoMode] = useState("rotate_360");
  const [qualityCategory, setQualityCategory] = useState("");
  const [videoPlatform, setVideoPlatform] = useState("douyin");

  // ── Talking head state ──
  const [avatarType, setAvatarType] = useState("model_female_01");
  const [targetLanguage, setTargetLanguage] = useState("zh");
  const [scriptSegments, setScriptSegments] = useState(
    DEFAULT_SEGMENTS.map(s => ({ ...s, content: "" }))
  );
  const [scriptGenerating, setScriptGenerating] = useState(false);

  // ── Presenter state (legacy, used by talking_head) ──
  const [presenterStyle, setPresenterStyle] = useState("handheld");
  const [presenterRole, setPresenterRole] = useState("pro_female");

  // ── Viral clone state ──
  const [cloneVideoUrl, setCloneVideoUrl] = useState("");
  const [cloneAnalyzing, setCloneAnalyzing] = useState(false);
  const [cloneAnalyzed, setCloneAnalyzed] = useState(false);
  const [cloneTaskId, setCloneTaskId] = useState("");
  const [cloneShots, setCloneShots] = useState<any[]>([]);
  const [cloneSceneStyle, setCloneSceneStyle] = useState("简约白底");

  const analyzeTimerRef = useRef<any>(null);
  const analyzeAbortRef = useRef<AbortController | null>(null);

  // ── Image upload ──
  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (!user) { toast.error("请先登录"); return; }
    const remaining = 5 - images.length;
    const files = acceptedFiles.slice(0, remaining);
    if (files.length === 0) return;
    const newImages: UploadedImage[] = files.map(f => ({
      file: f, preview: URL.createObjectURL(f), url: "", uploading: true,
    }));
    setImages(prev => [...prev, ...newImages]);
    for (let i = 0; i < files.length; i++) {
      try {
        const formData = new FormData();
        formData.append("file", files[i]);
        const res = await api.upload(formData);
        setImages(prev => prev.map((img, idx) =>
          idx === images.length + i ? { ...img, url: res.url, uploading: false } : img
        ));
      } catch {
        toast.error("上传失败");
        setImages(prev => prev.filter((_, idx) => idx !== images.length + i));
      }
    }
  }, [images, user]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { "image/*": [".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp", ".gif"] },
    maxFiles: 5, disabled: images.length >= 5,
  });

  const removeImage = (index: number) => {
    setImages(prev => prev.filter((_, i) => i !== index));
  };

  // ── AI Analysis ──
  const autoAnalyze = useCallback(async () => {
    const urls = images.filter(i => i.url).map(i => i.url);
    if (!urls.length) return;
    if (analyzeAbortRef.current) analyzeAbortRef.current.abort();
    const controller = new AbortController();
    analyzeAbortRef.current = controller;
    setAnalyzing(true);
    setAnalyzeProgress(0);
    const timer = setInterval(() => {
      setAnalyzeProgress(p => Math.min(p + (p < 60 ? 8 : p < 85 ? 2 : 0.5), 92));
    }, 300);
    analyzeTimerRef.current = timer;
    try {
      const isPresenter = activeScene === "talking_head";
      const res = await api.post("/analyze-image", {
        image_urls: urls,
        mode: isPresenter ? "presenter_script" : undefined,
      });
      clearInterval(timer);
      setAnalyzeProgress(100);
      if (isPresenter && res.data.script_segments) {
        const segs = scriptSegments.map(s => ({
          ...s,
          content: res.data.script_segments[s.key] || s.content,
        }));
        setScriptSegments(segs);
      }
      if (res.data.selling_points && !sellingPoints) {
        setTimeout(() => setSellingPoints(res.data.selling_points), 200);
      }
    } catch {}
    finally {
      clearInterval(timer);
      analyzeTimerRef.current = null;
      setAnalyzing(false);
      setAnalyzeProgress(0);
    }
  }, [images, activeScene, sellingPoints, scriptSegments]);

  useEffect(() => {
    const allDone = images.length > 0 && !images.some(i => i.uploading);
    if (allDone && !analyzing && !sellingPoints) {
      autoAnalyze();
    }
  }, [images.filter(i => !i.uploading).length]);

  // ── AI Script Generation ──
  const generateScript = async () => {
    if (!sellingPoints && images.length === 0) {
      toast.error("请先输入商品信息或上传图片");
      return;
    }
    setScriptGenerating(true);
    try {
      const res = await api.post("/generate-script", {
        product_info: sellingPoints || "电商商品",
        style: "selling",
        duration: videoDuration,
        language: targetLanguage,
        image_urls: images.filter(i => i.url).map(i => i.url),
      });
      if (res.data.segments) {
        setScriptSegments(prev => prev.map(s => {
          const match = res.data.segments.find((seg: any) => seg.key === s.key);
          return match ? { ...s, content: match.content } : s;
        }));
      }
      if (res.data.selling_points && !sellingPoints) {
        setSellingPoints(res.data.selling_points);
      }
      toast.success("脚本生成完成");
    } catch {
      toast.error("脚本生成失败");
    } finally {
      setScriptGenerating(false);
    }
  };

  // ── Link parsing ──
  const parseLink = async () => {
    if (!referenceLink) return;
    setLinkParsing(true);
    try {
      const res = await api.post("/parse-link", { url: referenceLink });
      if (res.data.description) {
        toast.success(res.data.description);
      }
      if (res.data.title && !sellingPoints) {
        setSellingPoints(res.data.title);
      }
    } catch {
      toast.error("链接解析失败");
    } finally {
      setLinkParsing(false);
    }
  };

  // ── Clone analysis ──
  const startCloneAnalysis = async () => {
    if (!cloneVideoUrl) {
      toast.error("请输入视频链接或上传视频");
      return;
    }
    const taskId = crypto.randomUUID();
    setCloneAnalyzing(true);
    setCloneAnalyzed(false);
    setCloneTaskId(taskId);
    try {
      await api.post("/video-clone/analyze", {
        task_id: taskId,
        video_url: cloneVideoUrl,
      });
      // Poll for results
      const poll = async () => {
        try {
          const res = await api.get(`/video-clone/analyze/${taskId}`);
          if (res.data.status === "analyzed") {
            setCloneAnalyzing(false);
            setCloneAnalyzed(true);
            setCloneShots(res.data.shots || []);
          } else if (res.data.status === "failed") {
            setCloneAnalyzing(false);
            toast.error(res.data.message || "分析失败");
          } else {
            setTimeout(poll, 2000);
          }
        } catch { setTimeout(poll, 3000); }
      };
      poll();
    } catch {
      setCloneAnalyzing(false);
      toast.error("分析失败");
    }
  };

  // ── Can generate ──
  const canGenerate = (() => {
    if (generating) return false;
    if (!activeScene) return false;
    if (activeScene === "viral_clone") return cloneAnalyzed;
    return images.length > 0 && !images.some(i => i.uploading);
  })();

  // ── Generate ──
  const handleGenerate = async () => {
    if (!user) { toast.error("请先登录"); router.push("/login"); return; }
    if (!canGenerate || !activeScene) return;
    setGenerating(true);

    const taskId = crypto.randomUUID();
    router.push(`/result/${taskId}?scene=${activeScene}`);

    try {
      const body: any = {
        task_id: taskId,
        scene_type: activeScene,
        images: images.filter(i => i.url).map(i => i.url),
        selling_points: sellingPoints,
        style,
        reference_video_url: referenceVideoUrl || undefined,
        reference_link: referenceLink || undefined,
      };

      if (activeScene === "main_image") {
        const plat = PLATFORM_LIST.find(p => p.name === platform);
        body.platform = plat ? `${plat.name}${plat.size}` : `自定义${customWidth}×${customHeight}`;
        body.output_types = ["main_image"];
      } else if (activeScene === "detail_page") {
        body.detail_modules = detailModules;
        body.detail_style = detailStyle;
        body.output_types = ["detail_page"];
      } else if (activeScene === "product_video") {
        body.video_duration = videoDuration;
        body.video_style = "product";
        body.voice_option = voiceOption;
        body.product_video_mode = productVideoMode;
        body.quality_enhance_category = qualityCategory || undefined;
        body.output_types = ["video"];
      } else if (activeScene === "talking_head") {
        body.video_duration = videoDuration;
        body.video_style = "presenter";
        body.voice_option = voiceOption;
        body.voice_emotion = voiceEmotion;
        body.avatar_type = avatarType;
        body.target_language = targetLanguage;
        body.presenter_style = presenterStyle;
        body.presenter_role = presenterRole;
        body.script_segments = scriptSegments
          .filter(s => s.enabled && s.content)
          .map(s => ({ key: s.key, label: s.label, content: s.content }));
        body.selling_points = scriptSegments
          .filter(s => s.enabled && s.content)
          .map(s => `【${s.label}】${s.content}`)
          .join("\n");
        body.output_types = ["video"];
      } else if (activeScene === "oral_broadcast") {
        body.video_duration = videoDuration;
        body.video_style = "oral_broadcast";
        body.voice_option = voiceOption;
        body.target_language = targetLanguage;
        body.script_segments = scriptSegments
          .filter(s => s.enabled && s.content)
          .map(s => ({ key: s.key, label: s.label, content: s.content }));
        body.selling_points = scriptSegments
          .filter(s => s.enabled && s.content)
          .map(s => `【${s.label}】${s.content}`)
          .join("\n");
        body.output_types = ["video"];
      } else if (activeScene === "viral_clone") {
        body.output_types = ["video"];
      }

      await api.post("/generate", body);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || "生成失败");
    } finally {
      setGenerating(false);
    }
  };

  // ── Handle clone generate ──
  const handleCloneGenerate = async () => {
    if (!user) { toast.error("请先登录"); return; }
    if (!cloneAnalyzed || !cloneTaskId) return;
    setGenerating(true);
    router.push(`/result/${cloneTaskId}?scene=viral_clone`);
    try {
      await api.post("/video-clone/generate", {
        task_id: cloneTaskId,
        product_images: images.filter(i => i.url).map(i => i.url),
        product_info: sellingPoints,
        scene_style: cloneSceneStyle,
      });
    } catch {} finally { setGenerating(false); }
  };

  // ── Render helpers ──
  const needsImages = !!activeScene && activeScene !== "viral_clone";
  const needsSellingPoints = !!activeScene && activeScene !== "viral_clone" && activeScene !== "talking_head";

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* ═══ Top Hero ═══ */}
      <div className="bg-gradient-to-r from-violet-600 via-purple-600 to-indigo-600 text-white">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-6">
          <div className="flex items-center gap-3 mb-1">
            <Sparkles className="w-6 h-6" />
            <h1 className="text-xl font-bold">AI 电商内容工厂</h1>
          </div>
          <p className="text-sm text-white/70">从文案到成片，分钟级产出，成本降低 98%</p>
        </div>
      </div>

      {/* ═══ Scene Tabs (3 parent tabs: 短视频 | 商品主图 | 详情页) ═══ */}
      <div className="sticky top-0 z-30 bg-white border-b border-gray-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex justify-center gap-2 py-2">
            {([
              { key: "short_video" as const, label: "短视频", badge: "热门", desc: "AI 智能生成电商短视频" },
              { key: "main_image" as const, label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
              { key: "detail_page" as const, label: "详情页", desc: "AI 智能生成详情页模块" },
            ]).map(tab => (
              <button
                key={tab.key}
                onClick={() => { setActiveTab(tab.key); if (tab.key !== "short_video") setActiveVideoType(""); }}
                className={cn(
                  "flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium whitespace-nowrap transition-all duration-200",
                  activeTab === tab.key
                    ? "bg-gradient-to-r from-violet-500 to-purple-600 text-white shadow-lg shadow-violet-500/20"
                    : "text-gray-600 hover:bg-gray-100 hover:text-gray-900"
                )}
              >
                <span>{tab.label}</span>
                {tab.badge && (
                  <span className={cn(
                    "text-[10px] px-1.5 py-0.5 rounded-full font-bold",
                    activeTab === tab.key ? "bg-white/20" : "bg-red-100 text-red-600"
                  )}>
                    {tab.badge}
                  </span>
                )}
              </button>
            ))}
          </div>
          <p className="text-xs text-gray-400 pb-2 text-center">
            {activeTab === "short_video" ? "AI 智能生成电商短视频" :
             activeTab === "main_image" ? "AI 一键生成 5 套电商主图" : "AI 智能生成详情页模块"}
          </p>
        </div>
      </div>

      {/* ═══ Main Content ═══ */}
      <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-6">
        {/* Video Type Cards (shown when 短视频 tab is active) */}
        {activeTab === "short_video" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            {([
              { key: "product_video" as SceneType, icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], gradient: "from-blue-50 to-blue-100/50", borderColor: "border-blue-200", activeBorder: "ring-blue-500" },
              { key: "talking_head" as SceneType, icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], gradient: "from-orange-50 to-orange-100/50", borderColor: "border-orange-200", activeBorder: "ring-orange-500" },
              { key: "oral_broadcast" as SceneType, icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], gradient: "from-emerald-50 to-emerald-100/50", borderColor: "border-emerald-200", activeBorder: "ring-emerald-500" },
              { key: "viral_clone" as SceneType, icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", gradient: "from-pink-50 to-pink-100/50", borderColor: "border-pink-200", activeBorder: "ring-pink-500" },
            ]).map(card => (
              <button
                key={card.key}
                onClick={() => setActiveVideoType(card.key)}
                className={cn(
                  "flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left",
                  `bg-gradient-to-r ${card.gradient}`,
                  activeVideoType === card.key
                    ? `${card.borderColor} ring-2 ${card.activeBorder} shadow-md`
                    : `${card.borderColor} hover:shadow-md`
                )}
              >
                <div className="w-14 h-14 rounded-xl bg-white/70 flex items-center justify-center text-3xl flex-shrink-0">
                  {card.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-bold text-gray-800">{card.title}</span>
                    {card.badge && <span className="text-[10px] px-1.5 py-0.5 rounded-full font-bold bg-red-100 text-red-600">{card.badge}</span>}
                  </div>
                  <p className="text-xs text-gray-500 mb-2">{card.desc}</p>
                  <div className="flex flex-wrap gap-1">
                    {card.tags.map(tag => (
                      <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-violet-50 text-violet-600">{tag}</span>
                    ))}
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-gray-300 flex-shrink-0" />
              </button>
            ))}
          </div>
        )}

        {(activeVideoType || activeTab === "main_image" || activeTab === "detail_page") && (
          <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
            {/* ═══ Left Column: Inputs (3 cols) ═══ */}
            <div className="lg:col-span-3 space-y-5">

              {/* ── Multi-modal Input: Link ── */}
              {(activeVideoType === "product_video" || activeVideoType === "talking_head") && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center gap-2 mb-3">
                    <LinkIcon className="w-4 h-4 text-gray-400" />
                    <h3 className="font-semibold text-sm">商品链接</h3>
                    <span className="text-xs text-gray-400">选填，自动提取商品信息</span>
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={referenceLink}
                      onChange={e => setReferenceLink(e.target.value)}
                      placeholder="粘贴淘宝/京东/拼多多等商品链接"
                      className="input-field flex-1 text-sm"
                    />
                    {referenceLink && (
                      <button
                        onClick={parseLink}
                        disabled={linkParsing}
                        className="btn-secondary text-xs px-3 py-2 whitespace-nowrap"
                      >
                        {linkParsing ? <Loader2 className="w-3 h-3 animate-spin" /> : "解析"}
                      </button>
                    )}
                  </div>
                </div>
              )}

              {/* ── Image Upload ── */}
              {needsImages && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Camera className="w-4 h-4 text-violet-500" />
                      <h3 className="font-semibold text-sm">商品图片</h3>
                    </div>
                    <span className="text-xs text-gray-400">{images.length}/5</span>
                  </div>
                  {images.length === 0 ? (
                    <div
                      {...getRootProps()}
                      className={cn(
                        "border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all",
                        isDragActive ? "border-violet-400 bg-violet-50" : "border-gray-200 hover:border-violet-300 hover:bg-violet-50/30"
                      )}
                    >
                      <input {...getInputProps()} />
                      <Upload className="w-10 h-10 text-gray-300 mx-auto mb-3" />
                      <p className="font-medium text-gray-600 text-sm">拖拽或点击上传商品图片</p>
                      <p className="text-xs text-gray-400 mt-1">JPG/PNG/WEBP/HEIC，最多 5 张</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-5 gap-2">
                      {images.map((img, i) => (
                        <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-gray-100">
                          <img src={img.preview} alt="" className="w-full h-full object-cover" />
                          {img.uploading && (
                            <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
                              <Loader2 className="w-5 h-5 text-white animate-spin" />
                            </div>
                          )}
                          {!img.uploading && img.url && (
                            <div className="absolute top-1 right-1 w-4 h-4 rounded-full bg-emerald-500 flex items-center justify-center">
                              <CheckCircle2 className="w-3 h-3 text-white" />
                            </div>
                          )}
                          <button
                            onClick={() => removeImage(i)}
                            className="absolute top-1 left-1 w-5 h-5 rounded-full bg-black/50 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                          >
                            <X className="w-3 h-3" />
                          </button>
                        </div>
                      ))}
                      {images.length < 5 && (
                        <div {...getRootProps()} className="aspect-square rounded-xl border-2 border-dashed border-gray-200 flex items-center justify-center cursor-pointer hover:border-violet-300 hover:bg-violet-50/30 transition-colors">
                          <input {...getInputProps()} />
                          <Plus className="w-6 h-6 text-gray-300" />
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* ── Reference Video (product_video) ── */}
              {activeScene === "product_video" && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center gap-2 mb-3">
                    <Video className="w-4 h-4 text-gray-400" />
                    <h3 className="font-semibold text-sm">参考视频</h3>
                    <span className="text-xs text-gray-400">选填，用于风格参考</span>
                  </div>
                  <input
                    type="text"
                    value={referenceVideoUrl}
                    onChange={e => setReferenceVideoUrl(e.target.value)}
                    placeholder="粘贴参考视频链接（抖音/快手/小红书）"
                    className="input-field text-sm w-full"
                  />
                </div>
              )}

              {/* ── Selling Points (non-talking_head) ── */}
              {needsSellingPoints && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Type className="w-4 h-4 text-violet-500" />
                      <h3 className="font-semibold text-sm">
                        {activeScene === "product_video" ? "视频文案" : "商品卖点"}
                      </h3>
                    </div>
                    {sellingPoints && (
                      <button onClick={() => setSellingPoints("")} className="text-xs text-gray-400 hover:text-gray-600">
                        清空
                      </button>
                    )}
                  </div>
                  {analyzing && (
                    <div className="mb-3 bg-violet-50 rounded-xl p-3">
                      <div className="flex items-center justify-between text-xs mb-1.5">
                        <span className="text-violet-600 font-medium flex items-center gap-1.5">
                          <Sparkles className="w-3 h-3" />AI 正在识别商品信息...
                        </span>
                        <span className="text-violet-500">{Math.round(analyzeProgress)}%</span>
                      </div>
                      <div className="h-1.5 bg-violet-100 rounded-full overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-violet-500 to-purple-500 rounded-full transition-all duration-300" style={{ width: `${analyzeProgress}%` }} />
                      </div>
                    </div>
                  )}
                  <textarea
                    value={sellingPoints}
                    onChange={e => setSellingPoints(e.target.value)}
                    placeholder={analyzing ? "可直接输入，AI 文案生成完会自动填入" : "上传图片后 AI 自动生成，也可手动输入商品卖点"}
                    className="input-field text-sm w-full min-h-[80px] resize-y"
                  />
                  {/* Quick tags */}
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {["材质工艺", "核心功能", "使用场景", "目标人群", "规格参数", "品牌优势"].map(tag => (
                      <button
                        key={tag}
                        onClick={() => setSellingPoints(sp => sp + (sp ? "，" : "") + tag + "：")}
                        className="text-xs px-2.5 py-1 rounded-lg bg-gray-50 text-gray-500 hover:bg-violet-50 hover:text-violet-600 transition-colors"
                      >
                        + {tag}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* ── Talking Head: Script Editor ── */}
              {activeScene === "talking_head" && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-violet-500" />
                      <h3 className="font-semibold text-sm">口播脚本</h3>
                    </div>
                    <button
                      onClick={generateScript}
                      disabled={scriptGenerating}
                      className="text-xs px-3 py-1.5 rounded-lg bg-violet-50 text-violet-600 hover:bg-violet-100 transition-colors flex items-center gap-1.5"
                    >
                      {scriptGenerating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Wand2 className="w-3 h-3" />}
                      AI 生成脚本
                    </button>
                  </div>
                  <div className="space-y-3">
                    {scriptSegments.map((seg, i) => (
                      <div key={seg.key} className={cn("rounded-xl border transition-all", seg.enabled ? "border-gray-200 bg-white" : "border-gray-100 bg-gray-50 opacity-60")}>
                        <div className="flex items-center justify-between px-4 py-2.5">
                          <div className="flex items-center gap-2">
                            <span className="text-base">{seg.icon}</span>
                            <span className="text-sm font-medium">{seg.label}</span>
                          </div>
                          <button
                            onClick={() => setScriptSegments(prev => prev.map((s, j) => j === i ? { ...s, enabled: !s.enabled, content: s.enabled ? "" : s.content } : s))}
                            className={cn("w-8 h-5 rounded-full transition-colors relative", seg.enabled ? "bg-violet-500" : "bg-gray-300")}
                          >
                            <div className={cn("w-3.5 h-3.5 rounded-full bg-white absolute top-0.5 transition-all", seg.enabled ? "left-[18px]" : "left-1")} />
                          </button>
                        </div>
                        {seg.enabled && (
                          <div className="px-4 pb-3">
                            <textarea
                              value={seg.content}
                              onChange={e => setScriptSegments(prev => prev.map((s, j) => j === i ? { ...s, content: e.target.value } : s))}
                              placeholder={seg.placeholder}
                              className="input-field text-sm w-full min-h-[60px] resize-y"
                            />
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-gray-400 mt-3 flex items-center gap-1">
                    <Sparkles className="w-3 h-3" />
                    关闭不需要的段落，AI 会自动跳过
                  </p>
                </div>
              )}

              {/* ── Oral Broadcast: Script Editor ── */}
              {activeScene === "oral_broadcast" && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-violet-500" />
                      <h3 className="font-semibold text-sm">讲解脚本</h3>
                    </div>
                    <button
                      onClick={generateScript}
                      disabled={scriptGenerating}
                      className="text-xs px-3 py-1.5 rounded-lg bg-violet-50 text-violet-600 hover:bg-violet-100 transition-colors flex items-center gap-1.5"
                    >
                      {scriptGenerating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Wand2 className="w-3 h-3" />}
                      AI 生成脚本
                    </button>
                  </div>
                  <div className="space-y-3">
                    {scriptSegments.map((seg, i) => (
                      <div key={seg.key} className={cn("rounded-xl border transition-all", seg.enabled ? "border-gray-200 bg-white" : "border-gray-100 bg-gray-50 opacity-60")}>
                        <div className="flex items-center justify-between px-4 py-2.5">
                          <div className="flex items-center gap-2">
                            <span className="text-base">{seg.icon}</span>
                            <span className="text-sm font-medium">{seg.label}</span>
                          </div>
                          <button
                            onClick={() => setScriptSegments(prev => prev.map((s, j) => j === i ? { ...s, enabled: !s.enabled, content: s.enabled ? "" : s.content } : s))}
                            className={cn("w-8 h-5 rounded-full transition-colors relative", seg.enabled ? "bg-violet-500" : "bg-gray-300")}
                          >
                            <div className={cn("w-3.5 h-3.5 rounded-full bg-white absolute top-0.5 transition-all", seg.enabled ? "left-[18px]" : "left-1")} />
                          </button>
                        </div>
                        {seg.enabled && (
                          <div className="px-4 pb-3">
                            <textarea
                              value={seg.content}
                              onChange={e => setScriptSegments(prev => prev.map((s, j) => j === i ? { ...s, content: e.target.value } : s))}
                              placeholder={seg.placeholder}
                              className="input-field text-sm w-full min-h-[60px] resize-y"
                            />
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-gray-400 mt-3 flex items-center gap-1">
                    <Sparkles className="w-3 h-3" />
                    AI 将根据脚本生成配音视频，无需数字人
                  </p>
                </div>
              )}

              {/* ── Viral Clone: Video Input ── */}
              {activeScene === "viral_clone" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <div className="flex items-center gap-2 mb-3">
                      <Copy className="w-4 h-4 text-violet-500" />
                      <h3 className="font-semibold text-sm">参考视频</h3>
                    </div>
                    <input
                      type="text"
                      value={cloneVideoUrl}
                      onChange={e => setCloneVideoUrl(e.target.value)}
                      placeholder="粘贴爆款视频链接（抖音/快手/淘宝/小红书...）"
                      className="input-field text-sm w-full"
                    />
                    {cloneVideoUrl && !cloneAnalyzed && (
                      <button
                        onClick={startCloneAnalysis}
                        disabled={cloneAnalyzing}
                        className="btn-primary text-sm py-2.5 px-6 mt-3"
                      >
                        {cloneAnalyzing ? (
                          <><Loader2 className="w-4 h-4 mr-2 animate-spin" />分析中...</>
                        ) : (
                          <><Eye className="w-4 h-4 mr-2" />开始分析</>
                        )}
                      </button>
                    )}
                  </div>

                  {/* Clone shots preview */}
                  {cloneAnalyzed && cloneShots.length > 0 && (
                    <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                      <div className="flex items-center justify-between mb-3">
                        <h3 className="font-semibold text-sm">分镜预览</h3>
                        <span className="text-xs bg-violet-100 text-violet-600 px-2 py-0.5 rounded-lg">{cloneShots.length}个镜头</span>
                      </div>
                      <div className="flex gap-3 overflow-x-auto pb-2">
                        {cloneShots.map((shot: any, i: number) => (
                          <div key={i} className="flex-shrink-0 w-28">
                            {shot.frame_url ? (
                              <img src={shot.frame_url} alt="" className="w-28 h-20 rounded-lg object-cover" />
                            ) : (
                              <div className="w-28 h-20 rounded-lg bg-gray-100 flex items-center justify-center">
                                <Film className="w-6 h-6 text-gray-300" />
                              </div>
                            )}
                            <p className="text-xs text-gray-500 mt-1 truncate">{shot.analysis?.description || `镜头${i + 1}`}</p>
                            <p className="text-[10px] text-gray-400">{shot.duration}s</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Clone: product image + style */}
                  {cloneAnalyzed && (
                    <>
                      <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                        <div className="flex items-center gap-2 mb-3">
                          <Camera className="w-4 h-4 text-violet-500" />
                          <h3 className="font-semibold text-sm">替换商品图</h3>
                          <span className="text-xs text-gray-400">选填</span>
                        </div>
                        <div className="grid grid-cols-5 gap-2">
                          {images.map((img, i) => (
                            <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-gray-100">
                              <img src={img.preview} alt="" className="w-full h-full object-cover" />
                              {img.uploading && (
                                <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
                                  <Loader2 className="w-5 h-5 text-white animate-spin" />
                                </div>
                              )}
                              <button onClick={() => removeImage(i)} className="absolute top-1 left-1 w-5 h-5 rounded-full bg-black/50 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                <X className="w-3 h-3" />
                              </button>
                            </div>
                          ))}
                          {images.length < 5 && (
                            <div {...getRootProps()} className="aspect-square rounded-xl border-2 border-dashed border-gray-200 flex items-center justify-center cursor-pointer hover:border-violet-300">
                              <input {...getInputProps()} />
                              <Plus className="w-6 h-6 text-gray-300" />
                            </div>
                          )}
                        </div>
                      </div>
                      <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                        <h3 className="font-semibold text-sm mb-3">场景风格</h3>
                        <div className="grid grid-cols-5 gap-2">
                          {STYLE_PRESETS.map(s => (
                            <button key={s.name} onClick={() => setCloneSceneStyle(s.name)}
                              className={cn("rounded-xl p-3 text-center transition-all border",
                                cloneSceneStyle === s.name ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                              )}>
                              <span className="text-lg">{s.icon}</span>
                              <p className="text-xs font-medium mt-1">{s.name}</p>
                            </button>
                          ))}
                        </div>
                      </div>
                    </>
                  )}
                </>
              )}
            </div>

            {/* ═══ Right Column: Config (2 cols) ═══ */}
            <div className="lg:col-span-2 space-y-5">

              {/* ── Main Image Config ── */}
              {activeScene === "main_image" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">主图风格</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {STYLE_PRESETS.map(s => (
                        <button key={s.name} onClick={() => setStyle(s.name)}
                          className={cn(
                            "rounded-xl p-3 transition-all border",
                            style === s.name ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <div className={cn("w-full h-8 rounded-lg bg-gradient-to-r mb-2", s.gradient)} />
                          <p className="text-xs font-medium">{s.name}</p>
                          <p className="text-[10px] text-gray-400">{s.desc}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">适用平台</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {PLATFORM_LIST.map(p => (
                        <button key={p.name} onClick={() => setPlatform(p.name)}
                          className={cn(
                            "rounded-xl px-2.5 py-2 text-center transition-all border",
                            platform === p.name ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{p.name}</p>
                          <p className="text-[10px] text-gray-400">{p.size}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  {/* Category hint */}
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">商品品类</h3>
                    <p className="text-xs text-gray-400 mb-2">选择品类可优化 AI 生成提示词</p>
                    <div className="flex flex-wrap gap-1.5">
                      {CATEGORY_OPTIONS.map(c => (
                        <button key={c.key} onClick={() => setQualityCategory(k => k === c.key ? "" : c.key)}
                          className={cn(
                            "text-xs px-3 py-1.5 rounded-lg border transition-colors",
                            qualityCategory === c.key ? "border-violet-500 bg-violet-50 text-violet-600" : "border-gray-100 text-gray-500 hover:border-violet-200"
                          )}>
                          {c.label}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* ── Detail Page Config ── */}
              {activeScene === "detail_page" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">内容模块</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {DETAIL_MODULES.map(m => {
                        const isActive = detailModules.includes(m.key);
                        return (
                          <button key={m.key}
                            onClick={() => setDetailModules(prev =>
                              isActive ? prev.filter(k => k !== m.key) : [...prev, m.key]
                            )}
                            className={cn(
                              "flex items-center gap-2 rounded-xl px-3 py-2.5 border transition-all",
                              isActive ? "border-violet-500 bg-violet-50" : "border-gray-100 hover:border-violet-200"
                            )}>
                            <m.icon className={cn("w-4 h-4", isActive ? "text-violet-600" : "text-gray-400")} />
                            <span className={cn("text-xs font-medium", isActive ? "text-violet-700" : "text-gray-500")}>{m.label}</span>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">设计风格</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {DETAIL_STYLES.map(s => (
                        <button key={s.key} onClick={() => setDetailStyle(s.key)}
                          className={cn(
                            "rounded-xl px-3 py-2.5 text-left border transition-all",
                            detailStyle === s.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{s.label}</p>
                          <p className="text-[10px] text-gray-400">{s.desc}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">适用平台</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {PLATFORM_LIST.map(p => (
                        <button key={p.name} onClick={() => setPlatform(p.name)}
                          className={cn(
                            "rounded-xl px-2.5 py-2 text-center transition-all border",
                            platform === p.name ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{p.name}</p>
                          <p className="text-[10px] text-gray-400">{p.size}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* ── Product Video Config ── */}
              {activeScene === "product_video" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">展示模式</h3>
                    <div className="space-y-2">
                      {PRODUCT_VIDEO_MODES.map(m => {
                        const Icon = MODE_ICONS[m.icon] || PlayCircle;
                        return (
                          <button key={m.key} onClick={() => setProductVideoMode(m.key)}
                            className={cn(
                              "w-full flex items-center gap-3 rounded-xl px-4 py-3 border transition-all text-left",
                              productVideoMode === m.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                            )}>
                            <Icon className={cn("w-5 h-5", productVideoMode === m.key ? "text-violet-600" : "text-gray-400")} />
                            <div>
                              <p className="text-sm font-medium">{m.label}</p>
                              <p className="text-xs text-gray-400">{m.desc}</p>
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">品类优化</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {CATEGORY_OPTIONS.map(c => (
                        <button key={c.key} onClick={() => setQualityCategory(k => k === c.key ? "" : c.key)}
                          className={cn(
                            "text-xs px-3 py-1.5 rounded-lg border transition-colors",
                            qualityCategory === c.key ? "border-violet-500 bg-violet-50 text-violet-600" : "border-gray-100 text-gray-500 hover:border-violet-200"
                          )}>
                          {c.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">视频时长</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {[{ v: 15, l: "15s", d: "快节奏种草" }, { v: 30, l: "30s", d: "标准推荐" }, { v: 60, l: "60s", d: "深度展示" }].map(d => (
                        <button key={d.v} onClick={() => setVideoDuration(d.v)}
                          className={cn(
                            "rounded-xl px-3 py-3 text-center border transition-all",
                            videoDuration === d.v ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-lg font-bold">{d.l}</p>
                          <p className="text-[10px] text-gray-400">{d.d}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">配音选择</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {VOICE_OPTIONS.map(v => (
                        <button key={v.value} onClick={() => setVoiceOption(v.value)}
                          className={cn(
                            "flex items-center gap-2 rounded-xl px-3 py-2.5 border transition-all",
                            voiceOption === v.value ? "border-violet-500 bg-violet-50" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <span className="text-base">{v.icon}</span>
                          <span className="text-xs font-medium">{v.label}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">适用平台</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {VIDEO_PLATFORMS.map(p => (
                        <button key={p.key} onClick={() => setVideoPlatform(p.key)}
                          className={cn(
                            "rounded-xl px-2.5 py-2 text-center border transition-all",
                            videoPlatform === p.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{p.label}</p>
                          <p className="text-[10px] text-gray-400">{p.ratio}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* ── Talking Head Config ── */}
              {activeScene === "talking_head" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">数字人形象</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {AVATAR_OPTIONS.map(a => (
                        <button key={a.key} onClick={() => setAvatarType(a.key)}
                          className={cn(
                            "rounded-xl px-3 py-3 text-left border transition-all",
                            avatarType === a.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-sm font-medium">{a.label}</p>
                          <p className="text-[10px] text-gray-400">{a.desc}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">展示方式</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {PRESENTER_STYLES.map(s => (
                        <button key={s.value} onClick={() => setPresenterStyle(s.value)}
                          className={cn(
                            "rounded-xl px-3 py-3 text-center border transition-all",
                            presenterStyle === s.value ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <span className="text-xl block mb-1">{s.icon}</span>
                          <p className="text-xs font-medium">{s.label}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">情感语调</h3>
                    <div className="flex flex-wrap gap-1.5">
                      {EMOTION_OPTIONS.map(e => (
                        <button key={e.key} onClick={() => setVoiceEmotion(e.key)}
                          className={cn(
                            "text-xs px-3 py-1.5 rounded-lg border transition-colors",
                            voiceEmotion === e.key ? "border-violet-500 bg-violet-50 text-violet-600" : "border-gray-100 text-gray-500 hover:border-violet-200"
                          )}>
                          {e.label}
                          <span className="text-gray-400 ml-1">{e.desc}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">语言</h3>
                    <div className="grid grid-cols-4 gap-2">
                      {LANGUAGE_OPTIONS.map(l => (
                        <button key={l.key} onClick={() => setTargetLanguage(l.key)}
                          className={cn(
                            "rounded-xl px-2.5 py-2 text-center border transition-all",
                            targetLanguage === l.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{l.label}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">视频时长</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {[{ v: 15, l: "15s", d: "快节奏" }, { v: 30, l: "30s", d: "标准" }, { v: 60, l: "60s", d: "深度" }].map(d => (
                        <button key={d.v} onClick={() => setVideoDuration(d.v)}
                          className={cn(
                            "rounded-xl px-3 py-3 text-center border transition-all",
                            videoDuration === d.v ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-lg font-bold">{d.l}</p>
                          <p className="text-[10px] text-gray-400">{d.d}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">配音选择</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {VOICE_OPTIONS.map(v => (
                        <button key={v.value} onClick={() => setVoiceOption(v.value)}
                          className={cn(
                            "flex items-center gap-2 rounded-xl px-3 py-2.5 border transition-all",
                            voiceOption === v.value ? "border-violet-500 bg-violet-50" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <span className="text-base">{v.icon}</span>
                          <span className="text-xs font-medium">{v.label}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* ── Oral Broadcast Config ── */}
              {activeScene === "oral_broadcast" && (
                <>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">配音风格</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {VOICE_OPTIONS.map(v => (
                        <button key={v.value} onClick={() => setVoiceOption(v.value)}
                          className={cn(
                            "flex items-center gap-2 rounded-xl px-3 py-2.5 border transition-all",
                            voiceOption === v.value ? "border-violet-500 bg-violet-50" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <span className="text-base">{v.icon}</span>
                          <span className="text-xs font-medium">{v.label}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">语言</h3>
                    <div className="grid grid-cols-4 gap-2">
                      {LANGUAGE_OPTIONS.map(l => (
                        <button key={l.key} onClick={() => setTargetLanguage(l.key)}
                          className={cn(
                            "rounded-xl px-2.5 py-2 text-center border transition-all",
                            targetLanguage === l.key ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-xs font-medium">{l.label}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                    <h3 className="font-semibold text-sm mb-3">视频时长</h3>
                    <div className="grid grid-cols-3 gap-2">
                      {[{ v: 15, l: "15s", d: "快节奏" }, { v: 30, l: "30s", d: "标准" }, { v: 60, l: "60s", d: "深度" }].map(d => (
                        <button key={d.v} onClick={() => setVideoDuration(d.v)}
                          className={cn(
                            "rounded-xl px-3 py-3 text-center border transition-all",
                            videoDuration === d.v ? "border-violet-500 bg-violet-50 ring-1 ring-violet-500" : "border-gray-100 hover:border-violet-200"
                          )}>
                          <p className="text-lg font-bold">{d.l}</p>
                          <p className="text-[10px] text-gray-400">{d.d}</p>
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* ═══ Generate Button ═══ */}
              {activeScene && (
                <div className="bg-white rounded-2xl border border-gray-100 p-5 shadow-sm">
                  <p className="text-[10px] text-gray-400 text-center mb-3">本内容由 AI 生成，仅供参考</p>
                  {activeVideoType === "viral_clone" ? (
                    <button
                      onClick={handleCloneGenerate}
                      disabled={!cloneAnalyzed || generating}
                      className={cn(
                        "btn-primary w-full py-3.5 text-base font-semibold",
                        (!cloneAnalyzed || generating) && "opacity-50 cursor-not-allowed"
                      )}
                    >
                      {generating ? (
                        <><Loader2 className="w-5 h-5 mr-2 animate-spin" />生成中...</>
                      ) : (
                        <><Wand2 className="w-5 h-5 mr-2" />开始爆款复刻</>
                      )}
                    </button>
                  ) : (
                    <button
                      onClick={handleGenerate}
                      disabled={!canGenerate}
                      className={cn(
                        "btn-primary w-full py-3.5 text-base font-semibold",
                        !canGenerate && "opacity-50 cursor-not-allowed"
                      )}
                    >
                      {generating ? (
                        <><Loader2 className="w-5 h-5 mr-2 animate-spin" />生成中...</>
                      ) : (
                        <><Wand2 className="w-5 h-5 mr-2" />立即生成</>
                      )}
                    </button>
                  )}
                  <div className="flex items-center justify-center gap-4 mt-2 text-xs text-gray-400">
                    <span className="flex items-center gap-1"><Zap className="w-3 h-3" />{GENERATE_COST} 积分</span>
                    <span className="flex items-center gap-1"><Clock className="w-3 h-3" />约 30s</span>
                    {user && <span>余额: {user.credits} 积分</span>}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
