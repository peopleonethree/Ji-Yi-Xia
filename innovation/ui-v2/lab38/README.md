# lab38 功能测试版 114

仅用于 com.todaytodo.lab。冻结输入为 lab37 112 的已签名 APK，输出保留其全部 dex 和渲染进程退出保护。未改正式渠道。不要将测试包、签名材料或镜像加入仓库。

## 构建与复测

从 G:/About/output/lab38 运行 python G:/About/Today-Work/innovation/ui-v2/lab38/build.py ../lab37/Ji-Yi-Xia-lab37.apk。要求 Node 24、Python 3.11+、JDK 17+、ANDROID_SDK_ROOT 指向安装了 35.0.0 的 SDK，沿用本机测试签名。测试从同一输出目录执行 node --test G:/About/Today-Work/innovation/ui-v2/lab38/test.cjs，NODE_PATH 指向现有 jsdom 安装。工作台采用 lab34/workbench.cjs，旧 welcome-music 用例预期批量导入控件已删除，与现行需求冲突。

isolated 源码复制到独立的 G:/About/output/lab38-isolated，kit 加入本次 APK、前版原计划和合成素材。将 build-tools/35.0.0 与 JDK bin 放入 PATH，依次执行 build.py、fixtures.py、delta.py、pack.py。重新构建签名包后先核准哈希再更新 isolated/build.py 中的输入摘要。另需已有 lab30 原包与 lab33 共享镜像、apktool.jar。lab39/115 仅作更新校验样本，禁止安装。下一个实际测试包避开 115。

## 预检边界

早期候选逐行启用 content-visibility 时，交替试验增删耗时开启 4282/2633 ms，关闭 1617/1705 ms。最终方案对至少 256 行的待办以 32 行分块，复用行节点和监听器，归档、笔记长列表按行处理。普通无提醒行延迟创建日期和清除控件。笔记搜索在当前面板最多临时复用 500 个有内容签名的节点，退出或清空搜索释放，标签和摘要重新校验。

独立 AVD 预检仅三次预热和三组重启，不计入 DeepSeek 的 155 项。末次预热 WebView PSS 399345 KiB，三组六步 4264/7234/5392 ms，第二组增删 3304 ms，仍有波动。注意监测长距离跳转、分块高度估算、跨区选择、手账分组和提醒设置。不得从短测推断无泄漏或已通过四小时验收。
