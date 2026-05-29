var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    email: '',
    password: '',
    loading: false,
    showRegister: false,
    regName: '',
    regEmail: '',
    regPassword: '',
    regLoading: false
  },

  onEmailInput: function (e) {
    this.setData({ email: e.detail.value });
  },

  onPasswordInput: function (e) {
    this.setData({ password: e.detail.value });
  },

  onRegNameInput: function (e) {
    this.setData({ regName: e.detail.value });
  },

  onRegEmailInput: function (e) {
    this.setData({ regEmail: e.detail.value });
  },

  onRegPasswordInput: function (e) {
    this.setData({ regPassword: e.detail.value });
  },

  onLogin: function () {
    var that = this;
    if (!this.data.email || !this.data.password) {
      wx.showToast({ title: '请填写邮箱和密码', icon: 'none' });
      return;
    }
    this.setData({ loading: true });
    api.post('/api/advisor/login', {
      email: this.data.email,
      password: this.data.password
    }).then(function (res) {
      app.globalData.advisorId = res.advisor.id;
      app.globalData.advisorName = res.advisor.name;
      app.globalData.token = res.token;
      wx.setStorageSync('advisorId', res.advisor.id);
      wx.setStorageSync('advisorName', res.advisor.name);
      wx.setStorageSync('token', res.token);
      wx.switchTab({ url: '/pages/index/index' });
    }).catch(function (err) {
      wx.showToast({ title: err.message || '登录失败', icon: 'none' });
    }).finally(function () {
      that.setData({ loading: false });
    });
  },

  onRegister: function () {
    this.setData({ showRegister: !this.data.showRegister });
  },

  onSubmitRegister: function () {
    var that = this;
    if (!this.data.regName || !this.data.regEmail || !this.data.regPassword) {
      wx.showToast({ title: '请填写完整注册信息', icon: 'none' });
      return;
    }
    this.setData({ regLoading: true });
    api.post('/api/advisor/register', {
      name: this.data.regName,
      email: this.data.regEmail,
      password: this.data.regPassword
    }).then(function (res) {
      wx.showToast({ title: '注册成功，请登录', icon: 'success' });
      that.setData({
        showRegister: false,
        email: that.data.regEmail,
        regName: '',
        regEmail: '',
        regPassword: ''
      });
    }).catch(function (err) {
      wx.showToast({ title: err.message || '注册失败', icon: 'none' });
    }).finally(function () {
      that.setData({ regLoading: false });
    });
  }
});
