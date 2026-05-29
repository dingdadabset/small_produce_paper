var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    standards: [],
    title: '',
    selectedFile: null,
    uploading: false,
    uploadProgress: 0
  },

  onShow: function () {
    if (!app.globalData.advisorId) {
      wx.redirectTo({ url: '/pages/login/login' });
      return;
    }
    this.loadStandards();
  },

  loadStandards: function () {
    var that = this;
    api.get('/api/standards', { advisor_id: app.globalData.advisorId }).then(function (res) {
      that.setData({ standards: res.standards || [] });
    }).catch(function (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onTitleInput: function (e) {
    this.setData({ title: e.detail.value });
  },

  onChooseFile: function () {
    var that = this;
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      extension: ['pdf', 'doc', 'docx'],
      success: function (res) {
        that.setData({
          selectedFile: {
            path: res.tempFiles[0].path,
            name: res.tempFiles[0].name,
            size: res.tempFiles[0].size
          }
        });
      }
    });
  },

  onUpload: function () {
    var that = this;
    if (!this.data.title || !this.data.selectedFile) {
      wx.showToast({ title: '请填写标准名称并选择文件', icon: 'none' });
      return;
    }
    this.setData({ uploading: true, uploadProgress: 0 });
    api.upload('/api/standards/upload', this.data.selectedFile.path, {
      advisor_id: String(app.globalData.advisorId),
      title: this.data.title
    }).then(function (res) {
      wx.showToast({ title: '上传成功', icon: 'success' });
      that.setData({ title: '', selectedFile: null, uploadProgress: 100 });
      that.loadStandards();
    }).catch(function (err) {
      wx.showToast({ title: err.message || '上传失败', icon: 'none' });
    }).finally(function () {
      that.setData({ uploading: false });
    });
  }
});
