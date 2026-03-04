"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sparkles, Phone, Lock, User, Gift, ArrowRight, CheckCircle, MessageSquare } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";

const PERKS = [
  "注册即送 50000 积分",
  "AI 一键生成商品主图",
  "5 种专业风格可选",
  "支持淘宝 / 拼多多 / 自定义",
];

export default function RegisterPage() {
  const [mode, setMode] = useState<"password" | "sms">("password");
  const [phone, setPhone] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [nickname, setNickname] = useState("");
  const [loading, setLoading] = useState(false);
  const [countdown, setCountdown] = useState(0);
  const setAuth = useAuthStore((s) => s.setAuth);
  const router = useRouter();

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

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone) { toast.error("请输入手机号"); return; }

    if (mode === "password") {
      // Password registration
      if (!password) { toast.error("请设置密码"); return; }
      if (password.length < 6) { toast.error("密码至少6位"); return; }
      setLoading(true);
      try {
        const data = await api.register({ phone, password, nickname: nickname || "" });
        setAuth(data.user, data.access_token);
        toast.success("注册成功！");
        router.push("/generate");
      } catch (err: any) {
        toast.error(err.response?.data?.detail || "注册失败");
      } finally { setLoading(false); }
    } else {
      // SMS registration
      if (!code) { toast.error("请输入验证码"); return; }
      setLoading(true);
      try {
        const data = await api.smsLogin({ phone, code });
        setAuth(data.user, data.access_token);
        toast.success("注册成功！");
        router.push("/generate");
      } catch (err: any) {
        toast.error(err.response?.data?.detail || "注册失败");
      } finally { setLoading(false); }
    }
  };

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-8 sm:py-12 relative overflow-hidden">
      {/* Background */}
      <div className="absolute inset-0 bg-gradient-to-br from-purple-50 via-white to-blue-50" />
      <div className="absolute top-10 right-10 w-72 h-72 bg-purple-300/15 rounded-full blur-3xl animate-float" />
      <div className="absolute bottom-10 left-10 w-64 h-64 bg-blue-300/15 rounded-full blur-3xl" />

      <div className="relative flex flex-col lg:flex-row-reverse items-center gap-8 lg:gap-16 max-w-5xl w-full">
        {/* Right side - perks (hidden on mobile) */}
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
            加入我们，<br />开启 AI 创作之旅
          </h2>
          <p className="text-gray-500 mb-8 leading-relaxed">
            免费注册即可体验 AI 驱动的电商视觉创作平台
          </p>

          {/* Gift card */}
          <div className="bg-gradient-to-br from-amber-50 to-orange-50 rounded-2xl p-6 border border-amber-100/50 mb-6">
            <div className="flex items-center gap-2 text-amber-600 font-semibold mb-4">
              <Gift className="w-5 h-5" />
              新用户专属福利
            </div>
            <div className="space-y-3">
              {PERKS.map((perk) => (
                <div key={perk} className="flex items-center gap-2.5">
                  <CheckCircle className="w-4 h-4 text-emerald-500 flex-shrink-0" />
                  <span className="text-sm text-gray-700">{perk}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Left side - register form */}
        <div className="w-full max-w-md">
          <div className="bg-white/80 backdrop-blur-xl rounded-3xl border border-white/50 shadow-xl shadow-gray-200/50 p-6 sm:p-8 md:p-10">
            <div className="text-center mb-6 sm:mb-8">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-purple-600 to-blue-500 flex items-center justify-center mx-auto mb-5 shadow-lg shadow-purple-500/25 lg:hidden">
                <Sparkles className="w-7 h-7 text-white" />
              </div>
              <h1 className="text-xl sm:text-2xl font-bold text-gray-800">创建账号</h1>
              <div className="flex items-center justify-center gap-1.5 mt-2 text-xs sm:text-sm text-amber-600 font-medium bg-amber-50 rounded-full px-4 py-1.5 w-fit mx-auto">
                <Gift className="w-4 h-4" />注册即送 50000 积分
              </div>
            </div>

            {/* Register mode tabs */}
            <div className="flex bg-gray-100 rounded-xl p-1 mb-6">
              <button
                onClick={() => setMode("password")}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === "password" ? "bg-white text-gray-800 shadow-sm" : "text-gray-500"
                }`}
              >
                <Lock className="w-4 h-4" />账号密码注册
              </button>
              <button
                onClick={() => setMode("sms")}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === "sms" ? "bg-white text-gray-800 shadow-sm" : "text-gray-500"
                }`}
              >
                <MessageSquare className="w-4 h-4" />短信注册
              </button>
            </div>

            <form onSubmit={handleRegister} className="space-y-4 sm:space-y-5">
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
                <div>
                  <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">设置密码</label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                    <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="至少6位密码"
                      className="input-field pl-11" />
                  </div>
                  {password && (
                    <div className="mt-2 flex gap-1">
                      {[1,2,3,4].map((i) => (
                        <div key={i} className={`h-1 flex-1 rounded-full transition-colors ${
                          password.length >= i * 3 ? (password.length >= 10 ? 'bg-emerald-400' : password.length >= 6 ? 'bg-amber-400' : 'bg-red-400') : 'bg-gray-200'
                        }`} />
                      ))}
                    </div>
                  )}
                </div>
              )}

              <div>
                <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">昵称（可选）</label>
                <div className="relative">
                  <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input type="text" value={nickname} onChange={(e) => setNickname(e.target.value)} placeholder="给自己起个名字"
                    className="input-field pl-11" />
                </div>
              </div>

              <button type="submit" disabled={loading}
                className="btn-primary w-full disabled:opacity-50 group text-base py-3.5">
                {loading ? (
                  <span className="flex items-center gap-2">
                    <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    注册中...
                  </span>
                ) : (
                  <>注册<ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform" /></>
                )}
              </button>
            </form>

            {mode === "sms" && (
              <p className="text-center text-[11px] text-gray-400 mt-4">
                未注册手机号将自动创建账号
              </p>
            )}

            <p className="text-center text-xs sm:text-sm text-gray-400 mt-6 sm:mt-8">
              已有账号？<Link href="/login" className="text-blue-600 hover:text-blue-700 font-medium ml-1">去登录</Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
