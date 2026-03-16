"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Phone, Lock, User, Gift, ArrowRight, CheckCircle, MessageSquare, ImageIcon, FileText, Film } from "lucide-react";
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
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center px-4 py-8 sm:py-12 bg-[#f8f9fc]">
      <div className="flex flex-col lg:flex-row-reverse items-stretch gap-0 max-w-4xl w-full bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">

        {/* ── Right: Perks showcase ── */}
        <div className="hidden lg:flex flex-col justify-center flex-1 bg-gradient-to-br from-violet-50 via-purple-50 to-indigo-50 px-10 py-12">
          <h2 className="text-2xl font-bold text-gray-900 leading-tight mb-2">
            开启 AI 创作之旅
          </h2>
          <p className="text-sm text-gray-400 mb-10">
            免费注册，立即体验 AI 电商内容生成
          </p>

          {/* Gift card */}
          <div className="bg-white rounded-xl p-5 border border-gray-100 shadow-sm mb-8">
            <div className="flex items-center gap-2 text-amber-600 font-semibold text-sm mb-4">
              <Gift className="w-4 h-4" />
              新用户专属福利
            </div>
            <div className="space-y-3">
              {PERKS.map((perk) => (
                <div key={perk} className="flex items-center gap-2.5">
                  <CheckCircle className="w-4 h-4 text-emerald-500 flex-shrink-0" />
                  <span className="text-sm text-gray-600">{perk}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="pt-6 border-t border-gray-200/60">
            <div className="flex items-center gap-6">
              {[
                { value: "~30s", label: "生成" },
                { value: "6+", label: "方案" },
                { value: "98%", label: "降本" },
              ].map((s, i) => (
                <div key={s.label} className="flex items-center gap-2">
                  {i > 0 && <div className="w-px h-4 bg-gray-200 mr-4" />}
                  <span className="text-lg font-bold text-gray-800">{s.value}</span>
                  <span className="text-[11px] text-gray-400">{s.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* ── Left: Register form ── */}
        <div className="w-full lg:w-[420px] flex-shrink-0 px-6 sm:px-10 py-10 sm:py-12">
          <div className="mb-6">
            <h1 className="text-xl font-bold text-gray-900">创建账号</h1>
            <div className="flex items-center gap-1.5 mt-2 text-xs text-amber-600 font-medium bg-amber-50 rounded-lg px-3 py-1.5 w-fit">
              <Gift className="w-3.5 h-3.5" />注册即送 50000 积分
            </div>
          </div>

          {/* Mode tabs */}
          <div className="flex bg-gray-50 rounded-xl p-1 mb-6">
            <button
              onClick={() => setMode("password")}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                mode === "password" ? "bg-white text-gray-900 shadow-sm" : "text-gray-400"
              }`}
            >
              <Lock className="w-4 h-4" />账号密码
            </button>
            <button
              onClick={() => setMode("sms")}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                mode === "sms" ? "bg-white text-gray-900 shadow-sm" : "text-gray-400"
              }`}
            >
              <MessageSquare className="w-4 h-4" />短信注册
            </button>
          </div>

          <form onSubmit={handleRegister} className="space-y-5">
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
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1.5">设置密码</label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-300" />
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
              <label className="block text-xs font-medium text-gray-500 mb-1.5">昵称（可选）</label>
              <div className="relative">
                <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4.5 h-4.5 text-gray-300" />
                <input type="text" value={nickname} onChange={(e) => setNickname(e.target.value)} placeholder="给自己起个名字"
                  className="input-field pl-11" />
              </div>
            </div>

            <button type="submit" disabled={loading}
              className="w-full h-12 bg-violet-600 hover:bg-violet-700 text-white rounded-xl font-semibold text-sm transition-all disabled:opacity-50 flex items-center justify-center gap-2 active:scale-[0.98] shadow-lg shadow-violet-600/20">
              {loading ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  注册中...
                </>
              ) : (
                <>注册<ArrowRight className="w-4 h-4" /></>
              )}
            </button>
          </form>

          {mode === "sms" && (
            <p className="text-center text-[11px] text-gray-300 mt-4">
              未注册手机号将自动创建账号
            </p>
          )}

          <p className="text-center text-xs text-gray-400 mt-8">
            已有账号？<Link href="/login" className="text-gray-900 font-semibold ml-1 hover:underline">去登录</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
