"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useSearchParams, useRouter } from "next/navigation";
import Script from "next/script";
import { ArrowLeft, Download, Save, Type, Square, Circle, Trash2, Move, Loader2, Minus } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { cn } from "@auroravision/shared/utils";
import toast from "react-hot-toast";

declare global { interface Window { fabric: any; } }

export default function EditorPage() {
  const { imageId } = useParams<{ imageId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const { user } = useAuthStore();

  useEffect(() => {
    if (!user) router.push("/login");
  }, [user]);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const fabricRef = useRef<any>(null);
  const [tool, setTool] = useState("select");
  const [saving, setSaving] = useState(false);
  const [imageUrl, setImageUrl] = useState("");
  const [fabricLoaded, setFabricLoaded] = useState(false);
  const [canvasReady, setCanvasReady] = useState(false);

  useEffect(() => { loadTask(); }, [imageId]);
  useEffect(() => { if (fabricLoaded && imageUrl && canvasRef.current && !fabricRef.current) initCanvas(); }, [fabricLoaded, imageUrl]);

  const loadTask = async () => {
    try {
      const data = await api.getTask(imageId);
      const imgIdx = parseInt(searchParams.get("image") || "0");
      const images = data.results?.main_images || [];
      if (images[imgIdx]) setImageUrl(images[imgIdx].url || images[imgIdx].original_url || "");
    } catch { toast.error("加载失败"); }
  };

  const initCanvas = () => {
    const fabric = window.fabric; if (!fabric) return;
    const canvas = new fabric.Canvas(canvasRef.current, { width: 800, height: 800, backgroundColor: "#111827" });
    fabricRef.current = canvas;
    fabric.Image.fromURL(imageUrl, (img: any) => {
      if (!img.width || !img.height) return;
      const scale = Math.min(800 / img.width, 800 / img.height);
      img.scale(scale); img.set({ left: (800 - img.width * scale) / 2, top: (800 - img.height * scale) / 2 });
      canvas.setBackgroundImage(img, canvas.renderAll.bind(canvas)); setCanvasReady(true);
    }, { crossOrigin: "anonymous" });
  };

  const addText = () => { if (!fabricRef.current || !window.fabric) return; const f = window.fabric;
    const text = new f.IText("双击编辑", { left: 100, top: 100, fontSize: 36, fontFamily: "Arial", fill: "#fff", fontWeight: "bold", shadow: "rgba(0,0,0,0.6) 2px 2px 6px" });
    fabricRef.current.add(text); fabricRef.current.setActiveObject(text); };
  const addShape = (t: string) => { if (!fabricRef.current || !window.fabric) return; const f = window.fabric;
    const s = t === "rect" ? new f.Rect({ left: 100, top: 100, width: 200, height: 60, fill: "rgba(239,68,68,0.9)", rx: 10, ry: 10 })
    : t === "line" ? new f.Line([100, 100, 300, 100], { stroke: "#fff", strokeWidth: 3 })
    : new f.Circle({ left: 100, top: 100, radius: 50, fill: "rgba(59,130,246,0.9)" });
    fabricRef.current.add(s); fabricRef.current.setActiveObject(s); };
  const deleteSelected = () => { if (!fabricRef.current) return; const a = fabricRef.current.getActiveObject(); if (a) fabricRef.current.remove(a); };

  const handleSave = async () => { if (!fabricRef.current) return; setSaving(true);
    try { const d = fabricRef.current.toDataURL({ format: "png", quality: 1 }); await api.saveEdit({ image_data: d, task_id: imageId }); toast.success("保存成功"); }
    catch { toast.error("保存失败"); } finally { setSaving(false); } };

  const handleDownload = () => { if (!fabricRef.current) return;
    const d = fabricRef.current.toDataURL({ format: "png", quality: 1 }); const a = document.createElement("a"); a.href = d; a.download = `edited_${imageId}.png`; a.click(); };

  const tools = [
    { key: "select", icon: Move, label: "选择" },
    { key: "text", icon: Type, label: "文字", action: addText },
    { key: "rect", icon: Square, label: "矩形", action: () => addShape("rect") },
    { key: "circle", icon: Circle, label: "圆形", action: () => addShape("circle") },
    { key: "line", icon: Minus, label: "线条", action: () => addShape("line") },
    { key: "delete", icon: Trash2, label: "删除", action: deleteSelected },
  ];

  return (
    <>
      <Script src="https://cdnjs.cloudflare.com/ajax/libs/fabric.js/5.3.1/fabric.min.js" onLoad={() => setFabricLoaded(true)} />
      <div className="min-h-[calc(100vh-64px)] bg-gray-950 text-white flex flex-col">
        <div className="h-12 sm:h-14 bg-gray-900/95 backdrop-blur-xl border-b border-gray-800/50 flex items-center justify-between px-2 sm:px-4 gap-2 flex-wrap">
          <div className="flex items-center gap-2 sm:gap-4">
            <button onClick={() => router.back()} className="p-1.5 sm:p-2 hover:bg-gray-800 rounded-xl transition-colors"><ArrowLeft className="w-4 sm:w-5 h-4 sm:h-5" /></button>
            <span className="text-xs sm:text-sm font-medium text-gray-400 hidden sm:inline">图片编辑器</span>
          </div>
          <div className="flex items-center gap-0.5 sm:gap-1 bg-gray-800/60 rounded-xl p-0.5 sm:p-1 overflow-x-auto flex-shrink-0">
            {tools.map(({ key, icon: Icon, label, action }) => (
              <button key={key} onClick={() => { if (action) action(); else setTool(key); }} title={label}
                className={cn("flex items-center gap-1 px-2 sm:px-3 py-1.5 sm:py-2 rounded-lg text-xs sm:text-sm transition-all flex-shrink-0", tool === key ? "bg-blue-600 text-white shadow-md" : "text-gray-400 hover:text-white hover:bg-gray-700")}>
                <Icon className="w-3.5 sm:w-4 h-3.5 sm:h-4" /><span className="hidden lg:inline">{label}</span>
              </button>
            ))}
          </div>
          <div className="flex items-center gap-1 sm:gap-2 flex-shrink-0">
            <button onClick={handleDownload} className="flex items-center gap-1 px-2 sm:px-4 py-1.5 sm:py-2 rounded-xl bg-gray-800 hover:bg-gray-700 text-xs sm:text-sm transition-colors"><Download className="w-3.5 sm:w-4 h-3.5 sm:h-4" /><span className="hidden sm:inline">下载</span></button>
            <button onClick={handleSave} disabled={saving} className="flex items-center gap-1 px-2 sm:px-4 py-1.5 sm:py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-xs sm:text-sm disabled:opacity-50 transition-colors"><Save className="w-3.5 sm:w-4 h-3.5 sm:h-4" /><span className="hidden sm:inline">{saving ? "保存中..." : "保存"}</span><span className="sm:hidden">{saving ? "中" : "保"}</span></button>
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center relative overflow-auto p-2 sm:p-4">
          {!canvasReady && <div className="absolute flex flex-col items-center gap-2 sm:gap-3 text-gray-500 z-10"><Loader2 className="w-6 sm:w-8 h-6 sm:h-8 animate-spin" /><span className="text-xs sm:text-sm">加载中...</span></div>}
          <div className="rounded-2xl overflow-hidden shadow-2xl shadow-black/50 ring-1 ring-white/5"><canvas ref={canvasRef} /></div>
        </div>
      </div>
    </>
  );
}
