import type { TaskStatus } from "../types";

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

export function getStatusText(status: TaskStatus): string {
  const map: Record<TaskStatus, string> = {
    pending: "等待中",
    processing: "生成中",
    success: "已完成",
    failed: "失败",
  };
  return map[status] || status;
}

export function getStatusColor(status: TaskStatus): string {
  const map: Record<TaskStatus, string> = {
    pending: "text-yellow-600 bg-yellow-50",
    processing: "text-blue-600 bg-blue-50",
    success: "text-green-600 bg-green-50",
    failed: "text-red-600 bg-red-50",
  };
  return map[status] || "text-gray-600 bg-gray-50";
}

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

export const OUTPUT_TYPES = [
  { key: "main_image" as const, label: "电商主图(5张)" },
  { key: "detail_page" as const, label: "详情页" },
  { key: "video" as const, label: "短视频" },
] as const;

export const GENERATE_COST = 5;
