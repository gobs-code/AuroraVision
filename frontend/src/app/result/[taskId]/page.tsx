"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft, Download, RefreshCw, Image, FileText, Video,
  Loader2, CheckCircle, XCircle, Edit3, Package
} from "lucide-react";
import { generateAPI } from "@/lib/api";
import { cn, getStatusText } from "@/lib/utils";
import toast from "react-hot-toast";

type Tab = "main_image" | "detail_page" | "video";

export default function ResultPage() {
  const { taskId } = useParams<{ taskId: string }>();
  const router = useRouter();
  const [task, setTask] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<Tab>("main_image");
  const [selectedImage, setSelectedImage] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);
  const pollRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    fetchTask();
    connectWebSocket();
    return () => {
      if (wsRef.current) wsRef.current.close();
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [taskId]);

  const fetchTask = async () => {
    try {
      const res = await generateAPI.getTask(taskId);
      setTask(res.data);
      setLoading(false);
      if (res.data.status === "processing") {
        startPolling();
      }
    } catch {
      toast.error("获取任务失败");
      setLoading(false);
    }
  };

  const startPolling = () => {
    if (pollRef.current) return;
    pollRef.current = setInterval(async () => {
      try {
        const res = await generateAPI.getTask(taskId);
        setTask(res.data);
        if (res.data.status !== "processing") {
          if (pollRef.current) clearInterval(pollRef.current);
        }
      } catch {}
    }, 3000);
  };

  const connectWebSocket = () => {
    try {
      const protocol = window.location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${protocol}://${window.location.host}/ws/tasks/${taskId}`);
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        setTask((prev: any) => prev ? { ...prev, progress: data.progress, status: data.status || prev.status } : prev);
        if (data.status === "success" || data.status === "failed") {
          fetchTask();
        }
      };
      wsRef.current = ws;
    } catch {}
  };

  const downloadImage = (url: string, name: string) => {
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!task) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <p className="text-gray-500">任务不存在</p>
      </div>
    );
  }

  const mainImages = task.results?.main_images || [];
  const detailPages = task.results?.detail_pages || [];
  const videoResult = task.results?.video;

  const TABS = [
    { key: "main_image" as Tab, label: "主图", icon: Image, count: mainImages.length },
    { key: "detail_page" as Tab, label: "详情页", icon: FileText, count: detailPages.length },
    { key: "video" as Tab, label: "视频", icon: Video, count: videoResult ? 1 : 0 },
  ];

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-4">
          <button onClick={() => router.back()} className="p-2 hover:bg-gray-100 rounded-lg">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <h1 className="text-xl font-bold">生成结果</h1>
          {task.status === "processing" && (
            <div className="flex items-center gap-2 text-blue-600 text-sm">
              <Loader2 className="w-4 h-4 animate-spin" />
              生成中 {task.progress}%
            </div>
          )}
          {task.status === "success" && (
            <div className="flex items-center gap-1 text-green-600 text-sm">
              <CheckCircle className="w-4 h-4" />
              已完成
            </div>
          )}
          {task.status === "failed" && (
            <div className="flex items-center gap-1 text-red-600 text-sm">
              <XCircle className="w-4 h-4" />
              失败
            </div>
          )}
        </div>
        <button onClick={fetchTask} className="btn-secondary text-sm py-2">
          <RefreshCw className="w-4 h-4 mr-1" />
          刷新
        </button>
      </div>

      {/* Progress bar */}
      {task.status === "processing" && (
        <div className="mb-6">
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-aurora-gradient rounded-full transition-all duration-500"
              style={{ width: `${task.progress}%` }}
            />
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 mb-6">
        {TABS.map(({ key, label, icon: Icon, count }) => (
          <button
            key={key}
            onClick={() => setActiveTab(key)}
            className={cn(
              "flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-medium transition-all",
              activeTab === key
                ? "bg-blue-500 text-white shadow-md"
                : "bg-white text-gray-600 border border-gray-200 hover:bg-gray-50"
            )}
          >
            <Icon className="w-4 h-4" />
            {label}
            {count > 0 && (
              <span className={cn("px-2 py-0.5 rounded-full text-xs",
                activeTab === key ? "bg-white/20" : "bg-gray-100"
              )}>
                {count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="card p-6">
        {/* Main Images Tab */}
        {activeTab === "main_image" && (
          <div>
            {mainImages.length === 0 ? (
              <div className="text-center py-16 text-gray-400">
                {task.status === "processing" ? (
                  <div className="flex flex-col items-center">
                    <Loader2 className="w-12 h-12 animate-spin mb-4" />
                    <p>正在生成主图...</p>
                  </div>
                ) : (
                  <p>暂无主图结果</p>
                )}
              </div>
            ) : (
              <>
                {/* Large preview */}
                <div className="mb-6">
                  <div className="relative aspect-square max-w-lg mx-auto rounded-2xl overflow-hidden bg-gray-50">
                    <img
                      src={mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url}
                      alt={mainImages[selectedImage]?.scheme_name}
                      className="w-full h-full object-contain"
                    />
                  </div>
                  <div className="text-center mt-3">
                    <h3 className="font-semibold">{mainImages[selectedImage]?.scheme_name}</h3>
                    <p className="text-sm text-gray-500">{mainImages[selectedImage]?.description}</p>
                  </div>
                </div>

                {/* Thumbnails */}
                <div className="flex justify-center gap-3 mb-6">
                  {mainImages.map((img: any, i: number) => (
                    <button
                      key={i}
                      onClick={() => setSelectedImage(i)}
                      className={cn(
                        "w-20 h-20 rounded-xl overflow-hidden border-2 transition-all",
                        selectedImage === i ? "border-blue-500 ring-2 ring-blue-200" : "border-gray-200"
                      )}
                    >
                      <img src={img.url || img.original_url} alt={img.scheme_name} className="w-full h-full object-cover" />
                    </button>
                  ))}
                </div>

                {/* Actions */}
                <div className="flex justify-center gap-3">
                  <button
                    onClick={() => downloadImage(
                      mainImages[selectedImage]?.url || mainImages[selectedImage]?.original_url,
                      `主图_${mainImages[selectedImage]?.scheme_name}.png`
                    )}
                    className="btn-secondary text-sm"
                  >
                    <Download className="w-4 h-4 mr-1" />
                    下载当前
                  </button>
                  <Link
                    href={`/editor/${taskId}?image=${selectedImage}`}
                    className="btn-secondary text-sm"
                  >
                    <Edit3 className="w-4 h-4 mr-1" />
                    编辑
                  </Link>
                </div>
              </>
            )}
          </div>
        )}

        {/* Detail Pages Tab */}
        {activeTab === "detail_page" && (
          <div>
            {detailPages.length === 0 ? (
              <div className="text-center py-16 text-gray-400">
                {task.status === "processing" ? "正在生成详情页..." : "暂无详情页结果"}
              </div>
            ) : (
              <div className="space-y-6 max-w-2xl mx-auto">
                {detailPages.map((module: any, i: number) => (
                  <div key={i} className="border border-gray-100 rounded-xl overflow-hidden">
                    {module.image_url && (
                      <img src={module.image_url} alt={module.title} className="w-full" />
                    )}
                    <div className="p-4">
                      <span className="text-xs font-medium text-blue-600 bg-blue-50 px-2 py-1 rounded">
                        {module.type === "hero" ? "首屏" :
                         module.type === "selling_point" ? "卖点" :
                         module.type === "params" ? "参数" : "场景"}
                      </span>
                      <h3 className="font-semibold mt-2">{module.title}</h3>
                      {module.text_content && (
                        <p className="text-sm text-gray-500 mt-1">{module.text_content}</p>
                      )}
                      {module.params && (
                        <table className="w-full mt-3 text-sm">
                          <tbody>
                            {module.params.map((p: any, j: number) => (
                              <tr key={j} className="border-t border-gray-100">
                                <td className="py-2 text-gray-500 w-1/3">{p.name}</td>
                                <td className="py-2">{p.value}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Video Tab */}
        {activeTab === "video" && (
          <div className="text-center py-16">
            {videoResult?.video_url ? (
              <video controls className="max-w-md mx-auto rounded-xl">
                <source src={videoResult.video_url} />
              </video>
            ) : videoResult?.script ? (
              <div className="max-w-lg mx-auto text-left">
                <div className="flex items-center gap-2 text-blue-600 mb-4">
                  <Video className="w-5 h-5" />
                  <span className="font-medium">视频脚本已生成</span>
                </div>
                <p className="text-sm text-gray-500 mb-4">{videoResult.message}</p>
                <div className="space-y-3">
                  {videoResult.script.scenes?.map((scene: any, i: number) => (
                    <div key={i} className="p-3 bg-gray-50 rounded-lg text-sm">
                      <div className="font-medium">场景 {scene.scene_id || i + 1}</div>
                      <div className="text-gray-500 mt-1">
                        动效: {scene.effect} | 时长: {scene.duration}s
                      </div>
                      <div className="text-gray-600 mt-1">{scene.voiceover}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-gray-400">
                {task.status === "processing" ? "正在生成视频..." : "暂无视频结果"}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
