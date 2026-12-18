# 记一下 · 首次打开背景音乐（功能测试 1.0.68-lab28）

测试上线。仅 `com.todaytodo.lab`。构建输入为 lab24 底包（与 lab27 相同流程），产物同时包含更新检查的限流备用查询、铃声库与本功能。未改正式版，未向 GitHub 发布测试包。

## 行为与验收标准

- 触发：软件第一次安装后第一次打开，以及每次版本更新（versionName 变化）后的第一次打开。
  用 SharedPreferences `welcome_music.version` 记录已处理版本；同一版本再次打开不播放。
- 播放：自动播放《归舟未至·第九版》（`assets/guizhou-v9/1.wav`，52,992,044 字节，约 3 分 04 秒），整首播完一遍后自动停止；进入后台（onStop，离开应用）也自动停止。
- 不听：播放期间屏幕底部显示悬浮条「正在播放《归舟未至·第九版》」和「不听」按钮；点「不听」立即停止播放并移除悬浮条。
- 只停本次：点「不听」不写“永久关闭”记录，下次版本更新后的第一次打开仍会自动播放并再次显示「不听」。
- 走媒体音量（USAGE_MEDIA / CONTENT_TYPE_MUSIC），不改当前铃声、不改系统音量、不申请新权限。

## 实现

- `WelcomeMusic.java`：版本判断（`first`）、播放与悬浮条（`MediaPlayer` + `android.R.id.content` 底部悬浮条）、`leave` 停止。
- `build.py`：在 lab24 的 `classes.dex` 中注入 smali 钩子：
  - `MainActivity$LocalAssetClient.onPageFinished` 在 `PermissionGuide.first` 后调用 `WelcomeMusic.first`；
  - `MainActivity.onStop` 调用 `WelcomeMusic.leave`。
  并把 `WelcomeMusic` 与更新组件一起打进 `classes5.dex`。可选参数：`build.py <lab24.apk> <wav> [versionName] [versionCode]`，默认 `1.0.68-lab28`/99。

## 构建

在独立目录设置 `JAVA_HOME` 为 JDK 17、`ANDROID_SDK_ROOT=D:/MovedData/AndroidSdk`：

```
python <本目录>/build.py <lab24.apk> "<归舟未至·第九版.wav>"            # 1.0.68-lab28 (99)
python <本目录>/build.py <lab24.apk> "<归舟未至·第九版.wav>" 1.0.68-lab29 100
python <本目录>/build.py <lab24.apk> "<归舟未至·第九版.wav>" 1.0.68-lab30 101
```

离线校验产物（在工作目录）：`python <本目录>/verify.py <apk> "<归舟未至·第九版.wav>"`。

## 测试记录

2026-12-18 M098FE（c0b8de95），测试上线，未改正式版、未向 GitHub 发布。

- 构建与包：
  - lab28：`Ji-Yi-Xia-lab28.apk`，1.0.68-lab28（99），SHA-256 `00379555FFB0F6FED73F2BF35B7633F60A8C59B2B3071A005797486FE43B3B8C`（默认构建）
  - lab29：`Ji-Yi-Xia-lab29.apk`，1.0.68-lab29（100），`FD527E11656410FD493F8EB26DEE5ACA746A673512862E0570652EB84E896CAA`（仅版本号 +1，用于验证“下一次更新”）
  - lab30：`Ji-Yi-Xia-lab30.apk`，1.0.68-lab30（101），`D3AD532C681E0779CBEBA7E6B829B295286159DC105FBD1BC83596F1B5E9B55C`（同上）
  - `verify.py` 对三个包的离线检查通过（音频字节一致、classes.dex 钩子、classes5.dex 含 WelcomeMusic 与更新备用查询、设置页文案）。
- lab27 → lab28 覆盖安装（更新后首次打开）：自动开始播放，logcat `WelcomeMusic: first 1.0.68-lab28`、`started 归舟未至·第九版`；底部悬浮条「正在播放《归舟未至·第九版》」+「不听」可见；系统音频 `MediaPlayer u/pid:10382 state:started usage=USAGE_MEDIA content=CONTENT_TYPE_MUSIC`，媒体音量 55/150 未静音。
- 整首一遍：11:35:28.882 开始，11:38:33.108 `completed`（约 3 分 04 秒），悬浮条自动消失，应用无残留播放器。
- 同版本再次冷启动：无新增 WelcomeMusic 日志、无悬浮条、无播放器。
- lab28 → lab29 覆盖安装（下一次更新后首次打开）：再次自动播放并显示悬浮条与「不听」；点「不听」立即 `stopped`，悬浮条移除，音频 `state:started` 计数 0；同版本重启不再播放。
- lab28/29 → lab30 覆盖安装：自动播放；按 Home 离开应用 1.8 秒内 `stopped`、无残留播放器，回到应用同版本不再播放也不显示悬浮条。
- 回归：设置页显示 1.0.68-lab30，点「检查应用更新」（GitHub API 仍 403）经备用查询显示「当前已是最新测试版（1.0.68-lab30）」；当前铃声仍为「微澜.wav」，待办数据未变。

### 稳定性压测（lab30，2026-12-18 11:47:59–11:53:37）

脚本 `G:/About/output/stress-lab30/stress.py`，结果 `results.json` / `RESULTS.md` / `stress.log`。共 100 个操作步骤，全程无人工干预：
冷启动 20 次（force-stop → `am start -W`）→ 界面导航 10 轮（已办/笔记/今日待办切换 + 消息提醒与词库 + 词库与纠错 + 设置弹层开/关，60 次交互）→ 前后台切换 15 次（Home → 回前台）→ 设置页检查更新 5 次。

| 指标 | 结果 |
| --- | --- |
| 崩溃率 | 0%（崩溃 0、ANR 0；crash/events 缓冲区无该包记录） |
| 冷启动耗时 p95 | 153 ms（20 次：min 138 / 中位 143 / 均值 143.5 / p95 153 / max 153 ms） |
| 回前台耗时 | 15/15 次 `TotalTime=0 ms`，均立即回到前台 |
| 内存峰值 | PSS 207.4 MB（212,418 KB）、RSS 407.5 MB（417,244 KB），出现在第 5 次检查更新后的最终采样 |

- A 冷启动 ×20：20/20 成功；前 5 次均值 143.2 ms、后 5 次 144.2 ms（无退化）；PSS 171.6–172.1 MB 稳定。
- B 导航循环 ×10：10/10 回到主页面；PSS 194.1 → 198.4 → 200.8 → 203.6 MB（第 1 轮“消息提醒与词库”首次打开约 1 秒内未渲染完记为 1 次超时，后续正常，非功能失败）。
- C 前后台 ×15：15/15 正常；按 Home 后 PSS 回落至 170.8 MB（174,886 KB），无累积泄漏。
- D 检查更新 ×5：5/5 返回「当前已是最新测试版（1.0.68-lab30）」；耗时 7.92 / 5.38 / 5.37 / 5.37 / 5.35 s。
- 收尾：电池温度 13.8 → 15.1 °C；版本未变；数据完好（剩余 0 项 · 已办 30 · 笔记 1）。
- 说明：启动耗时取 `am start -W` 的 `TotalTime`（Activity 首帧显示，不含 WebView 全部可交互）；内存为分阶段采样，峰值取采样点最大值。

## 已知限制

- 未做清空数据的全新安装实测（避免清空现有账户数据）；全新安装与更新后首次打开走同一段“无版本记录即触发”的路径。
- 自动化验证覆盖到播放器开始/停止/播完与界面状态；实际听感需用户确认。
- 离开应用（onStop）即停止，不提供后台/锁屏播放。


## lab31 工作台首次打开回归（2026-12-18）

测试环境为 com.todaytodo.lab 1.0.68-lab31（102），M098FE，Android 17。仅测试上线，未发布正式版。

lab24 底包内的 message-workbench.js 仍会访问 cleanup-legacy.js 移除的姓名输入框。lab30 首次点击时清空缺失控件抛出 TypeError，提前写入的账号标记导致第二次跳过数据加载。专项冷启动复现 4/4。打包时保留底包的录音与历史记录逻辑，跳过缺失的可选控件，完成初始化再写入账号标记。

使用原 lab24 底包及第九版 WAV，通过 build.py 指定 1.0.68-lab31 102。执行 node test-workbench-apk.cjs <APK路径> 检验实际包内脚本在清理前绑定、清理后绑定、完整控件三种条件下的打开、草稿恢复和账号隔离。旧包 1/3，新包 3/3。原消息回归 8/8。

- 14:33:12 至 14:38:48 完成 100 步真机压力测试。保留点击消息入口后等 1 秒再取控件树的原条件，核对新快照和 WebView 异常，不清空系统日志。
- 冷启动 20/20，Android TotalTime 中位 139 ms，P95 149 ms。导航 10/10 轮，前后台 15/15 次，更新检查 5/5 次。异常、崩溃、ANR 均为 0。最终 PSS 209 MiB，剩余 0 项、已办 30 项、笔记 1 条。
- 额外 4 次独立冷启动，首击打开 4/4。逐次核对截图与标题，末轮进入本地词库成功。未向外发送消息。以上测试未测量工作台精确首帧耗时。
- APK SHA-256 为 36BE3BA67F2D541036F9805902D4285D53A4B2429F45E696E7D2562E57B7EBD4。
