var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    submissions: [],
    filteredSubmissions: [],
    currentFilter: 'all',
    studentId: null
  },

  onLoad: function (options) {
    if (options && options.student_id) {
      this.setData({ studentId: options.student_id });
    }
  },

  onShow: function () {
    if (!app.globalData.advisorId) {
      wx.redirectTo({ url: '/pages/login/login' });
      return;
    }
    this.loadSubmissions();
  },

  loadSubmissions: function () {
    var that = this;
    var params = {};
    if (this.data.studentId) {
      params.student_id = this.data.studentId;
    } else {
      params.advisor_id = app.globalData.advisorId;
    }

    api.get('/api/submissions', params).then(function (res) {
      var statusMap = {
        'pending': '待审阅',
        'reviewing': '审阅中',
        'revision': '需修改',
        'approved': '已通过'
      };
      var submissions = (res.submissions || []).map(function (s) {
        s.status_text = statusMap[s.status] || s.status;
        return s;
      });
      that.setData({ submissions: submissions });
      that.applyFilter();
    }).catch(function (err) {
      wx.showToast({ title: '加载失败', icon: 'none' });
    });
  },

  onFilterChange: function (e) {
    var filter = e.currentTarget.dataset.filter;
    this.setData({ currentFilter: filter });
    this.applyFilter();
  },

  applyFilter: function () {
    var filter = this.data.currentFilter;
    var filtered;
    if (filter === 'all') {
      filtered = this.data.submissions;
    } else {
      filtered = this.data.submissions.filter(function (s) {
        return s.status === filter;
      });
    }
    this.setData({ filteredSubmissions: filtered });
  },

  onSubmissionTap: function (e) {
    var id = e.currentTarget.dataset.id;
    wx.navigateTo({ url: '/pages/submission-detail/submission-detail?id=' + id });
  }
});
