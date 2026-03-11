/**
 * 启动页 / 登录页
 *
 * 流程：
 * 1. 检查缓存 token → 验证有效性
 * 2. 有效 → reLaunch 到 webview（清掉登录页栈）
 * 3. 无效/无 token → 显示登录界面
 * 4. 登录成功 → reLaunch 到 webview
 * 5. 支持 ?action=logout 参数触发退出登录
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
    agreed: false,
  },

  onLoad(options) {
    // 从 web 端退出登录时带 action=logout
    if (options.action === "logout") {
      app.clearAuth();
      this.setData({ showLogin: true, isLoggedIn: false });
      return;
    }

    if (app.globalData.token) {
      this.setData({ isLoggedIn: true });
      this._validateAndGo();
    } else {
      this.setData({ showLogin: true });
    }
  },

  // 从其他页面返回时检查状态
  onShow() {
    if (!app.globalData.token && this.data.isLoggedIn) {
      this.setData({ isLoggedIn: false, showLogin: true });
    }
  },

  /**
   * 验证 token 后跳转，带 3s 超时兜底
   */
  _validateAndGo() {
    let done = false;

    const timer = setTimeout(() => {
      if (!done) {
        done = true;
        if (app.globalData.token) {
          this._goWebview();
        } else {
          this.setData({ isLoggedIn: false, showLogin: true });
        }
      }
    }, 3000);

    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/me`,
      header: { Authorization: `Bearer ${app.globalData.token}` },
      success: (res) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        if (res.statusCode === 200) {
          app.globalData.userInfo = res.data;
          wx.setStorageSync("userInfo", res.data);
          this._goWebview();
        } else {
          app.clearAuth();
          this.setData({ isLoggedIn: false, showLogin: true });
        }
      },
      fail: () => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        // 网络失败，带旧 token 先跳
        this._goWebview();
      },
    });
  },

  // ── 协议勾选 ──
  toggleAgreed() {
    this.setData({ agreed: !this.data.agreed });
  },

  openAgreement() {
    wx.navigateTo({ url: "/pages/agreement/agreement" });
  },

  openPrivacy() {
    wx.navigateTo({ url: "/pages/privacy/privacy" });
  },

  // ── 展开/收起手机号表单 ──
  toggleSmsForm() {
    this.setData({ showSmsForm: !this.data.showSmsForm });
  },

  onPhoneInput(e) {
    this.setData({ phone: e.detail.value });
  },

  onCodeInput(e) {
    this.setData({ code: e.detail.value });
  },

  // ── 发送验证码 ──
  sendCode() {
    const { phone, codeCooldown } = this.data;
    if (codeCooldown > 0) return;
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
    if (!this.data.agreed) {
      wx.showToast({ title: "请先同意用户协议和隐私政策", icon: "none" });
      return;
    }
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
      setTimeout(() => this._goWebview(), 500);
    } catch (err) {
      wx.showToast({ title: err.message || "登录失败", icon: "none" });
    } finally {
      this.setData({ logging: false });
    }
  },

  // ── 微信手机号快捷登录 ──
  onGetPhoneNumber(e) {
    if (!this.data.agreed) {
      wx.showToast({ title: "请先同意用户协议和隐私政策", icon: "none" });
      return;
    }
    if (e.detail.errMsg !== "getPhoneNumber:ok") {
      return;
    }

    const { code } = e.detail;
    this.setData({ logging: true });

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
          setTimeout(() => this._goWebview(), 500);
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
    this._goWebview();
  },

  // ── 跳转生成页 ──
  _goWebview() {
    wx.reLaunch({ url: "/pages/generate/generate" });
  },

  // ── 分享 ──
  onShareAppMessage() {
    return {
      title: "巨量视界 AI — AI 一键生成电商主图/详情页/短视频",
      path: "/pages/index/index",
    };
  },

  onShareTimeline() {
    return {
      title: "巨量视界 AI — AI 电商内容生成平台",
    };
  },
});
