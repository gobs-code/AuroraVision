import type { TaskStatus, SceneType } from "../types";

export function cn(...classes: (string | undefined | null | false)[]) {
  return classes.filter(Boolean).join(" ");
}

export function formatDate(dateStr: string) {
  if (!dateStr) return "";
  const date = new Date(dateStr);
  return date.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatRelativeDate(dateStr: string): string {
  if (!dateStr) return "";
  const date = new Date(dateStr);
  const now = new Date();
  const diff = now.getTime() - date.getTime();
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (minutes < 1) return "刚刚";
  if (minutes < 60) return `${minutes}分钟前`;
  if (hours < 24) return `${hours}小时前`;
  if (days < 7) return `${days}天前`;

  const m = date.getMonth() + 1;
  const d = date.getDate();
  return `${m}月${d}日`;
}

export function getStatusText(status: TaskStatus): string {
  const map: Record<string, string> = {
    pending: "等待中",
    processing: "生成中",
    analyzing: "分析中",
    analyzed: "已分析",
    success: "已完成",
    failed: "失败",
  };
  return map[status] || status;
}

export function getStatusColor(status: TaskStatus): string {
  const map: Record<string, string> = {
    pending: "text-yellow-600 bg-yellow-50",
    processing: "text-blue-600 bg-blue-50",
    analyzing: "text-indigo-600 bg-indigo-50",
    analyzed: "text-purple-600 bg-purple-50",
    success: "text-green-600 bg-green-50",
    failed: "text-red-600 bg-red-50",
  };
  return map[status] || "text-gray-600 bg-gray-50";
}

// 场景配置
export const SCENE_TABS: { key: SceneType; label: string; desc: string; badge?: string; icon: string }[] = [
  { key: "product_video", label: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", icon: "shopping-bag", badge: "推荐" },
  { key: "talking_head", label: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", icon: "mic" },
  { key: "oral_broadcast", label: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", icon: "volume" },
  { key: "main_image", label: "商品主图", desc: "AI 一键生成 5 套电商主图", icon: "image" },
  { key: "detail_page", label: "详情页", desc: "AI 智能生成详情页模块", icon: "file-text" },
  { key: "viral_clone", label: "爆款复刻", desc: "分析爆款视频结构，AI 一键复刻同款效果", icon: "copy", badge: "HOT" },
  { key: "livestream_clip", label: "引流直播间", desc: "自动生成直播高光片段，提升直播间流量", icon: "radio", badge: "即将上线" },
];

export const STYLES = ["简约白底", "场景化", "轻奢感", "渐变色", "自然清新"] as const;

export const PLATFORMS = [
  "淘宝800×800",
  "天猫800×800",
  "京东800×800",
  "拼多多750×1000",
  "抖音800×800",
  "小红书1242×1660",
  "快手800×800",
  "1688 750×1000",
  "亚马逊1600×1600",
  "自定义",
] as const;

// 适用平台（视频发布平台）
export const VIDEO_PLATFORMS = [
  { key: "douyin", label: "抖音", ratio: "9:16" },
  { key: "kuaishou", label: "快手", ratio: "9:16" },
  { key: "xiaohongshu", label: "小红书", ratio: "9:16" },
  { key: "wechat_video", label: "视频号", ratio: "9:16" },
  { key: "tiktok", label: "TikTok", ratio: "9:16" },
  { key: "instagram", label: "Instagram Reels", ratio: "9:16" },
] as const;

export const OUTPUT_TYPES = [
  { key: "main_image" as const, label: "电商主图(5张)" },
  { key: "detail_page" as const, label: "详情页" },
  { key: "video" as const, label: "短视频" },
] as const;

// 情感 TTS 选项
export const EMOTION_OPTIONS = [
  { key: "joyful", label: "喜悦", desc: "开心活泼" },
  { key: "professional", label: "专业", desc: "稳重可靠" },
  { key: "urgent", label: "紧迫", desc: "限时抢购" },
  { key: "gentle", label: "温柔", desc: "贴心推荐" },
  { key: "exciting", label: "激昂", desc: "震撼登场" },
  { key: "calm", label: "沉稳", desc: "高端叙述" },
  { key: "warm", label: "温暖", desc: "日常分享" },
] as const;

// 语言选项
export const LANGUAGE_OPTIONS = [
  { key: "zh", label: "中文" },
  { key: "en", label: "English" },
  { key: "es", label: "Español" },
  { key: "ar", label: "العربية" },
  { key: "ja", label: "日本語" },
  { key: "ko", label: "한국어" },
  { key: "yue", label: "粤语" },
  { key: "min", label: "闽南语" },
] as const;

// 数字人形象选项
export const AVATAR_OPTIONS = [
  { key: "photo_avatar", label: "照片生成", desc: "上传照片生成数字人", icon: "camera" },
  { key: "video_clone", label: "视频克隆", desc: "克隆真人形象和声音", icon: "video" },
  { key: "model_female_01", label: "职业女性", desc: "专业干练", icon: "user" },
  { key: "model_female_02", label: "时尚达人", desc: "潮流种草", icon: "user" },
  { key: "model_male_01", label: "专业男士", desc: "稳重可靠", icon: "user" },
  { key: "model_foreign_01", label: "外籍模特", desc: "跨境电商", icon: "globe" },
] as const;

// 带货视频模式
export const PRODUCT_VIDEO_MODES = [
  { key: "rotate_360", label: "360°旋转", desc: "多角度全方位展示产品", icon: "rotate-cw" },
  { key: "closeup", label: "产品特写", desc: "放大细节展示质感", icon: "zoom-in" },
  { key: "feature_demo", label: "功能演示", desc: "动态演示产品功能", icon: "play-circle" },
  { key: "lifestyle", label: "场景化展示", desc: "生活场景中展示产品", icon: "home" },
  { key: "unboxing", label: "开箱展示", desc: "模拟开箱拆封过程", icon: "package" },
] as const;

// 品类选项（用于质感增强）
export const CATEGORY_OPTIONS = [
  { key: "clothing", label: "服装鞋帽" },
  { key: "beauty", label: "美妆护肤" },
  { key: "food", label: "食品饮料" },
  { key: "electronics", label: "3C数码" },
  { key: "home", label: "家居家纺" },
  { key: "jewelry", label: "珠宝首饰" },
  { key: "sports", label: "运动户外" },
  { key: "mother_baby", label: "母婴用品" },
  { key: "other", label: "其他" },
] as const;

export const GENERATE_COST = 5;
