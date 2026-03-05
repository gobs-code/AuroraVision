"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Image, Loader2, Clock, ArrowRight, History, Sparkles, Search } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { formatDate, getStatusText, getStatusColor, cn } from "@auroravision/shared/utils";
import type { HistoryItem } from "@auroravision/shared/types";
import toast from "react-hot-toast";

const STATUS_STYLES: Record<string, string> = {
  success: "bg-emerald-50 text-emerald-600 border-emerald-100",
  processing: "bg-blue-50 text-blue-600 border-blue-100",
  failed: "bg-red-50 text-red-600 border-red-100",
};

export default function HistoryPage() {
  const { user } = useAuthStore();
  const router = useRouter();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  useEffect(() => {
    if (!user) { router.push("/login"); return; }
    fetchHistory();
  }, [page, user]);

  const fetchHistory = async () => {
    setLoading(true);
    try { const data = await api.getHistory(page); setItems(data.items); setTotal(data.total); }
    catch { toast.error("加载失败"); } finally { setLoading(false); }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold flex items-center gap-2">
            <History className="w-6 h-6 text-purple-500" />
            生成历史
          </h1>
          <p className="text-sm text-gray-400 mt-1">查看所有 AI 生成记录</p>
        </div>
        <Link href="/generate" className="btn-primary text-sm py-2.5 px-5">
          <Sparkles className="w-4 h-4 mr-1.5" />新建生成
        </Link>
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-500 animate-pulse flex items-center justify-center">
            <Loader2 className="w-8 h-8 animate-spin text-white" />
          </div>
          <p className="text-sm text-gray-400">加载中...</p>
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-20">
          <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-gray-50 to-gray-100 flex items-center justify-center mx-auto mb-5">
            <Image className="w-12 h-12 text-gray-300" />
          </div>
          <h3 className="font-bold text-lg text-gray-700 mb-2">还没有生成记录</h3>
          <p className="text-sm text-gray-400 mb-6">上传商品图片，开始你的第一次 AI 创作</p>
          <Link href="/generate" className="btn-primary text-sm">
            <Sparkles className="w-4 h-4 mr-1.5" />开始第一次生成
          </Link>
        </div>
      ) : (
        <>
          <div className="space-y-3">
            {items.map((item, idx) => (
              <Link key={item.id} href={`/result/${item.id}`}
                className="group block bg-white rounded-2xl border border-gray-100 hover:border-gray-200 hover:shadow-lg hover:-translate-y-0.5 transition-all duration-300 overflow-hidden">
                <div className="flex items-center gap-4 p-4 sm:p-5">
                  {/* Thumbnail with colored left border */}
                  <div className="relative flex-shrink-0">
                    <div className={cn(
                      "absolute left-0 top-1 bottom-1 w-1 rounded-full",
                      item.status === "success" ? "bg-emerald-400" : item.status === "processing" ? "bg-blue-400" : "bg-red-400"
                    )} />
                    <div className="w-14 sm:w-16 h-14 sm:h-16 rounded-xl bg-gray-50 overflow-hidden ml-3">
                      {item.thumbnail ? (
                        <img src={item.thumbnail} alt="" className="w-full h-full object-cover" />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center">
                          <Image className="w-7 h-7 text-gray-200" />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-sm sm:text-base truncate text-gray-800">
                      {item.selling_points || "未命名任务"}
                    </p>
                    <div className="flex items-center gap-3 mt-1.5 text-xs text-gray-400 flex-wrap">
                      {item.style && (
                        <span className="px-2 py-0.5 bg-purple-50 text-purple-500 rounded-md">{item.style}</span>
                      )}
                      {item.platform && (
                        <span className="hidden sm:inline px-2 py-0.5 bg-blue-50 text-blue-500 rounded-md">{item.platform}</span>
                      )}
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatDate(item.created_at)}
                      </span>
                    </div>
                  </div>

                  {/* Status + arrow */}
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <span className={cn(
                      "px-2.5 py-1 rounded-lg text-xs font-medium border",
                      STATUS_STYLES[item.status] || "bg-gray-50 text-gray-500 border-gray-100"
                    )}>
                      {getStatusText(item.status)}
                    </span>
                    <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-purple-500 group-hover:translate-x-1 transition-all hidden sm:block" />
                  </div>
                </div>
              </Link>
            ))}
          </div>

          {/* Pagination */}
          {total > 20 && (
            <div className="flex items-center justify-center gap-3 pt-8">
              <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page === 1}
                className="btn-secondary text-sm disabled:opacity-40 px-5 py-2">上一页</button>
              <div className="flex items-center px-4 py-2 bg-gray-50 rounded-xl">
                <span className="text-sm text-gray-500">第 <span className="font-semibold text-gray-800">{page}</span> 页</span>
              </div>
              <button onClick={() => setPage(p => p+1)} disabled={items.length < 20}
                className="btn-secondary text-sm disabled:opacity-40 px-5 py-2">下一页</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
