"use client";

import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { useRouter } from "next/navigation";
import { Sparkles, User, LogOut, History, Coins } from "lucide-react";

export function Header() {
  const { user, logout } = useAuthStore();
  const router = useRouter();

  const handleLogout = () => {
    logout();
    router.push("/");
  };

  return (
    <header className="h-16 border-b border-gray-100 bg-white/80 backdrop-blur-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto h-full px-4 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2 group">
          <div className="w-8 h-8 rounded-lg bg-aurora-gradient flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <span className="text-xl font-bold bg-clip-text text-transparent bg-aurora-gradient">
            AuroraVision
          </span>
        </Link>

        {/* Nav */}
        <nav className="flex items-center gap-6">
          {user ? (
            <>
              <Link
                href="/generate"
                className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
              >
                视频生成
              </Link>
              <Link
                href="/templates"
                className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors"
              >
                模板市场
              </Link>
              <Link
                href="/dashboard/history"
                className="text-sm font-medium text-gray-600 hover:text-gray-900 transition-colors flex items-center gap-1"
              >
                <History className="w-4 h-4" />
                历史
              </Link>

              {/* Credits badge */}
              <div className="flex items-center gap-1 px-3 py-1.5 rounded-full bg-amber-50 text-amber-700 text-sm font-medium">
                <Coins className="w-4 h-4" />
                {user.credits}
              </div>

              {/* User menu */}
              <div className="relative group">
                <button className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900">
                  <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <User className="w-4 h-4" />
                  </div>
                  <span>{user.nickname}</span>
                </button>
                <div className="absolute right-0 top-full mt-2 w-48 py-2 bg-white rounded-xl border border-gray-100 shadow-lg opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all">
                  <Link
                    href="/dashboard"
                    className="flex items-center gap-2 px-4 py-2 text-sm text-gray-600 hover:bg-gray-50"
                  >
                    <User className="w-4 h-4" />
                    个人中心
                  </Link>
                  <Link
                    href="/dashboard/billing"
                    className="flex items-center gap-2 px-4 py-2 text-sm text-gray-600 hover:bg-gray-50"
                  >
                    <Coins className="w-4 h-4" />
                    积分账单
                  </Link>
                  <button
                    onClick={handleLogout}
                    className="flex items-center gap-2 px-4 py-2 text-sm text-red-500 hover:bg-red-50 w-full"
                  >
                    <LogOut className="w-4 h-4" />
                    退出登录
                  </button>
                </div>
              </div>
            </>
          ) : (
            <>
              <Link href="/login" className="btn-secondary text-sm py-2">
                登录
              </Link>
              <Link href="/register" className="btn-primary text-sm py-2">
                免费注册
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
