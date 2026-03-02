"use client";

import Link from "next/link";
import { Sparkles, Image, FileText, Video, Wand2, Layers, Shield, Zap, ArrowRight, Star } from "lucide-react";

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-aurora-gradient-soft" />
        <div className="absolute top-20 left-10 w-72 h-72 bg-purple-300/20 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-10 right-10 w-96 h-96 bg-cyan-300/20 rounded-full blur-3xl animate-float" style={{ animationDelay: "3s" }} />
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-24 sm:py-32 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass text-sm text-purple-700 font-medium mb-8 shadow-sm">
            <Sparkles className="w-4 h-4" />
            AI 驱动的电商视觉内容生成平台
          </div>
          <h1 className="text-4xl sm:text-5xl md:text-7xl font-bold mb-6 tracking-tight">
            <span className="bg-clip-text text-transparent bg-aurora-gradient">一键生成</span>
            <br />
            <span className="text-gray-900">电商主图、详情页、短视频</span>
          </h1>
          <p className="text-lg sm:text-xl text-gray-500 mb-12 max-w-2xl mx-auto leading-relaxed">
            上传商品图片，输入卖点描述，AI 自动生成 5 套不同风格的电商素材。支持在线编辑和一键下载。
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link href="/generate" className="btn-primary text-lg px-10 py-4 group">
              <Wand2 className="w-5 h-5 mr-2 group-hover:rotate-12 transition-transform" />
              免费开始
              <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
            </Link>
            <Link href="/templates" className="btn-secondary text-lg px-10 py-4">
              浏览模板
            </Link>
          </div>
          <div className="mt-12 flex items-center justify-center gap-6 text-sm text-gray-400">
            <span className="flex items-center gap-1"><Star className="w-4 h-4 text-amber-400 fill-amber-400" /> 注册送50积分</span>
            <span>|</span>
            <span>无需GPU</span>
            <span>|</span>
            <span>Docker一键部署</span>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 sm:py-32 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center mb-20">
            <span className="text-sm font-semibold text-purple-600 tracking-wider uppercase">核心能力</span>
            <h2 className="text-3xl sm:text-4xl font-bold mt-3 mb-4">三大 AI 生成引擎</h2>
            <p className="text-gray-500 max-w-xl mx-auto">从商品图片到完整电商素材，全流程 AI 自动化，分钟级交付</p>
          </div>
          <div className="grid md:grid-cols-3 gap-6 sm:gap-8">
            {[
              { icon: Image, title: "电商主图生成", desc: "5 套不同风格方案 — 简约白底、场景化、促销风、轻奢感、情感化。支持淘宝、拼多多等平台尺寸。", color: "purple", gradient: "from-purple-500 to-violet-600" },
              { icon: FileText, title: "详情页智能编排", desc: "AI 自动规划结构 — 首屏大图 + 卖点模块 + 参数规格 + 使用场景，一键生成完整详情页。", color: "blue", gradient: "from-blue-500 to-cyan-600" },
              { icon: Video, title: "商品短视频", desc: "基于已生成素材自动合成 15-30 秒商品展示短视频，包含动效、AI 配音和字幕。", color: "cyan", gradient: "from-cyan-500 to-teal-600" },
            ].map((f, i) => (
              <div key={i} className="group relative card-static p-8 sm:p-10 overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-bl from-gray-50 to-transparent rounded-bl-full" />
                <div className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${f.gradient} text-white flex items-center justify-center mb-6 shadow-lg shadow-${f.color}-500/20 group-hover:scale-110 transition-transform duration-300`}>
                  <f.icon className="w-7 h-7" />
                </div>
                <h3 className="text-xl font-bold mb-3">{f.title}</h3>
                <p className="text-gray-500 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Steps */}
      <section className="py-24 sm:py-32 bg-gray-50/50">
        <div className="max-w-5xl mx-auto px-4 sm:px-6">
          <div className="text-center mb-20">
            <span className="text-sm font-semibold text-blue-600 tracking-wider uppercase">使用流程</span>
            <h2 className="text-3xl sm:text-4xl font-bold mt-3">三步搞定电商素材</h2>
          </div>
          <div className="grid md:grid-cols-3 gap-8 sm:gap-12">
            {[
              { step: 1, title: "上传商品图片", desc: "支持 1-5 张图片：实拍图、白底图、竞品参考图均可" },
              { step: 2, title: "描述卖点", desc: "简单输入商品核心卖点，如材质、功能、使用场景" },
              { step: 3, title: "AI 一键生成", desc: "自动生成 5 套主图 + 详情页 + 短视频，实时预览进度" },
            ].map((s) => (
              <div key={s.step} className="text-center group">
                <div className="w-20 h-20 rounded-3xl bg-aurora-gradient text-white text-3xl font-bold flex items-center justify-center mx-auto mb-6 shadow-xl shadow-purple-500/20 group-hover:scale-110 transition-transform duration-300">
                  {s.step}
                </div>
                <h3 className="text-xl font-bold mb-2">{s.title}</h3>
                <p className="text-gray-500">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 sm:py-32">
        <div className="max-w-4xl mx-auto px-4 sm:px-6">
          <div className="relative card-static p-12 sm:p-16 text-center overflow-hidden">
            <div className="absolute inset-0 bg-aurora-gradient-soft" />
            <div className="absolute top-0 right-0 w-64 h-64 bg-purple-200/30 rounded-full blur-3xl" />
            <div className="relative">
              <h2 className="text-3xl sm:text-4xl font-bold mb-4">立即体验 AI 生成</h2>
              <p className="text-gray-600 mb-10 text-lg">注册即送 50 积分，每次生成仅需 5 积分</p>
              <Link href="/register" className="btn-primary text-lg px-10 py-4">
                免费注册开始使用
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-100 py-8 sm:py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-aurora-gradient flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-bold bg-clip-text text-transparent bg-aurora-gradient">AuroraVision</span>
          </div>
          <p className="text-sm text-gray-400">&copy; 2024 AuroraVision. AI 电商视觉内容生成平台</p>
        </div>
      </footer>
    </div>
  );
}
