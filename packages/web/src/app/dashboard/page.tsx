"use client";

import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { User, History, Coins, Sparkles, ArrowRight } from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuthStore();
  if (!user) return <div className="flex items-center justify-center min-h-[60vh]"><Link href="/login" className="btn-primary">请先登录</Link></div>;

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-6 lg:px-8 py-8 sm:py-12">
      <div className="card-static p-6 sm:p-8 md:p-10 mb-6 sm:mb-8 bg-aurora-gradient-soft relative overflow-hidden">
        <div className="absolute top-0 right-0 w-48 h-48 bg-purple-200/20 rounded-full blur-3xl" />
        <div className="relative flex flex-col sm:flex-row sm:items-center gap-4 sm:gap-6">
          <div className="w-16 sm:w-20 h-16 sm:h-20 rounded-2xl bg-white/80 backdrop-blur flex items-center justify-center shadow-sm flex-shrink-0">
            <User className="w-8 sm:w-10 h-8 sm:h-10 text-purple-400" />
          </div>
          <div className="flex-1">
            <h1 className="text-xl sm:text-2xl font-bold">{user.nickname}</h1>
            <p className="text-sm sm:text-base text-gray-500 mt-0.5">{user.phone}</p>
          </div>
          <div className="text-right">
            <div className="text-3xl sm:text-4xl font-bold text-amber-600">{user.credits}</div>
            <div className="text-xs sm:text-sm text-gray-400">可用积分</div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 sm:gap-5">
        {[
          { href: "/generate", icon: Sparkles, title: "开始生成", desc: "上传商品图片，AI 生成素材", color: "purple" },
          { href: "/dashboard/history", icon: History, title: "生成历史", desc: "查看和下载过往结果", color: "blue" },
          { href: "/dashboard/billing", icon: Coins, title: "积分账单", desc: "查看积分使用记录", color: "amber" },
        ].map((item) => (
          <Link key={item.href} href={item.href} className="card-static p-5 sm:p-6 group hover:shadow-lg hover:-translate-y-0.5 transition-all duration-300">
            <div className={`w-10 sm:w-12 h-10 sm:h-12 rounded-xl bg-${item.color}-100 flex items-center justify-center mb-3 sm:mb-4`}>
              <item.icon className={`w-5 sm:w-6 h-5 sm:h-6 text-${item.color}-600`} />
            </div>
            <h3 className="font-semibold text-sm sm:text-base mb-1">{item.title}</h3>
            <p className="text-xs sm:text-sm text-gray-500">{item.desc}</p>
            <ArrowRight className="w-4 h-4 text-gray-300 mt-3 sm:mt-4 group-hover:translate-x-1 group-hover:text-purple-500 transition-all" />
          </Link>
        ))}
      </div>
    </div>
  );
}
