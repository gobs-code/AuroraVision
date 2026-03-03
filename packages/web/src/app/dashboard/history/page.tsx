"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Image, Loader2, Clock, ArrowRight } from "lucide-react";
import { api } from "@/lib/client";
import { formatDate, getStatusText, getStatusColor, cn } from "@auroravision/shared/utils";
import type { HistoryItem } from "@auroravision/shared/types";
import toast from "react-hot-toast";

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  useEffect(() => { fetchHistory(); }, [page]);

  const fetchHistory = async () => {
    setLoading(true);
    try { const data = await api.getHistory(page); setItems(data.items); setTotal(data.total); }
    catch { toast.error("加载失败"); } finally { setLoading(false); }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12">
      <h1 className="text-xl sm:text-2xl font-bold mb-6 sm:mb-8">生成历史</h1>
      {loading ? <div className="flex justify-center py-12 sm:py-20"><Loader2 className="w-8 h-8 animate-spin text-blue-500" /></div>
      : items.length === 0 ? (
        <div className="text-center py-12 sm:py-20">
          <div className="w-16 sm:w-20 h-16 sm:h-20 rounded-2xl bg-gray-50 flex items-center justify-center mx-auto mb-3 sm:mb-4"><Image className="w-8 sm:w-10 h-8 sm:h-10 text-gray-300" /></div>
          <p className="text-sm sm:text-base text-gray-400 mb-4 sm:mb-6">还没有生成记录</p>
          <Link href="/generate" className="btn-primary text-sm sm:text-base">开始第一次生成</Link>
        </div>
      ) : (
        <div className="space-y-2 sm:space-y-3">
          {items.map((item) => (
            <Link key={item.id} href={`/result/${item.id}`} className="card-static p-3 sm:p-5 flex items-center gap-3 sm:gap-4 hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 group">
              <div className="w-12 sm:w-16 h-12 sm:h-16 rounded-xl bg-gray-50 overflow-hidden flex-shrink-0">
                {item.thumbnail ? <img src={item.thumbnail} alt="" className="w-full h-full object-cover" /> : <div className="w-full h-full flex items-center justify-center"><Image className="w-6 sm:w-8 h-6 sm:h-8 text-gray-200" /></div>}
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-sm sm:text-base truncate">{item.selling_points || "未命名任务"}</p>
                <div className="flex items-center gap-2 sm:gap-3 mt-1 sm:mt-1.5 text-xs text-gray-400 flex-wrap">
                  <span>{item.style}</span><span className="hidden sm:inline">{item.platform}</span>
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" />{formatDate(item.created_at)}</span>
                </div>
              </div>
              <span className={cn("px-2 sm:px-3 py-0.5 sm:py-1 rounded-full text-xs font-medium flex-shrink-0", getStatusColor(item.status))}>{getStatusText(item.status)}</span>
              <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-purple-500 transition-colors flex-shrink-0 hidden sm:block" />
            </Link>
          ))}
          {total > 20 && <div className="flex justify-center gap-2 pt-4 sm:pt-6 flex-wrap">
            <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page === 1} className="btn-secondary text-xs sm:text-sm disabled:opacity-50">上一页</button>
            <span className="flex items-center px-2 sm:px-4 text-xs sm:text-sm text-gray-400">第 {page} 页</span>
            <button onClick={() => setPage(p => p+1)} disabled={items.length < 20} className="btn-secondary text-xs sm:text-sm disabled:opacity-50">下一页</button>
          </div>}
        </div>
      )}
    </div>
  );
}
