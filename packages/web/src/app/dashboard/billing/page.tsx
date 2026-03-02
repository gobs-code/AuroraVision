"use client";

import { useAuthStore } from "@/lib/store";
import { Coins, TrendingUp, TrendingDown, Sparkles } from "lucide-react";

export default function BillingPage() {
  const { user } = useAuthStore();
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12">
      <h1 className="text-2xl font-bold mb-8">积分账单</h1>
      <div className="card-static p-8 sm:p-10 mb-8 bg-gradient-to-br from-amber-50 to-orange-50 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-40 h-40 bg-amber-200/20 rounded-full blur-3xl" />
        <div className="relative flex items-center gap-5">
          <div className="w-16 h-16 rounded-2xl bg-amber-100 flex items-center justify-center"><Coins className="w-8 h-8 text-amber-600" /></div>
          <div><div className="text-sm text-gray-500">当前积分余额</div><div className="text-4xl font-bold text-amber-600">{user?.credits || 0}</div></div>
        </div>
      </div>
      <div className="card-static p-6 sm:p-8 mb-6">
        <h2 className="font-semibold mb-5 text-lg">积分说明</h2>
        <div className="space-y-4 text-sm">
          <div className="flex items-center gap-3 text-gray-600"><div className="w-8 h-8 rounded-lg bg-green-50 flex items-center justify-center"><TrendingUp className="w-4 h-4 text-green-500" /></div>注册赠送 50 积分</div>
          <div className="flex items-center gap-3 text-gray-600"><div className="w-8 h-8 rounded-lg bg-red-50 flex items-center justify-center"><TrendingDown className="w-4 h-4 text-red-500" /></div>每次生成消耗 5 积分（包含主图 + 详情页 + 视频）</div>
        </div>
      </div>
      <div className="card-static p-6 sm:p-8">
        <h2 className="font-semibold mb-4 text-lg">消费记录</h2>
        <div className="text-center py-12"><Sparkles className="w-10 h-10 text-gray-200 mx-auto mb-3" /><p className="text-sm text-gray-400">消费记录功能即将上线</p></div>
      </div>
    </div>
  );
}
