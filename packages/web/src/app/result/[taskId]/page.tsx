"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, Download, RefreshCw, Image, FileText, Video,
  Loader2, CheckCircle, XCircle, Edit3, Sparkles,
  ChevronLeft, ChevronRight, ZoomIn
} from "lucide-react";
import { api } from "@/lib/client";
import { cn, getStatusText } from "@auroravision/shared/utils";
import type { Task, MainImageResult, DetailPageModule, VideoResult } from "@auroravision/shared/types";
import toast from "react-hot-toast";

type Tab = "main_image" | "detail_page" | "video";

const TAB_COLORS: Record<Tab, { gradient: string; shadow: string }> = {
  main_image: { gradient: "from-blue-500 to-cyan-500", shadow: "shadow-blue-500/20" },
  detail_page: { gradient: "from-violet-500 to-purple-500", shadow: "shadow-violet-500/20" },
  video: { gradient: "from-orange-500 to-red-500", shadow: "shadow-orange-500/20" },
};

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
  const [detailDownloading, setDetailDownloading] = useState(false);
  const pollRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    fetchTask();
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [taskId]);

  // Auto-select the first relevant tab based on output_types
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
      setTask(data);
      setLoading(false);
      setLoadError("");
      if (data.status === "processing") startPolling();
    } catch (err: any) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "";
      // 404 = task not yet in DB, retry; other errors = real failure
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
        setTask(data);
        if (data.status !== "processing" && pollRef.current) clearInterval(pollRef.current);
      } catch {}
    }, 3000);
  };

  if (!loading && !task) return (
    <div className="max-w-4xl mx-auto px-4 py-16 text-center">
      <div className="w-20 h-20 rounded-2xl bg-gray-100 flex items-center justify-center mx-auto mb-4">
        <XCircle className="w-10 h-10 text-gray-300" />
      </div>
      <p className="text-gray-500 mb-2">{loadError || "任务不存在"}</p>
      <p className="text-xs text-gray-400 mb-4">任务 ID: {taskId}</p>
      <div className="flex items-center justify-center gap-3">
        <button onClick={() => { setLoading(true); retryCountRef.current = 0; fetchTask(); }} className="btn-secondary text-sm">
          <RefreshCw className="w-4 h-4 mr-1.5" />重试
        </button>
        <Link href="/generate" className="btn-primary text-sm">返回生成页</Link>
      </div>
    </div>
  );

  const isProcessing = loading || task?.status === "processing";
  const mainImages = task?.results?.main_images || [];
  const detailPages = task?.results?.detail_pages || [];
  const videoResult = task?.results?.video;

  const outputTypes: string[] = task?.output_types || [];

  const ALL_TABS = [
    { key: "main_image" as Tab, label: "商品主图", icon: Image, count: mainImages.length, type: "main_image" as string },
    { key: "detail_page" as Tab, label: "详情页", icon: FileText, count: detailPages.length, type: "detail_page" as string },
    { key: "video" as Tab, label: "短视频", icon: Video, count: videoResult ? 1 : 0, type: "video" as string },
  ];

  // Only show tabs for output types the user selected
  const TABS = outputTypes.length > 0
    ? ALL_TABS.filter(t => outputTypes.includes(t.type))
    : ALL_TABS;

  const navigateImage = (dir: number) => {
    setSelectedImage((prev) => {
      const next = prev + dir;
      if (next < 0) return mainImages.length - 1;
      if (next >= mainImages.length) return 0;
      return next;
    });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-6 sm:py-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 sm:mb-8 gap-3">
        <div className="flex items-center gap-3 sm:gap-4">
          <button onClick={() => router.back()} className="p-2.5 hover:bg-gray-100 rounded-xl transition-colors">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-lg sm:text-xl font-bold flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-purple-500" />
              生成结果
            </h1>
            <p className="text-xs text-gray-400 mt-0.5">任务 ID: {taskId.slice(0, 8)}...</p>
          </div>
          {isProcessing && (
            <div className="flex items-center gap-2 text-blue-600 text-xs sm:text-sm bg-blue-50 border border-blue-100 px-3 py-1.5 rounded-full animate-pulse">
              <Loader2 className="w-4 h-4 animate-spin" />{task?.progress ?? 0}%
            </div>
          )}
          {task?.status === "success" && (
            <div className="flex items-center gap-1.5 text-emerald-600 text-xs sm:text-sm bg-emerald-50 border border-emerald-100 px-3 py-1.5 rounded-full">
              <CheckCircle className="w-4 h-4" />完成
            </div>
          )}
          {task?.status === "failed" && (
            <div className="flex items-center gap-1.5 text-red-600 text-xs sm:text-sm bg-red-50 border border-red-100 px-3 py-1.5 rounded-full">
              <XCircle className="w-4 h-4" />失败
            </div>
          )}
        </div>
        <button type="button" onClick={async () => { setRefreshing(true); await fetchTask(); setRefreshing(false); toast.success("已刷新"); }} disabled={refreshing} className="btn-secondary text-xs sm:text-sm py-2 px-4">
          <RefreshCw className={`w-4 h-4 mr-1.5 ${refreshing ? "animate-spin" : ""}`} />{refreshing ? "刷新中..." : "刷新"}
        </button>
      </div>

      {/* Progress bar */}
      {isProcessing && (
        <div className="mb-6 sm:mb-8 bg-white rounded-2xl p-4 border border-gray-100">
          <div className="flex items-center justify-between text-sm mb-2">
            <span className="text-gray-500">生成进度</span>
            <span className="font-semibold text-blue-600">{task?.progress ?? 0}%</span>
          </div>
          <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-blue-500 via-purple-500 to-cyan-500 rounded-full transition-all duration-700 ease-out relative"
              style={{ width: `${task?.progress ?? 0}%` }}>
              <div className="absolute inset-0 animate-shimmer" />
            </div>
          </div>
        </div>
      )}

      {/* Tab Navigation - pill style */}
      <div className="flex gap-2 mb-6 p-1.5 bg-gray-100 rounded-2xl w-fit">
        {TABS.map(({ key, label, icon: Icon, count }) => {
          const tabColors = TAB_COLORS[key];
          const isActive = activeTab === key;
          return (
            <button key={key} onClick={() => setActiveTab(key)}
              className={cn(
                "flex items-center gap-2 px-4 sm:px-6 py-2.5 sm:py-3 rounded-xl text-xs sm:text-sm font-medium transition-all duration-300",
                isActive
                  ? `bg-gradient-to-r ${tabColors.gradient} text-white shadow-lg ${tabColors.shadow}`
                  : "text-gray-500 hover:text-gray-700 hover:bg-white/60"
              )}>
              <Icon className="w-4 h-4" />
              <span className="hidden sm:inline">{label}</span>
              {count > 0 && (
                <span className={cn(
                  "px-2 py-0.5 rounded-full text-xs font-semibold",
                  isActive ? "bg-white/20" : "bg-gray-200/80 text-gray-500"
                )}>{count}</span>
              )}
            </button>
          );
        })}
      </div>

      {/* Content */}
      <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
        {/* Main Image Tab */}
        {activeTab === "main_image" && (
          mainImages.length === 0 ? (
            <div className="text-center py-16 sm:py-24">
              {isProcessing ? (
                <div className="flex flex-col items-center gap-4">
                  <div className="w-20 h-20 rounded-2xl bg-blue-50 flex items-center justify-center">
                    <Loader2 className="w-10 h-10 animate-spin text-blue-400" />
                  </div>
                  <div>
                    <p className="font-medium text-gray-700">正在生成主图...</p>
                    <p className="text-xs text-gray-400 mt-1">AI 正在为您创作 5 套方案</p>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3">
                  <div className="w-20 h-20 rounded-2xl bg-gray-50 flex items-center justify-center">
                    <Image className="w-10 h-10 text-gray-300" />
                  </div>
                  <p className="text-gray-400">暂无主图结果</p>
                  <p className="text-xs text-gray-300">请检查后端日志确认生成是否成功</p>
                </div>
              )}
            </div>
          ) : (
            <div className="p-4 sm:p-6 md:p-8">
              <div className="flex flex-col lg:flex-row gap-6 lg:gap-8">
                {/* Large preview */}
                <div className="flex-1">
                  <div className="relative group">
                    <div className="aspect-square rounded-2xl overflow-hidden bg-gray-50 ring-1 ring-gray-100 relative">
                      <img
                        src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url}
                        alt={mainImages[selectedImage]?.scheme_name}
                        className="w-full h-full object-contain transition-transform duration-500"
                      />
                      {mainImages.length > 1 && (
                        <>
                          <button onClick={() => navigateImage(-1)}
                            className="absolute left-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-white/80 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-white">
                            <ChevronLeft className="w-5 h-5" />
                          </button>
                          <button onClick={() => navigateImage(1)}
                            className="absolute right-3 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-white/80 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-white">
                            <ChevronRight className="w-5 h-5" />
                          </button>
                        </>
                      )}
                      <button onClick={() => setLightboxOpen(true)}
                        className="absolute top-3 right-3 w-10 h-10 rounded-xl bg-white/80 backdrop-blur-sm shadow-lg flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity hover:bg-white">
                        <ZoomIn className="w-5 h-5" />
                      </button>
                    </div>
                    <div className="absolute bottom-3 left-1/2 -translate-x-1/2 bg-black/60 backdrop-blur-sm text-white text-xs px-3 py-1 rounded-full">
                      {selectedImage + 1} / {mainImages.length}
                    </div>
                  </div>
                </div>

                {/* Right panel */}
                <div className="lg:w-72 xl:w-80 flex flex-col">
                  <div className="bg-gradient-to-br from-blue-50 to-cyan-50 rounded-2xl p-5 mb-4 border border-blue-100/50">
                    <span className="text-xs font-semibold text-blue-600 bg-blue-100 px-2.5 py-0.5 rounded-lg">方案 {selectedImage + 1}</span>
                    <h3 className="font-bold text-lg mt-2">{mainImages[selectedImage]?.scheme_name}</h3>
                    <p className="text-sm text-gray-500 mt-1.5 leading-relaxed">{mainImages[selectedImage]?.description}</p>
                    {mainImages[selectedImage]?.text_overlay && (
                      <div className="mt-3 p-2.5 bg-white/60 rounded-xl">
                        <span className="text-xs text-gray-400">文案叠加</span>
                        <p className="font-medium text-sm mt-0.5">{mainImages[selectedImage]?.text_overlay}</p>
                      </div>
                    )}
                  </div>
                  <div className="grid grid-cols-5 lg:grid-cols-3 gap-2 mb-5">
                    {mainImages.map((img: MainImageResult, i: number) => (
                      <button key={i} onClick={() => setSelectedImage(i)}
                        className={cn(
                          "aspect-square rounded-xl overflow-hidden transition-all duration-200",
                          selectedImage === i
                            ? "ring-2 ring-blue-500 ring-offset-2 scale-105 shadow-lg"
                            : "ring-1 ring-gray-200 hover:ring-blue-300 hover:shadow-md"
                        )}>
                        <img src={img.url || img.original_url} alt={img.scheme_name} className="w-full h-full object-cover" />
                      </button>
                    ))}
                  </div>
                  <div className="space-y-2 mt-auto">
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
                    }} className="btn-secondary w-full text-sm py-2.5">
                      {downloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                      {downloading ? "下载中..." : "下载当前主图"}
                    </button>
                    <Link href={`/editor/${taskId}?image=${selectedImage}`}
                      className="btn-primary w-full text-sm py-2.5">
                      <Edit3 className="w-4 h-4 mr-2" />在线编辑
                    </Link>
                  </div>
                </div>
              </div>
            </div>
          )
        )}

        {/* Detail Page Tab */}
        {activeTab === "detail_page" && (
          detailPages.length === 0 ? (
            <div className="text-center py-16 sm:py-24">
              {isProcessing ? (
                <div className="flex flex-col items-center gap-4">
                  <div className="w-20 h-20 rounded-2xl bg-violet-50 flex items-center justify-center">
                    <Loader2 className="w-10 h-10 animate-spin text-violet-400" />
                  </div>
                  <p className="font-medium text-gray-700">正在生成详情页...</p>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-3">
                  <div className="w-20 h-20 rounded-2xl bg-gray-50 flex items-center justify-center">
                    <FileText className="w-10 h-10 text-gray-300" />
                  </div>
                  <p className="text-gray-400">暂无详情页</p>
                </div>
              )}
            </div>
          ) : (
            <div className="p-4 sm:p-6 md:p-8">
              {/* Action buttons - above phone mockup for visibility */}
              <div className="flex items-center justify-center gap-3 mb-6">
                <button type="button" disabled={refreshing}
                  onClick={async () => {
                    setRefreshing(true);
                    try { await fetchTask(); toast.success("已刷新"); }
                    catch { toast.error("刷新失败"); }
                    finally { setRefreshing(false); }
                  }}
                  className="btn-secondary text-sm py-2.5 px-5">
                  <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? "animate-spin" : ""}`} />
                  {refreshing ? "刷新中..." : "刷新详情页"}
                </button>
                <button type="button" disabled={detailDownloading}
                  onClick={async () => {
                    const imageUrls = detailPages
                      .filter((m: DetailPageModule) => m.image_url)
                      .map((m: DetailPageModule) => m.image_url!);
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
                        } catch (e) { toast.error(`第${i + 1}张下载失败`); }
                      }
                      toast.success(`已下载 ${imageUrls.length} 张详情页图片`);
                    } catch { toast.error("下载出错"); }
                    finally { setDetailDownloading(false); }
                  }}
                  className="btn-primary text-sm py-2.5 px-5">
                  {detailDownloading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Download className="w-4 h-4 mr-2" />}
                  {detailDownloading ? "下载中..." : `下载全部图片 (${detailPages.filter((m: DetailPageModule) => m.image_url).length})`}
                </button>
              </div>

              {/* Phone mockup */}
              <div className="max-w-2xl mx-auto">
                <div className="bg-gray-900 rounded-[2.5rem] p-3 sm:p-4 shadow-2xl">
                  <div className="bg-white rounded-[2rem] overflow-hidden">
                    <div className="h-8 bg-gray-900 flex items-center justify-center">
                      <div className="w-24 h-5 bg-black rounded-full" />
                    </div>
                    <div className="max-h-[75vh] overflow-y-auto">
                      {detailPages.map((mod: DetailPageModule, i: number) => (
                        <div key={i} className="border-b border-gray-50 last:border-b-0">
                          {mod.image_url && <img src={mod.image_url} alt={mod.title} className="w-full" />}
                          <div className="p-4 sm:p-6">
                            <span className={cn(
                              "text-xs font-bold px-2.5 py-1 rounded-md uppercase tracking-wider",
                              mod.type === "hero" ? "bg-violet-100 text-violet-700" :
                              mod.type === "selling_point" ? "bg-blue-100 text-blue-700" :
                              mod.type === "params" ? "bg-gray-100 text-gray-700" :
                              "bg-amber-100 text-amber-700"
                            )}>
                              {mod.type === "hero" ? "首屏" : mod.type === "selling_point" ? "卖点" : mod.type === "params" ? "参数" : "场景"}
                            </span>
                            <h3 className="font-bold text-base sm:text-lg mt-3">{mod.title}</h3>
                            {mod.text_content && <p className="text-sm text-gray-500 mt-2 leading-relaxed">{mod.text_content}</p>}
                            {mod.params && (
                              <div className="mt-3 bg-gray-50 rounded-xl p-4">
                                {mod.params.map((p, j) => (
                                  <div key={j} className="flex justify-between py-2 border-b border-gray-100 last:border-0 text-sm">
                                    <span className="text-gray-400">{p.name}</span>
                                    <span className="font-medium">{p.value}</span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                    <div className="h-7 flex items-center justify-center">
                      <div className="w-36 h-1.5 bg-gray-200 rounded-full" />
                    </div>
                  </div>
                </div>
              </div>
              <p className="text-xs text-gray-400 text-center mt-4">共 {detailPages.length} 个模块</p>
            </div>
          )
        )}

        {/* Video Tab */}
        {activeTab === "video" && (
          <div className="p-4 sm:p-6 md:p-8">
            {videoResult?.video_url ? (
              <div className="max-w-lg mx-auto">
                <video controls className="w-full rounded-2xl shadow-lg"><source src={videoResult.video_url} /></video>
              </div>
            ) : videoResult?.script ? (
              <div className="max-w-2xl mx-auto">
                <div className="flex items-center gap-3 mb-6 p-4 bg-gradient-to-r from-orange-50 to-amber-50 rounded-2xl border border-orange-100/50">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-orange-500 to-red-500 flex items-center justify-center flex-shrink-0">
                    <Video className="w-6 h-6 text-white" />
                  </div>
                  <div>
                    <span className="font-semibold text-gray-800">视频脚本已生成</span>
                    <p className="text-xs text-gray-400 mt-0.5">
                      总时长 {videoResult.script.total_duration || 20}s · {videoResult.script.scenes?.length || 0} 个分镜
                    </p>
                  </div>
                </div>
                <div className="relative pl-8">
                  <div className="absolute left-3 top-0 bottom-0 w-0.5 bg-gradient-to-b from-orange-300 via-orange-200 to-transparent" />
                  <div className="space-y-4">
                    {videoResult.script.scenes?.map((scene, i) => (
                      <div key={i} className="relative">
                        <div className="absolute -left-8 top-3 w-6 h-6 rounded-full bg-white border-2 border-orange-400 flex items-center justify-center">
                          <span className="text-[10px] font-bold text-orange-600">{i + 1}</span>
                        </div>
                        <div className="bg-white border border-gray-100 rounded-xl p-4 hover:shadow-md transition-shadow">
                          <div className="flex items-center justify-between mb-2">
                            <span className="font-semibold text-sm">场景 {scene.scene_id || i + 1}</span>
                            <div className="flex items-center gap-2 text-xs text-gray-400">
                              <span className="px-2 py-0.5 bg-orange-50 text-orange-600 rounded-md font-medium">{scene.effect}</span>
                              <span>{scene.duration}s</span>
                            </div>
                          </div>
                          {scene.text && <p className="text-sm font-medium text-gray-700 mb-1.5">&ldquo;{scene.text}&rdquo;</p>}
                          {scene.voiceover && <p className="text-xs text-gray-500 leading-relaxed"><span className="text-gray-400">配音: </span>{scene.voiceover}</p>}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="text-center mt-8">
                  <p className="text-xs text-gray-400">{videoResult.message}</p>
                </div>
              </div>
            ) : (
              <div className="text-center py-16 sm:py-24">
                {isProcessing ? (
                  <div className="flex flex-col items-center gap-4">
                    <div className="w-20 h-20 rounded-2xl bg-orange-50 flex items-center justify-center">
                      <Loader2 className="w-10 h-10 animate-spin text-orange-400" />
                    </div>
                    <p className="font-medium text-gray-700">正在生成视频脚本...</p>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-3">
                    <div className="w-20 h-20 rounded-2xl bg-gray-50 flex items-center justify-center">
                      <Video className="w-10 h-10 text-gray-300" />
                    </div>
                    <p className="text-gray-400">暂无视频</p>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Lightbox */}
      {lightboxOpen && mainImages[selectedImage] && (
        <div className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center p-4" onClick={() => setLightboxOpen(false)}>
          <button className="absolute top-4 right-4 w-10 h-10 rounded-full bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
            <XCircle className="w-6 h-6" />
          </button>
          <img src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url} alt={mainImages[selectedImage]?.scheme_name}
            className="max-w-full max-h-[90vh] object-contain rounded-lg" onClick={(e) => e.stopPropagation()} />
          {mainImages.length > 1 && (
            <>
              <button onClick={(e) => { e.stopPropagation(); navigateImage(-1); }}
                className="absolute left-4 top-1/2 -translate-y-1/2 w-12 h-12 rounded-full bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
                <ChevronLeft className="w-6 h-6" />
              </button>
              <button onClick={(e) => { e.stopPropagation(); navigateImage(1); }}
                className="absolute right-4 top-1/2 -translate-y-1/2 w-12 h-12 rounded-full bg-white/10 text-white flex items-center justify-center hover:bg-white/20 transition">
                <ChevronRight className="w-6 h-6" />
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
