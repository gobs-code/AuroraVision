"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Download, RefreshCw, Image, FileText, Video, Loader2, CheckCircle, XCircle, Edit3 } from "lucide-react";
import { api } from "@/lib/client";
import { cn, getStatusText } from "@auroravision/shared/utils";
import type { Task, MainImageResult, DetailPageModule, VideoResult } from "@auroravision/shared/types";
import toast from "react-hot-toast";

type Tab = "main_image" | "detail_page" | "video";

export default function ResultPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const router = useRouter();
  const [task, setTask] = useState<Task | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<Tab>("main_image");
  const [selectedImage, setSelectedImage] = useState(0);
  const pollRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    fetchTask();
    return () => { if (pollRef.current) clearInterval(pollRef.current); };
  }, [taskId]);

  const fetchTask = async () => {
    try {
      const data = await api.getTask(taskId);
      setTask(data);
      setLoading(false);
      if (data.status === "processing") startPolling();
    } catch { toast.error("获取任务失败"); setLoading(false); }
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

  if (loading) return <div className="flex items-center justify-center min-h-[60vh]"><Loader2 className="w-8 h-8 animate-spin text-blue-500" /></div>;
  if (!task) return <div className="max-w-4xl mx-auto px-4 py-16 text-center text-gray-500">任务不存在</div>;

  const mainImages = task.results?.main_images || [];
  const detailPages = task.results?.detail_pages || [];
  const videoResult = task.results?.video;

  const TABS = [
    { key: "main_image" as Tab, label: "主图", icon: Image, count: mainImages.length },
    { key: "detail_page" as Tab, label: "详情页", icon: FileText, count: detailPages.length },
    { key: "video" as Tab, label: "视频", icon: Video, count: videoResult ? 1 : 0 },
  ];

  return (
    <div className="max-w-6xl mx-auto px-4 md:px-6 lg:px-8 py-6 sm:py-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-6 sm:mb-8 gap-3">
        <div className="flex items-center gap-2 sm:gap-4">
          <button onClick={() => router.back()} className="p-2 hover:bg-gray-100 rounded-xl transition-colors"><ArrowLeft className="w-5 h-5" /></button>
          <h1 className="text-lg sm:text-xl font-bold">生成结果</h1>
          {task.status === "processing" && <div className="flex items-center gap-2 text-blue-600 text-xs sm:text-sm bg-blue-50 px-2 sm:px-3 py-1 sm:py-1.5 rounded-full"><Loader2 className="w-4 h-4 animate-spin" />{task.progress}%</div>}
          {task.status === "success" && <div className="flex items-center gap-1.5 text-green-600 text-xs sm:text-sm bg-green-50 px-2 sm:px-3 py-1 sm:py-1.5 rounded-full"><CheckCircle className="w-4 h-4" />完成</div>}
          {task.status === "failed" && <div className="flex items-center gap-1.5 text-red-600 text-xs sm:text-sm bg-red-50 px-2 sm:px-3 py-1 sm:py-1.5 rounded-full"><XCircle className="w-4 h-4" />失败</div>}
        </div>
        <button onClick={fetchTask} className="btn-secondary text-xs sm:text-sm py-1.5 sm:py-2 px-3 sm:px-4"><RefreshCw className="w-3.5 sm:w-4 h-3.5 sm:h-4 mr-1" />刷新</button>
      </div>

      {task.status === "processing" && (
        <div className="mb-6 sm:mb-8"><div className="h-2 bg-gray-100 rounded-full overflow-hidden"><div className="h-full bg-aurora-gradient rounded-full transition-all duration-700 ease-out" style={{ width: `${task.progress}%` }} /></div></div>
      )}

      <div className="flex flex-wrap gap-2 mb-4 sm:mb-6">
        {TABS.map(({ key, label, icon: Icon, count }) => (
          <button key={key} onClick={() => setActiveTab(key)}
            className={cn("flex items-center gap-1 sm:gap-2 px-3 sm:px-6 py-2 sm:py-3 rounded-xl text-xs sm:text-sm font-medium transition-all",
              activeTab === key ? "bg-aurora-gradient text-white shadow-lg shadow-purple-500/20" : "bg-white text-gray-500 border border-gray-200 hover:bg-gray-50")}>
            <Icon className="w-4 h-4" /><span className="hidden sm:inline">{label}</span><span className="sm:hidden">{label.charAt(0)}</span>
            {count > 0 && <span className={cn("px-1.5 sm:px-2 py-0.5 rounded-full text-xs", activeTab === key ? "bg-white/20" : "bg-gray-100")}>{count}</span>}
          </button>
        ))}
      </div>

      <div className="card-static p-4 sm:p-6 md:p-8">
        {activeTab === "main_image" && (
          mainImages.length === 0 ? (
            <div className="text-center py-12 sm:py-20 text-gray-400">{task.status === "processing" ? <><Loader2 className="w-10 sm:w-12 h-10 sm:h-12 animate-spin mx-auto mb-3 sm:mb-4" /><p className="text-sm sm:text-base">正在生成主图...</p></> : "暂无主图结果"}</div>
          ) : (
            <>
              <div className="mb-6 sm:mb-8"><div className="relative aspect-square max-w-xs sm:max-w-md mx-auto rounded-2xl overflow-hidden bg-gray-50 ring-1 ring-gray-100">
                <img src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url} alt={mainImages[selectedImage]?.scheme_name} className="w-full h-full object-contain" />
              </div>
              <div className="text-center mt-3 sm:mt-4"><h3 className="font-bold text-base sm:text-lg">{mainImages[selectedImage]?.scheme_name}</h3><p className="text-xs sm:text-sm text-gray-400 mt-1">{mainImages[selectedImage]?.description}</p></div></div>
              <div className="flex justify-center gap-2 sm:gap-3 mb-6 sm:mb-8 flex-wrap">
                {mainImages.map((img: MainImageResult, i: number) => (
                  <button key={i} onClick={() => setSelectedImage(i)}
                    className={cn("w-16 sm:w-20 h-16 sm:h-20 rounded-xl overflow-hidden transition-all flex-shrink-0", selectedImage === i ? "ring-2 ring-purple-500 ring-offset-2 scale-105" : "ring-1 ring-gray-200 hover:ring-gray-300")}>
                    <img src={img.url || img.original_url} alt={img.scheme_name} className="w-full h-full object-cover" />
                  </button>
                ))}
              </div>
              <div className="flex flex-col sm:flex-row justify-center gap-2 sm:gap-3">
                <a href={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url} download className="btn-secondary text-xs sm:text-sm px-3 sm:px-4 py-2 sm:py-2.5"><Download className="w-3.5 sm:w-4 h-3.5 sm:h-4 mr-1 sm:mr-1.5" />下载</a>
                <Link href={`/editor/${taskId}?image=${selectedImage}`} className="btn-primary text-xs sm:text-sm px-3 sm:px-4 py-2 sm:py-2.5"><Edit3 className="w-3.5 sm:w-4 h-3.5 sm:h-4 mr-1 sm:mr-1.5" />编辑</Link>
              </div>
            </>
          )
        )}

        {activeTab === "detail_page" && (
          detailPages.length === 0 ? (
            <div className="text-center py-12 sm:py-20 text-gray-400 text-sm sm:text-base">{task.status === "processing" ? "正在生成详情页..." : "暂无详情页"}</div>
          ) : (
            <div className="space-y-4 sm:space-y-6 max-w-2xl mx-auto">
              {detailPages.map((mod: DetailPageModule, i: number) => (
                <div key={i} className="border border-gray-100 rounded-2xl overflow-hidden">
                  {mod.image_url && <img src={mod.image_url} alt={mod.title} className="w-full" />}
                  <div className="p-4 sm:p-5">
                    <span className="text-xs font-semibold text-purple-600 bg-purple-50 px-2.5 py-1 rounded-lg">
                      {mod.type === "hero" ? "首屏" : mod.type === "selling_point" ? "卖点" : mod.type === "params" ? "参数" : "场景"}
                    </span>
                    <h3 className="font-bold mt-2 sm:mt-2.5 text-sm sm:text-base">{mod.title}</h3>
                    {mod.text_content && <p className="text-xs sm:text-sm text-gray-500 mt-1.5 leading-relaxed">{mod.text_content}</p>}
                    {mod.params && (
                      <table className="w-full mt-2 sm:mt-3 text-xs sm:text-sm"><tbody>
                        {mod.params.map((p, j) => <tr key={j} className="border-t border-gray-50"><td className="py-2 text-gray-400 w-1/3">{p.name}</td><td className="py-2 font-medium">{p.value}</td></tr>)}
                      </tbody></table>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )
        )}

        {activeTab === "video" && (
          <div className="text-center py-10 sm:py-16">
            {videoResult?.video_url ? (
              <video controls className="max-w-xs sm:max-w-md mx-auto rounded-2xl shadow-lg"><source src={videoResult.video_url} /></video>
            ) : videoResult?.script ? (
              <div className="max-w-lg mx-auto text-left px-2 sm:px-0">
                <div className="flex items-center gap-2 text-blue-600 mb-4 sm:mb-6"><Video className="w-4 sm:w-5 h-4 sm:h-5" /><span className="font-semibold text-sm sm:text-base">视频脚本已生成</span></div>
                <p className="text-xs sm:text-sm text-gray-400 mb-4 sm:mb-6">{videoResult.message}</p>
                <div className="space-y-2 sm:space-y-3">
                  {videoResult.script.scenes?.map((scene, i) => (
                    <div key={i} className="p-3 sm:p-4 bg-gray-50 rounded-xl text-xs sm:text-sm"><div className="font-semibold">场景 {scene.scene_id || i + 1}</div><div className="text-gray-400 mt-1">动效: {scene.effect} · {scene.duration}s</div><div className="text-gray-600 mt-1.5">{scene.voiceover}</div></div>
                  ))}
                </div>
              </div>
            ) : <div className="text-gray-400 text-sm sm:text-base">{task.status === "processing" ? "正在生成..." : "暂无视频"}</div>}
          </div>
        )}
      </div>
    </div>
  );
}
