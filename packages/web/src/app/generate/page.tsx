"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useDropzone } from "react-dropzone";
import {
  Upload, X, Sparkles, FileText, Loader2,
  CheckCircle2, Zap, Camera,
  Type, Film, Plus,
  Layers, Play, Music, Mic, Clock,
  Hash, Palette, Target, FileImage,
  Crown, Wand2,
  Copy, Globe, Video,
  RotateCw, ZoomIn, PlayCircle, Home, Package,
  Link as LinkIcon,
  Eye, ImageIcon, TrendingUp,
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

/* ═══════════════════════════════════════════════════════════
   Data: Top Tabs + Sub-scene Pills
   ═══════════════════════════════════════════════════════════ */

type TopTabKey = "video" | "image" | "detail";

const TOP_TABS: { key: TopTabKey; label: string; icon: string; badge?: string }[] = [
  { key: "video", label: "短视频", icon: "⚡", badge: "热门" },
  { key: "image", label: "商品主图", icon: "🖼️" },
  { key: "detail", label: "详情页", icon: "📄" },
];

type SubScene = {
  key: string;
  label: string;
  icon: string;
  sceneType: SceneType;
  badge?: string;
  /** Auto-applied hints when selected */
  styleHint?: string;
  categoryHint?: string;
};

const SUB_SCENES: Record<TopTabKey, SubScene[]> = {
  video: [
    { key: "pv", label: "产品展示", icon: "📷", sceneType: "product_video" },
    { key: "th", label: "人物讲解", icon: "🎤", sceneType: "talking_head" },
    { key: "ob", label: "口播视频", icon: "🎙️", sceneType: "oral_broadcast" },
    { key: "vc", label: "爆款复刻", icon: "✨", sceneType: "viral_clone", badge: "HOT" },
  ],
  image: [
    { key: "img_beauty", label: "美妆", icon: "💄", sceneType: "main_image", categoryHint: "beauty" },
    { key: "img_digital", label: "数码", icon: "📱", sceneType: "main_image", categoryHint: "digital" },
    { key: "img_food", label: "食品", icon: "🍜", sceneType: "main_image", categoryHint: "food" },
    { key: "img_fashion", label: "服饰", icon: "👗", sceneType: "main_image", categoryHint: "fashion" },
  ],
  detail: [
    { key: "dp_minimal", label: "简约", icon: "⬜", sceneType: "detail_page", styleHint: "modern" },
    { key: "dp_scene", label: "场景", icon: "🏞️", sceneType: "detail_page", styleHint: "warm" },
    { key: "dp_creative", label: "创意", icon: "🎨", sceneType: "detail_page", styleHint: "tech" },
    { key: "dp_brand", label: "品牌", icon: "📖", sceneType: "detail_page", styleHint: "luxury" },
  ],
};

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
  { name: "淘宝", size: "800×800", color: "bg-orange-50 text-orange-500 border-orange-200" },
  { name: "京东", size: "800×800", color: "bg-red-50 text-red-500 border-red-200" },
  { name: "拼多多", size: "750×352", color: "bg-red-50 text-red-600 border-red-200" },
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

/* ─── Scene title map ─── */
const SCENE_TITLES: Record<string, { title: string; desc: string; icon: any }> = {
  product_video: { title: "产品展示视频", desc: "AI 自动生成环绕拍摄·产品特写视频", icon: Video },
  talking_head: { title: "人物讲解视频", desc: "AI 生成真人模特手持展示讲解视频", icon: Mic },
  oral_broadcast: { title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", icon: Music },
  viral_clone: { title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", icon: Copy },
  main_image: { title: "商品主图", desc: "AI 一键生成 5 套电商主图方案", icon: ImageIcon },
  detail_page: { title: "详情页", desc: "AI 智能生成详情页模块内容", icon: FileText },
};

/* ─── Section Card wrapper ─── */
function SectionCard({ children, label, icon: Icon, extra, className }: {
  children: React.ReactNode; label: string; icon?: any; extra?: React.ReactNode; className?: string;
}) {
  return (
    <div className={cn("card-static p-5 space-y-4", className)}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          {Icon && (
            <div className="w-7 h-7 rounded-lg bg-gray-100 flex items-center justify-center">
              <Icon className="w-3.5 h-3.5 text-gray-600" />
            </div>
          )}
          <h3 className="font-semibold text-sm text-gray-800">{label}</h3>
        </div>
        {extra}
      </div>
      {children}
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════
   Main Page Component
   ═══════════════════════════════════════════════════════════ */

export default function GeneratePage() {
  const router = useRouter();
  const { user } = useAuthStore();

  /* ─── Navigation state ─── */
  const [activeTab, setActiveTab] = useState<TopTabKey>("video");
  const [activeSubKey, setActiveSubKey] = useState("pv");

  const currentSub = SUB_SCENES[activeTab].find(s => s.key === activeSubKey) || SUB_SCENES[activeTab][0];
  const activeScene = currentSub.sceneType;

  /* ─── Tab switch handler ─── */
  const switchTab = (tab: TopTabKey) => {
    setActiveTab(tab);
    const first = SUB_SCENES[tab][0];
    setActiveSubKey(first.key);
    // Apply style/category hints from first pill
    if (first.styleHint) setDetailStyle(first.styleHint);
    if (first.categoryHint) setQualityCategory(first.categoryHint);
    // Reset scene-specific state
    setScriptSegments(DEFAULT_SEGMENTS.map(s => ({ ...s, content: "" })));
    setCloneAnalyzed(false);
    setCloneShots([]);
    setCloneVideoUrl("");
    setVideoDuration(30);
  };

  /* ─── Sub-scene switch handler ─── */
  const switchSub = (sub: SubScene) => {
    setActiveSubKey(sub.key);
    if (sub.styleHint) setDetailStyle(sub.styleHint);
    if (sub.categoryHint) setQualityCategory(sub.categoryHint);
    // Reset scene-specific state on scene type change
    if (sub.sceneType !== currentSub.sceneType) {
      setScriptSegments(DEFAULT_SEGMENTS.map(s => ({ ...s, content: "" })));
      setCloneAnalyzed(false);
      setCloneShots([]);
      setCloneVideoUrl("");
      setVideoDuration(30);
    }
  };

  /* ─── Common state (persisted across scenes) ─── */
  const [images, setImages] = useState<UploadedImage[]>([]);
  const [sellingPoints, setSellingPoints] = useState("");
  const [generating, setGenerating] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeProgress, setAnalyzeProgress] = useState(0);

  /* ─── Multi-modal inputs ─── */
  const [referenceVideoUrl, setReferenceVideoUrl] = useState("");
  const [referenceLink, setReferenceLink] = useState("");
  const [linkParsing, setLinkParsing] = useState(false);

  /* ─── Main image state ─── */
  const [style, setStyle] = useState("简约白底");
  const [platform, setPlatform] = useState("淘宝");
  const [customWidth, setCustomWidth] = useState("800");
  const [customHeight, setCustomHeight] = useState("800");

  /* ─── Detail page state ─── */
  const [detailModules, setDetailModules] = useState(["hero", "selling_point", "params", "scene"]);
  const [detailStyle, setDetailStyle] = useState("modern");

  /* ─── Video state ─── */
  const [videoDuration, setVideoDuration] = useState(30);
  const [voiceOption, setVoiceOption] = useState("female_warm");
  const [voiceEmotion, setVoiceEmotion] = useState("professional");
  const [productVideoMode, setProductVideoMode] = useState("rotate_360");
  const [qualityCategory, setQualityCategory] = useState("");
  const [videoPlatform, setVideoPlatform] = useState("douyin");

  /* ─── Talking head state ─── */
  const [avatarType, setAvatarType] = useState("model_female_01");
  const [targetLanguage, setTargetLanguage] = useState("zh");
  const [scriptSegments, setScriptSegments] = useState(
    DEFAULT_SEGMENTS.map(s => ({ ...s, content: "" }))
  );
  const [scriptGenerating, setScriptGenerating] = useState(false);

  /* ─── Presenter state ─── */
  const [presenterStyle, setPresenterStyle] = useState("handheld");
  const [presenterRole, setPresenterRole] = useState("pro_female");

  /* ─── Viral clone state ─── */
  const [cloneVideoUrl, setCloneVideoUrl] = useState("");
  const [cloneAnalyzing, setCloneAnalyzing] = useState(false);
  const [cloneAnalyzed, setCloneAnalyzed] = useState(false);
  const [cloneTaskId, setCloneTaskId] = useState("");
  const [cloneShots, setCloneShots] = useState<any[]>([]);
  const [cloneSceneStyle, setCloneSceneStyle] = useState("简约白底");

  const analyzeTimerRef = useRef<any>(null);
  const analyzeAbortRef = useRef<AbortController | null>(null);

  /* ─── Image upload ─── */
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
        const res = await api.upload(files[i]);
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

  /* ─── AI Analysis ─── */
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
      const res = await api.analyzeImage(urls, isPresenter ? "presenter_script" : undefined);
      clearInterval(timer);
      setAnalyzeProgress(100);
      if (isPresenter && res.script_segments) {
        const segs = scriptSegments.map(s => ({
          ...s,
          content: res.script_segments?.[s.key] || s.content,
        }));
        setScriptSegments(segs);
      }
      if (res.selling_points && !sellingPoints) {
        setTimeout(() => setSellingPoints(res.selling_points), 200);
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

  /* ─── AI Script Generation ─── */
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

  /* ─── Link parsing ─── */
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

  /* ─── Clone analysis ─── */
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

  /* ─── Can generate ─── */
  const canGenerate = (() => {
    if (generating) return false;
    if (!activeScene) return false;
    if (activeScene === "viral_clone") return cloneAnalyzed;
    return images.length > 0 && !images.some(i => i.uploading);
  })();

  /* ─── 进入页面时检查有无正在进行的任务 ─── */
  useEffect(() => {
    const pending = localStorage.getItem("active_task_id");
    if (pending) {
      // 检查任务是否仍在进行
      api.getTask(pending).then((t: any) => {
        if (t.status === "processing" || t.status === "pending") {
          toast("检测到正在进行的任务，正在跳转...", { icon: "⏳" });
          router.push(`/result/${pending}`);
        } else {
          // 任务已完成/失败，清理
          localStorage.removeItem("active_task_id");
        }
      }).catch(() => {
        localStorage.removeItem("active_task_id");
      });
    }
  }, []);

  /* ─── Generate ─── */
  const handleGenerate = async () => {
    if (!user) { toast.error("请先登录"); router.push("/login"); return; }
    if (!canGenerate || !activeScene) return;
    setGenerating(true);
    const taskId = crypto.randomUUID();
    // 保存正在进行的任务ID，用于退出后恢复
    localStorage.setItem("active_task_id", taskId);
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

  /* ─── Handle clone generate ─── */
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

  /* ─── Render helpers ─── */
  const needsImages = activeScene !== "viral_clone";
  const needsSellingPoints = activeScene !== "viral_clone" && activeScene !== "talking_head";
  const sceneMeta = SCENE_TITLES[activeScene] || { title: "AI 生成", desc: "配置参数", icon: Sparkles };

  return (
    <div className="min-h-screen bg-[#f8f9fc]">

      {/* ═══ Hero + Tabs (combined header) ═══ */}
      <div className="bg-white border-b border-gray-100">
        <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8">
          {/* Title row */}
          <div className="pt-6 md:pt-8 pb-5">
            <h1 className="text-xl md:text-2xl font-bold tracking-tight text-gray-900">
              AI 商品视频生成
            </h1>
            <p className="text-xs text-gray-400 mt-1">上传商品图，AI 一键生成短视频、主图、详情页</p>
          </div>

          {/* ── Top Tabs: underline style ── */}
          <div className="flex items-center gap-0 -mb-px">
            {TOP_TABS.map(tab => {
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => switchTab(tab.key)}
                  className={cn(
                    "relative flex items-center gap-1.5 sm:gap-2 px-3.5 sm:px-6 py-3 sm:py-3.5 text-[13px] sm:text-sm font-medium whitespace-nowrap transition-all duration-200",
                    isActive
                      ? "text-violet-700"
                      : "text-gray-400 hover:text-violet-500"
                  )}
                >
                  <span className="text-base">{tab.icon}</span>
                  <span>{tab.label}</span>
                  {tab.badge && (
                    <span className="text-[10px] px-1.5 py-0.5 rounded-full font-bold bg-gradient-to-r from-red-500 to-pink-500 text-white">
                      {tab.badge}
                    </span>
                  )}
                  {/* Active underline */}
                  {isActive && (
                    <span className="absolute bottom-0 left-3 right-3 h-0.5 rounded-full bg-violet-600" />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* ═══ Sub-scene Pills ═══ */}
      <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 pt-6 pb-2">
        <div className="flex items-center gap-2.5 overflow-x-auto no-scrollbar">
          {SUB_SCENES[activeTab].map(sub => {
            const isActive = activeSubKey === sub.key;
            return (
              <button
                key={sub.key}
                onClick={() => switchSub(sub)}
                className={cn(
                  "flex items-center gap-1.5 sm:gap-2 px-3.5 sm:px-5 py-2 sm:py-2.5 rounded-xl text-xs sm:text-[13px] font-medium whitespace-nowrap transition-all duration-200",
                  isActive
                    ? "bg-violet-600 text-white shadow-sm shadow-violet-200"
                    : "bg-gray-100 text-gray-500 hover:bg-violet-50 hover:text-violet-600"
                )}
              >
                <span>{sub.icon}</span>
                <span>{sub.label}</span>
                {sub.badge && (
                  <span className={cn(
                    "text-[10px] px-1.5 py-0.5 rounded-full font-bold ml-0.5",
                    isActive ? "bg-white/25 text-white" : "bg-gradient-to-r from-red-500 to-pink-500 text-white"
                  )}>
                    {sub.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* ═══ Form Content ═══ */}
      <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-4 md:py-6">

        {/* Scene title */}
        <div className="flex items-center gap-2.5 mb-5">
          <div className="w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center">
            <sceneMeta.icon className="w-4 h-4 text-gray-600" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-800">{sceneMeta.title}</h2>
            <p className="text-[11px] text-gray-400">{sceneMeta.desc}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

          {/* ═══ Left Column ═══ */}
          <div className="space-y-5">

            {/* ── Multi-modal Input: Link ── */}
            {(activeScene === "product_video" || activeScene === "talking_head") && (
              <SectionCard label="商品链接" icon={LinkIcon}
                extra={<span className="text-[11px] text-gray-400 bg-gray-50 px-2 py-0.5 rounded-md">选填</span>}
              >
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
                      className="btn-secondary text-xs px-4 py-2 whitespace-nowrap"
                    >
                      {linkParsing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : "解析"}
                    </button>
                  )}
                </div>
              </SectionCard>
            )}

            {/* ── Image Upload ── */}
            {needsImages && (
              <SectionCard label="商品图片" icon={Camera}
                extra={<span className="text-[11px] font-medium text-gray-700 bg-gray-100 px-2 py-0.5 rounded-md">{images.length}/5</span>}
              >
                {images.length === 0 ? (
                  <div
                    {...getRootProps()}
                    className={cn(
                      "border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all duration-300",
                      isDragActive
                        ? "border-gray-400 bg-gray-50/50 scale-[1.01]"
                        : "border-gray-200 hover:border-gray-300 hover:bg-gray-50/20"
                    )}
                  >
                    <input {...getInputProps()} />
                    <div className="w-16 h-16 rounded-2xl bg-gray-100 flex items-center justify-center mx-auto mb-4">
                      <Upload className="w-7 h-7 text-gray-400" />
                    </div>
                    <p className="font-semibold text-gray-700 text-sm">拖拽或点击上传商品图片</p>
                    <p className="text-xs text-gray-400 mt-1.5">支持 JPG / PNG / WEBP / HEIC，最多 5 张</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-2.5">
                    {images.map((img, i) => (
                      <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-gray-100 hover:ring-gray-300 transition-all">
                        <img src={img.preview} alt="" className="w-full h-full object-cover" />
                        {img.uploading && (
                          <div className="absolute inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center">
                            <Loader2 className="w-5 h-5 text-white animate-spin" />
                          </div>
                        )}
                        {!img.uploading && img.url && (
                          <div className="absolute top-1.5 right-1.5 w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center shadow-sm">
                            <CheckCircle2 className="w-3 h-3 text-white" />
                          </div>
                        )}
                        <button
                          onClick={() => removeImage(i)}
                          className="absolute top-1.5 left-1.5 w-6 h-6 rounded-full bg-black/60 text-white flex items-center justify-center opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                    {images.length < 5 && (
                      <div {...getRootProps()} className="aspect-square rounded-xl border-2 border-dashed border-gray-200 flex items-center justify-center cursor-pointer hover:border-gray-300 hover:bg-gray-50 transition-all duration-200">
                        <input {...getInputProps()} />
                        <Plus className="w-6 h-6 text-gray-300" />
                      </div>
                    )}
                  </div>
                )}
              </SectionCard>
            )}

            {/* ── Reference Video (product_video) ── */}
            {activeScene === "product_video" && (
              <SectionCard label="参考视频" icon={Video}
                extra={<span className="text-[11px] text-gray-400 bg-gray-50 px-2 py-0.5 rounded-md">选填</span>}
              >
                <input
                  type="text"
                  value={referenceVideoUrl}
                  onChange={e => setReferenceVideoUrl(e.target.value)}
                  placeholder="粘贴参考视频链接（抖音/快手/小红书）"
                  className="input-field text-sm w-full"
                />
              </SectionCard>
            )}

            {/* ── Selling Points ── */}
            {needsSellingPoints && (
              <SectionCard label={activeScene === "product_video" ? "视频文案" : "商品卖点"} icon={Type}
                extra={sellingPoints ? (
                  <button onClick={() => setSellingPoints("")} className="text-[11px] text-gray-400 hover:text-red-500 transition-colors">
                    清空
                  </button>
                ) : undefined}
              >
                {analyzing && (
                  <div className="bg-gray-50 rounded-xl p-3.5">
                    <div className="flex items-center justify-between text-xs mb-2">
                      <span className="text-gray-700 font-medium flex items-center gap-1.5">
                        <Sparkles className="w-3 h-3 animate-pulse-soft" />AI 正在识别商品信息...
                      </span>
                      <span className="text-gray-600 font-semibold">{Math.round(analyzeProgress)}%</span>
                    </div>
                    <div className="h-1.5 bg-white/80 rounded-full overflow-hidden">
                      <div className="h-full bg-gray-900 rounded-full transition-all duration-300" style={{ width: `${analyzeProgress}%` }} />
                    </div>
                  </div>
                )}
                <textarea
                  value={sellingPoints}
                  onChange={e => setSellingPoints(e.target.value)}
                  placeholder={analyzing ? "可直接输入，AI 文案生成完会自动填入" : "上传图片后 AI 自动生成，也可手动输入商品卖点"}
                  className="input-field text-sm w-full min-h-[88px] resize-y"
                />
                <div className="flex flex-wrap gap-1.5">
                  {["材质工艺", "核心功能", "使用场景", "目标人群", "规格参数", "品牌优势"].map(tag => (
                    <button
                      key={tag}
                      onClick={() => setSellingPoints(sp => sp + (sp ? "，" : "") + tag + "：")}
                      className="text-[11px] px-2.5 py-1 rounded-lg bg-gray-50 text-gray-500 hover:bg-gray-50 hover:text-gray-700 transition-colors"
                    >
                      + {tag}
                    </button>
                  ))}
                </div>
              </SectionCard>
            )}

            {/* ── Script Editor (talking_head & oral_broadcast) ── */}
            {(activeScene === "talking_head" || activeScene === "oral_broadcast") && (
              <SectionCard
                label={activeScene === "talking_head" ? "口播脚本" : "讲解脚本"}
                icon={FileText}
                extra={
                  <button
                    onClick={generateScript}
                    disabled={scriptGenerating}
                    className="text-[11px] px-3 py-1.5 rounded-lg bg-violet-600 text-white hover:bg-violet-700 transition-all flex items-center gap-1.5 shadow-sm"
                  >
                    {scriptGenerating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Wand2 className="w-3 h-3" />}
                    AI 生成脚本
                  </button>
                }
              >
                <div className="space-y-2.5">
                  {scriptSegments.map((seg, i) => (
                    <div key={seg.key} className={cn(
                      "rounded-xl border transition-all duration-200",
                      seg.enabled ? "border-gray-200 bg-white shadow-sm" : "border-gray-100 bg-gray-50/50 opacity-50"
                    )}>
                      <div className="flex items-center justify-between px-4 py-3">
                        <div className="flex items-center gap-2.5">
                          <span className="text-lg">{seg.icon}</span>
                          <span className="text-sm font-medium text-gray-700">{seg.label}</span>
                        </div>
                        <button
                          onClick={() => setScriptSegments(prev => prev.map((s, j) => j === i ? { ...s, enabled: !s.enabled, content: s.enabled ? "" : s.content } : s))}
                          className={cn("w-9 h-5 rounded-full transition-colors relative", seg.enabled ? "bg-violet-600" : "bg-gray-300")}
                        >
                          <div className={cn("w-4 h-4 rounded-full bg-white absolute top-0.5 transition-all shadow-sm", seg.enabled ? "left-[18px]" : "left-0.5")} />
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
                <p className="text-[11px] text-gray-400 flex items-center gap-1.5 pt-1">
                  <Sparkles className="w-3 h-3" />
                  {activeScene === "talking_head" ? "关闭不需要的段落，AI 会自动跳过" : "AI 将根据脚本生成配音视频，无需数字人"}
                </p>
              </SectionCard>
            )}

            {/* ── Viral Clone: Video Input ── */}
            {activeScene === "viral_clone" && (
              <>
                <SectionCard label="参考视频" icon={Copy}>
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
                      className="btn-primary text-sm py-2.5 px-6"
                    >
                      {cloneAnalyzing ? (
                        <><Loader2 className="w-4 h-4 mr-2 animate-spin" />分析中...</>
                      ) : (
                        <><Eye className="w-4 h-4 mr-2" />开始分析</>
                      )}
                    </button>
                  )}
                </SectionCard>

                {/* Clone shots preview */}
                {cloneAnalyzed && cloneShots.length > 0 && (
                  <SectionCard label="分镜预览" icon={Film}
                    extra={<span className="badge-gray text-[11px]">{cloneShots.length}个镜头</span>}
                  >
                    <div className="flex gap-3 overflow-x-auto pb-2 no-scrollbar">
                      {cloneShots.map((shot: any, i: number) => (
                        <div key={i} className="flex-shrink-0 w-28">
                          {shot.frame_url ? (
                            <img src={shot.frame_url} alt="" className="w-28 h-20 rounded-xl object-cover ring-1 ring-gray-100" />
                          ) : (
                            <div className="w-28 h-20 rounded-xl bg-gray-50 flex items-center justify-center">
                              <Film className="w-6 h-6 text-gray-300" />
                            </div>
                          )}
                          <p className="text-[11px] text-gray-500 mt-1.5 truncate">{shot.analysis?.description || `镜头${i + 1}`}</p>
                          <p className="text-[10px] text-gray-400">{shot.duration}s</p>
                        </div>
                      ))}
                    </div>
                  </SectionCard>
                )}

                {/* Clone: product image + style */}
                {cloneAnalyzed && (
                  <>
                    <SectionCard label="替换商品图" icon={Camera}
                      extra={<span className="text-[11px] text-gray-400 bg-gray-50 px-2 py-0.5 rounded-md">选填</span>}
                    >
                      <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-2.5">
                        {images.map((img, i) => (
                          <div key={i} className="relative aspect-square rounded-xl overflow-hidden group ring-1 ring-gray-100">
                            <img src={img.preview} alt="" className="w-full h-full object-cover" />
                            {img.uploading && (
                              <div className="absolute inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center">
                                <Loader2 className="w-5 h-5 text-white animate-spin" />
                              </div>
                            )}
                            <button onClick={() => removeImage(i)} className="absolute top-1.5 left-1.5 w-5 h-5 rounded-full bg-black/60 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                              <X className="w-3 h-3" />
                            </button>
                          </div>
                        ))}
                        {images.length < 5 && (
                          <div {...getRootProps()} className="aspect-square rounded-xl border-2 border-dashed border-gray-200 flex items-center justify-center cursor-pointer hover:border-gray-300 transition-colors">
                            <input {...getInputProps()} />
                            <Plus className="w-6 h-6 text-gray-300" />
                          </div>
                        )}
                      </div>
                    </SectionCard>

                    <SectionCard label="场景风格" icon={Palette}>
                      <div className="grid grid-cols-3 sm:grid-cols-4 md:grid-cols-5 gap-2">
                        {STYLE_PRESETS.map(s => (
                          <button key={s.name} onClick={() => setCloneSceneStyle(s.name)}
                            className={cn(
                              "rounded-xl p-3 text-center transition-all border",
                              cloneSceneStyle === s.name
                                ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                                : "border-gray-100 hover:border-gray-300 hover:bg-gray-50"
                            )}>
                            <span className="text-lg">{s.icon}</span>
                            <p className="text-[11px] font-medium mt-1">{s.name}</p>
                          </button>
                        ))}
                      </div>
                    </SectionCard>
                  </>
                )}
              </>
            )}

            {/* ── Main Image: Style (balanced to left) ── */}
            {activeScene === "main_image" && (
              <SectionCard label="主图风格" icon={Palette}>
                <div className="grid grid-cols-2 gap-2.5">
                  {STYLE_PRESETS.map(s => (
                    <button key={s.name} onClick={() => setStyle(s.name)}
                      className={cn(
                        "rounded-xl p-3.5 transition-all border group",
                        style === s.name
                          ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                          : "border-gray-100 hover:border-gray-300 hover:shadow-sm"
                      )}>
                      <div className={cn("w-full h-10 rounded-lg bg-gradient-to-r mb-2.5 transition-transform group-hover:scale-[1.02]", s.gradient)} />
                      <p className="text-xs font-semibold text-gray-700">{s.name}</p>
                      <p className="text-[10px] text-gray-400 mt-0.5">{s.desc}</p>
                    </button>
                  ))}
                </div>
              </SectionCard>
            )}

            {/* ── Detail Page: Modules (balanced to left) ── */}
            {activeScene === "detail_page" && (
              <SectionCard label="内容模块" icon={Layers}>
                <div className="grid grid-cols-2 gap-2.5">
                  {DETAIL_MODULES.map(m => {
                    const isActive = detailModules.includes(m.key);
                    return (
                      <button key={m.key}
                        onClick={() => setDetailModules(prev =>
                          isActive ? prev.filter(k => k !== m.key) : [...prev, m.key]
                        )}
                        className={cn(
                          "flex items-center gap-2.5 rounded-xl px-3.5 py-3 border transition-all",
                          isActive
                            ? "border-violet-600 bg-violet-50 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <m.icon className={cn("w-4 h-4", isActive ? "text-gray-700" : "text-gray-400")} />
                        <span className={cn("text-xs font-medium", isActive ? "text-gray-800" : "text-gray-500")}>{m.label}</span>
                      </button>
                    );
                  })}
                </div>
              </SectionCard>
            )}

            {/* ── Product Video: Mode (balanced to left) ── */}
            {activeScene === "product_video" && (
              <SectionCard label="展示模式" icon={Play}>
                <div className="space-y-2">
                  {PRODUCT_VIDEO_MODES.map(m => {
                    const Icon = MODE_ICONS[m.icon] || PlayCircle;
                    const isActive = productVideoMode === m.key;
                    return (
                      <button key={m.key} onClick={() => setProductVideoMode(m.key)}
                        className={cn(
                          "w-full flex items-center gap-3 rounded-xl px-4 py-3.5 border transition-all text-left",
                          isActive
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300 hover:bg-gray-50/50"
                        )}>
                        <div className={cn("w-9 h-9 rounded-lg flex items-center justify-center", isActive ? "bg-gray-100" : "bg-gray-50")}>
                          <Icon className={cn("w-4.5 h-4.5", isActive ? "text-gray-700" : "text-gray-400")} />
                        </div>
                        <div>
                          <p className="text-sm font-medium text-gray-700">{m.label}</p>
                          <p className="text-[11px] text-gray-400">{m.desc}</p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </SectionCard>
            )}

            {/* ── Talking Head: Avatar (balanced to left) ── */}
            {activeScene === "talking_head" && (
              <>
                <SectionCard label="数字人形象" icon={Crown}>
                  <div className="grid grid-cols-2 gap-2.5">
                    {AVATAR_OPTIONS.map(a => (
                      <button key={a.key} onClick={() => setAvatarType(a.key)}
                        className={cn(
                          "rounded-xl px-3.5 py-3 text-left border transition-all",
                          avatarType === a.key
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-sm font-medium text-gray-700">{a.label}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{a.desc}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="展示方式" icon={Camera}>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                    {PRESENTER_STYLES.map(s => (
                      <button key={s.value} onClick={() => setPresenterStyle(s.value)}
                        className={cn(
                          "rounded-xl px-3 py-3.5 text-center border transition-all",
                          presenterStyle === s.value
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <span className="text-2xl block mb-1">{s.icon}</span>
                        <p className="text-xs font-medium text-gray-700">{s.label}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}
          </div>

          {/* ═══ Right Column ═══ */}
          <div className="space-y-5">

            {/* ── Main Image Config ── */}
            {activeScene === "main_image" && (
              <>
                <SectionCard label="适用平台" icon={Globe}>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {PLATFORM_LIST.map(p => (
                      <button key={p.name} onClick={() => setPlatform(p.name)}
                        className={cn(
                          "rounded-xl px-2.5 py-2.5 text-center transition-all border",
                          platform === p.name
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-semibold">{p.name}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{p.size}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="商品品类" icon={Target}
                  extra={<span className="text-[11px] text-gray-400">优化 AI 提示词</span>}
                >
                  <div className="flex flex-wrap gap-1.5">
                    {CATEGORY_OPTIONS.map(c => (
                      <button key={c.key} onClick={() => setQualityCategory(k => k === c.key ? "" : c.key)}
                        className={cn(
                          "text-[11px] px-3 py-1.5 rounded-lg border transition-all",
                          qualityCategory === c.key
                            ? "border-violet-600 bg-violet-50 text-violet-700 shadow-sm"
                            : "border-gray-100 text-gray-500 hover:border-gray-300 hover:bg-gray-50"
                        )}>
                        {c.label}
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}

            {/* ── Detail Page Config ── */}
            {activeScene === "detail_page" && (
              <>
                <SectionCard label="设计风格" icon={Palette}>
                  <div className="grid grid-cols-2 gap-2.5">
                    {DETAIL_STYLES.map(s => (
                      <button key={s.key} onClick={() => setDetailStyle(s.key)}
                        className={cn(
                          "rounded-xl px-3.5 py-3 text-left border transition-all",
                          detailStyle === s.key
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-semibold">{s.label}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{s.desc}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="适用平台" icon={Globe}>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {PLATFORM_LIST.map(p => (
                      <button key={p.name} onClick={() => setPlatform(p.name)}
                        className={cn(
                          "rounded-xl px-2.5 py-2.5 text-center transition-all border",
                          platform === p.name
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-semibold">{p.name}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{p.size}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}

            {/* ── Product Video Config ── */}
            {activeScene === "product_video" && (
              <>
                <SectionCard label="品类优化" icon={Target}>
                  <div className="flex flex-wrap gap-1.5">
                    {CATEGORY_OPTIONS.map(c => (
                      <button key={c.key} onClick={() => setQualityCategory(k => k === c.key ? "" : c.key)}
                        className={cn(
                          "text-[11px] px-3 py-1.5 rounded-lg border transition-all",
                          qualityCategory === c.key
                            ? "border-violet-600 bg-violet-50 text-violet-700 shadow-sm"
                            : "border-gray-100 text-gray-500 hover:border-gray-300"
                        )}>
                        {c.label}
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="视频时长" icon={Clock}>
                  <div className="grid grid-cols-3 gap-2.5">
                    {[{ v: 15, l: "15s", d: "快节奏种草" }, { v: 30, l: "30s", d: "标准推荐" }, { v: 60, l: "60s", d: "深度展示" }].map(d => (
                      <button key={d.v} onClick={() => setVideoDuration(d.v)}
                        className={cn(
                          "rounded-xl px-3 py-3.5 text-center border transition-all",
                          videoDuration === d.v
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xl font-bold text-gray-700">{d.l}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{d.d}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="配音选择" icon={Music}>
                  <div className="grid grid-cols-2 gap-2.5">
                    {VOICE_OPTIONS.map(v => (
                      <button key={v.value} onClick={() => setVoiceOption(v.value)}
                        className={cn(
                          "flex items-center gap-2.5 rounded-xl px-3.5 py-3 border transition-all",
                          voiceOption === v.value
                            ? "border-violet-600 bg-violet-50 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <span className="text-lg">{v.icon}</span>
                        <span className="text-xs font-medium text-gray-700">{v.label}</span>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="适用平台" icon={Globe}>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                    {VIDEO_PLATFORMS.map(p => (
                      <button key={p.key} onClick={() => setVideoPlatform(p.key)}
                        className={cn(
                          "rounded-xl px-2.5 py-2.5 text-center border transition-all",
                          videoPlatform === p.key
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-semibold">{p.label}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{p.ratio}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}

            {/* ── Talking Head Config ── */}
            {activeScene === "talking_head" && (
              <>
                <SectionCard label="情感语调" icon={Mic}>
                  <div className="flex flex-wrap gap-1.5">
                    {EMOTION_OPTIONS.map(e => (
                      <button key={e.key} onClick={() => setVoiceEmotion(e.key)}
                        className={cn(
                          "text-[11px] px-3 py-1.5 rounded-lg border transition-all",
                          voiceEmotion === e.key
                            ? "border-violet-600 bg-violet-50 text-violet-700 shadow-sm"
                            : "border-gray-100 text-gray-500 hover:border-gray-300"
                        )}>
                        {e.label}
                        <span className="text-gray-400 ml-1">{e.desc}</span>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="语言" icon={Globe}>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    {LANGUAGE_OPTIONS.map(l => (
                      <button key={l.key} onClick={() => setTargetLanguage(l.key)}
                        className={cn(
                          "rounded-xl px-2.5 py-2.5 text-center border transition-all",
                          targetLanguage === l.key
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-medium">{l.label}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="视频时长" icon={Clock}>
                  <div className="grid grid-cols-3 gap-2.5">
                    {[{ v: 15, l: "15s", d: "快节奏" }, { v: 30, l: "30s", d: "标准" }, { v: 60, l: "60s", d: "深度" }].map(d => (
                      <button key={d.v} onClick={() => setVideoDuration(d.v)}
                        className={cn(
                          "rounded-xl px-3 py-3.5 text-center border transition-all",
                          videoDuration === d.v
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xl font-bold text-gray-700">{d.l}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{d.d}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="配音选择" icon={Music}>
                  <div className="grid grid-cols-2 gap-2.5">
                    {VOICE_OPTIONS.map(v => (
                      <button key={v.value} onClick={() => setVoiceOption(v.value)}
                        className={cn(
                          "flex items-center gap-2.5 rounded-xl px-3.5 py-3 border transition-all",
                          voiceOption === v.value
                            ? "border-violet-600 bg-violet-50 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <span className="text-lg">{v.icon}</span>
                        <span className="text-xs font-medium text-gray-700">{v.label}</span>
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}

            {/* ── Oral Broadcast Config ── */}
            {activeScene === "oral_broadcast" && (
              <>
                <SectionCard label="配音风格" icon={Music}>
                  <div className="grid grid-cols-2 gap-2.5">
                    {VOICE_OPTIONS.map(v => (
                      <button key={v.value} onClick={() => setVoiceOption(v.value)}
                        className={cn(
                          "flex items-center gap-2.5 rounded-xl px-3.5 py-3 border transition-all",
                          voiceOption === v.value
                            ? "border-violet-600 bg-violet-50 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <span className="text-lg">{v.icon}</span>
                        <span className="text-xs font-medium text-gray-700">{v.label}</span>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="语言" icon={Globe}>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                    {LANGUAGE_OPTIONS.map(l => (
                      <button key={l.key} onClick={() => setTargetLanguage(l.key)}
                        className={cn(
                          "rounded-xl px-2.5 py-2.5 text-center border transition-all",
                          targetLanguage === l.key
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xs font-medium">{l.label}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
                <SectionCard label="视频时长" icon={Clock}>
                  <div className="grid grid-cols-3 gap-2.5">
                    {[{ v: 15, l: "15s", d: "快节奏" }, { v: 30, l: "30s", d: "标准" }, { v: 60, l: "60s", d: "深度" }].map(d => (
                      <button key={d.v} onClick={() => setVideoDuration(d.v)}
                        className={cn(
                          "rounded-xl px-3 py-3.5 text-center border transition-all",
                          videoDuration === d.v
                            ? "border-violet-600 bg-violet-50 ring-1 ring-violet-600/10 shadow-sm"
                            : "border-gray-100 hover:border-gray-300"
                        )}>
                        <p className="text-xl font-bold text-gray-700">{d.l}</p>
                        <p className="text-[10px] text-gray-400 mt-0.5">{d.d}</p>
                      </button>
                    ))}
                  </div>
                </SectionCard>
              </>
            )}

            {/* ═══ Generate Button (Premium CTA) ═══ */}
            <div className="card-elevated p-5 sticky top-4">
              <div className="text-center mb-4">
                <p className="text-[10px] text-gray-400">本内容由 AI 生成，仅供参考</p>
              </div>
              {activeScene === "viral_clone" ? (
                <button
                  onClick={handleCloneGenerate}
                  disabled={!cloneAnalyzed || generating}
                  className={cn(
                    "w-full py-3.5 rounded-2xl font-semibold text-base text-white",
                    "bg-violet-600 cursor-pointer",
                    "hover:bg-violet-700",
                    "transition-all duration-300 shadow-lg shadow-violet-600/20",
                    "hover:shadow-xl hover:shadow-violet-600/30 hover:-translate-y-0.5",
                    "active:translate-y-0 active:scale-[0.98]",
                    "flex items-center justify-center gap-2",
                    (!cloneAnalyzed || generating) && "opacity-50 cursor-not-allowed hover:translate-y-0 hover:shadow-lg"
                  )}
                >
                  {generating ? (
                    <><Loader2 className="w-5 h-5 animate-spin" />生成中...</>
                  ) : (
                    <><Wand2 className="w-5 h-5" />开始爆款复刻</>
                  )}
                </button>
              ) : (
                <button
                  onClick={handleGenerate}
                  disabled={!canGenerate}
                  className={cn(
                    "w-full py-3.5 rounded-2xl font-semibold text-base text-white",
                    "bg-violet-600 cursor-pointer",
                    "hover:bg-violet-700",
                    "transition-all duration-300 shadow-lg shadow-violet-600/20",
                    "hover:shadow-xl hover:shadow-violet-600/30 hover:-translate-y-0.5",
                    "active:translate-y-0 active:scale-[0.98]",
                    "flex items-center justify-center gap-2",
                    !canGenerate && "opacity-50 cursor-not-allowed hover:translate-y-0 hover:shadow-lg"
                  )}
                >
                  {generating ? (
                    <><Loader2 className="w-5 h-5 animate-spin" />生成中...</>
                  ) : (
                    <><Wand2 className="w-5 h-5" />立即生成</>
                  )}
                </button>
              )}
              <div className="flex items-center justify-center gap-5 mt-3">
                <span className="flex items-center gap-1 text-[11px] text-gray-400">
                  <Zap className="w-3 h-3 text-amber-400" />{GENERATE_COST} 积分
                </span>
                <span className="flex items-center gap-1 text-[11px] text-gray-400">
                  <Clock className="w-3 h-3" />约 30s
                </span>
                {user && (
                  <span className="text-[11px] text-gray-400">
                    余额 <span className="font-semibold text-gray-700">{user.credits}</span> 积分
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ═══ Mobile Bottom Bar ═══ */}
      <div className="lg:hidden fixed bottom-0 inset-x-0 bg-white/90 backdrop-blur-xl border-t border-gray-100/80 p-4 pb-[calc(1rem+env(safe-area-inset-bottom))] z-40">
        <button
          onClick={activeScene === "viral_clone" ? handleCloneGenerate : handleGenerate}
          disabled={activeScene === "viral_clone" ? (!cloneAnalyzed || generating) : !canGenerate}
          className={cn(
            "btn-primary w-full py-3.5 text-base font-semibold",
            (activeScene === "viral_clone" ? (!cloneAnalyzed || generating) : !canGenerate) && "opacity-50 cursor-not-allowed"
          )}
        >
          {generating ? (
            <><Loader2 className="w-5 h-5 mr-2 animate-spin" />生成中...</>
          ) : (
            <><Wand2 className="w-5 h-5 mr-2" />{activeScene === "viral_clone" ? "开始复刻" : "立即生成"}</>
          )}
        </button>
        <div className="flex items-center justify-center gap-4 mt-2 text-[11px] text-gray-400">
          <span className="flex items-center gap-1"><Zap className="w-3 h-3 text-amber-400" />{GENERATE_COST} 积分</span>
          {user && <span>余额 {user.credits}</span>}
        </div>
      </div>

      {/* Bottom spacer for mobile */}
      <div className="lg:hidden h-28" />

      {/* Bottom tip */}
      <div className="hidden lg:flex items-center justify-center gap-2 pb-8 text-xs text-gray-400">
        <TrendingUp className="w-3.5 h-3.5" />
        <span>已帮助 10,000+ 商家提升内容生产效率</span>
      </div>
    </div>
  );
}
