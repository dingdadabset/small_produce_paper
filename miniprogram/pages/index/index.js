var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    advisorName: '',
    studentCount: 0,
    pendingCount: 0,
    reviewingCount: 0,
    approvedCount: 0,
    recentSubmissions: []
  },

  onShow: function () {
    if (!app.globalData.advisorId) {
      wx.redirectTo({ url: '/pages/login/login' });
      return;
    }
    this.setData({ advisorName: app.globalData.advisorName });
    this.loadDashboard();
  },

  loadDashboard: function () {
    var that = this;
    var advisorId = app.globalData.advisorId;

    api.get('/api/students', { advisor_id: advisorId }).then(function (res) {
      that.setData({ studentCount: res.students.length });
    }).catch(function () {});

    api.get('/api/submissions', { advisor_id: advisorId }).then(function (res) {
      var submissions = res.submissions || [];
      var pending = 0;
      var reviewing = 0;
      var approved = 0;

      submissions.forEach(function (s) {
        if (s.status === 'pending') pending++;
        else if (s.status === 'reviewing') reviewing++;
        else if (s.status === 'approved') approved++;
      });

      var statusMap = {
        'pending': '待审阅',
        'reviewing': '审阅中',
        'revision': '需修改',
        'approved': '已通过'
      };

      var recent = submissions.slice(0, 5).map(function (s) {
        s.status_text = statusMap[s.status] || s.status;
        return s;
      });

      that.setData({
        pendingCount: pending,
        reviewingCount: reviewing,
        approvedCount: approved,
        recentSubmissions: recent
      });
    }).catch(function () {});
  },

  onSubmissionTap: function (e) {
    var id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/submission-detail/submission-detail?id=' + id });
  }
});
