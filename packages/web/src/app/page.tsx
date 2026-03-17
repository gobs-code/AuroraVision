"use client";

import Link from "next/link";
import { Sparkles, Image, FileText, Video, Wand2, Layers, Shield, Zap, ArrowRight, Star } from "lucide-react";

export default function HomePage() {
  return (
    <div className="min-h-screen">
      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-0 bg-aurora-gradient-soft" />
        <div className="absolute top-20 left-10 w-48 sm:w-72 h-48 sm:h-72 bg-gray-300/20 rounded-full blur-3xl animate-float" />
        <div className="absolute bottom-10 right-10 w-64 sm:w-96 h-64 sm:h-96 bg-cyan-300/20 rounded-full blur-3xl animate-float" style={{ animationDelay: "3s" }} />
        <div className="relative max-w-7xl mx-auto px-4 md:px-6 lg:px-8 py-16 sm:py-24 md:py-32 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full glass text-xs sm:text-sm text-gray-700 font-medium mb-6 sm:mb-8 shadow-sm">
            <Sparkles className="w-4 h-4" />
            AI 驱动的电商视觉内容生成平台
          </div>
          <h1 className="text-3xl sm:text-4xl md:text-5xl lg:text-7xl font-bold mb-4 sm:mb-6 tracking-tight">
            <span className="bg-clip-text text-transparent bg-aurora-gradient">一键生成</span>
            <br />
            <span className="text-gray-900">电商主图、详情页、短视频</span>
          </h1>
          <p className="text-base sm:text-lg md:text-xl text-gray-500 mb-8 sm:mb-12 max-w-2xl mx-auto leading-relaxed">
            上传商品图片，输入卖点描述，AI 自动生成 3 套不同风格的电商素材。支持在线编辑和一键下载。
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-4">
            <Link href="/generate" className="btn-primary text-base sm:text-lg px-6 sm:px-10 py-3 sm:py-4 group w-full sm:w-auto">
              <Wand2 className="w-5 h-5 mr-2 group-hover:rotate-12 transition-transform" />
              免费开始
              <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
            </Link>
            <Link href="/templates" className="btn-secondary text-base sm:text-lg px-6 sm:px-10 py-3 sm:py-4 w-full sm:w-auto">
              浏览模板
            </Link>
          </div>
          <div className="mt-8 sm:mt-12 flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-6 text-xs sm:text-sm text-gray-400">
            <span className="flex items-center gap-1"><Star className="w-4 h-4 text-amber-400 fill-amber-400" /> 注册送50000积分</span>
            <span className="hidden sm:inline">|</span>
            <span>秒级响应</span>
            <span className="hidden sm:inline">|</span>
            <span>简单易用</span>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-16 sm:py-24 md:py-32 bg-white">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="text-center mb-12 sm:mb-16 md:mb-20">
            <span className="text-xs sm:text-sm font-semibold text-gray-600 tracking-wider uppercase">核心能力</span>
            <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold mt-3 mb-3 sm:mb-4">三大 AI 生成引擎</h2>
            <p className="text-sm sm:text-base text-gray-500 max-w-xl mx-auto">从商品图片到完整电商素材，全流程 AI 自动化，分钟级交付</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6 md:gap-8">
            {[
              { icon: Image, title: "电商主图生成", desc: "5 套不同风格方案 — 简约白底、场景化、促销风、轻奢感、情感化。支持淘宝、拼多多等平台尺寸。", color: "gray", gradient: "from-gray-800 to-gray-900" },
              { icon: FileText, title: "详情页智能编排", desc: "AI 自动规划结构 — 首屏大图 + 卖点模块 + 参数规格 + 使用场景，一键生成完整详情页。", color: "blue", gradient: "from-blue-500 to-cyan-600" },
              { icon: Video, title: "商品短视频", desc: "基于已生成素材自动合成 15-30 秒商品展示短视频，包含动效、AI 配音和字幕。", color: "cyan", gradient: "from-cyan-500 to-teal-600" },
            ].map((f, i) => (
              <div key={i} className="group relative card-static p-6 sm:p-8 md:p-10 overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-bl from-gray-50 to-transparent rounded-bl-full" />
                <div className={`w-12 sm:w-14 h-12 sm:h-14 rounded-2xl bg-gradient-to-br ${f.gradient} text-white flex items-center justify-center mb-4 sm:mb-6 shadow-lg shadow-${f.color}-500/20 group-hover:scale-110 transition-transform duration-300`}>
                  <f.icon className="w-6 sm:w-7 h-6 sm:h-7" />
                </div>
                <h3 className="text-lg sm:text-xl font-bold mb-2 sm:mb-3">{f.title}</h3>
                <p className="text-sm sm:text-base text-gray-500 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Steps */}
      <section className="py-16 sm:py-24 md:py-32 bg-gray-50/50">
        <div className="max-w-5xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="text-center mb-12 sm:mb-16 md:mb-20">
            <span className="text-xs sm:text-sm font-semibold text-blue-600 tracking-wider uppercase">使用流程</span>
            <h2 className="text-2xl sm:text-3xl md:text-4xl font-bold mt-3">三步搞定电商素材</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 sm:gap-8 md:gap-12">
            {[
              { step: 1, title: "上传商品图片", desc: "支持 1-5 张图片：实拍图、白底图、竞品参考图均可" },
              { step: 2, title: "描述卖点", desc: "简单输入商品核心卖点，如材质、功能、使用场景" },
              { step: 3, title: "AI 一键生成", desc: "自动生成 3 套主图 + 详情页 + 短视频，实时预览进度" },
            ].map((s) => (
              <div key={s.step} className="text-center group">
                <div className="w-16 sm:w-20 h-16 sm:h-20 rounded-3xl bg-aurora-gradient text-white text-2xl sm:text-3xl font-bold flex items-center justify-center mx-auto mb-4 sm:mb-6 shadow-xl shadow-gray-900/20 group-hover:scale-110 transition-transform duration-300">
                  {s.step}
                </div>
                <h3 className="text-lg sm:text-xl font-bold mb-2">{s.title}</h3>
                <p className="text-sm sm:text-base text-gray-500">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-16 sm:py-24 md:py-32 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-white via-gray-50/40 to-gray-50/60" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-gradient-to-r from-gray-200/20 to-gray-200/20 rounded-full blur-3xl" />
        <div className="relative max-w-5xl mx-auto px-4 md:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-gray-100 text-gray-700 text-xs font-semibold mb-6 ring-1 ring-gray-200">
            <Zap className="w-3.5 h-3.5" /> 限时福利
          </div>
          <h2 className="text-3xl sm:text-4xl md:text-5xl font-bold mb-4 sm:mb-5 tracking-tight">
            <span className="text-gray-900">开启你的</span>
            <span className="bg-clip-text text-transparent bg-aurora-gradient"> AI 电商之旅</span>
          </h2>
          <p className="text-base sm:text-lg text-gray-500 mb-8 sm:mb-10 max-w-xl mx-auto leading-relaxed">
            新用户注册即送 <span className="font-bold text-gray-900">50,000</span> 积分，每次生成仅需 5 积分，足够生成 <span className="font-bold text-gray-900">10,000</span> 次
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link href="/register" className="btn-primary text-base sm:text-lg px-8 sm:px-12 py-3.5 sm:py-4 group w-full sm:w-auto">
              <Sparkles className="w-5 h-5 mr-2" />
              免费注册，立即体验
              <ArrowRight className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" />
            </Link>
          </div>
          <div className="mt-8 flex items-center justify-center gap-6 text-sm text-gray-400">
            <span className="flex items-center gap-1.5"><Shield className="w-4 h-4" /> 无需信用卡</span>
            <span className="flex items-center gap-1.5"><Star className="w-4 h-4 text-amber-400 fill-amber-400" /> 注册即可使用</span>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-400 py-10 sm:py-14">
        <div className="max-w-7xl mx-auto px-4 md:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-8">
            <div>
              <div className="flex items-center gap-2.5 mb-3">
                <div className="w-8 h-8 rounded-xl bg-aurora-gradient flex items-center justify-center">
                  <Sparkles className="w-4 h-4 text-white" />
                </div>
                <span className="text-lg font-bold text-white">AuroraVision</span>
              </div>
              <p className="text-sm text-gray-500 max-w-xs">AI 驱动的电商视觉内容生成平台，让每一件商品都拥有专业级视觉表现</p>
            </div>
            <div className="flex gap-6 sm:gap-10 text-sm">
              <div>
                <h4 className="text-white font-semibold mb-3">产品</h4>
                <div className="space-y-2">
                  <Link href="/generate" className="block hover:text-white transition-colors">主图生成</Link>
                  <Link href="/generate" className="block hover:text-white transition-colors">详情页生成</Link>
                  <Link href="/templates" className="block hover:text-white transition-colors">模板中心</Link>
                </div>
              </div>
              <div>
                <h4 className="text-white font-semibold mb-3">支持</h4>
                <div className="space-y-2">
                  <Link href="/login" className="block hover:text-white transition-colors">登录</Link>
                  <Link href="/register" className="block hover:text-white transition-colors">注册</Link>
                </div>
              </div>
            </div>
          </div>
          <div className="border-t border-gray-800 mt-8 pt-6 text-center text-xs text-gray-600">
            &copy; 2026 AuroraVision. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
}
