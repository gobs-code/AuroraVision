"use client";

import { useEffect } from "react";
import { handleMiniProgramToken, isMiniProgram } from "@/lib/miniprogram";

/**
 * 小程序 web-view 桥接组件
 *
 * 放在 RootLayout 中，页面加载时：
 * 1. 检测 URL 中的 _mp_token 参数 → 自动写入 localStorage
 * 2. 在小程序环境中注入微信 JSSDK
 * 3. 隐藏 web 端不需要的 UI（如 Header）
 */
export function MiniProgramBridge() {
  useEffect(() => {
    // 处理小程序传递的 token
    const token = handleMiniProgramToken();
    if (token) {
      console.log("[MP Bridge] Token received from miniprogram");
      // 如果在登录页，自动跳转到生成页
      if (window.location.pathname === "/login") {
        window.location.href = "/generate";
      }
    }

    // 在小程序环境中添加标识 class
    if (isMiniProgram()) {
      document.documentElement.classList.add("in-miniprogram");
    }
  }, []);

  return null; // 纯逻辑组件，无 UI 渲染
}
