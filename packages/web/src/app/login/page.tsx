"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Phone, Lock, ArrowRight, MessageSquare, ImageIcon, FileText, Film, Sparkles } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";

const REMEMBER_KEY = "av_remember";

const CAPABILITIES = [
  { icon: ImageIcon, label: "商品主图", desc: "6 套方案 · 30 秒出图", color: "text-blue-500", bg: "bg-blue-50" },
  { icon: FileText, label: "商品详情页", desc: "自动排版 · 多种模块", color: "text-emerald-500", bg: "bg-emerald-50" },
  { icon: Film, label: "短视频", desc: "口播 · 展示 · 爆款复刻", color: "text-violet-500", bg: "bg-violet-50" },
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
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-8 sm:py-12 bg-[#f8f9fc]">
      <div className="flex flex-col lg:flex-row items-stretch gap-0 max-w-4xl w-full bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">

        {/* ── Left: Capability showcase ── */}
        <div className="hidden lg:flex flex-col justify-between flex-1 relative overflow-hidden px-10 py-12 bg-[#fafbfe]">
          {/* Decorative background shapes */}
          <div className="absolute inset-0 overflow-hidden pointer-events-none">
            <div className="absolute -top-20 -left-20 w-64 h-64 rounded-full bg-violet-100/60 blur-3xl" />
            <div className="absolute top-1/2 -right-16 w-48 h-48 rounded-full bg-blue-100/50 blur-3xl" />
            <div className="absolute -bottom-10 left-1/3 w-40 h-40 rounded-full bg-purple-100/40 blur-3xl" />
            {/* Subtle grid pattern */}
            <div className="absolute inset-0 opacity-[0.03]" style={{
              backgroundImage: "radial-gradient(circle at 1px 1px, #6d28d9 1px, transparent 0)",
              backgroundSize: "24px 24px",
            }} />
          </div>

          <div className="relative z-10">
            <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-violet-100/80 text-violet-600 text-xs font-medium mb-5">
              <Sparkles className="w-3 h-3" />
              AI 驱动
            </div>
            <h2 className="text-2xl font-bold text-gray-900 leading-tight mb-2">
              AI 电商内容工厂
            </h2>
            <p className="text-sm text-gray-400 mb-10 leading-relaxed">
              上传商品图，AI 一键生成主图、详情页、短视频
            </p>

            <div className="space-y-3.5">
              {CAPABILITIES.map(({ icon: Icon, label, desc, color, bg }) => (
                <div key={label} className="flex items-center gap-4 bg-white/80 backdrop-blur-sm rounded-2xl px-4 py-3.5 border border-gray-100/80 shadow-sm hover:shadow-md transition-shadow">
                  <div className={`w-10 h-10 rounded-xl ${bg} flex items-center justify-center flex-shrink-0`}>
                    <Icon className={`w-[18px] h-[18px] ${color}`} />
                  </div>
                  <div>
                    <p className="font-semibold text-[13px] text-gray-800">{label}</p>
                    <p className="text-[11px] text-gray-400 mt-0.5">{desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="relative z-10 mt-10 pt-6 border-t border-gray-200/50">
            <div className="flex items-center justify-between">
              {[
                { value: "~30s", label: "生成速度" },
                { value: "6+", label: "方案数量" },
                { value: "98%", label: "成本降低" },
              ].map((s, i) => (
                <div key={s.label} className="text-center">
                  <p className="text-xl font-bold bg-gradient-to-r from-violet-600 to-purple-600 bg-clip-text text-transparent">{s.value}</p>
                  <p className="text-[10px] text-gray-400 mt-0.5 tracking-wide">{s.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ── Right: Login form ── */}
        <div className="w-full lg:w-[420px] flex-shrink-0 px-6 sm:px-10 py-10 sm:py-12">
          <div className="mb-8">
            <h1 className="text-xl font-bold text-gray-900">登录</h1>
            <p className="text-sm text-gray-400 mt-1">登录 AuroraVision 账号开始创作</p>
          </div>

          {/* Mode tabs */}
          <div className="flex bg-gray-50 rounded-xl p-1 mb-6">
            <button
              onClick={() => setMode("sms")}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                mode === "sms" ? "bg-white text-gray-900 shadow-sm" : "text-gray-400"
              }`}
            >
              <MessageSquare className="w-4 h-4" />短信登录
            </button>
            <button
              onClick={() => setMode("password")}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                mode === "password" ? "bg-white text-gray-900 shadow-sm" : "text-gray-400"
              }`}
            >
              <Lock className="w-4 h-4" />密码登录
            </button>
          </div>

          <form onSubmit={handleLogin} className="space-y-5">
            <div>
              <label className="block text-xs font-medium text-gray-500 mb-1.5">手机号</label>
              <div className="relative">
                <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-300" />
                <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="请输入手机号"
                  className="input-field pl-11" maxLength={11} />
              </div>
            </div>

            {mode === "sms" ? (
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1.5">验证码</label>
                <div className="flex gap-3">
                  <div className="relative flex-1">
                    <MessageSquare className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-300" />
                    <input type="text" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))} placeholder="6位验证码"
                      className="input-field pl-11" maxLength={6} inputMode="numeric" />
                  </div>
                  <button
                    type="button"
                    onClick={handleSendCode}
                    disabled={countdown > 0}
                    className={`flex-shrink-0 px-4 py-2.5 rounded-xl text-sm font-medium transition-all whitespace-nowrap ${
                      countdown > 0
                        ? "bg-gray-50 text-gray-300 cursor-not-allowed"
                        : "bg-violet-600 text-white hover:bg-violet-700 active:scale-[0.97]"
                    }`}
                  >
                    {countdown > 0 ? `${countdown}s` : "获取验证码"}
                  </button>
                </div>
              </div>
            ) : (
              <>
                <div>
                  <label className="block text-xs font-medium text-gray-500 mb-1.5">密码</label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-300" />
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="请输入密码"
                      className="input-field pl-11" />
                  </div>
                </div>
                <label className="flex items-center gap-2 cursor-pointer select-none">
                  <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)}
                    className="w-4 h-4 rounded border-gray-300 text-violet-600 focus:ring-violet-500 cursor-pointer" />
                  <span className="text-xs text-gray-400">记住密码</span>
                </label>
              </>
            )}

            <button type="submit" disabled={loading}
              className="w-full h-12 bg-violet-600 hover:bg-violet-700 text-white rounded-xl font-semibold text-sm transition-all disabled:opacity-50 flex items-center justify-center gap-2 active:scale-[0.98] shadow-lg shadow-violet-600/20">
              {loading ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  登录中...
                </>
              ) : (
                <>登录<ArrowRight className="w-4 h-4" /></>
              )}
            </button>
          </form>

          {mode === "sms" && (
            <p className="text-center text-[11px] text-gray-300 mt-4">
              未注册手机号将自动创建账号
            </p>
          )}

          <p className="text-center text-xs text-gray-400 mt-8">
            还没有账号？<Link href="/register" className="text-gray-900 font-semibold ml-1 hover:underline">免费注册</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
