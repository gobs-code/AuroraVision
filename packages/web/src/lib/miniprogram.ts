/**
 * 微信小程序 web-view 桥接工具
 *
 * 检测方式（三重保险）：
 * 1. UA 检测 micromessenger + miniprogram
 * 2. __wxjs_environment 全局变量
 * 3. localStorage _is_mp flag（URL 带 _mp_token 时种下）
 */

const MP_FLAG_KEY = "_is_mp";

/** 检测当前是否在微信小程序 web-view 中 */
export function isMiniProgram(): boolean {
  if (typeof window === "undefined") return false;

  // 方式1: localStorage flag（最可靠，由 handleMiniProgramToken 种下）
  try {
    if (localStorage.getItem(MP_FLAG_KEY) === "1") return true;
  } catch {}

  // 方式2: 全局变量
  if ((window as any).__wxjs_environment === "miniprogram") return true;

  // 方式3: UA 检测
  const ua = window.navigator.userAgent.toLowerCase();
  if (ua.includes("micromessenger") && ua.includes("miniprogram")) return true;

  // 方式4: URL 中有 _mp_token 参数
  try {
    if (new URLSearchParams(window.location.search).has("_mp_token")) return true;
  } catch {}

  return false;
}

/**
 * 从 URL 中提取小程序传递的 token 并自动登录
 * 在页面加载时调用一次
 */
export function handleMiniProgramToken(): string | null {
  if (typeof window === "undefined") return null;

  const params = new URLSearchParams(window.location.search);
  const mpToken = params.get("_mp_token");

  if (mpToken) {
    // 种下小程序标记
    try { localStorage.setItem(MP_FLAG_KEY, "1"); } catch {}

    // 存入 localStorage（与 web 端登录态共用）
    localStorage.setItem("token", mpToken);

    // 清除 URL 中的 token 参数（安全考虑）
    params.delete("_mp_token");
    const cleanSearch = params.toString();
    const newUrl = window.location.pathname + (cleanSearch ? `?${cleanSearch}` : "");
    window.history.replaceState({}, "", newUrl);

    return mpToken;
  }

  return null;
}

/**
 * 向小程序发送消息
 * 注意：postMessage 的数据不会实时到达小程序，
 * 而是在特定时机（后退、分享、组件销毁）触发
 */
export function postToMiniProgram(data: Record<string, any>): void {
  if (!isMiniProgram()) return;
  try {
    (window as any).wx?.miniProgram?.postMessage?.({ data });
  } catch (e) {
    console.warn("[MP Bridge] postMessage failed:", e);
  }
}

/**
 * 设置小程序分享信息
 */
export function setShareInfo(options: {
  title: string;
  path?: string;
  imageUrl?: string;
}): void {
  postToMiniProgram({
    type: "share",
    title: options.title,
    path: options.path || "/pages/index/index",
    imageUrl: options.imageUrl || "",
  });
}

/**
 * 请求小程序保存图片到相册
 */
export function saveImageToAlbum(imageUrl: string): void {
  if (isMiniProgram()) {
    postToMiniProgram({ type: "downloadImage", imageUrl });
  }
}

/**
 * 请求小程序跳转到登录页（token 过期时）
 */
export function requestLogin(): void {
  if (isMiniProgram()) {
    postToMiniProgram({ type: "login" });
  }
}

/**
 * 退出登录（小程序环境）
 * 直接调用 reLaunch 跳回登录页，不依赖 postMessage 时机
 */
export function mpLogout(): void {
  if (!isMiniProgram()) return;
  try {
    (window as any).wx?.miniProgram?.reLaunch?.({
      url: "/pages/index/index?action=logout",
    });
  } catch (e) {
    console.warn("[MP Bridge] reLaunch failed:", e);
  }
}

/**
 * 导航到小程序原生页面（实时，不依赖 postMessage）
 */
export function navigateToMiniPage(url: string): void {
  if (!isMiniProgram()) return;
  try {
    (window as any).wx?.miniProgram?.navigateTo?.({ url });
  } catch (e) {
    console.warn("[MP Bridge] navigateTo failed:", e);
  }
}

/**
 * 打开小程序侧边栏（个人信息 + 历史记录）
 */
export function mpOpenSidebar(): void {
  navigateToMiniPage("/pages/profile/profile");
}
