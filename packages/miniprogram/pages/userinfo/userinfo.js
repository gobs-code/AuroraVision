/**
 * 个人信息页
 * 展示用户详细信息，支持修改昵称和头像
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    navBarHeight: 0,
    userInfo: null,
    editingNickname: false,
    newNickname: "",
  },

  onLoad() {
    const sysInfo = wx.getSystemInfoSync();
    const menuBtn = wx.getMenuButtonBoundingClientRect();
    const statusBarHeight = sysInfo.statusBarHeight;
    const navBarHeight = menuBtn.height + (menuBtn.top - statusBarHeight) * 2;

    this.setData({ statusBarHeight, navBarHeight });
  },

  onShow() {
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo");
    this.setData({ userInfo: userInfo || {} });
  },

  // 返回
  goBack() {
    const pages = getCurrentPages();
    if (pages.length > 1) {
      wx.navigateBack();
    } else {
      wx.reLaunch({ url: "/pages/generate/generate" });
    }
  },

  // 修改头像
  changeAvatar() {
    wx.chooseMedia({
      count: 1,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const filePath = res.tempFiles[0].tempFilePath;
        wx.showLoading({ title: "上传中..." });
        wx.uploadFile({
          url: `${app.globalData.apiBaseURL}/auth/avatar`,
          filePath,
          name: "file",
          header: { Authorization: `Bearer ${app.globalData.token}` },
          success: (uploadRes) => {
            wx.hideLoading();
            if (uploadRes.statusCode === 200) {
              const data = JSON.parse(uploadRes.data);
              const userInfo = { ...this.data.userInfo, avatar: data.avatar_url };
              app.globalData.userInfo = userInfo;
              wx.setStorageSync("userInfo", userInfo);
              this.setData({ userInfo });
              wx.showToast({ title: "头像已更新", icon: "success" });
            } else {
              wx.showToast({ title: "上传失败", icon: "none" });
            }
          },
          fail: () => {
            wx.hideLoading();
            wx.showToast({ title: "上传失败", icon: "none" });
          },
        });
      },
    });
  },

  // 开始编辑昵称
  startEditNickname() {
    this.setData({
      editingNickname: true,
      newNickname: this.data.userInfo.nickname || "",
    });
  },

  onNicknameInput(e) {
    this.setData({ newNickname: e.detail.value });
  },

  // 保存昵称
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
});
