"use client";

import Link from "next/link";
import { useAuthStore } from "@/lib/store";
import { useRouter } from "next/navigation";
import { Sparkles, User, LogOut, History, Coins, Wand2, Menu, X } from "lucide-react";
import { useState, useEffect } from "react";
import { isMiniProgram, mpLogout, mpOpenSidebar } from "@/lib/miniprogram";

export function Header() {
  const { user, logout } = useAuthStore();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [inMP, setInMP] = useState(false);

  useEffect(() => {
    setInMP(isMiniProgram());
  }, []);

  const handleLogout = () => {
    logout();
    setMobileMenuOpen(false);
    // 小程序环境：reLaunch 回登录页
    if (isMiniProgram()) {
      mpLogout();
    } else {
      router.push("/");
    }
  };

  // 小程序环境：极简 Header（只有 ☰ 按钮）
  if (inMP) {
    return (
      <header className="h-10 bg-white sticky top-0 z-50">
        <div className="h-full px-3 flex items-center">
          <button
            onClick={mpOpenSidebar}
            className="flex items-center gap-1.5 p-1.5 -ml-1 active:bg-gray-100 rounded-lg transition-colors"
            aria-label="打开侧边栏"
          >
            <Menu className="w-[18px] h-[18px] text-gray-500" />
          </button>
        </div>
      </header>
    );
  }

  return (
    <header className="h-16 border-b border-gray-100/50 bg-white/80 backdrop-blur-xl sticky top-0 z-50">
      <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-9 h-9 rounded-xl bg-aurora-gradient flex items-center justify-center shadow-lg shadow-purple-500/20 group-hover:shadow-purple-500/30 transition-shadow">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <span className="hidden sm:inline text-xl font-bold bg-clip-text text-transparent bg-aurora-gradient">
            AuroraVision
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-2 sm:gap-4">
          {user ? (
            <>
              <Link href="/generate" className="flex items-center gap-1.5 text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3 py-2 rounded-lg hover:bg-gray-50">
                <Wand2 className="w-4 h-4" />
                生成
              </Link>
              <Link href="/templates" className="flex text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3 py-2 rounded-lg hover:bg-gray-50">
                模板
              </Link>
              <Link href="/dashboard/history" className="flex items-center gap-1.5 text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3 py-2 rounded-lg hover:bg-gray-50">
                <History className="w-4 h-4" />
                历史
              </Link>
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-gradient-to-r from-amber-50 to-orange-50 text-amber-700 text-sm font-semibold border border-amber-100">
                <Coins className="w-4 h-4" />
                <span>{user.credits}</span>
              </div>
              <div className="relative group">
                <button className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900 p-1.5">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-purple-100 to-blue-100 flex items-center justify-center ring-2 ring-white">
                    <User className="w-4 h-4 text-purple-600" />
                  </div>
                </button>
                <div className="absolute right-0 top-full mt-2 w-52 py-2 bg-white rounded-2xl border border-gray-100 shadow-xl shadow-gray-200/50 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 translate-y-1 group-hover:translate-y-0">
                  <div className="px-4 py-3 border-b border-gray-50">
                    <p className="font-medium text-sm">{user.nickname}</p>
                    <p className="text-xs text-gray-400">{user.phone}</p>
                  </div>
                  <Link href="/dashboard" className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-600 hover:bg-gray-50 transition-colors">
                    <User className="w-4 h-4" />个人中心
                  </Link>
                  <Link href="/dashboard/billing" className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-600 hover:bg-gray-50 transition-colors">
                    <Coins className="w-4 h-4" />积分账单
                  </Link>
                  <div className="border-t border-gray-50 mt-1 pt-1">
                    <button onClick={handleLogout} className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-red-500 hover:bg-red-50 w-full transition-colors">
                      <LogOut className="w-4 h-4" />退出登录
                    </button>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <>
              <Link href="/login" className="btn-secondary text-sm py-2 px-5">登录</Link>
              <Link href="/register" className="btn-primary text-sm py-2 px-5">免费注册</Link>
            </>
          )}
        </nav>

        {/* Mobile Menu Button */}
        <div className="md:hidden flex items-center gap-3">
          {user && (
            <div className="flex items-center gap-1.5 px-2 py-1 rounded-full bg-gradient-to-r from-amber-50 to-orange-50 text-amber-700 text-xs font-semibold border border-amber-100">
              <Coins className="w-3 h-3" />
              <span>{user.credits}</span>
            </div>
          )}
          <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="p-2 hover:bg-gray-100 rounded-lg transition-colors">
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-100 bg-white/95 backdrop-blur-sm">
          <div className="px-4 py-4 space-y-3">
            {user ? (
              <>
                <Link href="/generate" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-50 w-full">
                  <Wand2 className="w-4 h-4" />
                  生成
                </Link>
                <Link href="/templates" onClick={() => setMobileMenuOpen(false)} className="flex text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-50 w-full">
                  模板
                </Link>
                <Link href="/dashboard/history" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-50 w-full">
                  <History className="w-4 h-4" />
                  历史
                </Link>
                <Link href="/dashboard" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-50 w-full">
                  <User className="w-4 h-4" />
                  个人中心
                </Link>
                <Link href="/dashboard/billing" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2 rounded-lg hover:bg-gray-50 w-full">
                  <Coins className="w-4 h-4" />
                  积分账单
                </Link>
                <button onClick={handleLogout} className="flex items-center gap-2 text-sm font-medium text-red-500 hover:text-red-600 px-3 py-2 rounded-lg hover:bg-red-50 w-full">
                  <LogOut className="w-4 h-4" />
                  退出登录
                </button>
              </>
            ) : (
              <>
                <Link href="/login" onClick={() => setMobileMenuOpen(false)} className="btn-secondary text-sm py-2 px-4 w-full text-center">登录</Link>
                <Link href="/register" onClick={() => setMobileMenuOpen(false)} className="btn-primary text-sm py-2 px-4 w-full text-center">免费注册</Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
