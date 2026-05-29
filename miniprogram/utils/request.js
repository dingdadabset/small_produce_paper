var app = getApp();

function request(url, method, data) {
  return new Promise(function (resolve, reject) {
    wx.request({
      url: app.globalData.baseUrl + url,
      method: method,
      data: data,
      header: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + (app.globalData.token || '')
      },
      success: function (res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data);
        } else {
          reject({
            statusCode: res.statusCode,
            message: res.data.error || '请求失败'
          });
        }
      },
      fail: function (err) {
        reject({
          statusCode: 0,
          message: '网络错误，请检查网络连接'
        });
      }
    });
  });
}

function get(url, params) {
  var queryString = '';
  if (params) {
    var parts = [];
    for (var key in params) {
      if (params.hasOwnProperty(key) && params[key] !== undefined && params[key] !== null) {
        parts.push(encodeURIComponent(key) + '=' + encodeURIComponent(params[key]));
      }
    }
    if (parts.length > 0) {
      queryString = '?' + parts.join('&');
    }
  }
  return request(url + queryString, 'GET', null);
}

function post(url, data) {
  return request(url, 'POST', data);
}

function upload(url, filePath, formData) {
  return new Promise(function (resolve, reject) {
    wx.uploadFile({
      url: app.globalData.baseUrl + url,
      filePath: filePath,
      name: 'file',
      formData: formData || {},
      header: {
        'Authorization': 'Bearer ' + (app.globalData.token || '')
      },
      success: function (res) {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          var data = JSON.parse(res.data);
          resolve(data);
        } else {
          var errData = {};
          try {
            errData = JSON.parse(res.data);
          } catch (e) {
            errData = { error: '上传失败' };
          }
          reject({
            statusCode: res.statusCode,
            message: errData.error || '上传失败'
          });
        }
      },
      fail: function (err) {
        reject({
          statusCode: 0,
          message: '网络错误，请检查网络连接'
        });
      }
    });
  });
}

module.exports = {
  request: request,
  get: get,
  post: post,
  upload: upload
};
