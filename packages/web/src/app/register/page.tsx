"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Sparkles, Phone, Lock, User, Gift } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import toast from "react-hot-toast";

export default function RegisterPage() {
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [nickname, setNickname] = useState("");
  const [loading, setLoading] = useState(false);
  const setAuth = useAuthStore((s) => s.setAuth);
  const router = useRouter();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!phone || !password) { toast.error("请填写手机号和密码"); return; }
    if (password.length < 6) { toast.error("密码至少6位"); return; }
    setLoading(true);
    try {
      const data = await api.register({ phone, password, nickname: nickname || undefined });
      setAuth(data.user, data.access_token);
      toast.success("注册成功，已赠送 50 积分！");
      router.push("/generate");
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "注册失败");
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center bg-aurora-gradient-soft px-4 py-8 sm:py-12">
      <div className="absolute top-20 right-10 w-72 h-72 bg-purple-300/10 rounded-full blur-3xl" />
      <div className="relative card-static w-full max-w-md p-6 sm:p-8 md:p-10">
        <div className="text-center mb-6 sm:mb-8">
          <div className="w-12 sm:w-14 h-12 sm:h-14 rounded-2xl bg-aurora-gradient flex items-center justify-center mx-auto mb-4 sm:mb-5 shadow-lg shadow-purple-500/20">
            <Sparkles className="w-6 sm:w-7 h-6 sm:h-7 text-white" />
          </div>
          <h1 className="text-xl sm:text-2xl font-bold">创建账号</h1>
          <div className="flex items-center justify-center gap-1.5 mt-2 text-xs sm:text-sm text-amber-600 font-medium">
            <Gift className="w-4 h-4" />注册即送 50 积分
          </div>
        </div>
        <form onSubmit={handleRegister} className="space-y-4 sm:space-y-5">
          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">手机号</label>
            <div className="relative">
              <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="请输入手机号" className="input-field pl-11" />
            </div>
          </div>
          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">昵称（可选）</label>
            <div className="relative">
              <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input type="text" value={nickname} onChange={(e) => setNickname(e.target.value)} placeholder="给自己起个名字" className="input-field pl-11" />
            </div>
          </div>
          <div>
            <label className="block text-xs sm:text-sm font-medium text-gray-700 mb-1.5">密码</label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="至少6位密码" className="input-field pl-11" />
            </div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full disabled:opacity-50">
            {loading ? "注册中..." : "注册"}
          </button>
        </form>
        <p className="text-center text-xs sm:text-sm text-gray-400 mt-6 sm:mt-8">
          已有账号？<Link href="/login" className="text-blue-600 hover:text-blue-700 font-medium ml-1">去登录</Link>
        </p>
      </div>
    </div>
  );
}
