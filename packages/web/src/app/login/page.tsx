"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sparkles, Phone, Lock, ArrowRight } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";

const REMEMBER_KEY = "av_remember";

export default function LoginPage() {
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [loading, setLoading] = useState(false);
  const setAuth = useAuthStore((s) => s.setAuth);
  const router = useRouter();

  /* 页面加载时读取记住的凭据 */
  useEffect(() => {
    try {
      const saved = localStorage.getItem(REMEMBER_KEY);
      if (saved) {
        const { phone: p, password: pw } = JSON.parse(saved);
        if (p) setPhone(p);
        if (pw) setPassword(pw);
        setRemember(true);
      }
    } catch {}
  }, []);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone || !password) { toast.error("请填写手机号和密码"); return; }
    setLoading(true);
    try {
      const data = await api.login({ phone, password });

      /* 记住密码 */
      if (remember) {
        localStorage.setItem(REMEMBER_KEY, JSON.stringify({ phone, password }));
      } else {
        localStorage.removeItem(REMEMBER_KEY);
      }

      setAuth(data.user, data.access_token);
      toast.success("登录成功");
      router.push("/generate");
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "登录失败");
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center bg-aurora-gradient-soft px-4 py-8 sm:py-12">
      <div className="absolute top-20 left-10 w-72 h-72 bg-purple-300/10 rounded-full blur-3xl" />
      <div className="absolute bottom-20 right-10 w-96 h-96 bg-cyan-300/10 rounded-full blur-3xl" />
      <div className="relative card-static w-full max-w-md p-6 sm:p-8 md:p-10">
        <div className="text-center mb-6 sm:mb-8">
          <div className="w-12 sm:w-14 h-12 sm:h-14 rounded-2xl bg-aurora-gradient flex items-center justify-center mx-auto mb-4 sm:mb-5 shadow-lg shadow-purple-500/20">
            <Sparkles className="w-6 sm:w-7 h-6 sm:h-7 text-white" />
          </div>
          <h1 className="text-xl sm:text-2xl font-bold">欢迎回来</h1>
          <p className="text-gray-400 mt-1.5 text-xs sm:text-sm">登录你的 AuroraVision 账号</p>
        </div>
        <form onSubmit={handleLogin} className="space-y-4 sm:space-y-5">
          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">手机号</label>
            <div className="relative">
              <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="请输入手机号" className="input-field pl-11" />
            </div>
          </div>
          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">密码</label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="请输入密码" className="input-field pl-11" />
            </div>
          </div>
          {/* 记住密码 */}
          <label className="flex items-center gap-2 cursor-pointer select-none">
            <input
              type="checkbox"
              checked={remember}
              onChange={(e) => setRemember(e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
            />
            <span className="text-xs sm:text-sm text-gray-500">记住密码</span>
          </label>
          <button type="submit" disabled={loading} className="btn-primary w-full disabled:opacity-50 group">
            {loading ? "登录中..." : <><span>登录</span><ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform" /></>}
          </button>
        </form>
        <p className="text-center text-xs sm:text-sm text-gray-400 mt-6 sm:mt-8">
          还没有账号？<Link href="/register" className="text-blue-600 hover:text-blue-700 font-medium ml-1">免费注册</Link>
        </p>
      </div>
    </div>
  );
}
