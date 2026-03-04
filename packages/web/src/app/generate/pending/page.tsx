"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Sparkles } from "lucide-react";
import { api } from "@/lib/client";
import { useAuthStore } from "@/lib/store";
import { GENERATE_COST } from "@auroravision/shared/utils";
import toast from "react-hot-toast";

export default function PendingPage() {
  const router = useRouter();
  const { user, updateCredits } = useAuthStore();
  const started = useRef(false);
  const [status, setStatus] = useState("正在创建任务...");

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    const raw = sessionStorage.getItem("generate_params");
    if (!raw) {
      toast.error("参数丢失，请重新操作");
      router.replace("/generate");
      return;
    }

    sessionStorage.removeItem("generate_params");
    const params = JSON.parse(raw);

    api.createTask(params)
      .then((data) => {
        if (user) updateCredits(user.credits - GENERATE_COST);
        router.replace(`/result/${data.task_id}`);
      })
      .catch((err) => {
        setStatus("创建失败");
        toast.error(err.response?.data?.detail || "创建任务失败，请重试");
        setTimeout(() => router.replace("/generate"), 2000);
      });
  }, []);

  return (
    <div className="min-h-[calc(100vh-64px)] flex items-center justify-center bg-[#f0f2f5]">
      <div className="text-center space-y-4">
        <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 flex items-center justify-center shadow-xl shadow-indigo-500/30">
          <Sparkles className="w-7 h-7 text-white animate-pulse" />
        </div>
        <div className="space-y-2">
          <div className="flex items-center justify-center gap-2 text-gray-600">
            <Loader2 className="w-4 h-4 animate-spin text-indigo-500" />
            <span className="text-sm font-medium">{status}</span>
          </div>
          <p className="text-xs text-gray-400">正在为您准备 AI 生成任务</p>
        </div>
      </div>
    </div>
  );
}
