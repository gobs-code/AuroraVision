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
      { label: "材质工艺", icon: "craft" },
      { label: "核心功能", icon: "function" },
      { label: "使用场景", icon: "scene" },
      { label: "目标人群", icon: "audience" },
      { label: "规格参数", icon: "spec" },
      { label: "品牌优势", icon: "brand" },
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
      { name: "淘宝", size: "800×800", icon: "/assets/logos/taobao.png" },
      { name: "天猫", size: "800×800", icon: "/assets/logos/tmall.png" },
      { name: "京东", size: "800×800", icon: "/assets/logos/jd.png" },
      { name: "拼多多", size: "750×1000", icon: "/assets/logos/pinduoduo.png" },
      { name: "抖音", size: "800×800", icon: "/assets/logos/douyin.png" },
      { name: "小红书", size: "1242×1660", icon: "/assets/logos/xiaohongshu.png" },
      { name: "快手", size: "800×800", icon: "/assets/logos/kuaishou.png" },
      { name: "1688", size: "750×1000", icon: "/assets/logos/ali1688.png" },
      { name: "亚马逊", size: "1600×1600", icon: "/assets/logos/amazon.png" },
    ],
    platform: "淘宝",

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
      { name: "产品展示", desc: "环绕拍摄·产品特写", value: "product" },
      { name: "人物讲解", desc: "真人模特·手持展示", value: "presenter" },
    ],
    videoStyle: "product",
    voiceOptions: [
      { name: "温柔女声", value: "female_warm" },
      { name: "磁性男声", value: "male_deep" },
      { name: "活力少女", value: "female_young" },
      { name: "纯音乐", value: "bgm_only" },
    ],
    voiceOption: "female_warm",

    generating: false,
    canGenerate: false,
    analyzing: false,       // AI正在分析图片生成卖点
    analyzeProgress: 0,     // 进度条 0~100
  },

  _analyzeTask: null,       // 存储分析请求，用于中止
  _analyzeTimer: null,      // 进度条动画定时器

  onLoad() {
    const windowInfo = wx.getWindowInfo();
    const menuBtn = wx.getMenuButtonBoundingClientRect();
    const statusBarHeight = windowInfo.statusBarHeight;
    const menuBtnMarginTop = menuBtn.top - statusBarHeight;
    const navBarHeight = menuBtnMarginTop + menuBtn.height + menuBtnMarginTop;
    const navBarPaddingRight = windowInfo.windowWidth - menuBtn.left;
    const scrollHeight = windowInfo.windowHeight - statusBarHeight - navBarHeight;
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
    // 切换 tab 后，如果图片已上传且卖点为空，自动触发 AI 分析
    if (this.data.canGenerate && !this.data.analyzing && !this.data.sellingPoints) {
      this._autoAnalyze();
    }
  },

  openSidebar() {
    wx.navigateTo({ url: "/pages/profile/profile" });
  },

  // ── 登录检查 ──
  _checkLogin() {
    if (app.globalData.token) return true;
    wx.showModal({
      title: "请先登录",
      content: "该功能需要登录后使用",
      confirmText: "去登录",
      cancelText: "取消",
      success: (res) => {
        if (res.confirm) {
          wx.navigateTo({ url: "/pages/index/index" });
        }
      },
    });
    return false;
  },

  // ── 图片 ──
  chooseImage() {
    if (!this._checkLogin()) return;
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
      url: `${app.globalData.apiBaseURL}/upload`,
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
        } else if (res.statusCode === 401) {
          this.removeImage({ currentTarget: { dataset: { index } } });
          app.clearAuth();
          this.setData({ userInfo: null });
          wx.showModal({
            title: "登录已过期",
            content: "请重新登录后再上传图片",
            confirmText: "去登录",
            cancelText: "取消",
            success: (r) => {
              if (r.confirm) wx.navigateTo({ url: "/pages/index/index" });
            },
          });
        } else {
          wx.showToast({ title: "上传失败，请重试", icon: "none" });
          this.removeImage({ currentTarget: { dataset: { index } } });
        }
      },
      fail: () => {
        wx.showToast({ title: "网络异常，请重试", icon: "none" });
        this.removeImage({ currentTarget: { dataset: { index } } });
      },
    });
  },

  removeImage(e) {
    const idx = e.currentTarget.dataset.index;
    const images = [...this.data.images];
    images.splice(idx, 1);
    const update = { images };
    if (images.length === 0) {
      update.sellingPoints = "";
      this._abortAnalyze();
    }
    this.setData(update);
    this._updateCanGenerate();
  },

  _updateCanGenerate() {
    const { images } = this.data;
    const allDone = images.length > 0 && !images.some((i) => i.uploading);
    this.setData({ canGenerate: allDone });

    // 图片全部上传完成后，自动触发AI分析
    if (allDone && !this.data.analyzing && !this.data.sellingPoints) {
      this._autoAnalyze();
    }
  },

  // ── AI自动分析图片生成卖点（非阻塞，可中止）──
  _autoAnalyze() {
    const { images } = this.data;
    const urls = images.filter((i) => i.url).map((i) => i.url);
    if (!urls.length || !app.globalData.token) return;

    // 如果已有进行中的分析，先中止
    this._abortAnalyze();

    this.setData({ analyzing: true, analyzeProgress: 0 });
    this._startProgressAnim();

    this._analyzeTask = wx.request({
      url: `${app.globalData.apiBaseURL}/analyze-image`,
      method: "POST",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: { image_urls: urls },
      success: (res) => {
        if (res.statusCode === 200 && res.data.selling_points) {
          // 只在用户还没手动填写时自动填充
          if (!this.data.sellingPoints) {
            this.setData({ analyzeProgress: 100 });
            setTimeout(() => {
              this.setData({ sellingPoints: res.data.selling_points });
            }, 200);
          }
        }
      },
      complete: () => {
        this._stopProgressAnim();
        this._analyzeTask = null;
        this.setData({ analyzing: false, analyzeProgress: 0 });
      },
    });
  },

  // 中止正在进行的AI分析
  _abortAnalyze() {
    if (this._analyzeTask) {
      this._analyzeTask.abort();
      this._analyzeTask = null;
    }
    this._stopProgressAnim();
    this.setData({ analyzing: false, analyzeProgress: 0 });
  },

  // 模拟进度条动画（快起慢停，最高到90%等待真实完成）
  _startProgressAnim() {
    this._stopProgressAnim();
    let progress = 0;
    this._analyzeTimer = setInterval(() => {
      if (progress < 60) {
        progress += 8;        // 快速到60%
      } else if (progress < 85) {
        progress += 2;        // 中速到85%
      } else if (progress < 92) {
        progress += 0.5;      // 慢速到92%
      }
      // 卡在92%等待真实返回
      if (progress > 92) progress = 92;
      this.setData({ analyzeProgress: Math.round(progress) });
    }, 300);
  },

  _stopProgressAnim() {
    if (this._analyzeTimer) {
      clearInterval(this._analyzeTimer);
      this._analyzeTimer = null;
    }
  },

  // ── 输入 ──
  onSellingInput(e) { this.setData({ sellingPoints: e.detail.value }); },
  clearSellingPoints() {
    this.setData({ sellingPoints: "" });
  },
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
    if (!this._checkLogin()) return;
    if (this.data.generating || !this.data.canGenerate) return;

    // 如果AI文案还在生成中，直接丢弃
    if (this.data.analyzing) {
      this._abortAnalyze();
    }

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
      const plat = this.data.platforms.find((p) => p.name === platform);
      body.platform = plat ? `${plat.name}${plat.size}` : platform;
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

    wx.navigateTo({ url: `/pages/result/result?taskId=${taskId}&outputType=${activeTab}` });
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
