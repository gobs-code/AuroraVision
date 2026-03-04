"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Image, Loader2, Clock, ArrowRight } from "lucide-react";
import { historyAPI } from "@/lib/api";
import { formatDate, getStatusText, getStatusColor, cn } from "@/lib/utils";
import toast from "react-hot-toast";

export default function HistoryPage() {
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  useEffect(() => {
    fetchHistory();
  }, [page]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const res = await historyAPI.list(page);
      setItems(res.data.items);
      setTotal(res.data.total);
    } catch {
      toast.error("加载历史记录失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <h1 className="text-2xl font-bold mb-8">生成历史</h1>

      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-16">
          <Image className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <p className="text-gray-500 mb-4">还没有生成记录</p>
          <Link href="/generate" className="btn-primary">
            开始第一次生成
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => (
            <Link
              key={item.id}
              href={`/result/${item.id}`}
              className="card p-5 flex items-center gap-4 hover:shadow-md transition-shadow group"
            >
              {/* Thumbnail */}
              <div className="w-16 h-16 rounded-xl bg-gray-100 overflow-hidden flex-shrink-0">
                {item.thumbnail ? (
                  <img src={item.thumbnail} alt="" className="w-full h-full object-cover" />
                ) : (
                  <div className="w-full h-full flex items-center justify-center">
                    <Image className="w-8 h-8 text-gray-300" />
                  </div>
                )}
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <p className="font-medium truncate">{item.selling_points || "未命名任务"}</p>
                <div className="flex items-center gap-3 mt-1 text-xs text-gray-400">
                  <span>{item.style}</span>
                  <span>{item.platform}</span>
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {formatDate(item.created_at)}
                  </span>
                </div>
              </div>

              {/* Status */}
              <span className={cn("px-3 py-1 rounded-full text-xs font-medium", getStatusColor(item.status))}>
                {getStatusText(item.status)}
              </span>

              <ArrowRight className="w-4 h-4 text-gray-400 group-hover:text-blue-500 transition-colors" />
            </Link>
          ))}

          {/* Pagination */}
          {total > 20 && (
            <div className="flex justify-center gap-2 pt-4">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="btn-secondary text-sm disabled:opacity-50"
              >
                上一页
              </button>
              <span className="flex items-center px-4 text-sm text-gray-500">
                第 {page} 页
              </span>
              <button
                onClick={() => setPage((p) => p + 1)}
                disabled={items.length < 20}
                className="btn-secondary text-sm disabled:opacity-50"
              >
                下一页
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
