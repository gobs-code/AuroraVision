/**
 * AuroraVision 小程序入口
 *
 * 架构：原生小程序（不再用 web-view）
 */
App({
  globalData: {
    apiBaseURL: "https://jlxy.info/api",
    token: "",
    userInfo: null,
  },

  onLaunch() {
    const token = wx.getStorageSync("token");
    const userInfo = wx.getStorageSync("userInfo");
    if (token) {
      this.globalData.token = token;
      this.globalData.userInfo = userInfo;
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
          this.clearAuth();
        }
      },
    });
  },

  /**
   * 手机号 + 验证码登录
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
});
