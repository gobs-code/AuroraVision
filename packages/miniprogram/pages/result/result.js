/**
 * 结果页 - 轮询任务状态并展示结果
 */
const app = getApp();

Page({
  data: {
    taskId: "",
    status: "pending",
    progress: 0,
    progressText: "准备中...",
    errorMsg: "",
    mainImages: [],
    detailImages: [],
    videoUrl: "",
  },

  _timer: null,

  onLoad(options) {
    this.setData({ taskId: options.taskId || "" });
    this._startPolling();
  },

  onUnload() {
    this._stopPolling();
  },

  _startPolling() {
    this._poll();
    this._timer = setInterval(() => this._poll(), 3000);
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
        if (res.statusCode !== 200) return;

        const task = res.data;
        const status = task.status;

        if (status === "processing") {
          const p = task.progress || 0;
          this.setData({
            status: "processing",
            progress: Math.min(p, 95),
            progressText: task.progress_text || "AI 正在生成...",
          });
        } else if (status === "success" || status === "completed" || status === "done") {
          this._stopPolling();
          this._handleSuccess(task);
        } else if (status === "failed" || status === "error") {
          this._stopPolling();
          this.setData({
            status: "failed",
            errorMsg: task.error || task.message || "生成失败，请重试",
          });
        }
        // pending: keep polling
      },
    });
  },

  _handleSuccess(task) {
    // 兼容多种 API 返回格式
    const results = task.results || task.result || task.data || task || {};
    const baseURL = app.globalData.apiBaseURL.replace("/api", "");

    const fixURL = (url) => {
      if (!url) return "";
      return url.startsWith("http") ? url : `${baseURL}${url}`;
    };

    // 解析图片：兼容 [{url:...}] 或 ["url"] 格式
    const parseImages = (arr) => {
      if (!Array.isArray(arr)) return [];
      return arr.map((item) => ({
        url: fixURL(typeof item === "string" ? item : item.url || item.src || ""),
      })).filter((i) => i.url);
    };

    // 尝试多种字段名
    const mainImages = parseImages(
      results.main_images || results.mainImages || results.images || task.main_images || task.images || []
    );

    const detailImages = parseImages(
      results.detail_images || results.detailImages || task.detail_images || []
    );

    // 视频 URL 兼容多种格式
    const videoObj = results.video || task.video || {};
    const videoUrl = fixURL(
      typeof videoObj === "string" ? videoObj : (videoObj.url || videoObj.src || results.video_url || task.video_url || "")
    );

    console.log("[Result] task data:", JSON.stringify(task));
    console.log("[Result] parsed mainImages:", mainImages.length, "detailImages:", detailImages.length, "videoUrl:", videoUrl);

    this.setData({
      status: "success",
      progress: 100,
      mainImages,
      detailImages,
      videoUrl,
      noResults: mainImages.length === 0 && detailImages.length === 0 && !videoUrl,
    });

    // 刷新用户积分
    app.validateToken(app.globalData.token);
  },

  // ── 预览图片 ──
  previewImage(e) {
    const url = e.currentTarget.dataset.url;
    const urls = [
      ...this.data.mainImages.map((i) => i.url),
      ...this.data.detailImages.map((i) => i.url),
    ];
    wx.previewImage({ current: url, urls });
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

    wx.showLoading({ title: "保存中..." });
    let saved = 0;

    const saveNext = (idx) => {
      if (idx >= urls.length) {
        wx.hideLoading();
        wx.showToast({ title: `已保存 ${saved} 张`, icon: "success" });
        return;
      }

      wx.downloadFile({
        url: urls[idx],
        success: (res) => {
          if (res.statusCode === 200) {
            wx.saveImageToPhotosAlbum({
              filePath: res.tempFilePath,
              success: () => { saved++; },
              complete: () => saveNext(idx + 1),
            });
          } else {
            saveNext(idx + 1);
          }
        },
        fail: () => saveNext(idx + 1),
      });
    };

    saveNext(0);
  },

  goBack() {
    // 优先返回上一页，如果栈为空则跳转到生成页
    const pages = getCurrentPages();
    if (pages.length > 1) {
      wx.navigateBack();
    } else {
      wx.reLaunch({ url: "/pages/generate/generate" });
    }
  },
});
