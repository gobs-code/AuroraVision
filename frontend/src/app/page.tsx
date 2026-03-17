"use client";

import Link from "next/link";
import { Sparkles, Image, FileText, Video, Wand2, Zap, Shield } from "lucide-react";

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-aurora-gradient-soft" />
        <div className="relative max-w-7xl mx-auto px-4 py-24 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/80 text-sm text-purple-700 font-medium mb-8 shadow-sm">
            <Sparkles className="w-4 h-4" />
            AI 驱动的电商视觉内容生成
          </div>
          <h1 className="text-5xl md:text-6xl font-bold mb-6">
            <span className="bg-clip-text text-transparent bg-aurora-gradient">
              AI 商品视频
            </span>
            <br />
            一键生成，高效转化
          </h1>
          <p className="text-xl text-gray-600 mb-10 max-w-2xl mx-auto">
            上传商品图片，输入卖点描述，AI 自动生成商品短视频、电商主图和详情页。
            支持在线编辑和一键下载。
          </p>
          <div className="flex items-center justify-center gap-4">
            <Link href="/generate" className="btn-primary text-lg px-8 py-4">
              <Wand2 className="w-5 h-5 mr-2" />
              立即生成视频
            </Link>
            <Link href="/templates" className="btn-secondary text-lg px-8 py-4">
              浏览模板
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 bg-white">
        <div className="max-w-7xl mx-auto px-4">
          <h2 className="text-3xl font-bold text-center mb-4">三大核心能力</h2>
          <p className="text-gray-500 text-center mb-16">
            从商品图片到电商素材，全流程 AI 自动化
          </p>
          <div className="grid md:grid-cols-3 gap-8">
            <FeatureCard
              icon={<Video className="w-8 h-8" />}
              title="AI 商品短视频"
              description="上传商品图片即可自动生成 15-30 秒高转化短视频，包含动效、配音、字幕，一键发布到各大平台。"
              color="purple"
              highlight
            />
            <FeatureCard
              icon={<Image className="w-8 h-8" />}
              title="电商主图生成"
              description="5 套不同风格方案：简约白底、场景化、促销风、轻奢感、情感化。支持淘宝、拼多多等多平台尺寸。"
              color="blue"
            />
            <FeatureCard
              icon={<FileText className="w-8 h-8" />}
              title="详情页智能编排"
              description="AI 自动规划详情页结构，首屏大图 + 卖点模块 + 参数规格 + 使用场景，一键生成完整详情页。"
              color="cyan"
            />
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="py-24 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4">
          <h2 className="text-3xl font-bold text-center mb-16">三步搞定</h2>
          <div className="grid md:grid-cols-3 gap-12">
            <StepCard step={1} title="上传商品图片" desc="支持 1-5 张商品图片，实拍图、白底图、竞品参考图均可" />
            <StepCard step={2} title="输入卖点描述" desc="简单描述商品卖点，如材质、容量、功能特性等" />
            <StepCard step={3} title="一键生成" desc="AI 自动生成商品短视频 + 5 套主图方案 + 详情页" />
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24">
        <div className="max-w-4xl mx-auto px-4 text-center">
          <div className="card p-12 bg-aurora-gradient-soft">
            <h2 className="text-3xl font-bold mb-4">立即体验 AI 生成</h2>
            <p className="text-gray-600 mb-8">注册即送 50 积分，每次生成仅需 5 积分</p>
            <Link href="/register" className="btn-primary text-lg px-8 py-4">
              免费注册开始使用
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-100 py-8">
        <div className="max-w-7xl mx-auto px-4 text-center text-sm text-gray-400">
          AuroraVision &copy; 2024 - AI 电商视觉内容生成平台
        </div>
      </footer>
    </div>
  );
}

function FeatureCard({ icon, title, description, color, highlight }: {
  icon: React.ReactNode;
  title: string;
  description: string;
  color: string;
  highlight?: boolean;
}) {
  const colorMap: Record<string, string> = {
    purple: "from-purple-500 to-purple-600 shadow-purple-500/20",
    blue: "from-blue-500 to-blue-600 shadow-blue-500/20",
    cyan: "from-cyan-500 to-cyan-600 shadow-cyan-500/20",
  };
  return (
    <div className={`card p-8 hover:shadow-md transition-shadow ${highlight ? "ring-2 ring-purple-400 shadow-lg scale-105" : ""}`}>
      <div className={`w-16 h-16 rounded-2xl bg-gradient-to-br ${colorMap[color]} text-white flex items-center justify-center mb-6 shadow-lg`}>
        {icon}
      </div>
      <h3 className="text-xl font-bold mb-3">{title}</h3>
      <p className="text-gray-500 leading-relaxed">{description}</p>
    </div>
  );
}

function StepCard({ step, title, desc }: { step: number; title: string; desc: string }) {
  return (
    <div className="text-center">
      <div className="w-16 h-16 rounded-full bg-aurora-gradient text-white text-2xl font-bold flex items-center justify-center mx-auto mb-6">
        {step}
      </div>
      <h3 className="text-xl font-bold mb-2">{title}</h3>
      <p className="text-gray-500">{desc}</p>
    </div>
  );
}
