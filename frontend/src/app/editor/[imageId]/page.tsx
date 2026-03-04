"use client";

import { useState, useEffect, useRef } from "react";
import { useParams, useSearchParams, useRouter } from "next/navigation";
import Script from "next/script";
import {
  ArrowLeft, Download, Save, Type, Square, Circle,
  Trash2, Move, Loader2
} from "lucide-react";
import { generateAPI, editorAPI } from "@/lib/api";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";

declare global {
  interface Window {
    fabric: any;
  }
}

export default function EditorPage() {
  const { imageId } = useParams<{ imageId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const fabricRef = useRef<any>(null);
  const [tool, setTool] = useState<string>("select");
  const [saving, setSaving] = useState(false);
  const [imageUrl, setImageUrl] = useState("");
  const [fabricLoaded, setFabricLoaded] = useState(false);
  const [canvasReady, setCanvasReady] = useState(false);

  useEffect(() => {
    loadTask();
  }, [imageId]);

  useEffect(() => {
    if (fabricLoaded && imageUrl && canvasRef.current && !fabricRef.current) {
      initCanvas();
    }
  }, [fabricLoaded, imageUrl]);

  const loadTask = async () => {
    try {
      const res = await generateAPI.getTask(imageId);
      const imgIdx = parseInt(searchParams.get("image") || "0");
      const images = res.data.results?.main_images || [];
      if (images[imgIdx]) {
        setImageUrl(images[imgIdx].url || images[imgIdx].original_url);
      }
    } catch {
      toast.error("加载任务失败");
    }
  };

  const initCanvas = () => {
    const fabric = window.fabric;
    if (!fabric) return;

    const canvas = new fabric.Canvas(canvasRef.current, {
      width: 800,
      height: 800,
      backgroundColor: "#1a1a2e",
    });
    fabricRef.current = canvas;

    fabric.Image.fromURL(imageUrl, (img: any) => {
      if (!img.width || !img.height) return;
      const scale = Math.min(800 / img.width, 800 / img.height);
      img.scale(scale);
      img.set({
        left: (800 - img.width * scale) / 2,
        top: (800 - img.height * scale) / 2,
      });
      canvas.setBackgroundImage(img, canvas.renderAll.bind(canvas));
      setCanvasReady(true);
    }, { crossOrigin: "anonymous" });
  };

  const addText = () => {
    if (!fabricRef.current || !window.fabric) return;
    const fabric = window.fabric;
    const text = new fabric.IText("双击编辑文字", {
      left: 100, top: 100,
      fontSize: 36, fontFamily: "Arial",
      fill: "#ffffff", fontWeight: "bold",
      shadow: "rgba(0,0,0,0.5) 2px 2px 4px",
    });
    fabricRef.current.add(text);
    fabricRef.current.setActiveObject(text);
  };

  const addShape = (type: string) => {
    if (!fabricRef.current || !window.fabric) return;
    const fabric = window.fabric;
    const shape = type === "rect"
      ? new fabric.Rect({ left: 100, top: 100, width: 200, height: 60, fill: "rgba(239,68,68,0.9)", rx: 8, ry: 8 })
      : new fabric.Circle({ left: 100, top: 100, radius: 50, fill: "rgba(59,130,246,0.9)" });
    fabricRef.current.add(shape);
    fabricRef.current.setActiveObject(shape);
  };

  const deleteSelected = () => {
    if (!fabricRef.current) return;
    const active = fabricRef.current.getActiveObject();
    if (active) fabricRef.current.remove(active);
  };

  const handleSave = async () => {
    if (!fabricRef.current) return;
    setSaving(true);
    try {
      const dataUrl = fabricRef.current.toDataURL({ format: "png", quality: 1 });
      await editorAPI.save({ image_data: dataUrl, task_id: imageId });
      toast.success("保存成功");
    } catch {
      toast.error("保存失败");
    } finally {
      setSaving(false);
    }
  };

  const handleDownload = () => {
    if (!fabricRef.current) return;
    const dataUrl = fabricRef.current.toDataURL({ format: "png", quality: 1 });
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = `edited_${imageId}.png`;
    a.click();
  };

  const tools = [
    { key: "select", icon: Move, label: "选择" },
    { key: "text", icon: Type, label: "文字", action: addText },
    { key: "rect", icon: Square, label: "矩形", action: () => addShape("rect") },
    { key: "circle", icon: Circle, label: "圆形", action: () => addShape("circle") },
    { key: "delete", icon: Trash2, label: "删除", action: deleteSelected },
  ];

  return (
    <>
      <Script
        src="https://cdnjs.cloudflare.com/ajax/libs/fabric.js/5.3.1/fabric.min.js"
        onLoad={() => setFabricLoaded(true)}
      />
      <div className="min-h-[calc(100vh-64px)] bg-gray-900 text-white">
        {/* Toolbar */}
        <div className="h-14 bg-gray-800/95 backdrop-blur border-b border-gray-700/50 flex items-center justify-between px-4">
          <div className="flex items-center gap-4">
            <button onClick={() => router.back()} className="p-2 hover:bg-gray-700 rounded-lg transition-colors">
              <ArrowLeft className="w-5 h-5" />
            </button>
            <span className="text-sm font-medium text-gray-300">图片编辑器</span>
          </div>

          <div className="flex items-center gap-1 bg-gray-700/50 rounded-xl p-1">
            {tools.map(({ key, icon: Icon, label, action }) => (
              <button
                key={key}
                onClick={() => { if (action) action(); else setTool(key); }}
                className={cn(
                  "flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm transition-all",
                  tool === key
                    ? "bg-blue-600 text-white shadow-md"
                    : "text-gray-400 hover:text-white hover:bg-gray-600"
                )}
                title={label}
              >
                <Icon className="w-4 h-4" />
                <span className="hidden md:inline">{label}</span>
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2">
            <button onClick={handleDownload} className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-gray-700 hover:bg-gray-600 text-sm transition-colors">
              <Download className="w-4 h-4" />
              下载
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-sm disabled:opacity-50 transition-colors"
            >
              <Save className="w-4 h-4" />
              {saving ? "保存中..." : "保存"}
            </button>
          </div>
        </div>

        {/* Canvas area */}
        <div className="flex items-center justify-center" style={{ height: "calc(100vh - 64px - 56px)" }}>
          {!canvasReady && (
            <div className="absolute flex flex-col items-center gap-3 text-gray-400">
              <Loader2 className="w-8 h-8 animate-spin" />
              <span className="text-sm">加载编辑器中...</span>
            </div>
          )}
          <div className="rounded-2xl overflow-hidden shadow-2xl shadow-black/50 ring-1 ring-white/10">
            <canvas ref={canvasRef} />
          </div>
        </div>
      </div>
    </>
  );
}
