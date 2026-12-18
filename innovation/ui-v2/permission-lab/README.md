# 记一下 · 权限与使用场景

测试上线 1.0.68-lab24（95），仅 com.todaytodo.lab。与 lab23 的 AndroidManifest 权限清单逐行一致。首次启动本版展示一次说明，可直接跳过。查看入口为右上角账号 → 设置 → 权限管理。未选择授权也可以使用文字待办和笔记。

## 清单与触发时机

| Android 清单权限 | 使用场景 | 触发与拒绝后的行为 |
|---|---|---|
| POST_NOTIFICATIONS | 到点提醒、提前通知、后台响铃 | Android 13 起申请。首次成功保存含提醒的待办或改时间时先检查，关闭时说明原因。未授权仍保存数据。应用通知与到点通知通道分别检测。 |
| RECORD_AUDIO | 待办、助手、笔记语音输入、录音转写、录音附件和消息录音 | 开始录音前检查。未授权可打字，允许后再点一次才开始录音。WebView 仅向已授权的应用内安全来源提供音频采集。 |
| CAMERA | 拍照、扫描 | 用户点拍照或扫描才说明，未开启时可以从相册或文件选择。 |
| READ_CONTACTS | 从手机通讯录导入 | 先说明读取姓名和号码、筛选和核对流程。授权本身不执行导入。拒绝可手动录入。 |
| SCHEDULE_EXACT_ALARM（最高 API 32） | Android 12 / 12L 精确提醒 | 检测 canScheduleExactAlarms，缺少时跳转闹钟设置。未允许时不保证准时。 |
| USE_EXACT_ALARM | Android 13 及以上精确提醒 | 系统按应用能力处理，检查实际可用状态，不在首页重复申请。 |
| REQUEST_IGNORE_BATTERY_OPTIMIZATIONS | 部分设备的锁屏延迟排查 | 仅在有需要时打开后台运行或原有电池优化设置，不自动加入白名单。厂商自启动属于独立系统设置，无法统一判断。 |
| REQUEST_INSTALL_PACKAGES | GitHub 应用更新 | 仅用户点击安装已校验包时引导允许此来源，返回后再次点击安装。下载铃声无需此权限。 |
| USE_BIOMETRIC | 忘记密码等身份核验 | 调用系统生物识别或锁屏认证，无需应用读取指纹、面部数据。 |
| INTERNET | 云端识别、AI、GitHub、网络同步 | 由系统授予。网络不可用时在线功能受限，本地内容仍可使用。 |
| VIBRATE | 提醒与交互反馈 | 系统按设置控制。 |
| RECEIVE_BOOT_COMPLETED | 重启后恢复提醒 | 系统广播，可能受厂商自启动限制。 |
| WAKE_LOCK | 响铃时短时保持处理器运行 | 由系统处理，用户无需手动授予。 |
| FOREGROUND_SERVICE | 后台提醒服务 | 由系统处理，随提醒运行。 |
| FOREGROUND_SERVICE_MEDIA_PLAYBACK | 到点播放选择的铃声 | 由系统处理，不读取系统音乐库。 |

未声明地理位置、后台定位、通话记录读取、直接拨打、收发短信、所有文件访问或整库照片/音频读取。地名从文字中识别，拨号交给电话应用确认，文件、头像、相册、铃声由用户单选。GitHub 投稿涉及浏览器登录，QQ、微信跳转由目标应用处理。

## 引导策略与后续接入

- 首次仅展示说明，不连续请求权限。SharedPreferences permission_guide 记录是否见过说明、曾申请的权限、上次提醒受阻原因，实际权限每次以系统为准。用户再次打开系统设置或回到应用会刷新。
- 普通无提醒待办、保存失败、取消时间均不触发权限说明。批量保存后仅检查一次。相同阻塞原因不重复弹窗，恢复后可再次提示。通知、到点通道、精确闹钟按顺序检查。
- 新功能上线前在本清单新增触发动作、最小权限、拒绝后替代路径和回归用例。录音和相机复用 permissionFor('mic' / 'camera') 预检，提醒保存后调用 permissionFor('reminder')。停止录音不得受启动检查阻拦。尚未实现的功能不预申请权限。
- Android 参考 [运行时授权](https://developer.android.com/training/permissions/requesting)、[精确闹钟](https://developer.android.com/develop/background-work/services/alarms/schedule)、[通知授权](https://developer.android.com/develop/ui/views/notifications/notification-permission)。

## 构建与验收

在独立工作目录使用原实验版签名，设置 JAVA_HOME 为 JDK 17，运行 python <本目录>/build.py <lab23.apk>，再运行 node <本目录>/test.cjs。脚本校验基线哈希，依赖现有实验版 APK 打包工具，仅生成 lab24。当前构建目录 G:/About/output/permission-lab24。

2026-12-18，M098FE 真机，Android API 37。覆盖安装成功，签名一致，首次安装时间未变。首次升级引导可见，跳过后冷启动未再弹出。原未完成待办、29 条已办、1 条笔记计数及风铃初响仍在，未逐条校验内容。权限管理从通知设置返回后刷新。通知与麦克风已授权，相机和通讯录未授权，四项均与系统一致。点拍照出现说明，取消后待办仍在。自动化覆盖 17 条前端路径及网页版兜底，全部通过。

未清空测试数据，未重新安装全新账户，未替用户授权或撤销已有授权。首次全新安装、各项系统允许/拒绝及永久拒绝、不同 Android 版本与厂商后台限制、附件录音实录、全量提醒复测仍待验收。尚未发布正式版。
