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
        } else if (status === "success") {
          this._stopPolling();
          this._handleSuccess(task);
        } else if (status === "failed") {
          this._stopPolling();
          this.setData({
            status: "failed",
            errorMsg: task.error || "生成失败，请重试",
          });
        }
        // pending: keep polling
      },
    });
  },

  _handleSuccess(task) {
    const results = task.results || {};
    const baseURL = app.globalData.apiBaseURL.replace("/api", "");

    const fixURL = (url) => {
      if (!url) return "";
      return url.startsWith("http") ? url : `${baseURL}${url}`;
    };

    const mainImages = (results.main_images || []).map((img) => ({
      url: fixURL(img.url),
    }));

    const detailImages = (results.detail_images || []).map((img) => ({
      url: fixURL(img.url),
    }));

    const videoUrl = results.video?.url ? fixURL(results.video.url) : "";

    this.setData({
      status: "success",
      progress: 100,
      mainImages,
      detailImages,
      videoUrl,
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
    wx.navigateBack();
  },
});
