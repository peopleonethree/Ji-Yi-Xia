# lab36（110）功能测试

增量构建使用已签名的 lab35（108）原包。在独立输出目录设置 ANDROID_SDK_ROOT 与 JDK 17，执行 python <源码目录>/build.py <lab35原包>。本地签名和 SDK Build Tools 35.0.0 沿用 lab35。签名、APK、差分和镜像不入库。

使用 Node 24 和 voice-session-fix-20261026 的 jsdom，以解出 assets 的目录为工作目录执行 node --test <源码目录>/test.cjs。沿用 lab35 的迁移和笔记测试、lab34 的工作台专项；诊断 API 保持 lab35Timing 以兼容已有用例。模拟器计时细节见 isolated/kit/01-操作说明.md。run.py check 与 init 需要本机离线复测包。126 项主表和 42 项真机检查均等待复测，未正式上线。
