(function () {
  'use strict';
  var host = window.AndroidHost;
  var status = document.getElementById('app-update-status');
  var version = document.getElementById('app-update-version');
  var check = document.getElementById('app-update-check');
  var progress = document.getElementById('app-update-progress');
  var settings = document.getElementById('settings-layer');
  if (!host || typeof host.appUpdate !== 'function') {
    status.textContent = '请在 Android 应用中检查更新。';
    check.disabled = true;
    return;
  }
  version.textContent = host.appReleaseVersion();
  if (/-lab\d+$/.test(version.textContent)) {
    status.textContent = '仅检查功能测试版。发现新版后自动下载、校验并打开系统安装界面。';
  }

  function command(action) {
    try {
      var state = JSON.parse(host.appUpdate(action));
      if (!state.phase) return;
      var loading = state.phase === 'downloading' || state.phase === 'verifying';
      check.disabled = loading || state.phase === 'checking' || state.phase === 'installing';
      progress.hidden = !loading;
      progress.value = state.size > 0 ? Math.min(100, 100 * state.bytes / state.size) : 0;
      var message = state.message;
      if (loading && state.size > 0) message += '（' + Math.floor(progress.value) + '%）';
      if (status.textContent !== message) status.textContent = message;
    } catch (error) {
      status.textContent = '未能读取更新状态，请重新检查。';
      progress.hidden = true;
      check.disabled = false;
    }
  }
  check.addEventListener('click', function () {
    if (check.disabled) return;
    check.disabled = true;
    command('check');
  });
  function refresh() {
    if (!document.hidden && !settings.classList.contains('is-hidden')) command('status');
  }
  window.setInterval(refresh, 900);
  document.addEventListener('visibilitychange', refresh);
})();
