/**
 * web-view 核心页面（首页）
 *
 * 功能：
 * 1. 全屏加载 web 端页面
 * 2. 左上角 ☰ 按钮打开侧边栏（个人信息 + 历史记录）
 * 3. 接收 web 端 postMessage
 * 4. 原生转发分享
 */
const app = getApp();

Page({
  data: {
    url: "",
    title: "AuroraVision",
    shareInfo: null,
  },

  onLoad() {
    // 首页入口：无 token 时跳登录
    if (!app.globalData.token) {
      wx.redirectTo({ url: "/pages/index/index" });
      return;
    }
    this._loadURL();
  },

  onShow() {
    // 如果有待加载的路径（从侧边栏跳转回来时）
    const pendingPath = app.globalData.webviewPath;
    if (pendingPath && pendingPath !== "/generate") {
      const newURL = app.getWebURL(pendingPath);
      if (newURL !== this.data.url) {
        this.setData({ url: newURL });
      }
      app.globalData.webviewPath = "/generate";
    }
  },

  _loadURL() {
    const path = app.globalData.webviewPath || "/generate";
    this.setData({ url: app.getWebURL(path) });
    app.globalData.webviewPath = "/generate";
  },

  // ── 打开侧边栏（个人中心 + 历史记录） ──
  openSidebar() {
    wx.navigateTo({
      url: "/pages/profile/profile",
      fail: () => {
        wx.showToast({ title: "打开失败", icon: "none" });
      },
    });
  },

  /**
   * 接收 web 端 postMessage
   */
  onMessage(e) {
    const data = e.detail?.data;
    if (!data || !Array.isArray(data)) return;

    const msg = data[data.length - 1];

    switch (msg.type) {
      case "share":
        this.setData({
          shareInfo: {
            title: msg.title || "AuroraVision - AI 电商视觉",
            path: msg.path || "/pages/index/index",
            imageUrl: msg.imageUrl || "",
          },
        });
        break;

      case "setTitle":
        this.setData({ title: msg.title || "AuroraVision" });
        wx.setNavigationBarTitle({ title: msg.title || "AuroraVision" });
        break;

      case "navigate":
        if (msg.url) {
          wx.navigateTo({ url: msg.url });
        }
        break;

      case "login":
        wx.reLaunch({ url: "/pages/index/index" });
        break;

      case "logout":
        app.clearAuth();
        wx.reLaunch({ url: "/pages/index/index?action=logout" });
        break;

      case "openSidebar":
        this.openSidebar();
        break;

      case "downloadImage":
        if (msg.imageUrl) {
          this._saveImage(msg.imageUrl);
        }
        break;
    }
  },

  _saveImage(imageUrl) {
    wx.showLoading({ title: "保存中..." });
    wx.downloadFile({
      url: imageUrl,
      success: (res) => {
        if (res.statusCode === 200) {
          wx.saveImageToPhotosAlbum({
            filePath: res.tempFilePath,
            success: () => {
              wx.hideLoading();
              wx.showToast({ title: "已保存到相册", icon: "success" });
            },
            fail: (err) => {
              wx.hideLoading();
              if (err.errMsg.includes("auth deny")) {
                wx.showModal({
                  title: "需要授权",
                  content: "请允许保存图片到相册",
                  success: (res) => {
                    if (res.confirm) wx.openSetting();
                  },
                });
              } else {
                wx.showToast({ title: "保存失败", icon: "none" });
              }
            },
          });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: "下载失败", icon: "none" });
      },
    });
  },

  onWebviewLoad() {},

  onWebviewError(e) {
    console.error("[WEBVIEW] Load error:", e.detail);
    wx.showModal({
      title: "加载失败",
      content: "网页加载出错，请检查网络后重试",
      confirmText: "重试",
      cancelText: "返回",
      success: (res) => {
        if (res.confirm) {
          this.setData({ url: this.data.url });
        }
      },
    });
  },

  onShareAppMessage() {
    const { shareInfo } = this.data;
    return {
      title: shareInfo?.title || "AuroraVision - AI 一键生成电商主图、详情页、短视频",
      path: shareInfo?.path || "/pages/index/index",
      imageUrl: shareInfo?.imageUrl || "",
    };
  },

  onShareTimeline() {
    const { shareInfo } = this.data;
    return {
      title: shareInfo?.title || "AuroraVision - AI 电商视觉生成",
      imageUrl: shareInfo?.imageUrl || "",
    };
  },
});
