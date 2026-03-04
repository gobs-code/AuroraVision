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

export function getStatusText(status: string) {
  const map: Record<string, string> = {
    pending: "等待中",
    processing: "生成中",
    success: "已完成",
    failed: "失败",
  };
  return map[status] || status;
}

export function getStatusColor(status: string) {
  const map: Record<string, string> = {
    pending: "text-yellow-600 bg-yellow-50",
    processing: "text-blue-600 bg-blue-50",
    success: "text-green-600 bg-green-50",
    failed: "text-red-600 bg-red-50",
  };
  return map[status] || "text-gray-600 bg-gray-50";
}
