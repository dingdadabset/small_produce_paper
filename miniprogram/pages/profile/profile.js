var app = getApp();

Page({
  data: {
    advisorName: '',
    advisorEmail: '',
    avatarLetter: '',
    smtpHost: '',
    smtpPort: '587',
    smtpUser: '',
    smtpPassword: '',
    llmUrl: '',
    llmKey: '',
    llmModel: 'gpt-4'
  },

  onShow: function () {
    if (!app.globalData.advisorId) {
      wx.redirectTo({ url: '/pages/login/login' });
      return;
    }
    var name = app.globalData.advisorName || '';
    this.setData({
      advisorName: name,
      advisorEmail: wx.getStorageSync('advisorEmail') || '',
      avatarLetter: name.charAt(0).toUpperCase()
    });
    this.loadSettings();
  },

  loadSettings: function () {
    this.setData({
      smtpHost: wx.getStorageSync('smtpHost') || '',
      smtpPort: wx.getStorageSync('smtpPort') || '587',
      smtpUser: wx.getStorageSync('smtpUser') || '',
      smtpPassword: wx.getStorageSync('smtpPassword') || '',
      llmUrl: wx.getStorageSync('llmUrl') || '',
      llmKey: wx.getStorageSync('llmKey') || '',
      llmModel: wx.getStorageSync('llmModel') || 'gpt-4'
    });
  },

  onSmtpHostInput: function (e) {
    this.setData({ smtpHost: e.detail.value });
  },

  onSmtpPortInput: function (e) {
    this.setData({ smtpPort: e.detail.value });
  },

  onSmtpUserInput: function (e) {
    this.setData({ smtpUser: e.detail.value });
  },

  onSmtpPasswordInput: function (e) {
    this.setData({ smtpPassword: e.detail.value });
  },

  onLlmUrlInput: function (e) {
    this.setData({ llmUrl: e.detail.value });
  },

  onLlmKeyInput: function (e) {
    this.setData({ llmKey: e.detail.value });
  },

  onLlmModelInput: function (e) {
    this.setData({ llmModel: e.detail.value });
  },

  onSaveSmtp: function () {
    wx.setStorageSync('smtpHost', this.data.smtpHost);
    wx.setStorageSync('smtpPort', this.data.smtpPort);
    wx.setStorageSync('smtpUser', this.data.smtpUser);
    wx.setStorageSync('smtpPassword', this.data.smtpPassword);
    wx.showToast({ title: '邮件设置已保存', icon: 'success' });
  },

  onSaveLlm: function () {
    wx.setStorageSync('llmUrl', this.data.llmUrl);
    wx.setStorageSync('llmKey', this.data.llmKey);
    wx.setStorageSync('llmModel', this.data.llmModel);
    wx.showToast({ title: 'AI设置已保存', icon: 'success' });
  },

  onLogout: function () {
    wx.showModal({
      title: '确认退出',
      content: '确定要退出登录吗？',
      success: function (res) {
        if (res.confirm) {
          app.globalData.advisorId = null;
          app.globalData.advisorName = '';
          app.globalData.token = '';
          wx.removeStorageSync('advisorId');
          wx.removeStorageSync('advisorName');
          wx.removeStorageSync('token');
          wx.redirectTo({ url: '/pages/login/login' });
        }
      }
    });
  }
});
