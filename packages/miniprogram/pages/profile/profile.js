/**
 * 个人中心页
 *
 * 功能：
 * 1. 显示用户信息（头像、昵称、手机号、积分）
 * 2. 显示最近生成记录（最新 10 条）
 * 3. 退出登录
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    userInfo: null,
    historyList: [],
    historyCount: 0,
  },

  onLoad() {
    const sysInfo = wx.getSystemInfoSync();
    this.setData({ statusBarHeight: sysInfo.statusBarHeight || 44 });
  },

  onShow() {
    this._loadUserInfo();
    this._loadHistory();
  },

  _loadUserInfo() {
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo");
    this.setData({ userInfo: userInfo || null });

    // 如果有 token，刷新用户信息
    if (app.globalData.token) {
      wx.request({
        url: `${app.globalData.apiBaseURL}/auth/me`,
        header: { Authorization: `Bearer ${app.globalData.token}` },
        success: (res) => {
          if (res.statusCode === 200) {
            app.globalData.userInfo = res.data;
            wx.setStorageSync("userInfo", res.data);
            this.setData({ userInfo: res.data });
          }
        },
      });
    }
  },

  _loadHistory() {
    if (!app.globalData.token) {
      this.setData({ historyList: [], historyCount: 0 });
      return;
    }

    wx.request({
      url: `${app.globalData.apiBaseURL}/history`,
      header: {
        Authorization: `Bearer ${app.globalData.token}`,
        "Content-Type": "application/json",
      },
      data: { page: 1, page_size: 10 },
      success: (res) => {
        if (res.statusCode === 200 && res.data.items) {
          const baseURL = app.globalData.webBaseURL;
          const items = res.data.items.map((item) => ({
            ...item,
            timeAgo: this._formatTime(item.created_at),
            // 后端返回相对路径如 /api/generated/...，小程序 image 组件需要完整 URL
            thumbnail: item.thumbnail && !item.thumbnail.startsWith("http")
              ? `${baseURL}${item.thumbnail}`
              : item.thumbnail,
          }));
          this.setData({
            historyList: items,
            historyCount: res.data.total || items.length,
          });
        }
      },
    });
  },

  _formatTime(dateStr) {
    if (!dateStr) return "";
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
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
  },

  // ── 打开某条历史记录 ──
  openTask(e) {
    const taskId = e.currentTarget.dataset.id;
    if (!taskId) return;
    app.globalData.webviewPath = `/result/${taskId}`;
    wx.switchTab({ url: "/pages/webview/webview" });
  },

  // ── 查看全部历史 ──
  viewAllHistory() {
    app.globalData.webviewPath = "/dashboard/history";
    wx.switchTab({ url: "/pages/webview/webview" });
  },

  // ── 关于 ──
  openAbout() {
    wx.showModal({
      title: "AuroraVision",
      content: "AI 一键生成电商主图 · 详情页 · 短视频\n\nv1.0.0",
      showCancel: false,
      confirmText: "知道了",
    });
  },

  // ── 清除缓存 ──
  clearCache() {
    wx.showModal({
      title: "清除缓存",
      content: "确定要清除本地缓存吗？",
      success: (res) => {
        if (res.confirm) {
          wx.clearStorageSync();
          // 保留登录态
          if (app.globalData.token) {
            wx.setStorageSync("token", app.globalData.token);
            wx.setStorageSync("userInfo", app.globalData.userInfo);
          }
          wx.showToast({ title: "已清除", icon: "success" });
        }
      },
    });
  },

  // ── 退出登录 ──
  handleLogout() {
    wx.showModal({
      title: "退出登录",
      content: "确定要退出登录吗？",
      confirmColor: "#ff4d4f",
      success: (res) => {
        if (res.confirm) {
          app.clearAuth();
          this.setData({ userInfo: null, historyList: [], historyCount: 0 });
          wx.showToast({ title: "已退出", icon: "success" });
        }
      },
    });
  },

  // ── 去登录 ──
  goLogin() {
    wx.navigateTo({ url: "/pages/index/index" });
  },
});
