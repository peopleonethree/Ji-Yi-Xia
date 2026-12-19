# 记一下 · 功能测试 lab35（108）

仅用于 com.todaytodo.lab，等待 DeepSeek 专项复测。正式版未发布。

## 性能修复及回归

build.py 从校验过的 lab34（106）基线增量构建。关联笔记按 200 条分批读取，复用已加载的标签。保存时复用未改变的笔记行，启动时延迟渲染隐藏的大列表。窗口内 lab35Timing() 保留最近 80 次同步操作的名称、耗时和返回状态，不存正文。

使用 Python 3.11+、JDK 17、Android SDK Build Tools 35.0.0 及本机测试签名。在独立输出目录执行 python <源码目录>/build.py <lab34原包路径>，ANDROID_SDK_ROOT 指向 SDK。安装包、密钥和模拟器镜像均在仓库外保管。

在测试目录分别解出 lab35 的 assets 和 lab30 的 old/assets。使用 Node 24，NODE_PATH 指向项目 voice-session-fix-20261026/node_modules。在该目录执行 node --test <源码目录>/test.cjs <源码目录>/migration.cjs。工作台复用 node <源码目录>/../lab34/workbench.cjs <lab35原包路径>。迁移测试复用旧版写入的合成存储，真实覆盖升级仍需独立设备验收。

## 专项复测

在本目录运行 python isolated/kit/run.py progress 校验 [110 项专项记录](isolated/kit/专项复测记录.csv)。另有 [42 项真机检查](isolated/kit/ARM64待本人配合.csv)。历史七步法参见 [lab33 原计划](../lab33/isolated/kit/原计划/)。

[启动提示词](isolated/kit/00-先读-DeepSeek启动提示词.txt)和[操作说明](isolated/kit/01-操作说明.md)供本机离线交接包使用。check 和 init 需要交接包的校验清单及本地差分材料。isolated 下构建、样本和打包脚本依赖本机专用目录及既有共享镜像。模拟器配置仅包含文本模板。来源授权页和安装确认页分别取证，禁止实际安装更新样本。保留首轮异常与重试，避免误计为通过。
