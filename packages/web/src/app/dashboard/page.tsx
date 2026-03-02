"use client";

import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { User, History, Coins, Sparkles, ArrowRight } from "lucide-react";

export default function DashboardPage() {
  const { user } = useAuthStore();
  if (!user) return <div className="flex items-center justify-center min-h-[60vh]"><Link href="/login" className="btn-primary">请先登录</Link></div>;

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12">
      <div className="card-static p-8 sm:p-10 mb-8 bg-aurora-gradient-soft relative overflow-hidden">
        <div className="absolute top-0 right-0 w-48 h-48 bg-purple-200/20 rounded-full blur-3xl" />
        <div className="relative flex items-center gap-6">
          <div className="w-20 h-20 rounded-2xl bg-white/80 backdrop-blur flex items-center justify-center shadow-sm">
            <User className="w-10 h-10 text-purple-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold">{user.nickname}</h1>
            <p className="text-gray-500 mt-0.5">{user.phone}</p>
          </div>
          <div className="ml-auto text-right">
            <div className="text-4xl font-bold text-amber-600">{user.credits}</div>
            <div className="text-sm text-gray-400">可用积分</div>
          </div>
        </div>
      </div>
      <div className="grid md:grid-cols-3 gap-5">
        {[
          { href: "/generate", icon: Sparkles, title: "开始生成", desc: "上传商品图片，AI 生成素材", color: "purple" },
          { href: "/dashboard/history", icon: History, title: "生成历史", desc: "查看和下载过往结果", color: "blue" },
          { href: "/dashboard/billing", icon: Coins, title: "积分账单", desc: "查看积分使用记录", color: "amber" },
        ].map((item) => (
          <Link key={item.href} href={item.href} className="card-static p-6 group hover:shadow-lg hover:-translate-y-0.5 transition-all duration-300">
            <div className={`w-12 h-12 rounded-xl bg-${item.color}-100 flex items-center justify-center mb-4`}>
              <item.icon className={`w-6 h-6 text-${item.color}-600`} />
            </div>
            <h3 className="font-semibold mb-1">{item.title}</h3>
            <p className="text-sm text-gray-500">{item.desc}</p>
            <ArrowRight className="w-4 h-4 text-gray-300 mt-4 group-hover:translate-x-1 group-hover:text-purple-500 transition-all" />
          </Link>
        ))}
      </div>
    </div>
  );
}
