/**
 * 侧边栏页面
 *
 * 功能：
 * 1. 个人信息展示（头像、昵称、积分）
 * 2. 历史生成记录列表
 * 3. 点击记录 → 回到 webview 打开对应结果
 * 4. 退出登录
 *
 * 从 webview 页 navigateTo 进入，滑入动画在 onReady 中触发。
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    show: false,
    userInfo: null,
    historyList: [],
    historyCount: 0,
  },

  onLoad() {
    const sysInfo = wx.getSystemInfoSync();
    this.setData({ statusBarHeight: sysInfo.statusBarHeight || 44 });
  },

  onReady() {
    // 延迟一帧触发入场动画
    setTimeout(() => this.setData({ show: true }), 50);
  },

  onShow() {
    this._loadUserInfo();
    this._loadHistory();
  },

  // ── 关闭侧边栏 ──
  closeSidebar() {
    this.setData({ show: false });
    setTimeout(() => wx.navigateBack(), 300);
  },

  // ── 加载用户信息 ──
  _loadUserInfo() {
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo");
    this.setData({ userInfo: userInfo || null });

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

  // ── 加载历史记录 ──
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
      data: { page: 1, page_size: 20 },
      success: (res) => {
        if (res.statusCode === 200 && res.data.items) {
          const baseURL = app.globalData.apiBaseURL.replace("/api", "");
          const items = res.data.items.map((item) => ({
            ...item,
            timeAgo: this._formatTime(item.created_at),
            thumbnail:
              item.thumbnail && !item.thumbnail.startsWith("http")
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
    this.setData({ show: false });
    setTimeout(() => {
      // 用 redirectTo 替换当前 profile 页，这样返回直接回到 generate
      wx.redirectTo({ url: `/pages/result/result?taskId=${taskId}` });
    }, 300);
  },

  // ── 打开个人信息页 ──
  openUserInfo() {
    this.setData({ show: false });
    setTimeout(() => {
      wx.redirectTo({ url: "/pages/userinfo/userinfo" });
    }, 300);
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

  // ── 退出登录 ──
  handleLogout() {
    wx.showModal({
      title: "退出登录",
      content: "确定要退出登录吗？",
      confirmColor: "#ff4d4f",
      success: (res) => {
        if (res.confirm) {
          app.clearAuth();
          this.setData({ show: false });
          setTimeout(() => {
            wx.reLaunch({ url: "/pages/index/index?action=logout" });
          }, 300);
        }
      },
    });
  },

  // ── 去登录 ──
  goLogin() {
    this.setData({ show: false });
    setTimeout(() => {
      wx.reLaunch({ url: "/pages/index/index" });
    }, 300);
  },
});
