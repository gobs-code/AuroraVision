/**
 * 结果页 - 增量展示 + 轮询
 * v3: 图片生成一张显示一张，骨架屏占位，混合布局
 */
const app = getApp();

const TIPS = [
  "AI 正在分析商品特征，匹配最佳构图",
  "高品质生成需要一点时间，请耐心等待",
  "正在用专业审美优化画面细节",
  "每张图都经过多轮迭代，只为给你最好的效果",
  "灵感来自数百万设计师作品的训练",
  "正在根据你选择的风格进行定制化处理",
];

const VIDEO_STEPS = [
  { step: 1, text: "分析商品特征..." },
  { step: 2, text: "生成分镜脚本..." },
  { step: 3, text: "渲染关键帧..." },
  { step: 4, text: "合成视频画面..." },
  { step: 5, text: "最终优化输出..." },
];

const VIDEO_LOOP_TEXTS = ["持续渲染中...", "AI 精细调整画面...", "即将完成..."];

Page({
  data: {
    taskId: "",
    outputType: "main_image", // main_image | detail_page | video
    status: "pending",       // pending | processing | success | failed
    progress: 0,
    progressText: "准备中...",
    errorMsg: "",
    mainImages: [],
    detailImages: [],
    videoUrl: "",
    totalCount: 0,
    noResults: false,
    tip: TIPS[0],
    statusBarHeight: 0,
    navBarHeight: 44,
    // 骨架屏占位数量（还没生成完的）
    mainPlaceholders: [],
    detailPlaceholders: [],
    // 视频生成步骤动画
    videoStep: 0,
    videoStepText: "准备素材中...",
    // 自定义图片预览
    previewVisible: false,
    previewUrls: [],
    previewCurrent: 0,
  },

  _timer: null,
  _tipTimer: null,
  _tipIndex: 0,

  onLoad(options) {
    const windowInfo = wx.getWindowInfo();
    const statusBarHeight = windowInfo.statusBarHeight || 44;
    const screenHeight = windowInfo.windowHeight || 812;
    const outputType = options.outputType || "main_image";

    const navBarHeight = 44;
    const navTotalHeight = statusBarHeight + navBarHeight;
    // 滚动区高度 = 屏幕高度 - 导航栏高度（底部按钮在scroll内部）
    const scrollHeight = screenHeight - navTotalHeight;

    const initData = {
      taskId: options.taskId || "",
      outputType,
      statusBarHeight,
      navBarHeight,
      navTotalHeight,
      scrollHeight,
      mainPlaceholders: [],
      detailPlaceholders: [],
    };

    // 根据生成类型初始化骨架屏
    if (outputType === "main_image") {
      initData.mainPlaceholders = [1, 2, 3, 4, 5];
    } else if (outputType === "detail_page") {
      initData.detailPlaceholders = [1, 2, 3, 4];
    }
    // video 不需要骨架屏

    this.setData(initData);
    this._startPolling();
    this._startTipRotation();

    // 视频步骤动画（立即显示第一步，4秒切换一步）
    if (outputType === "video") {
      var that = this;
      var vsIdx = 0;
      that.setData({ videoStep: VIDEO_STEPS[0].step, videoStepText: VIDEO_STEPS[0].text });
      that._vsTimer = setInterval(function () {
        vsIdx++;
        if (vsIdx < VIDEO_STEPS.length) {
          that.setData({ videoStep: VIDEO_STEPS[vsIdx].step, videoStepText: VIDEO_STEPS[vsIdx].text });
        } else {
          var li = (vsIdx - VIDEO_STEPS.length) % VIDEO_LOOP_TEXTS.length;
          that.setData({ videoStepText: VIDEO_LOOP_TEXTS[li] });
        }
      }, 4000);
    }
  },

  onUnload() {
    this._stopPolling();
    this._stopTipRotation();
    if (this._vsTimer) { clearInterval(this._vsTimer); this._vsTimer = null; }
  },

  // ── 提示语轮播 ──
  _startTipRotation() {
    this._tipTimer = setInterval(() => {
      this._tipIndex = (this._tipIndex + 1) % TIPS.length;
      this.setData({ tip: TIPS[this._tipIndex] });
    }, 5000);
  },

  _stopTipRotation() {
    if (this._tipTimer) {
      clearInterval(this._tipTimer);
      this._tipTimer = null;
    }
  },

  // ── 轮询 ──
  _startPolling() {
    this._poll();
    this._timer = setInterval(() => this._poll(), 2500); // 2.5s 更快轮询
  },

  _stopPolling() {
    if (this._timer) {
      clearInterval(this._timer);
      this._timer = null;
    }
  },

  _poll() {
    const { taskId } = this.data;
    if (!taskId) return;

    wx.request({
      url: `${app.globalData.apiBaseURL}/tasks/${taskId}`,
      header: { Authorization: `Bearer ${app.globalData.token}` },
      success: (res) => {
        if (res.statusCode === 401) {
          this._stopPolling();
          this._stopTipRotation();
          app.clearAuth();
          wx.showModal({
            title: "登录已过期",
            content: "请重新登录后查看生成结果",
            confirmText: "去登录",
            showCancel: false,
            success: () => {
              wx.reLaunch({ url: "/pages/index/index" });
            },
          });
          return;
        }
        if (res.statusCode !== 200) return;

        const task = res.data;
        const status = task.status;

        // 不管 status，只要 results 有内容就增量展示
        if (task.results) {
          this._mergeResults(task.results);
        }

        if (status === "processing" || status === "pending") {
          const p = task.progress || (status === "pending" ? 5 : 0);
          const progress = Math.max(this.data.progress, Math.min(p, 95));
          this.setData({
            status: "processing",
            progress,
            progressText: task.progress_text || this._getDefaultHint(progress),
          });
        } else if (status === "success" || status === "completed" || status === "done") {
          this._stopPolling();
          this._stopTipRotation();
          if (this._vsTimer) { clearInterval(this._vsTimer); this._vsTimer = null; }
          // 最终合并一次确保完整
          if (task.results) {
            this._mergeResults(task.results);
          }
          const tc = this.data.mainImages.length + this.data.detailImages.length + (this.data.videoUrl ? 1 : 0);
          this.setData({
            status: "success",
            progress: 100,
            totalCount: tc,
            noResults: tc === 0,
            mainPlaceholders: [],
            detailPlaceholders: [],
          });
          app.validateToken(app.globalData.token);
        } else if (status === "failed" || status === "error") {
          this._stopPolling();
          this._stopTipRotation();
          const tc = this.data.mainImages.length + this.data.detailImages.length + (this.data.videoUrl ? 1 : 0);
          if (tc > 0) {
            // 部分成功：展示已有结果
            this.setData({ status: "success", progress: 100, totalCount: tc, noResults: false, mainPlaceholders: [], detailPlaceholders: [] });
          } else {
            this.setData({
              status: "failed",
              errorMsg: task.error || task.message || (task.results && task.results.error) || "生成失败，请重试",
            });
          }
        }
      },
    });
  },

  // ── 增量合并结果 ──
  _mergeResults(results) {
    const baseURL = app.globalData.apiBaseURL.replace("/api", "");
    const fixURL = (url) => {
      if (!url) return "";
      return url.startsWith("http") ? url : `${baseURL}${url}`;
    };

    const parseImages = (arr) => {
      if (!Array.isArray(arr)) return [];
      return arr
        .filter((item) => item != null)
        .map((item) => ({
          url: fixURL(typeof item === "string" ? item : item.url || item.image_url || item.src || ""),
        }))
        .filter((i) => i.url);
    };

    // 主图
    const newMain = parseImages(
      results.main_images || results.mainImages || results.images || []
    );
    const oldMainCount = this.data.mainImages.length;

    // 详情页
    const newDetail = parseImages(
      results.detail_pages || results.detail_images || results.detailPages || results.detailImages || []
    );
    const oldDetailCount = this.data.detailImages.length;

    // 视频
    const videoObj = results.video || {};
    const newVideoUrl = fixURL(
      typeof videoObj === "string" ? videoObj :
      (videoObj.video_url || videoObj.url || videoObj.src || results.video_url || "")
    );

    const updates = {};

    if (newMain.length > oldMainCount) {
      updates.mainImages = newMain;
      // 更新骨架屏占位：假设最多 5 张
      const remaining = Math.max(0, 5 - newMain.length);
      updates.mainPlaceholders = remaining > 0 && this.data.status !== "success"
        ? Array.from({ length: remaining }, (_, i) => i)
        : [];
    }

    if (newDetail.length > oldDetailCount) {
      updates.detailImages = newDetail;
      // 更新详情页骨架屏
      const detailRemaining = Math.max(0, 4 - newDetail.length);
      updates.detailPlaceholders = detailRemaining > 0 && this.data.status !== "success"
        ? Array.from({ length: detailRemaining }, (_, i) => i)
        : [];
    }

    if (newVideoUrl && newVideoUrl !== this.data.videoUrl) {
      updates.videoUrl = newVideoUrl;
    }

    if (Object.keys(updates).length > 0) {
      updates.totalCount = (updates.mainImages || this.data.mainImages).length
        + (updates.detailImages || this.data.detailImages).length
        + ((updates.videoUrl || this.data.videoUrl) ? 1 : 0);
      this.setData(updates);
    }
  },

  _getDefaultHint(progress) {
    if (progress < 15) return "AI 正在分析商品特征...";
    if (progress < 30) return "创意方案生成中...";
    if (progress < 60) return "主图高清渲染进行中...";
    if (progress < 80) return "详情页 & 视频并行生成中...";
    if (progress < 95) return "最后优化，即将完成...";
    return "完成！";
  },

  // ── 预览图片（自定义全屏预览器）──
  previewImage(e) {
    const url = e.currentTarget.dataset.url;
    const urls = [
      ...this.data.mainImages.map((i) => i.url),
      ...this.data.detailImages.map((i) => i.url),
    ];
    const idx = urls.indexOf(url);
    this.setData({
      previewVisible: true,
      previewUrls: urls,
      previewCurrent: idx >= 0 ? idx : 0,
    });
  },

  onPreviewChange(e) {
    this.setData({ previewCurrent: e.detail.current });
  },

  previewPrev() {
    const { previewCurrent, previewUrls } = this.data;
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

  saveCurrentImage() {
    const url = this.data.previewUrls[this.data.previewCurrent];
    if (!url) return;
    wx.showLoading({ title: "保存中..." });
    wx.downloadFile({
      url,
      success: (res) => {
        wx.saveImageToPhotosAlbum({
          filePath: res.tempFilePath,
          success: () => {
            wx.hideLoading();
            wx.showToast({ title: "已保存", icon: "success" });
          },
          fail: () => {
            wx.hideLoading();
            wx.showToast({ title: "保存失败", icon: "none" });
          },
        });
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: "下载失败", icon: "none" });
      },
    });
  },

  // ── 保存到相册 ──
  saveImages() {
    const urls = [
      ...this.data.mainImages.map((i) => i.url),
      ...this.data.detailImages.map((i) => i.url),
    ];

    if (urls.length === 0) {
      wx.showToast({ title: "没有可保存的图片", icon: "none" });
      return;
    }

    wx.showLoading({ title: `正在下载 ${urls.length} 张图片...` });

    // 并行下载所有图片
    let downloadCount = 0;
    const tempPaths = [];

    const downloadPromises = urls.map((url) => {
      return new Promise((resolve) => {
        wx.downloadFile({
          url,
          success: (res) => {
            downloadCount++;
            wx.showLoading({ title: `下载中 ${downloadCount}/${urls.length}` });
            if (res.statusCode === 200) {
              resolve(res.tempFilePath);
            } else {
              resolve(null);
            }
          },
          fail: () => resolve(null),
        });
      });
    });

    Promise.all(downloadPromises).then((paths) => {
      const validPaths = paths.filter(Boolean);
      if (validPaths.length === 0) {
        wx.hideLoading();
        wx.showToast({ title: "下载失败", icon: "none" });
        return;
      }

      wx.showLoading({ title: `正在保存 ${validPaths.length} 张...` });
      let saved = 0;
      let done = 0;

      validPaths.forEach((filePath) => {
        wx.saveImageToPhotosAlbum({
          filePath,
          success: () => { saved++; },
          complete: () => {
            done++;
            if (done >= validPaths.length) {
              wx.hideLoading();
              wx.showToast({ title: `已保存 ${saved} 张`, icon: "success" });
            }
          },
        });
      });
    });
  },

  goBack() {
    const pages = getCurrentPages();
    if (pages.length > 1) {
      wx.navigateBack();
    } else {
      wx.reLaunch({ url: "/pages/generate/generate" });
    }
  },
});
