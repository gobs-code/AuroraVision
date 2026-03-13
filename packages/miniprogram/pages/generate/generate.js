/**
 * 生成页 - 选择页（Hub）
 * 选择场景后跳转到表单页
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

    // 商品主图卡片
    mainImageCard: { icon: "🖼️", title: "商品主图", desc: "AI 一键生成 5 套电商主图，适配各大平台尺寸", tags: ["多风格", "多平台", "批量生成"], bg: "card-blue" },
    // 详情页卡片
    detailPageCard: { icon: "📄", title: "商品详情页", desc: "AI 智能生成详情页模块，支持多版式布局", tags: ["多版式", "内容模块", "设计调性"], bg: "card-purple" },
  },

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
    // 返回时恢复到短视频 tab
    const tab = this.data.tabs.find((t) => t.key === "short_video");
    this.setData({ userInfo, activeTab: "short_video", currentDesc: tab?.desc || "" });
    if (app.globalData.token) app.validateToken(app.globalData.token);
  },

  switchTab(e) {
    const key = e.currentTarget.dataset.key;
    const tab = this.data.tabs.find((t) => t.key === key);
    this.setData({ activeTab: key, currentDesc: tab?.desc || "" });

    // 商品主图/详情页：切换高亮后跳转表单页
    if (key === "main_image" || key === "detail_page") {
      setTimeout(() => {
        wx.navigateTo({ url: `/pages/generate-form/generate-form?sceneType=${key}` });
      }, 150);
    }
  },

  selectVideoType(e) {
    const key = e.currentTarget.dataset.key;
    wx.navigateTo({ url: `/pages/generate-form/generate-form?sceneType=${key}` });
  },

  goToForm(e) {
    const sceneType = e.currentTarget.dataset.scene;
    wx.navigateTo({ url: `/pages/generate-form/generate-form?sceneType=${sceneType}` });
  },

  openSidebar() {
    wx.navigateTo({ url: "/pages/profile/profile" });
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
