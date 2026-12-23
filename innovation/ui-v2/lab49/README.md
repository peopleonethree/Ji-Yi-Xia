# lab49：删除保护与实测误听候选

接续 lab48 的功能测试版修复（测试上线，不是正式发布）。基于 lab48 APK 只替换 manifest 版本、`assets/js/app.js`、`assets/styles.css`；native/模型/其它资产不变。

## 本轮修复

1. **待办误删保护（P0）**
   - `deleteTodo` 增加 700ms 防抖，避免删除后列表重排时同一坐标第二击删掉下一条。
   - 单条删除的 toast 提供 6.5 秒「撤销」按钮（`todo-delete-undo`），按原索引恢复并通过 `saveTodos()` 重新同步未来提醒。
   - 带操作的 toast 使用顶部安全区 `has-action`，避免被底部系统媒体条/键盘遮住；语音加入待办的撤销共用此容器。
   - 仅覆盖单条待办删除；批量/已办删除原有确认逻辑不变。已送达通知不会被 Undo 复活。

2. **真实误听候选覆盖（P1，仅手选，不自动改原文）**
   - 动作：`祭快递→寄快递`，动作后允许尾音 `你/啊/呀/吧/呢`。
   - 地点：`打兴机场→大兴机场`、`大兴机杨/机厂→大兴机场`。
   - 姓名别名：`李信/礼四→李四、李思、李斯`；`你司/里司→李思、李斯、李四`；`里斯`继续三位候选。
   - 姓名后文兼容 `几块儿地/几块地啊` 等口语形态，保持原文字不变。
   - 可选手动清理：去掉开头连续「嗯嗯…」、去掉动作/土地后的尾音。
   - 保留 lab46/lab48 已验收约定：`给李四几块地` 仍手选提供 `几块地→寄快递`，不自动改；真实土地/分配等负例仍不触发动作候选。

3. **lab48 R5-01 勘误**
   - lab48 已通过 `.vox-review-scroll` 在横屏滚动访问全部候选。此前把滚动容器内屏外元素的 DOM bounds 误判为遮挡；真实 Chromium 布局回归 6 个视口全部通过。lab49 未改布局，撤回 lab48-D02。

## 文件

- `apply_changes.py`：从 lab48 输出资产生成 lab49 的 `assets/js/app.js`、`assets/styles.css` 的补丁脚本（唯一源码改动生成器）。
- `app-lab48-to-lab49.patch`、`styles-lab48-to-lab49.patch`：生成的 unified diff。
- `build_lab49.py`：从已签名 lab48 APK 重新打包、改 manifest 为 `1.0.68-lab49` code132、zipalign/apksigner 签名并逐项校验未改条目 CRC。
- `build_formal.py`：把已验收的 lab49 运行时转为正式包。基于 lab49 APK 还原包名常量到 `com.todaytodo.app`（Manifest/资源/相关dex，重算dex校验），正式版本 `1.0.68-ui16` code90、label「记一下」；用原生产 keystore（别名 todaytodo）签名并校验证书 `208d51e3…0d1be0`。产出 `G:/About/output/jiyixia-ui16-release/Ji-Yi-Xia-v1.0.68-ui16.apk`。
- `test.cjs`：新增 4 项 jsdom 回归：观察误听候选覆盖、负例保持、误删防抖/Undo/通知重同步、修复后解析。运行方式：

```powershell
# 工作目录需有 assets/（从最终 APK 导出或 lab48-test 的 assets 加上本目录生成的两个文件）
$env:NODE_PATH='G:/About/Today-Work/voice-session-fix-20261026/node_modules'
$env:LAB49_APP_ENV='<lab1/tests/app-env.cjs 的绝对路径；仓库默认会自动找 ../../lab1/tests/app-env.cjs>'
node --test test.cjs
```

## 验证摘要

- 既有 lab43–48 回归 **28/28** + 新增 **4/4** = **32/32**；127 行文本回放与参考逐格一致。
- smoke exit0；burst 四档各20批/1000循环全部 complete / pass1 fail0 / exit0；3000档 elapsed 346.79s，未再出现60秒误中断。
- 真机 `com.todaytodo.lab` 保留数据覆盖安装成功。实机验证同坐标双击仅删除一条、顶部可见撤销条可恢复；测试用合成待办全部清理，未改用户原待办。
- 构建产物：`G:/About/output/lab49/Ji-Yi-Xia-lab49.apk`，659,742,075字节，SHA-256 `72df31d13143bc1db143a6c079d73c42495842cddda39d838920bdc442506eef`，debug签名证书SHA-256 `d280e8fb…54ece`。
- 未运行 lab49 完整四小时长稳，不宣称关闭 lab48-D05 排查信号；该风险说明保留在 lab49 测试记录中。正式包 ui16 已完成同签名覆盖安装并保留用户原数据，发布资产与摘要以 GitHub Release `v1.0.68-ui16` 为准。
