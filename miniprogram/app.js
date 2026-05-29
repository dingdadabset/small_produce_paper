App({
  onLaunch: function () {
    var advisorId = wx.getStorageSync('advisorId');
    var advisorName = wx.getStorageSync('advisorName');
    var token = wx.getStorageSync('token');
    if (advisorId && token) {
      this.globalData.advisorId = advisorId;
      this.globalData.advisorName = advisorName;
      this.globalData.token = token;
    }
  },
  globalData: {
    baseUrl: 'http://localhost:8080',
    advisorId: null,
    advisorName: '',
    token: ''
  }
});
