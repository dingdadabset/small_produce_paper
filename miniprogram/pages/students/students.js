var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    students: [],
    showAddModal: false,
    newName: '',
    newEmail: '',
    addLoading: false
  },

  onShow: function () {
    if (!app.globalData.advisorId) {
      wx.redirectTo({ url: '/pages/login/login' });
      return;
    }
    this.loadStudents();
  },

  loadStudents: function () {
    var that = this;
    api.get('/api/students', { advisor_id: app.globalData.advisorId }).then(function (res) {
      that.setData({ students: res.students || [] });
    }).catch(function (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onShowAddModal: function () {
    this.setData({ showAddModal: true });
  },

  onCloseModal: function () {
    this.setData({ showAddModal: false, newName: '', newEmail: '' });
  },

  onNameInput: function (e) {
    this.setData({ newName: e.detail.value });
  },

  onStudentEmailInput: function (e) {
    this.setData({ newEmail: e.detail.value });
  },

  onAddStudent: function () {
    var that = this;
    if (!this.data.newName || !this.data.newEmail) {
      wx.showToast({ title: '请填写完整信息', icon: 'none' });
      return;
    }
    this.setData({ addLoading: true });
    api.post('/api/students', {
      name: this.data.newName,
      email: this.data.newEmail,
      advisor_id: app.globalData.advisorId
    }).then(function (res) {
      wx.showToast({ title: '添加成功', icon: 'success' });
      that.setData({ showAddModal: false, newName: '', newEmail: '' });
      that.loadStudents();
    }).catch(function (err) {
      wx.showToast({ title: err.message || '添加失败', icon: 'none' });
    }).finally(function () {
      that.setData({ addLoading: false });
    });
  },

  onStudentTap: function (e) {
    var id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/submissions/submissions?student_id=' + id });
  }
});
