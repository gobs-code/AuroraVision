/**
 * 生成页 - 原生实现
 *
 * 功能：
 * 1. Tab 切换（主图/详情页/短视频）
 * 2. 图片上传（wx.chooseMedia → wx.uploadFile）
 * 3. 卖点输入 + 快捷标签
 * 4. 风格/平台/时长选择
 * 5. 调用后端 API 创建任务 → 跳转结果页
 */
const app = getApp();

Page({
  data: {
    // 状态栏 + 胶囊按钮布局
    statusBarHeight: 0,
    navBarHeight: 0,
    navBarTop: 0,
    navBarPaddingRight: 0,

    userInfo: null,

    // Tabs
    tabs: [
      { key: "main_image", label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
      { key: "detail_page", label: "详情页", desc: "AI 智能生成详情页模块" },
      { key: "video", label: "短视频", desc: "AI 生成产品展示视频", badge: "热门" },
    ],
    activeTab: "main_image",
    currentDesc: "AI 一键生成 5 套电商主图",

    // 图片上传
    images: [], // [{ path, url, uploading }]

    // 卖点
    sellingPoints: "",
    quickTags: [
      { label: "材质工艺", emoji: "🔧" },
      { label: "核心功能", emoji: "⚡" },
      { label: "使用场景", emoji: "🏠" },
      { label: "目标人群", emoji: "👥" },
      { label: "规格参数", emoji: "📐" },
    ],

    // 风格
    styles: [
      { name: "简约白底", icon: "🤍", desc: "干净专业", color: "#f8f8f8" },
      { name: "场景化", icon: "🌿", desc: "生活氛围", color: "#fef3c7" },
      { name: "轻奢感", icon: "✨", desc: "高端质感", color: "#374151" },
      { name: "渐变色", icon: "🎨", desc: "时尚现代", color: "#ddd6fe" },
      { name: "自然清新", icon: "🍃", desc: "户外自然", color: "#d1fae5" },
    ],
    style: "简约白底",

    // 平台
    platforms: [
      "淘宝800×800", "天猫800×800", "京东800×800",
      "拼多多750×1000", "抖音800×800", "小红书1242×1660",
      "快手800×800", "1688 750×1000", "亚马逊1600×1600",
    ],
    platform: "淘宝800×800",

    // 视频
    durations: [
      { value: 15, label: "15s", desc: "快节奏种草" },
      { value: 30, label: "30s", desc: "标准推荐" },
      { value: 60, label: "60s", desc: "深度展示" },
    ],
    videoDuration: 30,

    generating: false,
    canGenerate: false,

    // 页面滚动区高度
    scrollHeight: 0,
  },

  onLoad() {
    // 未登录 → 跳转登录页
    if (!app.globalData.token) {
      wx.reLaunch({ url: "/pages/index/index" });
      return;
    }

    // 计算自定义导航栏布局（对齐微信胶囊按钮）
    const sysInfo = wx.getSystemInfoSync();
    const menuBtn = wx.getMenuButtonBoundingClientRect();
    const statusBarHeight = sysInfo.statusBarHeight;
    // 胶囊按钮与状态栏的间距
    const menuBtnMarginTop = menuBtn.top - statusBarHeight;
    // 导航栏高度 = 胶囊按钮高度 + 上下等距
    const navBarHeight = menuBtnMarginTop + menuBtn.height + menuBtnMarginTop;
    // 胶囊按钮右侧留出空间
    const navBarPaddingRight = sysInfo.windowWidth - menuBtn.left;

    // 滚动区高度 = 屏幕高度 - 状态栏 - 导航栏 - 底部按钮区(约120px)
    const totalNavH = statusBarHeight + navBarHeight;
    const scrollHeight = sysInfo.windowHeight - totalNavH - 120;

    this.setData({
      statusBarHeight,
      navBarHeight,
      navBarTop,
      navBarPaddingRight,
      scrollHeight,
    });
  },

  onShow() {
    // 每次显示刷新用户信息（积分等）
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo");
    this.setData({ userInfo });
    // 后台刷新最新用户信息
    if (app.globalData.token) {
      app.validateToken(app.globalData.token);
    }
  },

  // ── Tab 切换 ──
  switchTab(e) {
    const key = e.currentTarget.dataset.key;
    const tab = this.data.tabs.find((t) => t.key === key);
    this.setData({ activeTab: key, currentDesc: tab?.desc || "" });
  },

  // ── 打开侧边栏 ──
  openSidebar() {
    wx.navigateTo({ url: "/pages/profile/profile" });
  },

  // ── 选择图片 ──
  chooseImage() {
    const remaining = 5 - this.data.images.length;
    if (remaining <= 0) return;

    wx.chooseMedia({
      count: remaining,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const newImages = res.tempFiles.map((f) => ({
          path: f.tempFilePath,
          url: "",
          uploading: true,
        }));

        this.setData({
          images: [...this.data.images, ...newImages],
        });
        this._updateCanGenerate();

        // 逐个上传
        newImages.forEach((img, i) => {
          const idx = this.data.images.length - newImages.length + i;
          this._uploadImage(img.path, idx);
        });
      },
    });
  },

  _uploadImage(filePath, index) {
    wx.uploadFile({
      url: `${app.globalData.apiBaseURL}/upload/image`,
      filePath,
      name: "file",
      header: {
        Authorization: `Bearer ${app.globalData.token}`,
      },
      success: (res) => {
        if (res.statusCode === 200) {
          const data = JSON.parse(res.data);
          const key = `images[${index}].url`;
          const key2 = `images[${index}].uploading`;
          this.setData({ [key]: data.url, [key2]: false });
          this._updateCanGenerate();
        } else {
          wx.showToast({ title: "上传失败", icon: "none" });
          this.removeImage({ currentTarget: { dataset: { index } } });
        }
      },
      fail: () => {
        wx.showToast({ title: "上传失败", icon: "none" });
        this.removeImage({ currentTarget: { dataset: { index } } });
      },
    });
  },

  removeImage(e) {
    const idx = e.currentTarget.dataset.index;
    const images = [...this.data.images];
    images.splice(idx, 1);
    this.setData({ images });
    this._updateCanGenerate();
  },

  _updateCanGenerate() {
    const { images } = this.data;
    const canGenerate = images.length > 0 && !images.some((i) => i.uploading);
    this.setData({ canGenerate });
  },

  // ── 卖点输入 ──
  onSellingInput(e) {
    this.setData({ sellingPoints: e.detail.value });
  },

  addTag(e) {
    const label = e.currentTarget.dataset.label;
    const sp = this.data.sellingPoints;
    this.setData({
      sellingPoints: sp + (sp ? "，" : "") + label + "：",
    });
  },

  // ── 选择风格 ──
  selectStyle(e) {
    this.setData({ style: e.currentTarget.dataset.name });
  },

  // ── 选择平台 ──
  selectPlatform(e) {
    this.setData({ platform: e.currentTarget.dataset.name });
  },

  // ── 选择时长 ──
  selectDuration(e) {
    this.setData({ videoDuration: Number(e.currentTarget.dataset.value) });
  },

  // ── 生成 ──
  handleGenerate() {
    if (!app.globalData.token) {
      wx.navigateTo({ url: "/pages/index/index" });
      return;
    }
    if (this.data.generating || !this.data.canGenerate) return;

    this.setData({ generating: true });

    const taskId = this._uuid();
    const { activeTab, images, sellingPoints, style, platform, videoDuration } = this.data;

    const body = {
      task_id: taskId,
      images: images.map((i) => i.url),
      selling_points: sellingPoints,
      style,
      platform,
      output_types: [activeTab],
    };

    if (activeTab === "video") {
      body.video_duration = videoDuration;
      body.video_style = "dynamic";
      body.voice_option = "female_warm";
      body.scene_count = 6;
    }

    // 先跳转结果页，后台发请求
    wx.navigateTo({
      url: `/pages/result/result?taskId=${taskId}`,
    });

    wx.request({
      url: `${app.globalData.apiBaseURL}/generate`,
      method: "POST",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: body,
      complete: () => {
        this.setData({ generating: false });
      },
    });
  },

  _uuid() {
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      const v = c === "x" ? r : (r & 0x3) | 0x8;
      return v.toString(16);
    });
  },
});
