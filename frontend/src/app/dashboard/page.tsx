"use client";

import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { User, History, Coins, Sparkles, ArrowRight } from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuthStore();

  if (!user) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Link href="/login" className="btn-primary">
          请先登录
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      {/* Profile card */}
      <div className="card p-8 mb-8 bg-aurora-gradient-soft">
        <div className="flex items-center gap-6">
          <div className="w-20 h-20 rounded-2xl bg-white/80 flex items-center justify-center shadow-sm">
            <User className="w-10 h-10 text-gray-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">{user.nickname}</h1>
            <p className="text-gray-500">{user.phone}</p>
          </div>
          <div className="ml-auto text-right">
            <div className="text-3xl font-bold text-amber-600">{user.credits}</div>
            <div className="text-sm text-gray-500">可用积分</div>
          </div>
        </div>
      </div>

      {/* Quick actions */}
      <div className="grid md:grid-cols-3 gap-4">
        <Link href="/generate" className="card p-6 hover:shadow-md transition-shadow group">
          <div className="w-12 h-12 rounded-xl bg-purple-100 flex items-center justify-center mb-4">
            <Sparkles className="w-6 h-6 text-purple-600" />
          </div>
          <h3 className="font-semibold mb-1">开始生成</h3>
          <p className="text-sm text-gray-500">上传商品图片，AI 生成素材</p>
          <ArrowRight className="w-4 h-4 text-gray-400 mt-3 group-hover:translate-x-1 transition-transform" />
        </Link>
        <Link href="/dashboard/history" className="card p-6 hover:shadow-md transition-shadow group">
          <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center mb-4">
            <History className="w-6 h-6 text-blue-600" />
          </div>
          <h3 className="font-semibold mb-1">生成历史</h3>
          <p className="text-sm text-gray-500">查看和下载过往生成结果</p>
          <ArrowRight className="w-4 h-4 text-gray-400 mt-3 group-hover:translate-x-1 transition-transform" />
        </Link>
        <Link href="/dashboard/billing" className="card p-6 hover:shadow-md transition-shadow group">
          <div className="w-12 h-12 rounded-xl bg-amber-100 flex items-center justify-center mb-4">
            <Coins className="w-6 h-6 text-amber-600" />
          </div>
          <h3 className="font-semibold mb-1">积分账单</h3>
          <p className="text-sm text-gray-500">查看积分消耗记录</p>
          <ArrowRight className="w-4 h-4 text-gray-400 mt-3 group-hover:translate-x-1 transition-transform" />
        </Link>
      </div>
    </div>
  );
}
