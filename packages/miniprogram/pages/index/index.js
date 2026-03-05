/**
 * 启动页 / 登录页
 *
 * 流程：
 * 1. 检查本地缓存 token
 * 2. 有 token → 直接跳 webview
 * 3. 无 token → 显示登录界面（手机号验证码 / 微信手机号快捷登录）
 * 4. 登录成功 → 跳 webview，URL 带上 token
 */
const app = getApp();

Page({
  data: {
    isLoggedIn: false,
    showLogin: false,
    showSmsForm: false,
    phone: "",
    code: "",
    codeCooldown: 0,
    logging: false,
  },

  onLoad() {
    if (app.globalData.token) {
      this.setData({ isLoggedIn: true });
      this.goWebview();
    } else {
      this.setData({ showLogin: true });
    }
  },

  // ── 展开手机号表单 ──
  toggleSmsForm() {
    this.setData({ showSmsForm: !this.data.showSmsForm });
  },

  // ── 输入处理 ──
  onPhoneInput(e) {
    this.setData({ phone: e.detail.value });
  },

  onCodeInput(e) {
    this.setData({ code: e.detail.value });
  },

  // ── 发送验证码 ──
  sendCode() {
    const { phone, codeCooldown } = this.data;
    if (codeCooldown > 0) return; // 冷却中
    if (!phone || phone.length !== 11) {
      wx.showToast({ title: "请输入正确手机号", icon: "none" });
      return;
    }

    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/send-code`,
      method: "POST",
      header: { "Content-Type": "application/json" },
      data: { phone },
      success: (res) => {
        if (res.statusCode === 200) {
          wx.showToast({ title: "验证码已发送", icon: "success" });
          this.startCooldown();
        } else {
          wx.showToast({
            title: res.data?.detail || "发送失败",
            icon: "none",
          });
        }
      },
      fail: () => {
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  startCooldown() {
    this.setData({ codeCooldown: 60 });
    const timer = setInterval(() => {
      if (this.data.codeCooldown <= 1) {
        clearInterval(timer);
        this.setData({ codeCooldown: 0 });
      } else {
        this.setData({ codeCooldown: this.data.codeCooldown - 1 });
      }
    }, 1000);
  },

  // ── 手机号 + 验证码登录 ──
  async handleLogin() {
    const { phone, code } = this.data;
    if (!phone || phone.length !== 11) {
      wx.showToast({ title: "请输入正确手机号", icon: "none" });
      return;
    }
    if (!code || code.length < 4) {
      wx.showToast({ title: "请输入验证码", icon: "none" });
      return;
    }

    this.setData({ logging: true });
    try {
      await app.login({ phone, code });
      wx.showToast({ title: "登录成功", icon: "success" });
      setTimeout(() => this.goWebview(), 500);
    } catch (err) {
      wx.showToast({ title: err.message || "登录失败", icon: "none" });
    } finally {
      this.setData({ logging: false });
    }
  },

  // ── 微信手机号快捷登录 ──
  onGetPhoneNumber(e) {
    if (e.detail.errMsg !== "getPhoneNumber:ok") {
      return; // 用户拒绝
    }

    const { code } = e.detail;
    this.setData({ logging: true });

    // 将微信手机号 code 发给后端，后端调用微信 API 获取真实手机号
    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/wx-phone-login`,
      method: "POST",
      header: { "Content-Type": "application/json" },
      data: { code },
      success: (res) => {
        if (res.statusCode === 200 && res.data.access_token) {
          app.globalData.token = res.data.access_token;
          app.globalData.userInfo = res.data.user;
          wx.setStorageSync("token", res.data.access_token);
          wx.setStorageSync("userInfo", res.data.user);
          wx.showToast({ title: "登录成功", icon: "success" });
          setTimeout(() => this.goWebview(), 500);
        } else {
          wx.showToast({
            title: res.data?.detail || "登录失败",
            icon: "none",
          });
        }
      },
      fail: () => {
        wx.showToast({ title: "网络错误", icon: "none" });
      },
      complete: () => {
        this.setData({ logging: false });
      },
    });
  },

  // ── 跳过登录 ──
  skipLogin() {
    this.goWebview();
  },

  // ── 跳转 webview ──
  goWebview(path = "/generate") {
    const url = app.getWebURL(path);
    wx.navigateTo({
      url: `/pages/webview/webview?url=${encodeURIComponent(url)}`,
    });
  },
});
