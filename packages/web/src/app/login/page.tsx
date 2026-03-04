"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sparkles, Phone, Lock, ArrowRight, Zap, Shield, Star, MessageSquare } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";

const REMEMBER_KEY = "av_remember";

const FEATURES = [
  { icon: Zap, label: "AI 一键生成", desc: "商品主图秒级生成" },
  { icon: Shield, label: "专业品质", desc: "电商级视觉效果" },
  { icon: Star, label: "多元风格", desc: "5 种风格任你选" },
];

export default function LoginPage() {
  const [mode, setMode] = useState<"sms" | "password">("sms");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [remember, setRemember] = useState(false);
  const [loading, setLoading] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const setAuth = useAuthStore((s) => s.setAuth);
  const router = useRouter();

  useEffect(() => {
    try {
      const saved = localStorage.getItem(REMEMBER_KEY);
      if (saved) {
        const { phone: p, password: pw } = JSON.parse(saved);
        if (p) setPhone(p);
        if (pw) { setPassword(pw); setMode("password"); }
        setRemember(true);
      }
    } catch {}
  }, []);

  // Countdown timer
  useEffect(() => {
    if (countdown <= 0) return;
    const timer = setTimeout(() => setCountdown(countdown - 1), 1000);
    return () => clearTimeout(timer);
  }, [countdown]);

  const handleSendCode = useCallback(async () => {
    if (!phone) { toast.error("请输入手机号"); return; }
    if (!/^1[3-9]\d{9}$/.test(phone)) { toast.error("手机号格式不正确"); return; }
    if (countdown > 0) return;
    try {
      const res = await api.sendCode({ phone });
      toast.success(res.message);
      setCountdown(60);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "发送失败");
    }
  }, [phone, countdown]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone) { toast.error("请输入手机号"); return; }

    if (mode === "sms") {
      if (!code) { toast.error("请输入验证码"); return; }
      setLoading(true);
      try {
        const data = await api.smsLogin({ phone, code });
        setAuth(data.user, data.access_token);
        toast.success("登录成功");
        router.push("/generate");
      } catch (err: any) {
        toast.error(err.response?.data?.detail || "登录失败");
      } finally { setLoading(false); }
    } else {
      if (!password) { toast.error("请输入密码"); return; }
      setLoading(true);
      try {
        const data = await api.login({ phone, password });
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
    }
  };

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-8 sm:py-12 relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute inset-0 bg-gradient-to-br from-blue-50 via-white to-purple-50" />
      <div className="absolute top-20 -left-20 w-72 h-72 bg-purple-300/15 rounded-full blur-3xl animate-float" />
      <div className="absolute bottom-20 -right-20 w-96 h-96 bg-cyan-300/15 rounded-full blur-3xl" />
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-blue-100/10 rounded-full blur-3xl" />

      <div className="relative flex flex-col lg:flex-row items-center gap-8 lg:gap-16 max-w-5xl w-full">
        {/* Left side - branding (hidden on mobile) */}
        <div className="hidden lg:block flex-1">
          <div className="flex items-center gap-3 mb-6">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-purple-600 to-blue-500 flex items-center justify-center shadow-lg shadow-purple-500/25">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <span className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-500 bg-clip-text text-transparent">
              AuroraVision
            </span>
          </div>
          <h2 className="text-3xl font-bold text-gray-800 leading-tight mb-4">
            AI 驱动的<br />电商视觉创作平台
          </h2>
          <p className="text-gray-500 mb-8 leading-relaxed">
            上传商品图片，输入卖点，一键生成专业级商品主图、详情页和短视频脚本
          </p>
          <div className="space-y-4">
            {FEATURES.map(({ icon: Icon, label, desc }) => (
              <div key={label} className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-50 to-purple-50 flex items-center justify-center border border-blue-100/50">
                  <Icon className="w-5 h-5 text-blue-600" />
                </div>
                <div>
                  <p className="font-semibold text-sm text-gray-800">{label}</p>
                  <p className="text-xs text-gray-400">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right side - login form */}
        <div className="w-full max-w-md">
          <div className="bg-white/80 backdrop-blur-xl rounded-3xl border border-white/50 shadow-xl shadow-gray-200/50 p-6 sm:p-8 md:p-10">
            <div className="text-center mb-6 sm:mb-8">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-600 to-blue-500 flex items-center justify-center mx-auto mb-5 shadow-lg shadow-purple-500/25 lg:hidden">
                <Sparkles className="w-7 h-7 text-white" />
              </div>
              <h1 className="text-xl sm:text-2xl font-bold text-gray-800">欢迎使用</h1>
              <p className="text-gray-400 mt-1.5 text-xs sm:text-sm">登录或注册 AuroraVision 账号</p>
            </div>

            {/* Login mode tabs */}
            <div className="flex bg-gray-100 rounded-xl p-1 mb-6">
              <button
                onClick={() => setMode("sms")}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === "sms" ? "bg-white text-gray-800 shadow-sm" : "text-gray-500"
                }`}
              >
                <MessageSquare className="w-4 h-4" />短信登录
              </button>
              <button
                onClick={() => setMode("password")}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === "password" ? "bg-white text-gray-800 shadow-sm" : "text-gray-500"
                }`}
              >
                <Lock className="w-4 h-4" />密码登录
              </button>
            </div>

            <form onSubmit={handleLogin} className="space-y-4 sm:space-y-5">
              <div>
                <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">手机号</label>
                <div className="relative">
                  <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="请输入手机号"
                    className="input-field pl-11" maxLength={11} />
                </div>
              </div>

              {mode === "sms" ? (
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">验证码</label>
                  <div className="flex gap-3">
                    <div className="relative flex-1">
                      <MessageSquare className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                      <input type="text" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))} placeholder="6位验证码"
                        className="input-field pl-11" maxLength={6} inputMode="numeric" />
                    </div>
                    <button
                      type="button"
                      onClick={handleSendCode}
                      disabled={countdown > 0}
                      className={`flex-shrink-0 px-4 py-2.5 rounded-xl text-sm font-medium transition-all whitespace-nowrap ${
                        countdown > 0
                          ? "bg-gray-100 text-gray-400 cursor-not-allowed"
                          : "bg-blue-600 text-white hover:bg-blue-700 active:scale-[0.97]"
                      }`}
                    >
                      {countdown > 0 ? `${countdown}s` : "获取验证码"}
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div>
                    <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">密码</label>
                    <div className="relative">
                      <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                      <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="请输入密码"
                        className="input-field pl-11" />
                    </div>
                  </div>
                  <label className="flex items-center gap-2 cursor-pointer select-none">
                    <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)}
                      className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer" />
                    <span className="text-xs sm:text-sm text-gray-500">记住密码</span>
                  </label>
                </>
              )}

              <button type="submit" disabled={loading}
                className="btn-primary w-full disabled:opacity-50 group text-base py-3.5">
                {loading ? (
                  <span className="flex items-center gap-2">
                    <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    登录中...
                  </span>
                ) : (
                  <>登录<ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform" /></>
                )}
              </button>
            </form>

            {mode === "sms" && (
              <p className="text-center text-[11px] text-gray-400 mt-4">
                未注册手机号将自动创建账号
              </p>
            )}

            {mode === "password" && (
              <p className="text-center text-xs sm:text-sm text-gray-400 mt-6 sm:mt-8">
                还没有账号？<Link href="/register" className="text-blue-600 hover:text-blue-700 font-medium ml-1">免费注册</Link>
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
