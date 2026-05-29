var api = require('../../utils/request.js');
var app = getApp();

Page({
  data: {
    submission: null,
    reviews: [],
    analyzing: false,
    approving: false,
    expandedReview: null
  },

  onLoad: function (options) {
    if (options && options.id) {
      this.setData({ submissionId: options.id });
      this.loadSubmission(options.id);
      this.loadReviews(options.id);
    }
  },

  loadSubmission: function (id) {
    var that = this;
    api.get('/api/submissions', { advisor_id: app.globalData.advisorId }).then(function (res) {
      var submissions = res.submissions || [];
      var found = submissions.filter(function (s) {
        return String(s.id) === String(id);
      });
      if (found.length > 0) {
        var statusMap = {
          'pending': '待审阅',
          'reviewing': '审阅中',
          'revision': '需修改',
          'approved': '已通过'
        };
        found[0].status_text = statusMap[found[0].status] || found[0].status;
        that.setData({ submission: found[0] });
      }
    }).catch(function () {});
  },

  loadReviews: function (id) {
    var that = this;
    api.get('/api/submissions/' + id + '/reviews').then(function (res) {
      var reviews = (res.reviews || []).map(function (r) {
        if (typeof r.issues === 'string') {
          try {
            r.issues = JSON.parse(r.issues);
          } catch (e) {
            r.issues = [];
          }
        }
        return r;
      });
      that.setData({ reviews: reviews });
    }).catch(function () {});
  },

  onAnalyze: function () {
    var that = this;
    var id = this.data.submissionId;
    wx.showModal({
      title: '确认分析',
      content: '确定要对该论文进行AI分析吗？',
      success: function (res) {
        if (res.confirm) {
          that.setData({ analyzing: true });
          api.post('/api/submissions/' + id + '/analyze').then(function (res) {
            wx.showToast({ title: '分析完成', icon: 'success' });
            that.loadSubmission(id);
            that.loadReviews(id);
          }).catch(function (err) {
            wx.showToast({ title: err.message || '分析失败', icon: 'none' });
          }).finally(function () {
            that.setData({ analyzing: false });
          });
        }
      }
    });
  },

  onApprove: function () {
    var that = this;
    var id = this.data.submissionId;
    wx.showModal({
      title: '确认通过',
      content: '确定要通过该论文审核吗？通过后将通知导师进行创新性审核。',
      success: function (res) {
        if (res.confirm) {
          that.setData({ approving: true });
          api.post('/api/submissions/' + id + '/approve').then(function (res) {
            wx.showToast({ title: '已通过审核', icon: 'success' });
            that.loadSubmission(id);
          }).catch(function (err) {
            wx.showToast({ title: err.message || '操作失败', icon: 'none' });
          }).finally(function () {
            that.setData({ approving: false });
          });
        }
      }
    });
  },

  onToggleReview: function (e) {
    var index = e.currentTarget.dataset.index;
    if (this.data.expandedReview === index) {
      this.setData({ expandedReview: null });
    } else {
      this.setData({ expandedReview: index });
    }
  },

  getCategoryText: function (category) {
    var map = {
      'format': '格式问题',
      'structure': '结构问题',
      'content': '内容问题',
      'citation': '引用问题',
      'language': '语言问题'
    };
    return map[category] || category;
  }
});
