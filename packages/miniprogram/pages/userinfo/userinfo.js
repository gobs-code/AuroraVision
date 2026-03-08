/**
 * 我的页面
 * 展示用户详细信息，支持修改昵称、头像、密码、手机号、注销账号
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    navBarHeight: 0,
    userInfo: null,

    // 编辑昵称
    editingNickname: false,
    newNickname: "",

    // 修改密码
    showPasswordModal: false,
    oldPassword: "",
    newPassword: "",
    confirmPassword: "",
    hasPassword: true, // 是否已设置过密码（短信登录用户可能没有）

    // 更换手机号
    showPhoneModal: false,
    phoneStep: 1, // 1: 输入新手机号 → 2: 输入验证码
    newPhone: "",
    smsCode: "",
    smsCooldown: 0,
    _smsTimer: null,
  },

  onLoad() {
    const windowInfo = wx.getWindowInfo();
    const menuBtn = wx.getMenuButtonBoundingClientRect();
    const statusBarHeight = windowInfo.statusBarHeight;
    const navBarHeight = menuBtn.height + (menuBtn.top - statusBarHeight) * 2;

    this.setData({ statusBarHeight, navBarHeight });
  },

  onShow() {
    if (!app.globalData.token) {
      wx.showModal({
        title: "请先登录",
        content: "该功能需要登录后使用",
        confirmText: "去登录",
        showCancel: false,
        success: () => {
          wx.reLaunch({ url: "/pages/index/index" });
        },
      });
      return;
    }
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo") || {};
    // 头像相对路径转完整 URL
    if (userInfo.avatar && !userInfo.avatar.startsWith("http")) {
      const baseURL = app.globalData.apiBaseURL.replace("/api", "");
      userInfo.avatar = `${baseURL}${userInfo.avatar}`;
    }
    this.setData({ userInfo });
  },

  onUnload() {
    if (this.data._smsTimer) {
      clearInterval(this.data._smsTimer);
    }
  },

  // ═══════════════════════════════════════
  // 返回
  // ═══════════════════════════════════════
  goBack() {
    const pages = getCurrentPages();
    if (pages.length > 1) {
      wx.navigateBack();
    } else {
      wx.reLaunch({ url: "/pages/generate/generate" });
    }
  },

  // ═══════════════════════════════════════
  // 修改头像
  // ═══════════════════════════════════════
  changeAvatar() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const filePath = res.tempFiles[0].tempFilePath;
        wx.showLoading({ title: "上传中..." });

        wx.uploadFile({
          url: `${app.globalData.apiBaseURL}/upload`,
          filePath,
          name: "file",
          header: { Authorization: `Bearer ${app.globalData.token}` },
          success: (uploadRes) => {
            if (uploadRes.statusCode === 401) {
              wx.hideLoading();
              app.clearAuth();
              wx.showModal({
                title: "登录已过期",
                content: "请重新登录",
                confirmText: "去登录",
                showCancel: false,
                success: () => { wx.reLaunch({ url: "/pages/index/index" }); },
              });
              return;
            }
            if (uploadRes.statusCode !== 200) {
              wx.hideLoading();
              wx.showToast({ title: "上传失败", icon: "none" });
              return;
            }

            const uploadData = JSON.parse(uploadRes.data);
            const avatarUrl = uploadData.url;
            const baseURL = app.globalData.apiBaseURL.replace("/api", "");
            const fullAvatarUrl = avatarUrl.startsWith("http") ? avatarUrl : `${baseURL}${avatarUrl}`;

            wx.request({
              url: `${app.globalData.apiBaseURL}/auth/me`,
              method: "PUT",
              header: {
                "Content-Type": "application/json",
                Authorization: `Bearer ${app.globalData.token}`,
              },
              data: { avatar: avatarUrl },
              success: (updateRes) => {
                wx.hideLoading();
                if (updateRes.statusCode === 200) {
                  const userInfo = { ...this.data.userInfo, avatar: fullAvatarUrl };
                  app.globalData.userInfo = userInfo;
                  wx.setStorageSync("userInfo", userInfo);
                  this.setData({ userInfo });
                  wx.showToast({ title: "头像已更新", icon: "success" });
                } else {
                  wx.showToast({ title: "保存失败", icon: "none" });
                }
              },
              fail: () => {
                wx.hideLoading();
                wx.showToast({ title: "网络错误", icon: "none" });
              },
            });
          },
          fail: () => {
            wx.hideLoading();
            wx.showToast({ title: "上传失败", icon: "none" });
          },
        });
      },
    });
  },

  // ═══════════════════════════════════════
  // 编辑昵称
  // ═══════════════════════════════════════
  startEditNickname() {
    this.setData({
      editingNickname: true,
      newNickname: this.data.userInfo.nickname || "",
    });
  },

  onNicknameInput(e) {
    this.setData({ newNickname: e.detail.value });
  },

  saveNickname() {
    const nickname = this.data.newNickname.trim();
    if (!nickname) {
      wx.showToast({ title: "昵称不能为空", icon: "none" });
      return;
    }
    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/me`,
      method: "PUT",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: { nickname },
      success: (res) => {
        if (res.statusCode === 200) {
          const userInfo = { ...this.data.userInfo, nickname };
          app.globalData.userInfo = userInfo;
          wx.setStorageSync("userInfo", userInfo);
          this.setData({ userInfo, editingNickname: false });
          wx.showToast({ title: "已保存", icon: "success" });
        } else {
          wx.showToast({ title: "保存失败", icon: "none" });
        }
      },
      fail: () => {
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  cancelEditNickname() {
    this.setData({ editingNickname: false });
  },

  // ═══════════════════════════════════════
  // 关于
  // ═══════════════════════════════════════
  openAbout() {
    wx.showModal({
      title: "AuroraVision",
      content: "AI 一键生成电商主图 · 详情页 · 短视频\n\nv1.0.0",
      showCancel: false,
      confirmText: "知道了",
    });
  },

  // ═══════════════════════════════════════
  // 修改密码
  // ═══════════════════════════════════════
  changePassword() {
    this.setData({
      showPasswordModal: true,
      oldPassword: "",
      newPassword: "",
      confirmPassword: "",
    });
  },

  onOldPasswordInput(e) {
    this.setData({ oldPassword: e.detail.value });
  },

  onNewPasswordInput(e) {
    this.setData({ newPassword: e.detail.value });
  },

  onConfirmPasswordInput(e) {
    this.setData({ confirmPassword: e.detail.value });
  },

  cancelPassword() {
    this.setData({ showPasswordModal: false });
  },

  savePassword() {
    const { oldPassword, newPassword, confirmPassword } = this.data;

    if (!newPassword) {
      wx.showToast({ title: "请输入新密码", icon: "none" });
      return;
    }
    if (newPassword.length < 6) {
      wx.showToast({ title: "密码至少6位", icon: "none" });
      return;
    }
    if (newPassword !== confirmPassword) {
      wx.showToast({ title: "两次密码不一致", icon: "none" });
      return;
    }

    wx.showLoading({ title: "保存中..." });
    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/password`,
      method: "PUT",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: {
        old_password: oldPassword,
        new_password: newPassword,
      },
      success: (res) => {
        wx.hideLoading();
        if (res.statusCode === 200) {
          this.setData({ showPasswordModal: false });
          wx.showToast({ title: "密码修改成功", icon: "success" });
        } else {
          const detail = (res.data && res.data.detail) || "修改失败";
          wx.showToast({ title: detail, icon: "none" });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  // ═══════════════════════════════════════
  // 更换手机号
  // ═══════════════════════════════════════
  changePhone() {
    this.setData({
      showPhoneModal: true,
      phoneStep: 1,
      newPhone: "",
      smsCode: "",
      smsCooldown: 0,
    });
  },

  onNewPhoneInput(e) {
    this.setData({ newPhone: e.detail.value });
  },

  onSmsCodeInput(e) {
    this.setData({ smsCode: e.detail.value });
  },

  cancelPhone() {
    if (this.data._smsTimer) {
      clearInterval(this.data._smsTimer);
    }
    this.setData({ showPhoneModal: false, smsCooldown: 0 });
  },

  // 发送验证码到新手机号
  sendSmsCode() {
    const phone = this.data.newPhone.trim();
    if (!/^1[3-9]\d{9}$/.test(phone)) {
      wx.showToast({ title: "请输入正确的手机号", icon: "none" });
      return;
    }
    if (phone === this.data.userInfo.phone) {
      wx.showToast({ title: "新手机号与当前相同", icon: "none" });
      return;
    }

    wx.showLoading({ title: "发送中..." });
    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/send-code`,
      method: "POST",
      header: { "Content-Type": "application/json" },
      data: { phone },
      success: (res) => {
        wx.hideLoading();
        if (res.statusCode === 200) {
          wx.showToast({ title: "验证码已发送", icon: "success" });
          this.setData({ phoneStep: 2 });
          this._startSmsCooldown();
        } else {
          const detail = (res.data && res.data.detail) || "发送失败";
          wx.showToast({ title: detail, icon: "none" });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  // 重新发送
  resendSmsCode() {
    if (this.data.smsCooldown > 0) return;
    this.sendSmsCode();
  },

  _startSmsCooldown() {
    if (this.data._smsTimer) clearInterval(this.data._smsTimer);
    this.setData({ smsCooldown: 60 });
    const timer = setInterval(() => {
      const cd = this.data.smsCooldown - 1;
      if (cd <= 0) {
        clearInterval(timer);
        this.setData({ smsCooldown: 0, _smsTimer: null });
      } else {
        this.setData({ smsCooldown: cd });
      }
    }, 1000);
    this.data._smsTimer = timer;
  },

  // 提交更换手机号
  savePhone() {
    const { newPhone, smsCode } = this.data;
    if (!smsCode || smsCode.length < 4) {
      wx.showToast({ title: "请输入验证码", icon: "none" });
      return;
    }

    wx.showLoading({ title: "验证中..." });
    wx.request({
      url: `${app.globalData.apiBaseURL}/auth/phone`,
      method: "PUT",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: {
        new_phone: newPhone.trim(),
        code: smsCode.trim(),
      },
      success: (res) => {
        wx.hideLoading();
        if (res.statusCode === 200) {
          // 更新本地用户信息
          const userInfo = { ...this.data.userInfo, phone: newPhone.trim() };
          app.globalData.userInfo = userInfo;
          wx.setStorageSync("userInfo", userInfo);
          this.setData({ userInfo, showPhoneModal: false });
          if (this.data._smsTimer) clearInterval(this.data._smsTimer);
          wx.showToast({ title: "手机号已更换", icon: "success" });
        } else {
          const detail = (res.data && res.data.detail) || "更换失败";
          wx.showToast({ title: detail, icon: "none" });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  // ═══════════════════════════════════════
  // 注销账号
  // ═══════════════════════════════════════
  deleteAccount() {
    wx.showModal({
      title: "注销账号",
      content: "注销后您的账号数据将被永久删除，且无法恢复。确定要注销吗？",
      confirmColor: "#ef4444",
      confirmText: "确认注销",
      success: (res) => {
        if (res.confirm) {
          wx.showLoading({ title: "处理中..." });
          wx.request({
            url: `${app.globalData.apiBaseURL}/auth/me`,
            method: "DELETE",
            header: { Authorization: `Bearer ${app.globalData.token}` },
            success: (delRes) => {
              wx.hideLoading();
              if (delRes.statusCode === 200) {
                // 清除本地数据
                app.globalData.token = "";
                app.globalData.userInfo = null;
                wx.removeStorageSync("token");
                wx.removeStorageSync("userInfo");
                wx.showToast({ title: "账号已注销", icon: "success" });
                setTimeout(() => {
                  wx.reLaunch({ url: "/pages/index/index" });
                }, 1500);
              } else {
                const detail = (delRes.data && delRes.data.detail) || "注销失败";
                wx.showToast({ title: detail, icon: "none" });
              }
            },
            fail: () => {
              wx.hideLoading();
              wx.showToast({ title: "网络错误", icon: "none" });
            },
          });
        }
      },
    });
  },
});
