# lab33 独立模拟器与 151 项补测

只测试 com.todaytodo.lab 1.0.68-lab33（104）。本目录保留搭建脚本、AVD 文本模板、更新样本生成脚本和空白计划。没有发布安装包、系统镜像、虚拟磁盘、签名文件或测试结果。等待 DeepSeek 回交，不能据此判定正式版合格。

[151 项执行记录](kit/151项执行记录.csv) 是唯一计分表。R4 有 73 项，R6 有 30 项，41 项需要 ARM64 真机或本人配合，另有 3 项环境回归和 4 项入口或迁移待确认。参见[环境操作](kit/01-环境与操作.md)、[口述清单](kit/口述及键盘表.csv)及[分步表](kit/原计划/分步耗时.csv)。原计划含历史用例，只按 151 项编号执行。

## 使用已有环境

- 仓库内可直接执行 python kit/run.py progress 核对表格。复测时使用独立工作副本，勿将个人数据、结果或媒体写入 Git。
- 在同一台 Windows 主机解压已交付的 DeepSeek ZIP。进入解压根目录，依次执行 python run.py check、python run.py init 和 python run.py start small。完整性清单、还原数据、素材、浏览器运行目录只随本地包提供。不要混用仓库文件与旧包的校验清单。
- 只使用 start.ps1 分配的专用实例。首次铺底用 python avd.py prepare small，有数据后用 python avd.py verify small，停止用 python avd.py stop small。参数可换 medium 或 large。脚本限定 AVD 名和端口，不要使用默认 adb 设备。

## 从源码重建本机环境

以下路径沿用本机配置。需要 WHPX、Python 3.11+、Node 24、PowerShell 7、JDK 17、Android SDK（D:/MovedData/AndroidSdk，API 34、build-tools 35.0.0、platform-tools、emulator）。仓库根为 G:/About/Today-Work。把 JDK bin 和 build-tools 35.0.0 放到当前终端 PATH。使用本机测试签名及用户目录 android-tools/apktool.jar（2.9.3）。

1. 仅在全新搭建时，将本目录复制到 G:/About/output/lab33-isolated，在该目录执行下面的构建命令。已有环境不要覆盖。须自行提供经授权的原始 lab33 包，位置为相邻的 lab33/Ji-Yi-Xia-lab33.apk，脚本检查原包摘要。
2. 确认已接受 Android SDK 对应许可后，按需执行 python get.py 获取并检查 Google API 34 r14 镜像。已有镜像跳过。不要提交下载分片或解压内容。
3. 执行 python build.py，再执行 python fixtures.py。前者制作模拟器专用副本，后者编译包含 WelcomeMusic 的更新副本、生成两种签名的下载样本和本地校验清单。测试签名需与原包一致，不能使用正式签名。生成的高版本样本只供回环服务使用。
4. 进入 kit 后执行 python run.py check，再启动所需实例。源码构建不执行 init。浏览器与多媒体测试使用本地总包所附配套文件。更新源只绑定本机回环，启动 update 后在 kit 执行 python source.py serve update，场景与证据要求见环境操作说明。

原始 APK 在 x86 翻译环境的离线语音预热线程出现崩溃，模拟器副本跳过两个预热方法。其测试结论不能替代原版 ARM64 验收。更新专用副本另外将请求定向至本机服务，保留包名、版本、摘要和签名检查。
