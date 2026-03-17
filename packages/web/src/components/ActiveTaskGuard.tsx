"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api } from "@/lib/client";
import toast from "react-hot-toast";

/**
 * 全局活跃任务守卫：
 * 当用户回到网站的任何页面（非结果页）时，
 * 如果有正在进行的任务，自动跳转到结果页。
 */
export function ActiveTaskGuard() {
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    // 如果已经在结果页，不用跳
    if (pathname.startsWith("/result/")) return;

    const pending = localStorage.getItem("active_task_id");
    if (!pending) return;

    // 检查任务是否仍在进行
    api.getTask(pending).then((t: any) => {
      if (t.status === "processing" || t.status === "pending") {
        toast("检测到正在进行的任务，正在跳转...", { icon: "⏳", id: "active-task" });
        router.push(`/result/${pending}`);
      } else if (t.status === "success" || t.status === "completed" || t.status === "done") {
        // 任务完成了但用户可能没看到结果，也跳转
        toast("上次生成已完成，查看结果", { icon: "✅", id: "active-task" });
        router.push(`/result/${pending}`);
        localStorage.removeItem("active_task_id");
      } else {
        // 失败或其他状态，清理
        localStorage.removeItem("active_task_id");
      }
    }).catch(() => {
      // API 失败，保留 active_task_id 下次再试
    });
  }, [pathname]);

  return null;
}
