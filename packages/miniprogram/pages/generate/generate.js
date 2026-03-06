/**
 * 生成页 - 原生实现
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    navBarHeight: 0,
    navBarPaddingRight: 0,
    scrollHeight: 0,
    userInfo: null,

    // Tabs
    tabs: [
      { key: "main_image", label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
      { key: "detail_page", label: "详情页", desc: "AI 智能生成详情页模块" },
      { key: "video", label: "短视频", desc: "AI 生成产品展示视频", badge: "热门" },
    ],
    activeTab: "main_image",
    currentDesc: "AI 一键生成 5 套电商主图",

    // 通用：图片上传
    images: [],
    sellingPoints: "",
    quickTags: [
      { label: "材质工艺", emoji: "🔧" },
      { label: "核心功能", emoji: "⚡" },
      { label: "使用场景", emoji: "🏠" },
      { label: "目标人群", emoji: "👥" },
      { label: "规格参数", emoji: "📐" },
    ],

    // ── 主图专属 ──
    styles: [
      { name: "简约白底", desc: "干净专业", color: "#f8f8f8" },
      { name: "场景化", desc: "生活氛围", color: "#fef3c7" },
      { name: "轻奢感", desc: "高端质感", color: "#374151" },
      { name: "渐变色", desc: "时尚现代", color: "#ddd6fe" },
      { name: "自然清新", desc: "户外自然", color: "#d1fae5" },
    ],
    style: "简约白底",
    platforms: [
      "淘宝800×800", "天猫800×800", "京东800×800",
      "拼多多750×1000", "抖音800×800", "小红书1242×1660",
      "快手800×800", "1688 750×1000", "亚马逊1600×1600",
    ],
    platform: "淘宝800×800",

    // ── 详情页专属 ──
    detailLayouts: [
      { name: "标准竖版", desc: "适合淘宝京东", value: "vertical" },
      { name: "横版卡片", desc: "适合小红书", value: "card" },
      { name: "长图拼接", desc: "适合拼多多", value: "long" },
    ],
    detailLayout: "vertical",
    detailModules: [
      { label: "产品展示", value: "showcase", checked: true },
      { label: "参数规格", value: "specs", checked: true },
      { label: "使用场景", value: "scene", checked: false },
      { label: "对比优势", value: "compare", checked: false },
      { label: "用户好评", value: "reviews", checked: false },
      { label: "品牌故事", value: "brand", checked: false },
    ],
    detailTones: [
      { name: "专业商务", value: "professional" },
      { name: "温暖亲和", value: "warm" },
      { name: "年轻潮流", value: "trendy" },
      { name: "简约高级", value: "minimal" },
    ],
    detailTone: "professional",

    // ── 视频专属 ──
    durations: [
      { value: 15, label: "15s", desc: "快节奏种草" },
      { value: 30, label: "30s", desc: "标准推荐" },
      { value: 60, label: "60s", desc: "深度展示" },
    ],
    videoDuration: 30,
    videoStyles: [
      { name: "动感展示", desc: "镜头切换+特效", value: "dynamic" },
      { name: "沉浸叙事", desc: "场景化故事感", value: "narrative" },
      { name: "快闪种草", desc: "快节奏信息流", value: "flash" },
    ],
    videoStyle: "dynamic",
    voiceOptions: [
      { name: "温柔女声", value: "female_warm" },
      { name: "磁性男声", value: "male_deep" },
      { name: "活力少女", value: "female_young" },
      { name: "纯音乐", value: "bgm_only" },
    ],
    voiceOption: "female_warm",

    generating: false,
    canGenerate: false,
  },

  onLoad() {
    if (!app.globalData.token) {
      wx.reLaunch({ url: "/pages/index/index" });
      return;
    }
    const sysInfo = wx.getSystemInfoSync();
    const menuBtn = wx.getMenuButtonBoundingClientRect();
    const statusBarHeight = sysInfo.statusBarHeight;
    const menuBtnMarginTop = menuBtn.top - statusBarHeight;
    const navBarHeight = menuBtnMarginTop + menuBtn.height + menuBtnMarginTop;
    const navBarPaddingRight = sysInfo.windowWidth - menuBtn.left;
    const scrollHeight = sysInfo.windowHeight - statusBarHeight - navBarHeight;
    this.setData({ statusBarHeight, navBarHeight, navBarPaddingRight, scrollHeight });
  },

  onShow() {
    const userInfo = app.globalData.userInfo || wx.getStorageSync("userInfo");
    this.setData({ userInfo });
    if (app.globalData.token) app.validateToken(app.globalData.token);
  },

  switchTab(e) {
    const key = e.currentTarget.dataset.key;
    const tab = this.data.tabs.find((t) => t.key === key);
    this.setData({ activeTab: key, currentDesc: tab?.desc || "" });
  },

  openSidebar() {
    wx.navigateTo({ url: "/pages/profile/profile" });
  },

  // ── 图片 ──
  chooseImage() {
    const remaining = 5 - this.data.images.length;
    if (remaining <= 0) return;
    wx.chooseMedia({
      count: remaining,
      mediaType: ["image"],
      sourceType: ["album", "camera"],
      success: (res) => {
        const newImages = res.tempFiles.map((f) => ({
          path: f.tempFilePath, url: "", uploading: true,
        }));
        this.setData({ images: [...this.data.images, ...newImages] });
        this._updateCanGenerate();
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
      filePath, name: "file",
      header: { Authorization: `Bearer ${app.globalData.token}` },
      success: (res) => {
        if (res.statusCode === 200) {
          const data = JSON.parse(res.data);
          this.setData({
            [`images[${index}].url`]: data.url,
            [`images[${index}].uploading`]: false,
          });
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
    this.setData({ canGenerate: images.length > 0 && !images.some((i) => i.uploading) });
  },

  // ── 输入 ──
  onSellingInput(e) { this.setData({ sellingPoints: e.detail.value }); },
  addTag(e) {
    const label = e.currentTarget.dataset.label;
    const sp = this.data.sellingPoints;
    this.setData({ sellingPoints: sp + (sp ? "，" : "") + label + "：" });
  },

  // ── 主图选项 ──
  selectStyle(e) { this.setData({ style: e.currentTarget.dataset.name }); },
  selectPlatform(e) { this.setData({ platform: e.currentTarget.dataset.name }); },

  // ── 详情页选项 ──
  selectDetailLayout(e) { this.setData({ detailLayout: e.currentTarget.dataset.value }); },
  toggleDetailModule(e) {
    const idx = e.currentTarget.dataset.index;
    const key = `detailModules[${idx}].checked`;
    this.setData({ [key]: !this.data.detailModules[idx].checked });
  },
  selectDetailTone(e) { this.setData({ detailTone: e.currentTarget.dataset.value }); },

  // ── 视频选项 ──
  selectDuration(e) { this.setData({ videoDuration: Number(e.currentTarget.dataset.value) }); },
  selectVideoStyle(e) { this.setData({ videoStyle: e.currentTarget.dataset.value }); },
  selectVoice(e) { this.setData({ voiceOption: e.currentTarget.dataset.value }); },

  // ── 生成 ──
  handleGenerate() {
    if (!app.globalData.token) { wx.navigateTo({ url: "/pages/index/index" }); return; }
    if (this.data.generating || !this.data.canGenerate) return;
    this.setData({ generating: true });

    const taskId = this._uuid();
    const { activeTab, images, sellingPoints, style, platform,
            videoDuration, videoStyle, voiceOption,
            detailLayout, detailModules, detailTone } = this.data;

    const body = {
      task_id: taskId,
      images: images.map((i) => i.url),
      selling_points: sellingPoints,
      output_types: [activeTab],
    };

    if (activeTab === "main_image") {
      body.style = style;
      body.platform = platform;
    } else if (activeTab === "detail_page") {
      body.detail_layout = detailLayout;
      body.detail_modules = detailModules.filter((m) => m.checked).map((m) => m.value);
      body.detail_tone = detailTone;
    } else if (activeTab === "video") {
      body.video_duration = videoDuration;
      body.video_style = videoStyle;
      body.voice_option = voiceOption;
      body.scene_count = 6;
    }

    wx.navigateTo({ url: `/pages/result/result?taskId=${taskId}` });
    wx.request({
      url: `${app.globalData.apiBaseURL}/generate`,
      method: "POST",
      header: { "Content-Type": "application/json", Authorization: `Bearer ${app.globalData.token}` },
      data: body,
      complete: () => { this.setData({ generating: false }); },
    });
  },

  _uuid() {
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
    });
  },
});
