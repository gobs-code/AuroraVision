/**
 * 侧边栏页面
 *
 * 功能：
 * 1. 个人信息展示（头像、昵称、积分）
 * 2. 历史生成记录列表（搜索 + 分类筛选 + 类型标签）
 * 3. 点击记录 → 跳转结果页
 * 4. 退出登录
 */
const app = getApp();

// 类型英文 → 中文映射
const TYPE_LABEL = {
  main_image: "主图",
  detail_page: "详情页",
  video: "视频",
};

Page({
  data: {
    statusBarHeight: 0,
    show: false,
    userInfo: null,

    // 历史记录
    historyList: [],    // 原始列表（全量）
    filteredList: [],   // 筛选后的列表（显示用）
    historyTotal: 0,

    // 搜索 & 筛选
    searchKeyword: "",
    activeFilter: "",   // "" = 全部, "main_image", "detail_page", "video"
    showSearchBar: false,
    _searchTimer: null,
  },

  onLoad() {
    const windowInfo = wx.getWindowInfo();
    this.setData({ statusBarHeight: windowInfo.statusBarHeight || 44 });
  },

  onReady() {
    setTimeout(() => this.setData({ show: true }), 50);
  },

  onShow() {
    this._loadUserInfo();
    this._loadHistory();
  },

  onUnload() {
    if (this.data._searchTimer) clearTimeout(this.data._searchTimer);
  },

  // ══════════════════════════════════════
  // 关闭侧边栏
  // ══════════════════════════════════════
  closeSidebar() {
    this.setData({ show: false });
    setTimeout(() => wx.navigateBack(), 300);
  },

  // ══════════════════════════════════════
  // 用户信息
  // ══════════════════════════════════════
  _fixAvatar(info) {
    if (info && info.avatar && !info.avatar.startsWith("http")) {
      const baseURL = app.globalData.apiBaseURL.replace("/api", "");
      info.avatar = `${baseURL}${info.avatar}`;
    }
    return info;
  },

  _loadUserInfo() {
    const userInfo = this._fixAvatar(app.globalData.userInfo || wx.getStorageSync("userInfo"));
    this.setData({ userInfo: userInfo || null });

    if (app.globalData.token) {
      wx.request({
        url: `${app.globalData.apiBaseURL}/auth/me`,
        header: { Authorization: `Bearer ${app.globalData.token}` },
        success: (res) => {
          if (res.statusCode === 200) {
            const data = res.data;
            if (data.avatar && !data.avatar.startsWith("http")) {
              const baseURL = app.globalData.apiBaseURL.replace("/api", "");
              data.avatar = `${baseURL}${data.avatar}`;
            }
            app.globalData.userInfo = data;
            wx.setStorageSync("userInfo", data);
            this.setData({ userInfo: data });
          }
        },
      });
    }
  },

  // ══════════════════════════════════════
  // 历史记录
  // ══════════════════════════════════════
  _loadHistory() {
    if (!app.globalData.token) {
      this.setData({ historyList: [], filteredList: [], historyTotal: 0 });
      return;
    }

    wx.request({
      url: `${app.globalData.apiBaseURL}/history`,
      header: {
        Authorization: `Bearer ${app.globalData.token}`,
        "Content-Type": "application/json",
      },
      data: { page: 1, page_size: 100 },
      success: (res) => {
        if (res.statusCode === 200 && res.data.items) {
          const baseURL = app.globalData.apiBaseURL.replace("/api", "");
          const items = res.data.items.map((item) => {
            // 截断卖点文本，去掉换行符，限制显示长度
            let displayTitle = (item.selling_points || "").replace(/[\r\n]+/g, " ").replace(/\s+/g, " ").trim();
            // 视频克隆任务的 selling_points 是视频链接，显示为"爆款复刻"
            if (displayTitle && (displayTitle.includes("douyin.com") || displayTitle.includes("kuaishou.com") || displayTitle.includes("xiaohongshu.com") || /^\d+\.\d+\s/.test(displayTitle))) {
              displayTitle = "爆款复刻视频";
            }
            if (!displayTitle) {
              const types = item.output_types || [];
              if (types.includes("video")) displayTitle = "视频生成";
              else displayTitle = "商品生成";
            }
            if (displayTitle.length > 25) {
              displayTitle = displayTitle.substring(0, 25) + "...";
            }
            return {
              ...item,
              timeAgo: this._formatTime(item.created_at),
              thumbnail:
                item.thumbnail && !item.thumbnail.startsWith("http")
                  ? `${baseURL}${item.thumbnail}`
                  : item.thumbnail,
              output_types: item.output_types || [],
              displayTitle,
              output_labels: (item.output_types || []).map(
                (t) => TYPE_LABEL[t] || t
              ),
            };
          });
          this.setData({
            historyList: items,
            historyTotal: res.data.total || items.length,
          });
          this._applyFilters();
        }
      },
    });
  },

  _formatTime(dateStr) {
    if (!dateStr) return "";
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / 60000);

    const pad = (n) => (n < 10 ? "0" + n : "" + n);
    const hh = pad(date.getHours());
    const mm = pad(date.getMinutes());
    const month = date.getMonth() + 1;
    const day = date.getDate();

    // 今天：显示 "今天 14:30"
    if (date.toDateString() === now.toDateString()) {
      if (minutes < 1) return "刚刚";
      return `今天 ${hh}:${mm}`;
    }

    // 昨天：显示 "昨天 14:30"
    const yesterday = new Date(now);
    yesterday.setDate(yesterday.getDate() - 1);
    if (date.toDateString() === yesterday.toDateString()) {
      return `昨天 ${hh}:${mm}`;
    }

    // 今年：显示 "3月12日 14:30"
    if (date.getFullYear() === now.getFullYear()) {
      return `${month}月${day}日 ${hh}:${mm}`;
    }

    // 往年：显示 "2025/3/12 14:30"
    return `${date.getFullYear()}/${month}/${day} ${hh}:${mm}`;
  },

  // ══════════════════════════════════════
  // 搜索
  // ══════════════════════════════════════
  toggleSearch() {
    const show = !this.data.showSearchBar;
    this.setData({ showSearchBar: show });
    if (!show && this.data.searchKeyword) {
      this.setData({ searchKeyword: "" });
      this._applyFilters();
    }
  },

  onSearchInput(e) {
    const keyword = e.detail.value;
    this.setData({ searchKeyword: keyword });

    // 防抖 300ms
    if (this.data._searchTimer) clearTimeout(this.data._searchTimer);
    this.data._searchTimer = setTimeout(() => {
      this._applyFilters();
    }, 300);
  },

  doSearch() {
    if (this.data._searchTimer) clearTimeout(this.data._searchTimer);
    this._applyFilters();
  },

  clearSearch() {
    this.setData({ searchKeyword: "" });
    this._applyFilters();
  },

  // ══════════════════════════════════════
  // 分类筛选
  // ══════════════════════════════════════
  onFilterTap(e) {
    const type = e.currentTarget.dataset.type;
    this.setData({ activeFilter: type });
    this._applyFilters();
  },

  // ══════════════════════════════════════
  // 应用搜索 + 筛选
  // ══════════════════════════════════════
  _applyFilters() {
    const { historyList, searchKeyword, activeFilter } = this.data;
    const kw = (searchKeyword || "").trim().toLowerCase();

    let filtered = historyList;

    // 关键词搜索
    if (kw) {
      filtered = filtered.filter((item) => {
        const sp = (item.selling_points || "").toLowerCase();
        const st = (item.style || "").toLowerCase();
        const pf = (item.platform || "").toLowerCase();
        return sp.includes(kw) || st.includes(kw) || pf.includes(kw);
      });
    }

    // 类型筛选
    if (activeFilter) {
      filtered = filtered.filter((item) => {
        const types = item.output_types || [];
        return types.includes(activeFilter);
      });
    }

    this.setData({ filteredList: filtered });
  },

  // ══════════════════════════════════════
  // 打开历史记录
  // ══════════════════════════════════════
  openTask(e) {
    const taskId = e.currentTarget.dataset.id;
    if (!taskId) return;
    // 获取该任务的输出类型，优先取第一个
    const item = this.data.filteredList.find(h => h.id === taskId);
    const outputType = (item && item.output_types && item.output_types[0]) || "main_image";
    this.setData({ show: false });
    setTimeout(() => {
      wx.redirectTo({ url: `/pages/result/result?taskId=${taskId}&outputType=${outputType}` });
    }, 300);
  },

  // ══════════════════════════════════════
  // 打开"我的"页
  // ══════════════════════════════════════
  openUserInfo() {
    this.setData({ show: false });
    setTimeout(() => {
      wx.redirectTo({ url: "/pages/userinfo/userinfo" });
    }, 300);
  },

  // ══════════════════════════════════════
  // 关于
  // ══════════════════════════════════════
  openAbout() {
    wx.showModal({
      title: "AuroraVision",
      content: "AI 一键生成电商主图 · 详情页 · 短视频\n\nv1.0.0",
      showCancel: false,
      confirmText: "知道了",
    });
  },

  // ══════════════════════════════════════
  // 退出登录
  // ══════════════════════════════════════
  handleLogout() {
    wx.showModal({
      title: "退出登录",
      content: "确定要退出登录吗？",
      confirmColor: "#ff4d4f",
      success: (res) => {
        if (res.confirm) {
          app.clearAuth();
          this.setData({ show: false });
          setTimeout(() => {
            wx.reLaunch({ url: "/pages/index/index?action=logout" });
          }, 300);
        }
      },
    });
  },

  // ══════════════════════════════════════
  // 去登录
  // ══════════════════════════════════════
  goLogin() {
    this.setData({ show: false });
    setTimeout(() => {
      wx.reLaunch({ url: "/pages/index/index" });
    }, 300);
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
