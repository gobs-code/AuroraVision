"use client";

import { useAuthStore } from "@/lib/store";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Coins, TrendingUp, TrendingDown, Sparkles } from "lucide-react";

export default function BillingPage() {
  const { user } = useAuthStore();
  const router = useRouter();
  if (!user) return <div className="flex items-center justify-center min-h-[60vh]"><Link href="/login" className="btn-primary">请先登录</Link></div>;
  return (
    <div className="max-w-4xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12">
      <h1 className="text-xl sm:text-2xl font-bold mb-6 sm:mb-8">积分账单</h1>
      <div className="card-static p-6 sm:p-8 md:p-10 mb-6 sm:mb-8 bg-gradient-to-br from-amber-50 to-orange-50 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-40 h-40 bg-amber-200/20 rounded-full blur-3xl" />
        <div className="relative flex items-center gap-3 sm:gap-5">
          <div className="w-12 sm:w-16 h-12 sm:h-16 rounded-2xl bg-amber-100 flex items-center justify-center flex-shrink-0"><Coins className="w-6 sm:w-8 h-6 sm:h-8 text-amber-600" /></div>
          <div><div className="text-xs sm:text-sm text-gray-500">当前积分余额</div><div className="text-2xl sm:text-4xl font-bold text-amber-600">{user?.credits || 0}</div></div>
        </div>
      </div>
      <div className="card-static p-5 sm:p-6 md:p-8 mb-4 sm:mb-6">
        <h2 className="font-semibold mb-4 sm:mb-5 text-base sm:text-lg">积分说明</h2>
        <div className="space-y-3 sm:space-y-4 text-xs sm:text-sm">
          <div className="flex items-center gap-2 sm:gap-3 text-gray-600"><div className="w-7 sm:w-8 h-7 sm:h-8 rounded-lg bg-green-50 flex items-center justify-center flex-shrink-0"><TrendingUp className="w-3.5 sm:w-4 h-3.5 sm:h-4 text-green-500" /></div>注册赠送 50 积分</div>
          <div className="flex items-center gap-2 sm:gap-3 text-gray-600"><div className="w-7 sm:w-8 h-7 sm:h-8 rounded-lg bg-red-50 flex items-center justify-center flex-shrink-0"><TrendingDown className="w-3.5 sm:w-4 h-3.5 sm:h-4 text-red-500" /></div>每次生成消耗 5 积分（包含主图 + 详情页 + 视频）</div>
        </div>
      </div>
      <div className="card-static p-5 sm:p-6 md:p-8">
        <h2 className="font-semibold mb-3 sm:mb-4 text-base sm:text-lg">消费记录</h2>
        <div className="text-center py-8 sm:py-12"><Sparkles className="w-8 sm:w-10 h-8 sm:h-10 text-gray-200 mx-auto mb-2 sm:mb-3" /><p className="text-xs sm:text-sm text-gray-400">消费记录功能即将上线</p></div>
      </div>
    </div>
  );
}
