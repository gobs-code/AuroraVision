import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Header } from "@/components/Header";
import { MiniProgramBridge } from "@/components/MiniProgramBridge";
import { ActiveTaskGuard } from "@/components/ActiveTaskGuard";
import { Toaster } from "react-hot-toast";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 1,
  userScalable: false,
  viewportFit: "cover",
};

export const metadata: Metadata = {
  title: "AuroraVision - AI 商品视频生成平台",
  description: "上传商品图片，AI 一键生成商品短视频、电商主图、详情页",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>
        <MiniProgramBridge />
        <ActiveTaskGuard />
        <Header />
        <main className="min-h-[calc(100vh-64px)]">{children}</main>
        <Toaster position="top-center" toastOptions={{
          style: { borderRadius: "12px", padding: "12px 20px", fontSize: "14px" },
        }} />
      </body>
    </html>
  );
}
