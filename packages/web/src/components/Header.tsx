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
    if (isMiniProgram()) {
      mpLogout();
    } else {
      router.push("/");
    }
  };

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
    <header className="h-16 bg-white/70 backdrop-blur-2xl border-b border-gray-100/60 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-indigo-600 flex items-center justify-center shadow-lg shadow-violet-500/20 group-hover:shadow-violet-500/30 transition-all duration-300 group-hover:scale-105">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <span className="hidden sm:inline text-lg font-bold gradient-text">
            AuroraVision
          </span>
        </Link>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-1">
          {user ? (
            <>
              <Link href="/generate" className="flex items-center gap-1.5 text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3.5 py-2 rounded-xl hover:bg-gray-50">
                <Wand2 className="w-4 h-4" />
                生成
              </Link>
              <Link href="/templates" className="flex text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3.5 py-2 rounded-xl hover:bg-gray-50">
                模板
              </Link>
              <Link href="/dashboard/history" className="flex items-center gap-1.5 text-sm font-medium text-gray-500 hover:text-gray-900 transition-colors px-3.5 py-2 rounded-xl hover:bg-gray-50">
                <History className="w-4 h-4" />
                历史
              </Link>

              {/* Credits badge */}
              <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-gradient-to-r from-amber-50 to-orange-50 text-amber-700 text-sm font-semibold border border-amber-100/80 ml-1">
                <Coins className="w-3.5 h-3.5" />
                <span>{user.credits}</span>
              </div>

              {/* User avatar dropdown */}
              <div className="relative group ml-1">
                <button className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-gray-900 p-1.5 rounded-xl hover:bg-gray-50 transition-colors">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-violet-100 to-indigo-100 flex items-center justify-center ring-2 ring-white shadow-sm">
                    <User className="w-4 h-4 text-violet-600" />
                  </div>
                </button>
                <div className="absolute right-0 top-full mt-2 w-56 py-1.5 bg-white/95 backdrop-blur-xl rounded-2xl border border-gray-100/80 shadow-xl shadow-gray-200/50 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 translate-y-1 group-hover:translate-y-0">
                  <div className="px-4 py-3 border-b border-gray-50">
                    <p className="font-semibold text-sm text-gray-800">{user.nickname}</p>
                    <p className="text-xs text-gray-400 mt-0.5">{user.phone}</p>
                  </div>
                  <div className="py-1">
                    <Link href="/dashboard" className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-600 hover:bg-gray-50 transition-colors rounded-lg mx-1.5">
                      <User className="w-4 h-4 text-gray-400" />个人中心
                    </Link>
                    <Link href="/dashboard/billing" className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-600 hover:bg-gray-50 transition-colors rounded-lg mx-1.5">
                      <Coins className="w-4 h-4 text-gray-400" />积分账单
                    </Link>
                  </div>
                  <div className="border-t border-gray-50 pt-1 pb-0.5">
                    <button onClick={handleLogout} className="flex items-center gap-2.5 px-4 py-2.5 text-sm text-red-500 hover:bg-red-50 w-[calc(100%-12px)] transition-colors rounded-lg mx-1.5">
                      <LogOut className="w-4 h-4" />退出登录
                    </button>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Link href="/login" className="btn-ghost text-sm py-2 px-4">登录</Link>
              <Link href="/register" className="btn-primary text-sm py-2 px-5">免费注册</Link>
            </div>
          )}
        </nav>

        {/* Mobile Menu Button */}
        <div className="md:hidden flex items-center gap-2">
          {user && (
            <div className="flex items-center gap-1 px-2.5 py-1 rounded-full bg-gradient-to-r from-amber-50 to-orange-50 text-amber-700 text-xs font-semibold border border-amber-100/80">
              <Coins className="w-3 h-3" />
              <span>{user.credits}</span>
            </div>
          )}
          <button onClick={() => setMobileMenuOpen(!mobileMenuOpen)} className="p-2 hover:bg-gray-50 rounded-xl transition-colors">
            {mobileMenuOpen ? <X className="w-5 h-5 text-gray-600" /> : <Menu className="w-5 h-5 text-gray-600" />}
          </button>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-gray-100/60 bg-white/95 backdrop-blur-xl animate-fade-in">
          <div className="px-4 py-3 space-y-1">
            {user ? (
              <>
                {/* User info */}
                <div className="flex items-center gap-3 px-3 py-3 mb-2">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-br from-violet-100 to-indigo-100 flex items-center justify-center">
                    <User className="w-5 h-5 text-violet-600" />
                  </div>
                  <div>
                    <p className="font-semibold text-sm">{user.nickname}</p>
                    <p className="text-xs text-gray-400">{user.phone}</p>
                  </div>
                </div>
                <Link href="/generate" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2.5 rounded-xl hover:bg-gray-50 w-full transition-colors">
                  <Wand2 className="w-4 h-4 text-gray-400" />生成
                </Link>
                <Link href="/templates" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2.5 rounded-xl hover:bg-gray-50 w-full transition-colors">
                  <Sparkles className="w-4 h-4 text-gray-400" />模板
                </Link>
                <Link href="/dashboard/history" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2.5 rounded-xl hover:bg-gray-50 w-full transition-colors">
                  <History className="w-4 h-4 text-gray-400" />历史
                </Link>
                <Link href="/dashboard" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2.5 rounded-xl hover:bg-gray-50 w-full transition-colors">
                  <User className="w-4 h-4 text-gray-400" />个人中心
                </Link>
                <Link href="/dashboard/billing" onClick={() => setMobileMenuOpen(false)} className="flex items-center gap-2.5 text-sm font-medium text-gray-600 hover:text-gray-900 px-3 py-2.5 rounded-xl hover:bg-gray-50 w-full transition-colors">
                  <Coins className="w-4 h-4 text-gray-400" />积分账单
                </Link>
                <div className="border-t border-gray-100 mt-2 pt-2">
                  <button onClick={handleLogout} className="flex items-center gap-2.5 text-sm font-medium text-red-500 hover:text-red-600 px-3 py-2.5 rounded-xl hover:bg-red-50 w-full transition-colors">
                    <LogOut className="w-4 h-4" />退出登录
                  </button>
                </div>
              </>
            ) : (
              <div className="space-y-2 pt-2">
                <Link href="/login" onClick={() => setMobileMenuOpen(false)} className="btn-ghost text-sm py-2.5 px-4 w-full text-center">登录</Link>
                <Link href="/register" onClick={() => setMobileMenuOpen(false)} className="btn-primary text-sm py-2.5 px-4 w-full text-center">免费注册</Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
