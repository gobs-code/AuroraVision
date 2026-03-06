/**
 * web-view 核心页面（tabBar 页）
 *
 * 功能：
 * 1. 全屏加载 web 端页面
 * 2. 接收 web 端 postMessage（分享、导航等）
 * 3. 支持原生转发分享
 * 4. 错误兜底处理
 *
 * 注意：作为 tabBar 页面，onLoad 只执行一次，
 * 每次切回通过 onShow 读取 globalData.webviewPath 刷新 URL。
 */
const app = getApp();

Page({
  data: {
    url: "",
    title: "AuroraVision",
    shareInfo: null,
  },

  onLoad() {
    // tabBar 页 onLoad 只执行一次，初始加载
    this._refreshURL();
  },

  onShow() {
    // 每次切回 tab 时检查是否需要更新 URL
    this._refreshURL();
  },

  /**
   * 根据 globalData.webviewPath 刷新 webview URL
   */
  _refreshURL() {
    const path = app.globalData.webviewPath || "/generate";
    const newURL = app.getWebURL(path);

    // 仅当 URL 变化时才刷新（避免不必要重载）
    if (newURL !== this.data.url) {
      this.setData({ url: newURL });
    }

    // 重置 webviewPath，避免重复加载
    app.globalData.webviewPath = "/generate";
  },

  /**
   * 接收 web 端通过 wx.miniProgram.postMessage 发送的消息
   * 消息在以下时机触发：小程序后退、组件销毁、分享
   *
   * Web 端发送示例：
   *   wx.miniProgram.postMessage({ data: { type: 'share', title: '...', imageUrl: '...' } })
   */
  onMessage(e) {
    const data = e.detail?.data;
    if (!data || !Array.isArray(data)) return;

    // postMessage 数据是数组，取最后一条
    const msg = data[data.length - 1];

    switch (msg.type) {
      case "share":
        // Web 端请求设置分享信息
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
        // Web 端请求跳转到其他小程序页面
        if (msg.url) {
          wx.navigateTo({ url: msg.url });
        }
        break;

      case "login":
        // Web 端请求登录（token 过期等场景）
        wx.reLaunch({ url: "/pages/index/index" });
        break;

      case "logout":
        // Web 端退出登录
        app.clearAuth();
        wx.reLaunch({ url: "/pages/index/index?action=logout" });
        break;

      case "downloadImage":
        // Web 端请求保存图片到相册
        if (msg.imageUrl) {
          this.saveImageToAlbum(msg.imageUrl);
        }
        break;
    }
  },

  /**
   * 保存图片到手机相册（小程序原生能力）
   */
  saveImageToAlbum(imageUrl) {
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
                    if (res.confirm) {
                      wx.openSetting();
                    }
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

  onWebviewLoad() {
    // web-view 加载完成
  },

  onWebviewError(e) {
    console.error("[WEBVIEW] Load error:", e.detail);
    wx.showModal({
      title: "加载失败",
      content: "网页加载出错，请检查网络后重试",
      confirmText: "重试",
      cancelText: "返回",
      success: (res) => {
        if (res.confirm) {
          // 重新加载
          this.setData({ url: this.data.url });
        } else {
          wx.navigateBack();
        }
      },
    });
  },

  /**
   * 转发分享
   */
  onShareAppMessage() {
    const { shareInfo } = this.data;
    return {
      title: shareInfo?.title || "AuroraVision - AI 一键生成电商主图、详情页、短视频",
      path: shareInfo?.path || "/pages/index/index",
      imageUrl: shareInfo?.imageUrl || "",
    };
  },

  /**
   * 分享到朋友圈
   */
  onShareTimeline() {
    const { shareInfo } = this.data;
    return {
      title: shareInfo?.title || "AuroraVision - AI 电商视觉生成",
      imageUrl: shareInfo?.imageUrl || "",
    };
  },
});
