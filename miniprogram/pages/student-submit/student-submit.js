var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    standards: [],
    selectedStandard: null,
    standardIndex: -1,
    selectedFile: null,
    studentId: null,
    uploading: false,
    uploadProgress: 0,
    submitted: false,
    submissionVersion: 1
  },

  onLoad: function (options) {
    if (options && options.student_id) {
      this.setData({ studentId: options.student_id });
    }
    this.loadStandards();
  },

  loadStandards: function () {
    var that = this;
    var advisorId = app.globalData.advisorId;
    if (advisorId) {
      api.get('/api/standards', { advisor_id: advisorId }).then(function (res) {
        that.setData({ standards: res.standards || [] });
      }).catch(function () {});
    }
  },

  onStandardChange: function (e) {
    var index = e.detail.value;
    this.setData({
      standardIndex: index,
      selectedStandard: this.data.standards[index]
    });
  },

  onChooseFile: function () {
    var that = this;
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      extension: ['pdf'],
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

  onSubmit: function () {
    var that = this;
    if (!this.data.studentId) {
      wx.showToast({ title: '缺少学生信息', icon: 'none' });
      return;
    }
    if (!this.data.selectedStandard) {
      wx.showToast({ title: '请选择评审标准', icon: 'none' });
      return;
    }
    if (!this.data.selectedFile) {
      wx.showToast({ title: '请选择论文文件', icon: 'none' });
      return;
    }

    this.setData({ uploading: true, uploadProgress: 0 });
    api.upload('/api/submissions/upload', this.data.selectedFile.path, {
      student_id: String(this.data.studentId),
      standard_id: String(this.data.selectedStandard.id)
    }).then(function (res) {
      that.setData({
        submitted: true,
        submissionVersion: res.submission ? res.submission.version : 1,
        uploading: false,
        uploadProgress: 100
      });
      wx.showToast({ title: '提交成功', icon: 'success' });
    }).catch(function (err) {
      wx.showToast({ title: err.message || '提交失败', icon: 'none' });
      that.setData({ uploading: false });
    });
  },

  onReset: function () {
    this.setData({
      selectedFile: null,
      submitted: false,
      uploadProgress: 0
    });
  }
});
