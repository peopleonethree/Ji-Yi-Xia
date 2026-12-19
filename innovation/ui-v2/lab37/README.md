# lab37（112）功能测试

在空白输出目录使用 JDK 17、Android Build Tools 35.0.0、Python 3.11+ 和本机 android-tools/apktool.jar，执行 python <源码目录>/build.py <lab36原包路径>。基线为签名版 110。仅更新主 dex 与清单，保持 WebView 静态资源和业务数据结构。渲染器丢失时销毁该视图并重建页面，30 秒内再次异常时退出页面以免循环。未保存内容可能丢失。

Android 14 x86_64 上三次历史异常均有 dumpMemInfo 帧；同一模拟器的 lab35 和 lab36 空档也能复现。改用 --local 并检查 PID 连续性。禁止将模拟器特定故障推断为所有真机都受影响。离线执行 python isolated/kit/test_sampling.py。工作台和网页回归沿用 lab36 测试环境。复测依据 isolated/kit/01-操作说明.md；完整性校验和样本还原依赖本机交接包。未正式上线。
