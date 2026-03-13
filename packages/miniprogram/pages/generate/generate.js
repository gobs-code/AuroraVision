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

    // Tabs — 3 大类（短视频 | 商品主图 | 详情页）
    tabs: [
      { key: "short_video", label: "短视频", desc: "AI 智能生成电商短视频", badge: "热门" },
      { key: "main_image", label: "商品主图", desc: "AI 一键生成 5 套电商主图" },
      { key: "detail_page", label: "详情页", desc: "AI 智能生成详情页模块" },
    ],
    activeTab: "short_video",
    activeVideoType: "",  // 选中的视频子类型：product_video / talking_head / oral_broadcast / viral_clone
    currentDesc: "AI 智能生成电商短视频",

    // 视频类型卡片
    videoTypeCards: [
      { key: "product_video", icon: "📷", title: "产品展示", desc: "AI 自动生成环绕拍摄·产品特写视频", tags: ["多角度展示", "场景自选", "智能配音"], bg: "card-blue" },
      { key: "talking_head", icon: "🎤", title: "人物讲解", desc: "AI 生成真人模特手持展示讲解视频", tags: ["自动脚本", "多种人设", "展示方式"], bg: "card-orange" },
      { key: "oral_broadcast", icon: "🎙️", title: "口播视频", desc: "AI 配音+字幕·纯语音讲解产品视频", tags: ["智能配音", "自动字幕", "多语言"], bg: "card-green" },
      { key: "viral_clone", icon: "✨", title: "爆款复刻", desc: "分析爆款视频结构·AI 一键复刻同款效果", tags: ["智能分镜", "一键复刻", "风格迁移"], badge: "HOT", bg: "card-pink" },
    ],

    // 图片预览
    previewVisible: false,
    previewUrls: [],
    previewCurrent: 0,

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

    // ── 多模态输入 ──
    referenceLink: "",
    referenceVideoUrl: "",
    linkParsing: false,

    // ── 带货视频：拍摄模式 ──
    productVideoModes: [
      { value: "rotate_360", label: "360°旋转", desc: "多角度全方位展示" },
      { value: "closeup", label: "产品特写", desc: "放大细节展示质感" },
      { value: "feature_demo", label: "功能演示", desc: "动态演示产品功能" },
      { value: "lifestyle", label: "场景化展示", desc: "生活场景中展示" },
      { value: "unboxing", label: "开箱展示", desc: "模拟开箱拆封过程" },
    ],
    productVideoMode: "rotate_360",

    // ── 口播视频：数字人形象 ──
    avatarOptions: [
      { key: "model_female_01", label: "职业女性", desc: "专业干练" },
      { key: "model_female_02", label: "时尚达人", desc: "潮流种草" },
      { key: "model_male_01", label: "专业男士", desc: "稳重可靠" },
      { key: "model_foreign_01", label: "外籍模特", desc: "跨境电商" },
    ],
    avatarType: "model_female_01",

    // ── 口播视频：情绪 ──
    emotionOptions: [
      { key: "joyful", label: "喜悦" },
      { key: "professional", label: "专业" },
      { key: "urgent", label: "紧迫" },
      { key: "gentle", label: "温柔" },
      { key: "exciting", label: "激昂" },
      { key: "warm", label: "温暖" },
    ],
    voiceEmotion: "professional",

    // ── 口播视频：语言 ──
    languageOptions: [
      { key: "zh", label: "中文" },
      { key: "en", label: "English" },
      { key: "es", label: "Español" },
      { key: "ja", label: "日本語" },
      { key: "ko", label: "한국어" },
      { key: "yue", label: "粤语" },
    ],
    targetLanguage: "zh",

    // ── 口播视频（纯语音）：配音风格 ──
    oralVoiceStyles: [
      { value: "female_warm", label: "温柔女声", desc: "亲和力强" },
      { value: "male_deep", label: "磁性男声", desc: "稳重专业" },
      { value: "female_young", label: "活力少女", desc: "年轻活泼" },
      { value: "male_young", label: "阳光男声", desc: "清新自然" },
    ],
    oralVoiceStyle: "female_warm",
    // 口播视频：脚本
    oralScriptSegments: [
      { key: "hook", label: "开场钩子", icon: "🪝", placeholder: "还在为选XX发愁吗？今天推荐一款...", content: "", enabled: true },
      { key: "intro", label: "产品介绍", icon: "📦", placeholder: "这款产品采用XXX材质，具有...", content: "", enabled: true },
      { key: "selling", label: "核心卖点", icon: "⭐", placeholder: "最大的亮点在于...其次...", content: "", enabled: true },
      { key: "closing", label: "结尾促单", icon: "🛒", placeholder: "现在下单立享优惠，数量有限...", content: "", enabled: true },
    ],

    // ── 品类增强 ──
    categoryOptions: [
      { key: "clothing", label: "服装鞋帽" },
      { key: "beauty", label: "美妆护肤" },
      { key: "food", label: "食品饮料" },
      { key: "electronics", label: "3C数码" },
      { key: "home", label: "家居家纺" },
      { key: "jewelry", label: "珠宝首饰" },
      { key: "other", label: "其他" },
    ],
    qualityCategory: "",

    // ── 适用平台（视频）──
    videoPlatforms: [
      { key: "douyin", label: "抖音", ratio: "9:16" },
      { key: "kuaishou", label: "快手", ratio: "9:16" },
      { key: "xiaohongshu", label: "小红书", ratio: "9:16" },
      { key: "wechat_video", label: "视频号", ratio: "9:16" },
      { key: "tiktok", label: "TikTok", ratio: "9:16" },
    ],
    videoPlatform: "douyin",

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

    // ── 视频时长 ──
    durations: [
      { value: 15, label: "15s", desc: "快节奏种草" },
      { value: 30, label: "30s", desc: "标准推荐" },
      { value: 60, label: "60s", desc: "深度展示" },
    ],
    videoDuration: 30,

    // ── 口播视频：脚本分段 ──
    scriptFilling: false,
    scriptFilledIdx: -1,
    scriptSegments: [
      { key: "opening", label: "开场白", icon: "👋", placeholder: "嗨～大家好，今天给大家分享一款超好用的...", content: "", enabled: true },
      { key: "intro", label: "产品介绍", icon: "📦", placeholder: "这是一款XXX材质的...", content: "", enabled: true },
      { key: "highlights", label: "卖点讲解", icon: "⭐", placeholder: "它最大的亮点就是...第二个优点是...", content: "", enabled: true },
      { key: "demo", label: "使用演示", icon: "🤲", placeholder: "我来给大家演示一下，你看这个...", content: "", enabled: false },
      { key: "closing", label: "结尾引导", icon: "🛒", placeholder: "喜欢的宝宝赶紧拍，今天还有优惠...", content: "", enabled: true },
    ],
    presenterStyles: [
      { name: "手持展示", desc: "手持产品近距离展示", value: "handheld", icon: "🤳" },
      { name: "桌面讲解", desc: "桌面摆放正面讲解", value: "desktop", icon: "🖥️" },
      { name: "半身出镜", desc: "半身入镜自然展示", value: "halfbody", icon: "🧑" },
    ],
    presenterStyle: "handheld",

    // ── 各场景独立图片存储 ──
    productVideoModeImages: [],
    talkingHeadModeImages: [],
    cloneModeImages: [],

    // ── 爆款复刻专属 ──
    cloneVideoUrl: "",
    cloneUploadId: "",
    cloneUploadName: "",
    cloneAnalyzing: false,
    cloneAnalyzed: false,
    cloneTaskId: "",
    cloneShots: [],
    cloneTotalShots: 0,
    cloneEstimatedCredits: 0,
    cloneProductImages: [],
    cloneSceneStyle: "简约白底",
    voiceOptions: [
      { name: "温柔女声", value: "female_warm" },
      { name: "磁性男声", value: "male_deep" },
      { name: "活力少女", value: "female_young" },
      { name: "纯音乐", value: "bgm_only" },
    ],
    voiceOption: "female_warm",

    generating: false,
    canGenerate: false,
    analyzing: false,
    analyzeProgress: 0,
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

  switchTab(e) {
    const key = e.currentTarget.dataset.key;
    const tab = this.data.tabs.find((t) => t.key === key);
    const update = { activeTab: key, currentDesc: tab?.desc || "" };

    // 切换父级 tab 时，清空视频子类型选择
    if (key !== "short_video") {
      update.activeVideoType = "";
    } else {
      // 回到短视频 tab 时，如果之前有选中的视频子类型则保留，否则清空
      if (this.data.activeTab !== "short_video") {
        update.activeVideoType = "";
      }
    }

    const oldVideoType = this.data.activeVideoType;

    // 离开视频模式时保存图片
    if (oldVideoType === "product_video") {
      update.productVideoModeImages = [...this.data.images];
    } else if (oldVideoType === "talking_head") {
      update.talkingHeadModeImages = [...this.data.images];
    }

    this.setData(update);
    if (this.data.canGenerate && !this.data.analyzing && !this.data.sellingPoints) {
      this._autoAnalyze();
    }
  },

  selectVideoType(e) {
    const key = e.currentTarget.dataset.key;
    const oldVideoType = this.data.activeVideoType;
    const update = { activeVideoType: key };

    // 离开旧视频模式时保存图片
    if (oldVideoType === "product_video") {
      update.productVideoModeImages = [...this.data.images];
    } else if (oldVideoType === "talking_head") {
      update.talkingHeadModeImages = [...this.data.images];
    }

    // 切到新视频模式时恢复图片
    if (key === "product_video") {
      update.images = [...(this.data.productVideoModeImages || [])];
    } else if (key === "talking_head") {
      update.images = [...(this.data.talkingHeadModeImages || [])];
    }

    this.setData(update);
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
          compressedWidth: info.width > info.height
            ? Math.min(info.width, 2000)
            : undefined,
          compressedHeight: info.height >= info.width
            ? Math.min(info.height, 2000)
            : undefined,
          success: (comp) => {
            this.setData({ [`images[${index}].path`]: comp.tempFilePath });
            this._uploadImage(comp.tempFilePath, index);
          },
          fail: () => {
            this._uploadImage(filePath, index);
          },
        });
      },
      fail: () => {
        this._uploadImage(filePath, index);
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

  previewImage(e) {
    const idx = e.currentTarget.dataset.index;
    const { images } = this.data;
    const urls = images.map(i => i.path || i.url);
    if (urls.length > 0) {
      this.setData({
        previewVisible: true,
        previewUrls: urls,
        previewCurrent: idx || 0,
      });
    }
  },

  onPreviewChange(e) {
    this.setData({ previewCurrent: e.detail.current });
  },

  previewPrev() {
    const { previewCurrent } = this.data;
    if (previewCurrent > 0) {
      this.setData({ previewCurrent: previewCurrent - 1 });
    }
  },

  previewNext() {
    const { previewCurrent, previewUrls } = this.data;
    if (previewCurrent < previewUrls.length - 1) {
      this.setData({ previewCurrent: previewCurrent + 1 });
    }
  },

  closePreview() {
    this.setData({ previewVisible: false });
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

    if (allDone && !this.data.analyzing) {
      if (this.data.activeVideoType === "talking_head") {
        const hasContent = this.data.scriptSegments.some(s => s.content);
        if (!hasContent) this._autoAnalyzeScript();
      } else if (!this.data.sellingPoints) {
        this._autoAnalyze();
      }
    }
  },

  // ── AI自动分析图片生成卖点（非阻塞，可中止）──
  _autoAnalyze() {
    const { images } = this.data;
    const urls = images.filter((i) => i.url).map((i) => i.url);
    if (!urls.length || !app.globalData.token) return;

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

  _abortAnalyze() {
    if (this._analyzeTask) {
      this._analyzeTask.abort();
      this._analyzeTask = null;
    }
    this._stopProgressAnim();
    this.setData({ analyzing: false, analyzeProgress: 0 });
  },

  _startProgressAnim() {
    this._stopProgressAnim();
    let progress = 0;
    this._analyzeTimer = setInterval(() => {
      if (progress < 60) {
        progress += 8;
      } else if (progress < 85) {
        progress += 2;
      } else if (progress < 92) {
        progress += 0.5;
      }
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

  // ── AI自动分析图片 → 生成讲解脚本（分段填充 + 动画）──
  _autoAnalyzeScript() {
    const { images } = this.data;
    const urls = images.filter((i) => i.url).map((i) => i.url);
    if (!urls.length || !app.globalData.token) return;

    this._abortAnalyze();
    this.setData({ analyzing: true, analyzeProgress: 0, scriptFilling: false, scriptFilledIdx: -1 });
    this._startProgressAnim();

    this._analyzeTask = wx.request({
      url: `${app.globalData.apiBaseURL}/analyze-image`,
      method: "POST",
      header: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${app.globalData.token}`,
      },
      data: { image_urls: urls, mode: "presenter_script" },
      success: (res) => {
        if (res.statusCode === 200) {
          this.setData({ analyzeProgress: 100 });
          const sp = res.data.selling_points || "";
          const scriptData = res.data.script_segments || null;
          setTimeout(() => {
            this._fillSegmentsCascade(sp, scriptData);
          }, 300);
        }
      },
      complete: () => {
        this._stopProgressAnim();
        this._analyzeTask = null;
        if (!this.data.scriptFilling) {
          this.setData({ analyzing: false, analyzeProgress: 0 });
        }
      },
    });
  },

  _fillSegmentsCascade(sellingPoints, scriptData) {
    const segments = [...this.data.scriptSegments];
    const enabledSegs = segments.filter(s => s.enabled);

    let fillMap = {};
    if (scriptData && typeof scriptData === "object") {
      fillMap = scriptData;
    } else if (sellingPoints) {
      const points = sellingPoints.split(/[,，;；\n]+/).filter(Boolean);
      fillMap = {
        opening: `大家好，今天给大家推荐一款好物`,
        intro: points.slice(0, 2).join("，"),
        highlights: points.slice(2, -1).map((p, i) => `${i + 1}. ${p.trim()}`).join("\n") || points.join("，"),
        closing: `喜欢的朋友赶紧下单，数量有限`,
      };
    }

    this.setData({ scriptFilling: true, scriptFilledIdx: -1, analyzing: false, analyzeProgress: 0 });

    let delay = 0;
    const segKeys = enabledSegs.map(s => s.key);

    segKeys.forEach((key, i) => {
      const content = fillMap[key] || "";
      if (!content) return;

      delay += 400;
      setTimeout(() => {
        this.setData({ scriptFilledIdx: i });

        const segIdx = segments.findIndex(s => s.key === key);
        if (segIdx < 0) return;

        let charIdx = 0;
        const chars = content.split("");
        const typeTimer = setInterval(() => {
          charIdx += 2;
          if (charIdx >= chars.length) {
            clearInterval(typeTimer);
            segments[segIdx].content = content;
            this.setData({ scriptSegments: [...segments] });
            if (i === segKeys.length - 1) {
              setTimeout(() => {
                this.setData({ scriptFilling: false, scriptFilledIdx: -1 });
              }, 300);
            }
          } else {
            segments[segIdx].content = chars.slice(0, charIdx).join("");
            this.setData({ scriptSegments: [...segments] });
          }
        }, 30);
      }, delay);
    });

    if (delay === 0) {
      this.setData({ scriptFilling: false, scriptFilledIdx: -1 });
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

  // ── 多模态输入 ──
  onReferenceLinkInput(e) { this.setData({ referenceLink: e.detail.value }); },
  onReferenceVideoUrlInput(e) { this.setData({ referenceVideoUrl: e.detail.value }); },

  // ── 带货视频选项 ──
  selectProductVideoMode(e) { this.setData({ productVideoMode: e.currentTarget.dataset.value }); },

  // ── 人物讲解选项 ──
  selectAvatarType(e) { this.setData({ avatarType: e.currentTarget.dataset.key }); },
  selectVoiceEmotion(e) { this.setData({ voiceEmotion: e.currentTarget.dataset.key }); },
  selectTargetLanguage(e) { this.setData({ targetLanguage: e.currentTarget.dataset.key }); },

  // ── 口播视频选项 ──
  selectOralVoiceStyle(e) { this.setData({ oralVoiceStyle: e.currentTarget.dataset.value }); },
  onOralSegmentInput(e) {
    const { idx } = e.currentTarget.dataset;
    const segments = [...this.data.oralScriptSegments];
    segments[idx].content = e.detail.value;
    this.setData({ oralScriptSegments: segments });
  },
  toggleOralSegment(e) {
    const { idx } = e.currentTarget.dataset;
    const segments = [...this.data.oralScriptSegments];
    segments[idx].enabled = !segments[idx].enabled;
    if (!segments[idx].enabled) segments[idx].content = "";
    this.setData({ oralScriptSegments: segments });
  },

  // ── 品类增强 ──
  selectQualityCategory(e) {
    const key = e.currentTarget.dataset.key;
    this.setData({ qualityCategory: this.data.qualityCategory === key ? "" : key });
  },

  // ── 适用平台（视频）──
  selectVideoPlatform(e) { this.setData({ videoPlatform: e.currentTarget.dataset.key }); },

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
  selectVoice(e) { this.setData({ voiceOption: e.currentTarget.dataset.value }); },
  selectPresenterStyle(e) { this.setData({ presenterStyle: e.currentTarget.dataset.value }); },

  // ── 讲解脚本分段 ──
  onScriptSegmentInput(e) {
    const { idx } = e.currentTarget.dataset;
    const segments = [...this.data.scriptSegments];
    segments[idx].content = e.detail.value;
    this.setData({ scriptSegments: segments });
  },
  toggleScriptSegment(e) {
    const { idx } = e.currentTarget.dataset;
    const segments = [...this.data.scriptSegments];
    segments[idx].enabled = !segments[idx].enabled;
    if (!segments[idx].enabled) segments[idx].content = "";
    this.setData({ scriptSegments: segments });
  },
  autoFillScript() {
    const sp = this.data.sellingPoints;
    if (!sp) return;
    const points = sp.split(/[,，;；\n]+/).filter(Boolean);
    const segments = [...this.data.scriptSegments];
    const hlIdx = segments.findIndex(s => s.key === "highlights");
    if (hlIdx >= 0 && !segments[hlIdx].content) {
      segments[hlIdx].content = points.map((p, i) => `${i + 1}. ${p.trim()}`).join("\n");
      segments[hlIdx].enabled = true;
    }
    this.setData({ scriptSegments: segments });
  },

  // ── 爆款复刻 ──
  onCloneUrlInput(e) {
    this.setData({ cloneVideoUrl: e.detail.value });
  },

  chooseCloneVideo() {
    if (!this._checkLogin()) return;
    wx.chooseMedia({
      count: 1,
      mediaType: ["video"],
      sourceType: ["album"],
      maxDuration: 120,
      success: (res) => {
        const file = res.tempFiles[0];
        this.setData({ cloneUploadName: "上传中..." });
        wx.uploadFile({
          url: `${app.globalData.apiBaseURL}/upload-video`,
          filePath: file.tempFilePath,
          name: "file",
          header: { Authorization: `Bearer ${app.globalData.token}` },
          success: (uploadRes) => {
            if (uploadRes.statusCode === 200) {
              const data = JSON.parse(uploadRes.data);
              this.setData({
                cloneUploadId: data.file_id,
                cloneUploadName: data.filename || "视频已上传",
              });
            } else {
              wx.showToast({ title: "上传失败", icon: "none" });
              this.setData({ cloneUploadName: "" });
            }
          },
          fail: () => {
            wx.showToast({ title: "上传失败", icon: "none" });
            this.setData({ cloneUploadName: "" });
          },
        });
      },
    });
  },

  clearCloneVideo() {
    this.setData({
      cloneVideoUrl: "", cloneUploadId: "", cloneUploadName: "",
      cloneAnalyzed: false, cloneShots: [], cloneTaskId: "",
    });
  },

  startCloneAnalysis() {
    if (!this._checkLogin()) return;
    if (!this.data.cloneVideoUrl && !this.data.cloneUploadId) {
      wx.showToast({ title: "请输入视频链接或上传视频", icon: "none" });
      return;
    }
    const taskId = this._uuid();
    this.setData({
      cloneAnalyzing: true, cloneAnalyzed: false,
      cloneTaskId: taskId, cloneShots: [],
    });

    wx.request({
      url: `${app.globalData.apiBaseURL}/video-clone/analyze`,
      method: "POST",
      header: { "Content-Type": "application/json", Authorization: `Bearer ${app.globalData.token}` },
      data: {
        task_id: taskId,
        video_url: this.data.cloneVideoUrl || undefined,
        upload_id: this.data.cloneUploadId || undefined,
      },
      success: (res) => {
        if (res.statusCode === 200) {
          this._pollCloneAnalysis(res.data.task_id);
        } else {
          this.setData({ cloneAnalyzing: false });
          wx.showToast({ title: res.data?.detail || "分析失败", icon: "none" });
        }
      },
      fail: () => {
        this.setData({ cloneAnalyzing: false });
        wx.showToast({ title: "网络错误", icon: "none" });
      },
    });
  },

  _pollCloneAnalysis(taskId) {
    const poll = () => {
      wx.request({
        url: `${app.globalData.apiBaseURL}/video-clone/analyze/${taskId}`,
        header: { Authorization: `Bearer ${app.globalData.token}` },
        success: (res) => {
          const d = res.data;
          if (d.status === "analyzed") {
            const baseURL = app.globalData.apiBaseURL.replace("/api", "");
            const shots = (d.shots || []).map(shot => {
              if (shot.frame_url && !shot.frame_url.startsWith("http")) {
                shot.frame_url = `${baseURL}${shot.frame_url}`;
              }
              return shot;
            });
            this.setData({
              cloneAnalyzing: false,
              cloneAnalyzed: true,
              cloneShots: shots,
              cloneTotalShots: d.total_shots || 0,
              cloneEstimatedCredits: d.estimated_credits || 0,
            });
          } else if (d.status === "failed") {
            this.setData({ cloneAnalyzing: false });
            wx.showToast({ title: d.message || "分析失败", icon: "none" });
          } else {
            setTimeout(poll, 2000);
          }
        },
        fail: () => { setTimeout(poll, 3000); },
      });
    };
    poll();
  },

  selectCloneSceneStyle(e) {
    this.setData({ cloneSceneStyle: e.currentTarget.dataset.name });
  },

  onCloneFrameError(e) {
    const idx = e.currentTarget.dataset.idx;
    const key = `cloneShots[${idx}]._loadErr`;
    this.setData({ [key]: true });
  },

  handleCloneGenerate() {
    if (!this._checkLogin()) return;
    if (!this.data.cloneAnalyzed || !this.data.cloneTaskId) return;
    if (this.data.generating) return;
    this.data.generating = true;

    const taskId = this.data.cloneTaskId;
    wx.vibrateShort({ type: "light" });
    wx.navigateTo({ url: `/pages/result/result?taskId=${taskId}&outputType=video` });

    setTimeout(() => {
      this.setData({ btnTapped: true });
      wx.request({
        url: `${app.globalData.apiBaseURL}/video-clone/generate`,
        method: "POST",
        header: { "Content-Type": "application/json", Authorization: `Bearer ${app.globalData.token}` },
        data: {
          task_id: taskId,
          product_images: this.data.images.filter((i) => i.url).map((i) => i.url),
          product_info: this.data.sellingPoints,
          scene_style: this.data.cloneSceneStyle,
        },
        complete: () => { this.data.generating = false; },
      });
    }, 0);
  },

  // ── 生成 ──
  handleGenerate() {
    if (!this._checkLogin()) return;
    if (this.data.generating || !this.data.canGenerate) return;
    this.data.generating = true;

    const taskId = this._uuid();
    const { activeTab, activeVideoType } = this.data;

    // 实际场景类型：视频子类型 or 父级 tab
    const sceneType = activeTab === "short_video" ? activeVideoType : activeTab;

    // 根据场景确定 outputType
    let outputType = sceneType;
    if (sceneType === "product_video" || sceneType === "talking_head" || sceneType === "oral_broadcast") {
      outputType = "video";
    }

    wx.vibrateShort({ type: "light" });
    wx.navigateTo({ url: `/pages/result/result?taskId=${taskId}&outputType=${outputType}` });

    setTimeout(() => {
      this.setData({ btnTapped: true });
      if (this.data.analyzing) this._abortAnalyze();

      const { images, sellingPoints, style, platform,
              videoDuration, voiceOption,
              detailLayout, detailModules, detailTone } = this.data;

      const body = {
        task_id: taskId,
        images: images.map((i) => i.url),
        selling_points: sellingPoints,
        scene_type: sceneType,
      };

      if (sceneType === "product_video") {
        body.output_types = ["video"];
        body.video_duration = videoDuration;
        body.voice_option = voiceOption;
        body.product_video_mode = this.data.productVideoMode;
        body.quality_enhance_category = this.data.qualityCategory;
        body.voice_emotion = this.data.voiceEmotion;
        body.video_platform = this.data.videoPlatform;
        if (this.data.referenceVideoUrl) body.reference_video_url = this.data.referenceVideoUrl;
        if (this.data.referenceLink) body.reference_link = this.data.referenceLink;
      } else if (sceneType === "talking_head") {
        body.output_types = ["video"];
        body.video_duration = videoDuration;
        body.avatar_type = this.data.avatarType;
        body.target_language = this.data.targetLanguage;
        body.voice_emotion = this.data.voiceEmotion;
        body.presenter_style = this.data.presenterStyle;
        const enabledSegs = this.data.scriptSegments.filter(s => s.enabled && s.content);
        body.script_segments = enabledSegs.map(s => ({ key: s.key, label: s.label, content: s.content }));
        body.selling_points = enabledSegs.map(s => `【${s.label}】${s.content}`).join("\n");
      } else if (sceneType === "oral_broadcast") {
        body.output_types = ["video"];
        body.video_duration = videoDuration;
        body.voice_option = this.data.oralVoiceStyle;
        body.target_language = this.data.targetLanguage;
        body.video_style = "oral_broadcast";
        const oralSegs = this.data.oralScriptSegments.filter(s => s.enabled && s.content);
        body.script_segments = oralSegs.map(s => ({ key: s.key, label: s.label, content: s.content }));
        body.selling_points = oralSegs.map(s => `【${s.label}】${s.content}`).join("\n");
      } else if (sceneType === "main_image") {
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

  _uuid() {
    return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
      const r = (Math.random() * 16) | 0;
      return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
    });
  },
});
