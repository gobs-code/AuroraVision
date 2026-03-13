/**
 * 生成页 - 选择页（Hub）+ 主图/详情页内联表单
 */
const app = getApp();

Page({
  data: {
    statusBarHeight: 0,
    navBarHeight: 0,
    navBarPaddingRight: 0,
    scrollHeight: 0,
    userInfo: null,

    // Tabs — 3 大类（短视频 | 商品主图 | 详情页）
    tabs: [
      { key: "short_video", label: "短视频", desc: "AI 智能生成电商短视频", badge: "热门" },
      { key: "main_image", label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
      { key: "detail_page", label: "详情页", desc: "AI 智能生成详情页模块" },
    ],
    activeTab: "short_video",
    currentDesc: "AI 智能生成电商短视频",

    // 视频类型卡片
    videoTypeCards: [
      { key: "product_video", icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], bg: "card-blue" },
      { key: "talking_head", icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], bg: "card-orange" },
      { key: "oral_broadcast", icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], bg: "card-green" },
      { key: "viral_clone", icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", bg: "card-pink" },
    ],

    // ══ 内联表单（商品主图 / 详情页共用）══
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

    // 图片预览
    previewVisible: false,
    previewUrls: [],
    previewCurrent: 0,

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

    // ── 生成状态 ──
    generating: false,
    canGenerate: false,
    analyzing: false,
    analyzeProgress: 0,
    btnTapped: false,
  },

  _analyzeTask: null,
  _analyzeTimer: null,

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
    this.setData({ userInfo, btnTapped: false });
    this.data.generating = false;
    if (app.globalData.token) app.validateToken(app.globalData.token);
  },

  // ══════ Tab 切换 ══════
  switchTab(e) {
    const key = e.currentTarget.dataset.key;
    const tab = this.data.tabs.find((t) => t.key === key);
    this.setData({ activeTab: key, currentDesc: tab?.desc || "" });
  },

  selectVideoType(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/generate-form/generate-form?sceneType=${key}` });
  },

  openSidebar() {
    wx.navigateTo({ url: "/pages/profile/profile" });
  },

  // ══════ 登录检查 ══════
  _checkLogin() {
    if (app.globalData.token) return true;
    wx.showModal({
      title: "请先登录",
      content: "该功能需要登录后使用",
      confirmText: "去登录",
      cancelText: "取消",
      success: (res) => {
        if (res.confirm) wx.navigateTo({ url: "/pages/index/index" });
      },
    });
    return false;
  },

  // ══════ 图片上传 ══════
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
          this._compressAndUpload(img.path, idx);
        });
      },
    });
  },

  _compressAndUpload(filePath, index) {
    wx.getImageInfo({
      src: filePath,
      success: (info) => {
        const needCompress = info.width > 1500 || info.height > 1500;
        if (!needCompress) {
          this._uploadImage(filePath, index);
          return;
        }
        wx.compressImage({
          src: filePath,
          quality: 80,
          compressedWidth: info.width > info.height ? Math.min(info.width, 2000) : undefined,
          compressedHeight: info.height >= info.width ? Math.min(info.height, 2000) : undefined,
          success: (comp) => {
            this.setData({ [`images[${index}].path`]: comp.tempFilePath });
            this._uploadImage(comp.tempFilePath, index);
          },
          fail: () => this._uploadImage(filePath, index),
        });
      },
      fail: () => this._uploadImage(filePath, index),
    });
  },

  _uploadImage(filePath, index, _retry = 0) {
    const MAX_RETRY = 3;
    // 首次超时给足 60s（冷启动可能慢），重试用 30s
    const timeout = _retry === 0 ? 60000 : 30000;
    // 重试间隔递增：1s → 2s → 3s
    const retryDelay = (_retry + 1) * 1000;

    wx.uploadFile({
      url: `${app.globalData.apiBaseURL}/upload`,
      filePath, name: "file",
      header: { Authorization: `Bearer ${app.globalData.token}` },
      timeout,
      success: (res) => {
        if (res.statusCode === 200) {
          try {
            const data = JSON.parse(res.data);
            this.setData({
              [`images[${index}].url`]: data.url,
              [`images[${index}].uploading`]: false,
            });
            this._updateCanGenerate();
          } catch (e) {
            console.error("[UPLOAD] JSON解析失败:", res.data);
            if (_retry < MAX_RETRY) {
              setTimeout(() => this._uploadImage(filePath, index, _retry + 1), retryDelay);
            } else {
              wx.showToast({ title: "上传失败，请重试", icon: "none" });
              this.removeImage({ currentTarget: { dataset: { index } } });
            }
          }
        } else if (res.statusCode === 401) {
          this.removeImage({ currentTarget: { dataset: { index } } });
          app.clearAuth();
          this.setData({ userInfo: null });
          wx.showModal({
            title: "登录已过期",
            content: "请重新登录后再上传图片",
            confirmText: "去登录",
            cancelText: "取消",
            success: (r) => { if (r.confirm) wx.navigateTo({ url: "/pages/index/index" }); },
          });
        } else if (_retry < MAX_RETRY) {
          console.warn(`[UPLOAD] 状态码${res.statusCode}，第${_retry + 1}次重试...`);
          setTimeout(() => this._uploadImage(filePath, index, _retry + 1), retryDelay);
        } else {
          wx.showToast({ title: "上传失败，请重试", icon: "none" });
          this.removeImage({ currentTarget: { dataset: { index } } });
        }
      },
      fail: (err) => {
        console.warn(`[UPLOAD] 网络异常(${_retry + 1}/${MAX_RETRY}):`, err.errMsg || err);
        if (_retry < MAX_RETRY) {
          setTimeout(() => this._uploadImage(filePath, index, _retry + 1), retryDelay);
        } else {
          wx.showToast({ title: "网络异常，请重试", icon: "none" });
          this.removeImage({ currentTarget: { dataset: { index } } });
        }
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

  previewImage(e) {
    const idx = e.currentTarget.dataset.index;
    const urls = this.data.images.map(i => i.path || i.url);
    if (urls.length > 0) {
      this.setData({ previewVisible: true, previewUrls: urls, previewCurrent: idx || 0 });
    }
  },
  onPreviewChange(e) { this.setData({ previewCurrent: e.detail.current }); },
  previewPrev() {
    if (this.data.previewCurrent > 0) this.setData({ previewCurrent: this.data.previewCurrent - 1 });
  },
  previewNext() {
    if (this.data.previewCurrent < this.data.previewUrls.length - 1) this.setData({ previewCurrent: this.data.previewCurrent + 1 });
  },
  closePreview() { this.setData({ previewVisible: false }); },

  // ══════ 卖点输入 ══════
  onSellingInput(e) { this.setData({ sellingPoints: e.detail.value }); },
  clearSellingPoints() { this.setData({ sellingPoints: "" }); },
  addTag(e) {
    const label = e.currentTarget.dataset.label;
    const sp = this.data.sellingPoints;
    this.setData({ sellingPoints: sp + (sp ? "，" : "") + label + "：" });
  },

  // ══════ 主图选项 ══════
  selectStyle(e) { this.setData({ style: e.currentTarget.dataset.name }); },
  selectPlatform(e) { this.setData({ platform: e.currentTarget.dataset.name }); },

  // ══════ 详情页选项 ══════
  selectDetailLayout(e) { this.setData({ detailLayout: e.currentTarget.dataset.value }); },
  toggleDetailModule(e) {
    const idx = e.currentTarget.dataset.index;
    this.setData({ [`detailModules[${idx}].checked`]: !this.data.detailModules[idx].checked });
  },
  selectDetailTone(e) { this.setData({ detailTone: e.currentTarget.dataset.value }); },

  // ══════ 生成状态 ══════
  _updateCanGenerate() {
    const { images } = this.data;
    const allDone = images.length > 0 && !images.some((i) => i.uploading);
    this.setData({ canGenerate: allDone });
    if (allDone && !this.data.analyzing && !this.data.sellingPoints) {
      this._autoAnalyze();
    }
  },

  // ══════ AI 自动识别卖点 ══════
  _autoAnalyze() {
    const urls = this.data.images.filter((i) => i.url).map((i) => i.url);
    if (!urls.length || !app.globalData.token) return;
    this._abortAnalyze();
    this.setData({ analyzing: true, analyzeProgress: 0 });
    this._startProgressAnim();
    this._analyzeTask = wx.request({
      url: `${app.globalData.apiBaseURL}/analyze-image`,
      method: "POST",
      header: { "Content-Type": "application/json", Authorization: `Bearer ${app.globalData.token}` },
      data: { image_urls: urls },
      success: (res) => {
        if (res.statusCode === 200 && res.data.selling_points && !this.data.sellingPoints) {
          this.setData({ analyzeProgress: 100 });
          setTimeout(() => { this.setData({ sellingPoints: res.data.selling_points }); }, 200);
        }
      },
      complete: () => {
        this._stopProgressAnim();
        this._analyzeTask = null;
        this.setData({ analyzing: false, analyzeProgress: 0 });
      },
    });
  },

  _abortAnalyze() {
    if (this._analyzeTask) { this._analyzeTask.abort(); this._analyzeTask = null; }
    this._stopProgressAnim();
    this.setData({ analyzing: false, analyzeProgress: 0 });
  },

  _startProgressAnim() {
    this._stopProgressAnim();
    let progress = 0;
    this._analyzeTimer = setInterval(() => {
      if (progress < 60) progress += 8;
      else if (progress < 85) progress += 2;
      else if (progress < 92) progress += 0.5;
      if (progress > 92) progress = 92;
      this.setData({ analyzeProgress: Math.round(progress) });
    }, 300);
  },

  _stopProgressAnim() {
    if (this._analyzeTimer) { clearInterval(this._analyzeTimer); this._analyzeTimer = null; }
  },

  // ══════ 生成 ══════
  handleGenerate() {
    if (!this._checkLogin()) return;
    if (this.data.generating || !this.data.canGenerate) return;
    this.data.generating = true;

    const taskId = this._uuid();
    const sceneType = this.data.activeTab; // main_image or detail_page

    wx.vibrateShort({ type: "light" });
    wx.navigateTo({ url: `/pages/result/result?taskId=${taskId}&outputType=${sceneType}` });

    setTimeout(() => {
      this.setData({ btnTapped: true });
      if (this.data.analyzing) this._abortAnalyze();

      const { images, sellingPoints, style, platform, detailLayout, detailModules, detailTone } = this.data;
      const body = {
        task_id: taskId,
        images: images.map((i) => i.url),
        selling_points: sellingPoints,
        scene_type: sceneType,
      };

      if (sceneType === "main_image") {
        body.output_types = ["main_image"];
        body.style = style;
        const plat = this.data.platforms.find((p) => p.name === platform);
        body.platform = plat ? `${plat.name}${plat.size}` : platform;
      } else if (sceneType === "detail_page") {
        body.output_types = ["detail_page"];
        body.detail_layout = detailLayout;
        body.detail_modules = detailModules.filter((m) => m.checked).map((m) => m.value);
        body.detail_tone = detailTone;
      }

      wx.request({
        url: `${app.globalData.apiBaseURL}/generate`,
        method: "POST",
        header: { "Content-Type": "application/json", Authorization: `Bearer ${app.globalData.token}` },
        data: body,
        complete: () => { this.data.generating = false; },
      });
    }, 0);
  },

  // ── 分享 ──
  onShareAppMessage() {
    return { title: "巨量视界 AI — AI 一键生成电商主图/详情页/短视频", path: "/pages/index/index" };
  },
  onShareTimeline() {
    return { title: "巨量视界 AI — AI 电商内容生成平台" };
  },

  _uuid() {
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
    });
  },
});
