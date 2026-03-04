"use client";

import { useAuthStore } from "@/lib/store";
import { Coins, TrendingUp, TrendingDown } from "lucide-react";

export default function BillingPage() {
  const { user } = useAuthStore();

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <h1 className="text-2xl font-bold mb-8">积分账单</h1>

      {/* Balance card */}
      <div className="card p-8 mb-8 bg-gradient-to-br from-amber-50 to-orange-50">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-amber-100 flex items-center justify-center">
            <Coins className="w-8 h-8 text-amber-600" />
          </div>
          <div>
            <div className="text-sm text-gray-500">当前积分余额</div>
            <div className="text-4xl font-bold text-amber-600">{user?.credits || 0}</div>
          </div>
        </div>
      </div>

      {/* Pricing info */}
      <div className="card p-6 mb-8">
        <h2 className="font-semibold mb-4">积分说明</h2>
        <div className="space-y-3 text-sm text-gray-600">
          <div className="flex items-center gap-3">
            <TrendingUp className="w-4 h-4 text-green-500" />
            注册赠送 50 积分
          </div>
          <div className="flex items-center gap-3">
            <TrendingDown className="w-4 h-4 text-red-500" />
            每次生成消耗 5 积分（包含主图 + 详情页 + 视频）
          </div>
        </div>
      </div>

      {/* Placeholder for credit logs */}
      <div className="card p-6">
        <h2 className="font-semibold mb-4">消费记录</h2>
        <p className="text-sm text-gray-400 text-center py-8">
          消费记录将在此显示
        </p>
      </div>
    </div>
  );
}
