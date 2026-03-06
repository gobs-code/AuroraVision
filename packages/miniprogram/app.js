/**
 * AuroraVision 小程序入口
 *
 * 架构：web-view 嵌套方案
 * - 小程序作为壳，通过 web-view 加载 Next.js 网站
 * - 登录态通过 URL token 传递给 web 端
 * - web 端代码改一处，两端同步更新
 */
App({
  globalData: {
    // Web 端基础 URL（生产环境替换为实际域名）
    webBaseURL: "https://jlxy.info",
    // 后端 API 基础 URL
    apiBaseURL: "https://jlxy.info/api",
    // 用户 token（登录后设置）
    token: "",
    // 用户信息
    userInfo: null,
    // webview 待加载路径（switchTab 不支持参数，用 globalData 传递）
    webviewPath: "/generate",
  },

  onLaunch() {
    // 检查本地缓存的登录态
    const token = wx.getStorageSync("token");
    const userInfo = wx.getStorageSync("userInfo");
    if (token) {
      this.globalData.token = token;
      this.globalData.userInfo = userInfo;
      // 验证 token 是否有效
      this.validateToken(token);
    }
  },

  /**
   * 验证 token 有效性
   */
  validateToken(token) {
    wx.request({
      url: `${this.globalData.apiBaseURL}/auth/me`,
      header: { Authorization: `Bearer ${token}` },
      success: (res) => {
        if (res.statusCode === 200) {
          this.globalData.userInfo = res.data;
          wx.setStorageSync("userInfo", res.data);
        } else {
          // token 失效，清除
          this.clearAuth();
        }
      },
      fail: () => {
        // 网络错误不清除，下次重试
      },
    });
  },

  /**
   * 小程序登录 → 获取 web 端 token
   * 使用手机号快速验证登录（与 web 端共用账号体系）
   */
  login({ phone, code }) {
    return new Promise((resolve, reject) => {
      wx.request({
        url: `${this.globalData.apiBaseURL}/auth/sms-login`,
        method: "POST",
        header: { "Content-Type": "application/json" },
        data: { phone, code },
        success: (res) => {
          if (res.statusCode === 200 && res.data.access_token) {
            this.globalData.token = res.data.access_token;
            this.globalData.userInfo = res.data.user;
            wx.setStorageSync("token", res.data.access_token);
            wx.setStorageSync("userInfo", res.data.user);
            resolve(res.data);
          } else {
            reject(new Error(res.data?.detail || "登录失败"));
          }
        },
        fail: (err) => reject(err),
      });
    });
  },

  /**
   * 清除登录态
   */
  clearAuth() {
    this.globalData.token = "";
    this.globalData.userInfo = null;
    wx.removeStorageSync("token");
    wx.removeStorageSync("userInfo");
  },

  /**
   * 获取带 token 的 web URL
   */
  getWebURL(path = "/") {
    const base = this.globalData.webBaseURL;
    const token = this.globalData.token;
    const separator = path.includes("?") ? "&" : "?";
    // 通过 URL 参数将 token 传给 web 端
    return token
      ? `${base}${path}${separator}_mp_token=${token}`
      : `${base}${path}`;
  },
});
