"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Image, Loader2, Clock, ArrowRight, History, Sparkles, Search, X, FileText, Film, LayoutGrid } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { formatRelativeDate, getStatusText, getStatusColor, cn } from "@auroravision/shared/utils";
import type { HistoryItem } from "@auroravision/shared/types";
import toast from "react-hot-toast";

const STATUS_STYLES: Record<string, string> = {
  success: "bg-emerald-50 text-emerald-600 border-emerald-100",
  processing: "bg-blue-50 text-blue-600 border-blue-100",
  failed: "bg-red-50 text-red-600 border-red-100",
};

const TYPE_TABS = [
  { key: "", label: "全部", icon: LayoutGrid },
  { key: "main_image", label: "主图", icon: Image },
  { key: "detail_page", label: "详情页", icon: FileText },
  { key: "video", label: "视频", icon: Film },
];

export default function HistoryPage() {
  const { user } = useAuthStore();
  const router = useRouter();
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [outputType, setOutputType] = useState("");

  useEffect(() => {
    if (!user) { router.push("/login"); return; }
    fetchHistory();
  }, [page, user, search, outputType]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const data = await api.getHistory(page, 20, search || undefined, outputType || undefined);
      setItems(data.items);
      setTotal(data.total);
    } catch { toast.error("加载失败"); }
    finally { setLoading(false); }
  };

  const handleSearch = useCallback(() => {
    setPage(1);
    setSearch(searchInput.trim());
  }, [searchInput]);

  const handleTypeChange = useCallback((type: string) => {
    setPage(1);
    setOutputType(type);
  }, []);

  const clearSearch = useCallback(() => {
    setSearchInput("");
    setSearch("");
    setPage(1);
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold flex items-center gap-2">
            <History className="w-6 h-6 text-gray-700" />
            生成历史
          </h1>
          <p className="text-sm text-gray-400 mt-1">查看所有 AI 生成记录 · 共 {total} 条</p>
        </div>
        <Link href="/generate" className="btn-primary text-sm py-2.5 px-5">
          <Sparkles className="w-4 h-4 mr-1.5" />新建生成
        </Link>
      </div>

      {/* Search bar */}
      <div className="flex items-center gap-3 mb-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="搜索卖点、风格关键词..."
            className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-gray-200 bg-white text-sm focus:border-gray-400 focus:ring-2 focus:ring-gray-100 outline-none transition-all"
          />
          {searchInput && (
            <button onClick={clearSearch} className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 rounded-full bg-gray-200 hover:bg-gray-300 flex items-center justify-center transition-colors">
              <X className="w-3 h-3 text-gray-500" />
            </button>
          )}
        </div>
        <button onClick={handleSearch} className="btn-secondary text-sm py-2.5 px-5 flex-shrink-0">
          搜索
        </button>
      </div>

      {/* Type filter tabs */}
      <div className="flex gap-1.5 mb-6 p-1 bg-gray-100 rounded-xl w-fit max-w-full overflow-x-auto no-scrollbar">
        {TYPE_TABS.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => handleTypeChange(key)}
            className={cn(
              "flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium transition-all duration-200",
              outputType === key
                ? "bg-white text-gray-900 shadow-sm ring-1 ring-black/[0.04]"
                : "text-gray-500 hover:text-gray-700 hover:bg-white/50"
            )}
          >
            <Icon className={cn("w-3.5 h-3.5", outputType === key ? "text-gray-700" : "")} />
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-20 gap-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-gray-700 to-gray-900 animate-pulse flex items-center justify-center">
            <Loader2 className="w-8 h-8 animate-spin text-white" />
          </div>
          <p className="text-sm text-gray-400">加载中...</p>
        </div>
      ) : items.length === 0 ? (
        <div className="text-center py-20">
          <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-gray-50 to-gray-100 flex items-center justify-center mx-auto mb-5">
            <Image className="w-12 h-12 text-gray-300" />
          </div>
          <h3 className="font-bold text-lg text-gray-700 mb-2">
            {search || outputType ? "没有匹配的记录" : "还没有生成记录"}
          </h3>
          <p className="text-sm text-gray-400 mb-6">
            {search || outputType ? "换个关键词试试" : "上传商品图片，开始你的第一次 AI 创作"}
          </p>
          {search || outputType ? (
            <button onClick={() => { clearSearch(); setOutputType(""); }} className="btn-secondary text-sm">
              清除筛选
            </button>
          ) : (
            <Link href="/generate" className="btn-primary text-sm">
              <Sparkles className="w-4 h-4 mr-1.5" />开始第一次生成
            </Link>
          )}
        </div>
      ) : (
        <>
          <div className="space-y-3">
            {items.map((item) => (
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
                    <div className="flex items-center gap-2 mt-1.5 text-xs text-gray-400 flex-wrap">
                      {item.output_types?.map((ot) => (
                        <span key={ot} className={cn(
                          "px-1.5 py-0.5 rounded-md text-[11px] font-medium",
                          ot === "main_image" ? "bg-blue-50 text-blue-500" :
                          ot === "detail_page" ? "bg-gray-100 text-gray-700" :
                          "bg-orange-50 text-orange-500"
                        )}>
                          {ot === "main_image" ? "主图" : ot === "detail_page" ? "详情页" : "视频"}
                        </span>
                      ))}
                      {item.style && (
                        <span className="px-2 py-0.5 bg-gray-100 text-gray-700 rounded-md">{item.style}</span>
                      )}
                      {item.platform && (
                        <span className="hidden sm:inline px-2 py-0.5 bg-blue-50 text-blue-500 rounded-md">{item.platform}</span>
                      )}
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatRelativeDate(item.created_at)}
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
                    <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-gray-700 group-hover:translate-x-1 transition-all hidden sm:block" />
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
                <span className="text-sm text-gray-500">第 <span className="font-semibold text-gray-800">{page}</span> / {Math.ceil(total / 20)} 页</span>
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
