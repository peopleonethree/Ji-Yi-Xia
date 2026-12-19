# 记一下 · 功能测试 lab34（106）

仅用于 com.todaytodo.lab。等待 DeepSeek 复测，未通过正式上线验收。

## 构建与回归

- 在独立空输出目录用 Python 执行本目录 build.py，唯一参数为已签名的 lab33（104）APK 绝对路径。脚本核对基线摘要，增量修订 WebView 和版本信息，使用本机 Android 调试签名。需要原测试签名、JDK 17 和 Android SDK Build Tools 35.0.0。不要在仓库目录生成安装包。
- 使用 Node 24 和项目 voice-session-fix-20261026 的 jsdom。将 NODE_PATH 指向该目录的 node_modules。将 lab34 APK 的 assets 目录完整解到测试工作目录，在该工作目录执行 node --test <本目录绝对路径>/test.cjs，再执行 node <本目录绝对路径>/workbench.cjs <lab34安装包路径>。
- 专项覆盖大列表更新、笔记搜索清空及过期回调、姓名与通话记录导入、容量限制和旧备份迁入。旧数据需本人提供导出文本并确认，不自动认领无归属档案。R4-002 原生崩溃仍需复测。

## 151 项复测

在本目录运行 python isolated/kit/run.py progress 可独立校验[记录表](isolated/kit/151项执行记录.csv)。[分步计划](../lab33/isolated/kit/原计划/)沿用上轮方法，以本轮编号和环境为准。测试证据保存在独立工作副本。

[启动提示词](isolated/kit/00-先读-DeepSeek启动提示词.txt)和[操作说明](isolated/kit/01-环境与操作.md)中的 check、init 等命令供本机离线交接包使用。仓库未包含安装包、差分数据、素材、镜像或签名文件，不能只靠源码执行还原。

模拟器沿用 lab33 的 Android 14 共享镜像。本机工作目录为 G:/About/output/lab34-isolated，使用 isolated/avd 下的配置模板。isolated/build.py 和 fixtures.py 仅在该目录执行，前者锁定交接包对应的 APK 摘要，后者依赖前者。模拟器和更新样本均不得装入日用手机。来源授权与安装、锁屏声音、真人口述须另验。
