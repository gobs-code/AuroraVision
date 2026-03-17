"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, Download, RefreshCw, Image, FileText, Video,
  Loader2, CheckCircle, XCircle, Edit3, Sparkles,
  ChevronLeft, ChevronRight, ChevronDown, ZoomIn, DownloadCloud,
  RotateCw, Share2, Copy, ExternalLink, Wand2, Check, Play
} from "lucide-react";
import { api } from "@/lib/client";
import { cn, getStatusText } from "@auroravision/shared/utils";
import type { Task, MainImageResult, DetailPageModule, VideoResult } from "@auroravision/shared/types";
import toast from "react-hot-toast";

type Tab = "main_image" | "detail_page" | "video";

const TIPS = [
  "AI 正在分析商品特征，匹配最佳构图",
  "高品质生成需要一点时间，请耐心等待",
  "正在用专业审美优化画面细节",
  "每张图都经过多轮迭代，只为给你最好的效果",
  "灵感来自数百万设计师作品的训练",
  "正在根据你选择的风格进行定制化处理",
];

/* ── Skeleton placeholder ── */
function SkeletonCard({ index }: { index: number }) {
  return (
    <div className="aspect-square rounded-2xl overflow-hidden relative bg-gradient-to-br from-gray-50 via-gray-100/50 to-gray-50"
      style={{ animationDelay: `${index * 120}ms` }}>
      <div className="absolute inset-0 flex items-center justify-center">
        <div className="relative">
          <div className="w-10 h-10 rounded-full border-2 border-gray-200 border-t-gray-900 animate-spin" />
          <div className="absolute inset-0 w-10 h-10 rounded-full border-2 border-transparent border-b-gray-300 animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }} />
        </div>
      </div>
      <div className="absolute bottom-3 right-3 w-7 h-7 rounded-lg bg-white/80 backdrop-blur-sm flex items-center justify-center shadow-sm">
        <span className="text-[11px] font-bold text-gray-400">{index + 1}</span>
      </div>
    </div>
  );
}

function DetailSkeleton({ index }: { index: number }) {
  return (
    <div className="animate-pulse" style={{ animationDelay: `${index * 200}ms` }}>
      <div className="h-48 bg-gradient-to-br from-gray-50 to-gray-100/80 flex items-center justify-center">
        <div className="w-8 h-8 rounded-full border-2 border-gray-200 border-t-gray-700 animate-spin" />
      </div>
      <div className="p-5 space-y-3">
        <div className="h-4 w-14 bg-gray-100 rounded-lg" />
        <div className="h-5 w-2/3 bg-gray-100 rounded-lg" />
        <div className="h-3.5 w-full bg-gray-50 rounded-lg" />
        <div className="h-3.5 w-1/2 bg-gray-50 rounded-lg" />
      </div>
    </div>
  );
}

export default function ResultPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const router = useRouter();
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<Tab>("main_image");
  const [tabInitialized, setTabInitialized] = useState(false);
  const [selectedImage, setSelectedImage] = useState(0);
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [batchDownloading, setBatchDownloading] = useState(false);
  const [detailDownloading, setDetailDownloading] = useState(false);
  const [detailExpanded, setDetailExpanded] = useState(false);
  const [videoDownloading, setVideoDownloading] = useState(false);
  const [tip, setTip] = useState(TIPS[0]);
  const pollRef = useRef<NodeJS.Timeout | null>(null);
  const tipRef = useRef<NodeJS.Timeout | null>(null);
  const tipIndexRef = useRef(0);
  const maxProgressRef = useRef(0);

  useEffect(() => {
    fetchTask();
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
      if (tipRef.current) clearInterval(tipRef.current);
    };
  }, [taskId]);

  useEffect(() => {
    const isProcessing = loading || task?.status === "processing" || task?.status === "pending";
    if (isProcessing && !tipRef.current) {
      tipRef.current = setInterval(() => {
        tipIndexRef.current = (tipIndexRef.current + 1) % TIPS.length;
        setTip(TIPS[tipIndexRef.current]);
      }, 5000);
    }
    if (!isProcessing && tipRef.current) {
      clearInterval(tipRef.current);
      tipRef.current = null;
    }
  }, [loading, task?.status]);

  useEffect(() => {
    if (task && !tabInitialized) {
      const types = task.output_types || [];
      if (types.includes("video") && !types.includes("main_image") && !types.includes("detail_page")) {
        setActiveTab("video");
      } else if (types.includes("detail_page") && !types.includes("main_image")) {
        setActiveTab("detail_page");
      } else {
        setActiveTab("main_image");
      }
      setTabInitialized(true);
    }
  }, [task, tabInitialized]);

  const retryCountRef = useRef(0);
  const [loadError, setLoadError] = useState<string>("");
  const fetchTask = async () => {
    try {
      const data = await api.getTask(taskId);
      retryCountRef.current = 0;
      if (data.progress) {
        maxProgressRef.current = Math.max(maxProgressRef.current, data.progress);
      }
      setTask(data);
      setLoading(false);
      setLoadError("");
      if (data.status === "processing" || data.status === "pending") {
        startPolling();
      } else {
        // 任务已结束，清除现场保护标记
        const activeId = localStorage.getItem("active_task_id");
        if (activeId === taskId) localStorage.removeItem("active_task_id");
      }
    } catch (err: any) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "";
      if (status === 404 && retryCountRef.current < 15) {
        retryCountRef.current++;
        setTimeout(fetchTask, 2000);
      } else {
        const msg = detail || err?.message || "获取任务失败";
        toast.error(msg);
        setLoadError(msg);
        setLoading(false);
      }
    }
  };

  const startPolling = () => {
    if (pollRef.current) return;
    pollRef.current = setInterval(async () => {
      try {
        const data = await api.getTask(taskId);
        if (data.progress) {
          maxProgressRef.current = Math.max(maxProgressRef.current, data.progress);
        }
        setTask(data);
        if (data.status !== "processing" && data.status !== "pending") {
          if (pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
          }
          // 任务完成，清除现场保护标记
          const activeId = localStorage.getItem("active_task_id");
          if (activeId === taskId) localStorage.removeItem("active_task_id");
        }
      } catch {}
    }, 2500);
  };

  const downloadAllImages = useCallback(async () => {
    const urls: string[] = [
      ...mainImages.map(i => i.url || i.original_url || ""),
      ...detailPages.filter(m => m.image_url).map(m => m.image_url!),
    ].filter(Boolean);
    if (urls.length === 0) { toast.error("没有可下载的图片"); return; }
    setBatchDownloading(true);
    let downloaded = 0;
    try {
      for (let i = 0; i < urls.length; i++) {
        try {
          const resp = await fetch(urls[i]);
          if (!resp.ok) continue;
          const blob = await resp.blob();
          const blobUrl = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = blobUrl;
          a.download = `image_${i + 1}.png`;
          document.body.appendChild(a);
          a.click();
          document.body.removeChild(a);
          URL.revokeObjectURL(blobUrl);
          downloaded++;
          await new Promise(r => setTimeout(r, 400));
        } catch {}
      }
      toast.success(`已下载 ${downloaded} 张图片`);
    } catch { toast.error("下载出错"); }
    finally { setBatchDownloading(false); }
  }, [task]);

  /* ── Error state ── */
  if (!loading && !task) return (
    <div className="min-h-[60vh] flex items-center justify-center px-4">
      <div className="text-center animate-fade-in">
        <div className="w-20 h-20 rounded-3xl bg-gray-50 flex items-center justify-center mx-auto mb-5">
          <XCircle className="w-9 h-9 text-gray-300" />
        </div>
        <h2 className="font-semibold text-lg text-gray-700 mb-1">{loadError || "任务不存在"}</h2>
        <p className="text-sm text-gray-400 mb-6">ID: {taskId.slice(0, 12)}...</p>
        <div className="flex items-center justify-center gap-3">
          <button onClick={() => { setLoading(true); retryCountRef.current = 0; fetchTask(); }} className="btn-secondary">
            <RefreshCw className="w-4 h-4 mr-2" />重试
          </button>
          <Link href="/generate" className="btn-primary">返回</Link>
        </div>
      </div>
    </div>
  );

  const isProcessing = loading || task?.status === "processing" || task?.status === "pending";
  const isSuccess = task?.status === "success" || (task?.status as string) === "completed" || (task?.status as string) === "done";
  const isFailed = task?.status === "failed";
  const mainImages: MainImageResult[] = task?.results?.main_images || [];
  const detailPages: DetailPageModule[] = task?.results?.detail_pages || [];
  const videoResult = task?.results?.video;
  const progress = Math.max(maxProgressRef.current, task?.progress ?? 0);
  const progressText = task?.progress_text || (progress < 15 ? "AI 正在分析商品特征..." : progress < 30 ? "创意方案生成中..." : progress < 60 ? "主图高清渲染进行中..." : progress < 80 ? "详情页 & 视频并行生成中..." : progress < 95 ? "最后优化，即将完成..." : "完成！");
  const outputTypes: string[] = task?.output_types || [];
  const mainPlaceholderCount = isProcessing ? Math.max(0, 5 - mainImages.length) : 0;
  const detailPlaceholderCount = isProcessing ? Math.max(0, 4 - detailPages.length) : 0;
  const totalCount = mainImages.length + detailPages.length + (videoResult?.video_url ? 1 : 0);
  const hasVideo = !!videoResult?.video_url;

  const ALL_TABS = [
    { key: "main_image" as Tab, label: "商品主图", icon: Image, count: mainImages.length, type: "main_image" },
    { key: "detail_page" as Tab, label: "详情页", icon: FileText, count: detailPages.length, type: "detail_page" },
    { key: "video" as Tab, label: "短视频", icon: Video, count: videoResult ? 1 : 0, type: "video" },
  ];
  const TABS = outputTypes.length > 0 ? ALL_TABS.filter(t => outputTypes.includes(t.type)) : ALL_TABS;

  const navigateImage = (dir: number) => {
    setSelectedImage((prev) => {
      const next = prev + dir;
      if (next < 0) return mainImages.length - 1;
      if (next >= mainImages.length) return 0;
      return next;
    });
  };

  return (
    <div className="min-h-screen bg-[#f8f9fc]">
      {/* ═══════════════════════════════════════════════════
          Top Status Bar — Floating glass header
          ═══════════════════════════════════════════════════ */}
      <div className="sticky top-0 z-40 glass-card border-b border-gray-100/60">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex items-center justify-between h-14 sm:h-16">
            {/* Left: Back + Title */}
            <div className="flex items-center gap-3">
              <button onClick={() => router.back()} className="p-2 hover:bg-gray-100 rounded-xl transition-colors -ml-2">
                <ArrowLeft className="w-5 h-5 text-gray-500" />
              </button>
              <div className="hidden sm:block w-px h-6 bg-gray-200" />
              <div>
                <h1 className="text-base font-bold text-gray-800">生成结果</h1>
              </div>
            </div>

            {/* Center: Status badge */}
            <div className="absolute left-1/2 -translate-x-1/2 hidden sm:flex">
              {isProcessing && (
                <div className="flex items-center gap-2 bg-gray-100 text-gray-700 px-4 py-1.5 rounded-full text-sm font-medium animate-pulse-soft">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>生成中 · {progress}%</span>
                </div>
              )}
              {isSuccess && (
                <div className="flex items-center gap-2 bg-emerald-50 text-emerald-700 px-4 py-1.5 rounded-full text-sm font-medium">
                  <Check className="w-3.5 h-3.5" />
                  <span>生成完成 · {totalCount} 项内容</span>
                </div>
              )}
              {isFailed && (
                <div className="flex items-center gap-2 bg-red-50 text-red-600 px-4 py-1.5 rounded-full text-sm font-medium">
                  <XCircle className="w-3.5 h-3.5" />
                  <span>生成失败</span>
                </div>
              )}
            </div>

            {/* Right: Actions */}
            <div className="flex items-center gap-2">
              {isSuccess && totalCount > 0 && (
                <>
                  <button type="button" disabled={batchDownloading} onClick={downloadAllImages}
                    className="btn-primary text-xs py-2 px-4 rounded-xl">
                    {batchDownloading ? <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" /> : <DownloadCloud className="w-3.5 h-3.5 mr-1.5" />}
                    {batchDownloading ? "下载中..." : "保存全部"}
                  </button>
                  <Link href="/generate" className="btn-ghost text-xs py-2 px-3">
                    <RotateCw className="w-3.5 h-3.5 sm:mr-1.5" />
                    <span className="hidden sm:inline">再次生成</span>
                  </Link>
                </>
              )}
              {isFailed && (
                <Link href="/generate" className="btn-primary text-xs py-2 px-4 rounded-xl">
                  <RotateCw className="w-3.5 h-3.5 mr-1.5" />重新生成
                </Link>
              )}
              <button type="button" onClick={async () => { setRefreshing(true); await fetchTask(); setRefreshing(false); toast.success("已刷新"); }}
                disabled={refreshing} className="btn-ghost text-xs py-2 px-2.5">
                <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-3 sm:px-4 md:px-6 lg:px-8 pt-4 sm:pt-6 pb-24 sm:pb-12">
        {/* ═══════════════════════════════════════════════════
            Progress Section — Premium animated progress
            ═══════════════════════════════════════════════════ */}
        {isProcessing && (
          <div className="mb-8 animate-fade-in">
            <div className="card-elevated p-4 sm:p-6 md:p-8">
              {/* Step indicators — connected timeline */}
              <div className="flex items-center mb-6">
                {[
                  { label: "分析", threshold: 10 },
                  { label: "方案", threshold: 25 },
                  { label: "渲染", threshold: 50 },
                  { label: "优化", threshold: 80 },
                  { label: "完成", threshold: 100 },
                ].map((step, i, arr) => {
                  const isActive = progress >= step.threshold;
                  const isCurrent = progress >= (i === 0 ? 0 : arr[i-1].threshold) && progress < step.threshold;
                  return (
                    <div key={i} className="flex items-center flex-1 last:flex-none">
                      <div className="flex flex-col items-center">
                        <div className={cn(
                          "w-7 h-7 sm:w-9 sm:h-9 rounded-lg sm:rounded-xl flex items-center justify-center text-[10px] sm:text-xs font-bold transition-all duration-500",
                          isActive ? "bg-violet-600 text-white scale-105" :
                          isCurrent ? "bg-gray-100 text-gray-600 animate-pulse-soft" :
                          "bg-gray-50 text-gray-300 border border-gray-100"
                        )}>
                          {isActive ? <Check className="w-4 h-4" /> : i + 1}
                        </div>
                        <span className={cn("text-[10px] mt-1.5 font-medium",
                          isActive ? "text-gray-700" : isCurrent ? "text-gray-500" : "text-gray-300"
                        )}>
                          {step.label}
                        </span>
                      </div>
                      {i < arr.length - 1 && (
                        <div className="flex-1 h-0.5 mx-2 mt-[-18px] rounded-full overflow-hidden bg-gray-100">
                          <div className={cn("h-full bg-violet-600 transition-all duration-700",
                            isActive ? "w-full" : "w-0"
                          )} />
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Progress bar */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700">{progressText}</span>
                  <span className="text-sm font-bold text-gray-900">{progress}%</span>
                </div>
                <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                  <div className="h-full bg-violet-600 rounded-full transition-all duration-700 ease-out relative"
                    style={{ width: `${progress}%` }}>
                    <div className="absolute inset-0 overflow-hidden rounded-full">
                      <div className="absolute inset-0 w-full h-full bg-gradient-to-r from-transparent via-white/40 to-transparent animate-shimmer" />
                    </div>
                  </div>
                </div>
                <p className="text-xs text-gray-400">{tip}</p>
              </div>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════
            Success Banner — Compact celebration
            ═══════════════════════════════════════════════════ */}
        {isSuccess && (
          <div className="mb-6 animate-fade-in">
            <div className="flex items-center justify-between bg-white rounded-2xl px-5 py-3.5 border border-gray-100">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-emerald-50 flex items-center justify-center">
                  <CheckCircle className="w-5 h-5 text-emerald-500" />
                </div>
                <div>
                  <span className="font-semibold text-gray-800 text-sm">生成完成</span>
                  <span className="text-xs text-gray-400 ml-2">共 {totalCount} 项内容已就绪</span>
                </div>
              </div>
              <span className="badge-emerald text-[11px]">AI 生成</span>
            </div>
          </div>
        )}

        {/* ═══════════════════════════════════════════════════
            Video-first Stacked Layout (when video result exists)
            ═══════════════════════════════════════════════════ */}
        {hasVideo && (
          <div className="space-y-6 animate-fade-in">
            {/* ── VIDEO SECTION ── */}
            <section>
              <div className="flex items-center gap-2.5 mb-4">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-sm shadow-orange-500/20">
                  <Play className="w-4 h-4 text-white" />
                </div>
                <h2 className="font-bold text-base text-gray-800">短视频</h2>
                <span className="badge-amber text-[10px]">VIDEO</span>
              </div>
              <div className="max-w-3xl mx-auto">
                <div className="card-elevated overflow-hidden">
                  <video
                    controls
                    autoPlay
                    muted
                    loop
                    playsInline
                    className="w-full rounded-2xl"
                  >
                    <source src={videoResult!.video_url} />
                  </video>
                </div>
                <div className="text-center mt-4">
                  <button
                    type="button"
                    disabled={videoDownloading}
                    onClick={async () => {
                      setVideoDownloading(true);
                      try {
                        const resp = await fetch(videoResult!.video_url!);
                        if (!resp.ok) throw new Error("Download failed");
                        const blob = await resp.blob();
                        const blobUrl = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = blobUrl;
                        a.download = `video_${taskId.slice(0, 8)}.mp4`;
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
                        URL.revokeObjectURL(blobUrl);
                        toast.success("视频下载成功");
                      } catch { toast.error("视频下载失败"); }
                      finally { setVideoDownloading(false); }
                    }}
                    className="btn-primary text-sm py-2.5 px-6 rounded-xl inline-flex items-center"
                  >
                    {videoDownloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                    {videoDownloading ? "下载中..." : "下载视频"}
                  </button>
                </div>
              </div>
            </section>

            {/* ── MAIN IMAGES SECTION — compact horizontal strip ── */}
            {mainImages.length > 0 && (
              <section>
                <div className="flex items-center gap-2.5 mb-3">
                  <div className="w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center">
                    <Image className="w-4 h-4 text-gray-600" />
                  </div>
                  <h2 className="font-bold text-base text-gray-800">商品主图</h2>
                  <span className="badge-gray text-[10px]">{mainImages.length}</span>
                </div>
                <div className="card-elevated p-3">
                  <div className="flex gap-3 overflow-x-auto no-scrollbar pb-1" style={{ maxHeight: "10rem" }}>
                    {mainImages.map((img: MainImageResult, i: number) => (
                      <button
                        key={i}
                        onClick={() => { setSelectedImage(i); setLightboxOpen(true); }}
                        className="flex-none w-28 h-28 rounded-xl overflow-hidden ring-1 ring-gray-100 hover:ring-gray-300 hover:shadow-md transition-all duration-200 relative group img-hover-zoom"
                      >
                        <img src={img.url || img.original_url} alt={img.scheme_name} className="w-full h-full object-cover" />
                        <div className="absolute inset-0 bg-black/0 group-hover:bg-black/10 transition-colors flex items-center justify-center">
                          <ZoomIn className="w-5 h-5 text-white opacity-0 group-hover:opacity-100 transition-opacity drop-shadow-lg" />
                        </div>
                        <div className="absolute bottom-1 right-1 w-5 h-5 rounded-md bg-black/40 backdrop-blur-sm flex items-center justify-center">
                          <span className="text-[10px] font-bold text-white">{i + 1}</span>
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              </section>
            )}

            {/* ── DETAIL PAGE SECTION — collapsible accordion ── */}
            {detailPages.length > 0 && (
              <section>
                <button
                  type="button"
                  onClick={() => setDetailExpanded(prev => !prev)}
                  className="w-full flex items-center justify-between gap-2.5 mb-3 group cursor-pointer"
                >
                  <div className="flex items-center gap-2.5">
                    <div className="w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center">
                      <FileText className="w-4 h-4 text-gray-600" />
                    </div>
                    <h2 className="font-bold text-base text-gray-800">详情页</h2>
                    <span className="badge-gray text-[10px]">{detailPages.length} 个模块</span>
                  </div>
                  <ChevronDown className={cn("w-5 h-5 text-gray-400 transition-transform duration-300", detailExpanded && "rotate-180")} />
                </button>
                {detailExpanded && (
                  <div className="animate-fade-in">
                    {/* Action bar */}
                    <div className="flex items-center justify-center gap-3 mb-4">
                      <button type="button" disabled={detailDownloading}
                        onClick={async () => {
                          const imageUrls = detailPages.filter((m: DetailPageModule) => m.image_url).map((m: DetailPageModule) => m.image_url!);
                          if (imageUrls.length === 0) { toast.error("没有可下载的图片"); return; }
                          setDetailDownloading(true);
                          try {
                            for (let i = 0; i < imageUrls.length; i++) {
                              try {
                                const resp = await fetch(imageUrls[i]);
                                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                                const blob = await resp.blob();
                                const blobUrl = URL.createObjectURL(blob);
                                const a = document.createElement("a");
                                a.href = blobUrl;
                                a.download = `detail_${i + 1}.png`;
                                document.body.appendChild(a);
                                a.click();
                                document.body.removeChild(a);
                                URL.revokeObjectURL(blobUrl);
                                await new Promise(r => setTimeout(r, 600));
                              } catch { toast.error(`第${i + 1}张下载失败`); }
                            }
                            toast.success(`已下载 ${imageUrls.length} 张详情页图片`);
                          } catch { toast.error("下载出错"); }
                          finally { setDetailDownloading(false); }
                        }}
                        className="btn-primary text-sm py-2 px-4 rounded-xl">
                        {detailDownloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                        {detailDownloading ? "下载中..." : `下载全部 (${detailPages.filter((m: DetailPageModule) => m.image_url).length})`}
                      </button>
                    </div>
                    {/* Phone mockup */}
                    <div className="max-w-lg mx-auto">
                      <div className="bg-gradient-to-b from-gray-800 to-gray-900 rounded-[2.8rem] p-3 shadow-2xl shadow-gray-900/30">
                        <div className="bg-white rounded-[2.2rem] overflow-hidden">
                          <div className="h-9 bg-gray-900 flex items-center justify-center relative">
                            <div className="w-28 h-6 bg-black rounded-b-2xl" />
                          </div>
                          <div className="max-h-[75vh] overflow-y-auto no-scrollbar">
                            {detailPages.map((mod: DetailPageModule, i: number) => (
                              <div key={i} className="border-b border-gray-50/80 last:border-b-0">
                                {mod.image_url && <img src={mod.image_url} alt={mod.title} className="w-full" />}
                                {(mod.title || mod.text_content || mod.params) && (
                                  <div className="p-5">
                                    <span className={cn(
                                      "text-[10px] font-bold px-2 py-0.5 rounded-md uppercase tracking-wider",
                                      mod.type === "hero" ? "bg-gray-100 text-gray-700" :
                                      mod.type === "selling_point" ? "bg-blue-50 text-blue-600" :
                                      mod.type === "params" ? "bg-gray-100 text-gray-500" :
                                      "bg-amber-50 text-amber-600"
                                    )}>
                                      {mod.type === "hero" ? "首屏" : mod.type === "selling_point" ? "卖点" : mod.type === "params" ? "参数" : "场景"}
                                    </span>
                                    {mod.title && <h3 className="font-bold text-base mt-2.5 text-gray-800">{mod.title}</h3>}
                                    {mod.text_content && <p className="text-sm text-gray-500 mt-1.5 leading-relaxed">{mod.text_content}</p>}
                                    {mod.params && (
                                      <div className="mt-3 bg-gray-50 rounded-xl overflow-hidden">
                                        {mod.params.map((p, j) => (
                                          <div key={j} className="flex justify-between py-2.5 px-4 border-b border-gray-100/80 last:border-0 text-sm">
                                            <span className="text-gray-400">{p.name}</span>
                                            <span className="font-medium text-gray-700">{p.value}</span>
                                          </div>
                                        ))}
                                      </div>
                                    )}
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                          <div className="h-8 flex items-center justify-center">
                            <div className="w-32 h-1 bg-gray-200 rounded-full" />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </section>
            )}
          </div>
        )}

        {/* ═══════════════════════════════════════════════════
            Tab Navigation — Pill-style tabs (only when no video)
            ═══════════════════════════════════════════════════ */}
        {!hasVideo && (
        <div className="flex gap-1 sm:gap-1.5 mb-4 sm:mb-6 p-1 bg-gray-100/80 rounded-xl sm:rounded-2xl w-full sm:w-fit overflow-x-auto no-scrollbar">
          {TABS.map(({ key, label, icon: Icon, count }) => {
            const isActive = activeTab === key;
            return (
              <button key={key} onClick={() => setActiveTab(key)}
                className={cn(
                  "flex items-center gap-1.5 sm:gap-2 px-3 sm:px-5 py-2 sm:py-2.5 rounded-lg sm:rounded-xl text-xs sm:text-sm font-medium transition-all duration-300 whitespace-nowrap flex-1 sm:flex-none justify-center sm:justify-start",
                  isActive
                    ? "bg-white text-gray-900 shadow-sm shadow-gray-200/50"
                    : "text-gray-400 hover:text-gray-600"
                )}>
                <Icon className={cn("w-4 h-4", isActive ? "text-gray-700" : "")} />
                <span>{label}</span>
                {count > 0 && (
                  <span className={cn(
                    "min-w-[20px] h-5 px-1.5 rounded-md text-[11px] font-bold flex items-center justify-center",
                    isActive ? "bg-gray-200 text-gray-700" : "bg-gray-200/80 text-gray-400"
                  )}>{count}</span>
                )}
                {isProcessing && count === 0 && (
                  <Loader2 className="w-3 h-3 animate-spin text-gray-300" />
                )}
              </button>
            );
          })}
        </div>
        )}

        {/* ═══════════════════════════════════════════════════
            Content Area (tab-based, only when no video)
            ═══════════════════════════════════════════════════ */}

        {/* ── Main Image Tab ── */}
        {!hasVideo && activeTab === "main_image" && (
          mainImages.length === 0 && !isProcessing ? (
            <div className="card-elevated text-center py-20 animate-fade-in">
              <div className="w-16 h-16 rounded-2xl bg-gray-50 flex items-center justify-center mx-auto mb-4">
                <Image className="w-8 h-8 text-gray-300" />
              </div>
              <p className="text-gray-400 text-sm">暂无主图结果</p>
            </div>
          ) : mainImages.length === 0 && isProcessing ? (
            <div className="card-elevated p-6 sm:p-8 animate-fade-in">
              <div className="flex items-center gap-2.5 mb-5">
                <div className="w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center">
                  <Loader2 className="w-4 h-4 animate-spin text-gray-700" />
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-700">正在生成主图</span>
                  <span className="text-xs text-gray-400 ml-2">AI 正在为您创作 6 套方案</span>
                </div>
              </div>
              <div className="grid grid-cols-3 sm:grid-cols-3 lg:grid-cols-6 gap-2 sm:gap-3">
                {[0,1,2,3,4,5].map(i => <SkeletonCard key={i} index={i} />)}
              </div>
            </div>
          ) : (
            <div className="animate-fade-in">
              <div className="flex flex-col lg:flex-row gap-4 sm:gap-6">
                {/* ── Large Preview ── */}
                <div className="flex-1 min-w-0">
                  <div className="card-elevated overflow-hidden">
                    <div className="relative group">
                      <div className="aspect-square bg-gradient-to-br from-gray-50 to-gray-100/30 relative overflow-hidden">
                        <img
                          src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url}
                          alt={mainImages[selectedImage]?.scheme_name}
                          className="w-full h-full object-contain transition-transform duration-500"
                        />
                        {/* Navigation arrows */}
                        {mainImages.length > 1 && (
                          <>
                            <button onClick={() => navigateImage(-1)}
                              className="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-xl bg-white/90 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-all hover:scale-105">
                              <ChevronLeft className="w-5 h-5 text-gray-700" />
                            </button>
                            <button onClick={() => navigateImage(1)}
                              className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-xl bg-white/90 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-all hover:scale-105">
                              <ChevronRight className="w-5 h-5 text-gray-700" />
                            </button>
                          </>
                        )}
                        {/* Zoom button */}
                        <button onClick={() => setLightboxOpen(true)}
                          className="absolute top-3 right-3 w-10 h-10 rounded-xl bg-white/90 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-all hover:scale-105">
                          <ZoomIn className="w-5 h-5 text-gray-700" />
                        </button>
                      </div>
                      {/* Image counter pill */}
                      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-black/50 backdrop-blur-md text-white text-xs px-4 py-1.5 rounded-full font-medium">
                        {selectedImage + 1} / {mainImages.length}
                      </div>
                    </div>
                  </div>
                </div>

                {/* ── Right Panel: Info + Thumbnails ── */}
                <div className="lg:w-80 flex flex-col gap-3 sm:gap-4">
                  {/* Scheme info card */}
                  <div className="card-elevated p-4 sm:p-5">
                    <div className="flex items-center gap-2 mb-3">
                      <span className="badge-gray text-[11px]">方案 {selectedImage + 1}</span>
                      <span className="text-xs text-gray-300">{mainImages[selectedImage]?.style}</span>
                    </div>
                    <h3 className="font-bold text-lg text-gray-800 leading-tight">{mainImages[selectedImage]?.scheme_name}</h3>
                    {mainImages[selectedImage]?.description && (
                      <p className="text-sm text-gray-500 mt-2 leading-relaxed">{mainImages[selectedImage]?.description}</p>
                    )}
                    {mainImages[selectedImage]?.text_overlay && (
                      <div className="mt-3 p-3 bg-gray-50 rounded-xl">
                        <span className="text-[10px] text-gray-400 uppercase tracking-wider font-semibold">文案叠加</span>
                        <p className="font-medium text-sm mt-1 text-gray-700">{mainImages[selectedImage]?.text_overlay}</p>
                      </div>
                    )}
                  </div>

                  {/* Thumbnails grid */}
                  <div className="card-elevated p-3">
                    <div className="grid grid-cols-3 sm:grid-cols-6 lg:grid-cols-3 gap-2">
                      {mainImages.map((img: MainImageResult, i: number) => (
                        <button key={i} onClick={() => setSelectedImage(i)}
                          className={cn(
                            "aspect-square rounded-xl overflow-hidden transition-all duration-200 relative img-hover-zoom",
                            selectedImage === i
                              ? "ring-2 ring-gray-900 ring-offset-2 shadow-lg shadow-gray-900/10"
                              : "ring-1 ring-gray-100 hover:ring-gray-300 hover:shadow-md"
                          )}>
                          <img src={img.url || img.original_url} alt={img.scheme_name} className="w-full h-full object-cover" />
                          {selectedImage === i && (
                            <div className="absolute bottom-1 right-1 w-5 h-5 rounded-md bg-gray-900 flex items-center justify-center">
                              <Check className="w-3 h-3 text-white" />
                            </div>
                          )}
                        </button>
                      ))}
                      {Array.from({ length: mainPlaceholderCount }).map((_, i) => (
                        <div key={`skel-${i}`} className="aspect-square rounded-xl bg-gray-50 ring-1 ring-gray-100 flex items-center justify-center">
                          <div className="w-4 h-4 rounded-full border-2 border-gray-200 border-t-gray-700 animate-spin" />
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Action buttons */}
                  <div className="space-y-2">
                    <button type="button" disabled={downloading} onClick={async () => {
                      const imgUrl = mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url;
                      if (!imgUrl) { toast.error("无可下载图片"); return; }
                      setDownloading(true);
                      try {
                        const resp = await fetch(imgUrl);
                        const blob = await resp.blob();
                        const blobUrl = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = blobUrl;
                        a.download = `main_image_${selectedImage + 1}.png`;
                        document.body.appendChild(a);
                        a.click();
                        document.body.removeChild(a);
                        URL.revokeObjectURL(blobUrl);
                        toast.success("下载成功");
                      } catch { toast.error("下载失败"); }
                      finally { setDownloading(false); }
                    }} className="btn-secondary w-full text-sm py-2.5 rounded-xl">
                      {downloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                      {downloading ? "下载中..." : "下载当前主图"}
                    </button>
                    <Link href={`/editor/${taskId}?image=${selectedImage}`}
                      className="btn-primary w-full text-sm py-2.5 rounded-xl">
                      <Edit3 className="w-4 h-4 mr-2" />在线编辑
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          )
        )}

        {/* ── Detail Page Tab ── */}
        {!hasVideo && activeTab === "detail_page" && (
          detailPages.length === 0 && !isProcessing ? (
            <div className="card-elevated text-center py-20 animate-fade-in">
              <div className="w-16 h-16 rounded-2xl bg-gray-50 flex items-center justify-center mx-auto mb-4">
                <FileText className="w-8 h-8 text-gray-300" />
              </div>
              <p className="text-gray-400 text-sm">暂无详情页</p>
            </div>
          ) : (
            <div className="animate-fade-in">
              {/* Action bar */}
              <div className="flex items-center justify-center gap-3 mb-6">
                <button type="button" disabled={refreshing}
                  onClick={async () => {
                    setRefreshing(true);
                    try { await fetchTask(); toast.success("已刷新"); }
                    catch { toast.error("刷新失败"); }
                    finally { setRefreshing(false); }
                  }}
                  className="btn-secondary text-sm py-2.5 px-5 rounded-xl">
                  <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? "animate-spin" : ""}`} />
                  {refreshing ? "刷新中..." : "刷新"}
                </button>
                <button type="button" disabled={detailDownloading}
                  onClick={async () => {
                    const imageUrls = detailPages.filter((m: DetailPageModule) => m.image_url).map((m: DetailPageModule) => m.image_url!);
                    if (imageUrls.length === 0) { toast.error("没有可下载的图片"); return; }
                    setDetailDownloading(true);
                    try {
                      for (let i = 0; i < imageUrls.length; i++) {
                        try {
                          const resp = await fetch(imageUrls[i]);
                          if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                          const blob = await resp.blob();
                          const blobUrl = URL.createObjectURL(blob);
                          const a = document.createElement("a");
                          a.href = blobUrl;
                          a.download = `detail_${i + 1}.png`;
                          document.body.appendChild(a);
                          a.click();
                          document.body.removeChild(a);
                          URL.revokeObjectURL(blobUrl);
                          await new Promise(r => setTimeout(r, 600));
                        } catch { toast.error(`第${i + 1}张下载失败`); }
                      }
                      toast.success(`已下载 ${imageUrls.length} 张详情页图片`);
                    } catch { toast.error("下载出错"); }
                    finally { setDetailDownloading(false); }
                  }}
                  className="btn-primary text-sm py-2.5 px-5 rounded-xl">
                  {detailDownloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                  {detailDownloading ? "下载中..." : `下载全部 (${detailPages.filter((m: DetailPageModule) => m.image_url).length})`}
                </button>
              </div>

              {/* Phone mockup */}
              <div className="max-w-lg mx-auto">
                <div className="bg-gradient-to-b from-gray-800 to-gray-900 rounded-[2.8rem] p-3 shadow-2xl shadow-gray-900/30">
                  <div className="bg-white rounded-[2.2rem] overflow-hidden">
                    {/* Notch */}
                    <div className="h-9 bg-gray-900 flex items-center justify-center relative">
                      <div className="w-28 h-6 bg-black rounded-b-2xl" />
                    </div>
                    <div className="max-h-[75vh] overflow-y-auto no-scrollbar">
                      {detailPages.map((mod: DetailPageModule, i: number) => (
                        <div key={i} className="border-b border-gray-50/80 last:border-b-0">
                          {mod.image_url && <img src={mod.image_url} alt={mod.title} className="w-full" />}
                          {(mod.title || mod.text_content || mod.params) && (
                            <div className="p-5">
                              <span className={cn(
                                "text-[10px] font-bold px-2 py-0.5 rounded-md uppercase tracking-wider",
                                mod.type === "hero" ? "bg-gray-100 text-gray-700" :
                                mod.type === "selling_point" ? "bg-blue-50 text-blue-600" :
                                mod.type === "params" ? "bg-gray-100 text-gray-500" :
                                "bg-amber-50 text-amber-600"
                              )}>
                                {mod.type === "hero" ? "首屏" : mod.type === "selling_point" ? "卖点" : mod.type === "params" ? "参数" : "场景"}
                              </span>
                              {mod.title && <h3 className="font-bold text-base mt-2.5 text-gray-800">{mod.title}</h3>}
                              {mod.text_content && <p className="text-sm text-gray-500 mt-1.5 leading-relaxed">{mod.text_content}</p>}
                              {mod.params && (
                                <div className="mt-3 bg-gray-50 rounded-xl overflow-hidden">
                                  {mod.params.map((p, j) => (
                                    <div key={j} className="flex justify-between py-2.5 px-4 border-b border-gray-100/80 last:border-0 text-sm">
                                      <span className="text-gray-400">{p.name}</span>
                                      <span className="font-medium text-gray-700">{p.value}</span>
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      ))}
                      {Array.from({ length: detailPlaceholderCount }).map((_, i) => (
                        <DetailSkeleton key={`dskel-${i}`} index={i} />
                      ))}
                    </div>
                    {/* Home indicator */}
                    <div className="h-8 flex items-center justify-center">
                      <div className="w-32 h-1 bg-gray-200 rounded-full" />
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-400 text-center mt-4">
                {isProcessing ? `${detailPages.length} 个模块已就绪` : `共 ${detailPages.length} 个模块`}
              </p>
            </div>
          )
        )}

        {/* ── Video Tab ── */}
        {!hasVideo && activeTab === "video" && (
          <div className="animate-fade-in">
            {videoResult?.video_url ? (
              <div className="max-w-lg mx-auto">
                <div className="card-elevated overflow-hidden">
                  <video controls className="w-full"><source src={videoResult.video_url} /></video>
                </div>
                <div className="text-center mt-5">
                  <a href={videoResult.video_url} download className="btn-primary text-sm py-2.5 px-6 rounded-xl inline-flex items-center">
                    <Download className="w-4 h-4 mr-2" />下载视频
                  </a>
                </div>
              </div>
            ) : videoResult?.script ? (
              <div className="max-w-2xl mx-auto">
                {/* Script header */}
                <div className="card-elevated p-5 mb-6">
                  <div className="flex items-center gap-3">
                    <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center shadow-lg shadow-orange-500/20">
                      <Video className="w-5 h-5 text-white" />
                    </div>
                    <div className="flex-1">
                      <span className="font-semibold text-gray-800 text-sm">视频脚本已生成</span>
                      <p className="text-xs text-gray-400 mt-0.5">
                        总时长 {videoResult.script.total_duration || 20}s · {videoResult.script.scenes?.length || 0} 个分镜
                      </p>
                    </div>
                    <span className="badge-amber text-[11px]">脚本</span>
                  </div>
                </div>

                {/* Timeline */}
                <div className="relative pl-8">
                  <div className="absolute left-3 top-0 bottom-0 w-px bg-gradient-to-b from-orange-300 via-orange-200 to-transparent" />
                  <div className="space-y-3">
                    {videoResult.script.scenes?.map((scene, i) => (
                      <div key={i} className="relative">
                        <div className="absolute -left-8 top-4 w-6 h-6 rounded-lg bg-white border-2 border-orange-300 flex items-center justify-center shadow-sm">
                          <span className="text-[10px] font-bold text-orange-600">{i + 1}</span>
                        </div>
                        <div className="card-elevated p-4 hover:shadow-lg transition-shadow">
                          <div className="flex items-center justify-between mb-2">
                            <span className="font-medium text-sm text-gray-700">场景 {scene.scene_id || i + 1}</span>
                            <div className="flex items-center gap-2">
                              <span className="badge-amber text-[10px]">{scene.effect}</span>
                              <span className="text-xs text-gray-400">{scene.duration}s</span>
                            </div>
                          </div>
                          {scene.text && <p className="text-sm font-medium text-gray-700 mb-1">&ldquo;{scene.text}&rdquo;</p>}
                          {scene.voiceover && <p className="text-xs text-gray-400 leading-relaxed">配音：{scene.voiceover}</p>}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                {videoResult.message && (
                  <p className="text-xs text-gray-400 text-center mt-8">{videoResult.message}</p>
                )}
              </div>
            ) : (
              <div className="card-elevated text-center py-20">
                {isProcessing ? (
                  <div className="flex flex-col items-center gap-4">
                    <div className="w-16 h-16 rounded-2xl bg-orange-50 flex items-center justify-center">
                      <Loader2 className="w-8 h-8 animate-spin text-orange-400" />
                    </div>
                    <div>
                      <p className="font-medium text-gray-700 text-sm">正在生成视频</p>
                      <p className="text-xs text-gray-400 mt-1">AI 视频渲染需要较长时间</p>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-3">
                    <div className="w-16 h-16 rounded-2xl bg-gray-50 flex items-center justify-center">
                      <Video className="w-8 h-8 text-gray-300" />
                    </div>
                    <p className="text-gray-400 text-sm">暂无视频</p>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* ═══════════════════════════════════════════════════
          Bottom Bar — Mobile-optimized actions
          ═══════════════════════════════════════════════════ */}
      {/* Mobile bottom bar — shown during processing (with progress) and on success (with actions) */}
      <div className="fixed bottom-0 left-0 right-0 z-30 sm:hidden glass-card border-t border-gray-100/60 px-4 py-3 pb-[max(12px,env(safe-area-inset-bottom))]">
        {isProcessing && (
          <div className="flex items-center gap-3">
            <div className="flex-1">
              <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                <div className="h-full bg-violet-600 rounded-full transition-all duration-700" style={{ width: `${progress}%` }} />
              </div>
            </div>
            <span className="text-xs font-medium text-gray-500 whitespace-nowrap">{progress}% 生成中</span>
          </div>
        )}
        {isSuccess && totalCount > 0 && (
          <div className="flex gap-2">
            <Link href="/generate" className="btn-secondary flex-1 text-sm py-2.5 justify-center rounded-xl">
              <RotateCw className="w-4 h-4 mr-1.5" />继续生成
            </Link>
            <button type="button" disabled={batchDownloading} onClick={downloadAllImages}
              className="btn-primary flex-1 text-sm py-2.5 justify-center rounded-xl">
              {batchDownloading ? <Loader2 className="w-4 h-4 mr-1.5 animate-spin" /> : <DownloadCloud className="w-4 h-4 mr-1.5" />}
              保存到相册
            </button>
          </div>
        )}
        {isFailed && (
          <Link href="/generate" className="btn-primary w-full text-sm py-2.5 justify-center rounded-xl">
            <RotateCw className="w-4 h-4 mr-1.5" />重新生成
          </Link>
        )}
      </div>

      {/* ═══════════════════════════════════════════════════
          Lightbox
          ═══════════════════════════════════════════════════ */}
      {lightboxOpen && mainImages[selectedImage] && (
        <div className="fixed inset-0 z-50 bg-black/95 backdrop-blur-xl flex items-center justify-center p-4" onClick={() => setLightboxOpen(false)}>
          <button className="absolute top-5 right-5 w-10 h-10 rounded-xl bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
            <XCircle className="w-5 h-5" />
          </button>
          <img src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url} alt={mainImages[selectedImage]?.scheme_name}
            className="max-w-full max-h-[90vh] object-contain rounded-2xl" onClick={(e) => e.stopPropagation()} />
          {mainImages.length > 1 && (
            <>
              <button onClick={(e) => { e.stopPropagation(); navigateImage(-1); }}
                className="absolute left-4 top-1/2 -translate-y-1/2 w-12 h-12 rounded-xl bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
                <ChevronLeft className="w-6 h-6" />
              </button>
              <button onClick={(e) => { e.stopPropagation(); navigateImage(1); }}
                className="absolute right-4 top-1/2 -translate-y-1/2 w-12 h-12 rounded-xl bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
                <ChevronRight className="w-6 h-6" />
              </button>
            </>
          )}
          {/* Bottom image counter */}
          <div className="absolute bottom-6 left-1/2 -translate-x-1/2 flex items-center gap-2">
            {mainImages.map((_, i) => (
              <button key={i} onClick={(e) => { e.stopPropagation(); setSelectedImage(i); }}
                className={cn("w-2 h-2 rounded-full transition-all",
                  selectedImage === i ? "bg-white w-6" : "bg-white/30 hover:bg-white/60"
                )} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
