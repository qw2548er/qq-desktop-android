# QQ琉璃 · 电脑端 QQ 安卓移植版（单 APK）

把**官方 Linux 版 QQ（QQNT 3.2.36-55723 arm64）**原封不动装进一个 Android APK 里运行：
APK 内置 Ubuntu 24.04 rootfs + proot + Xvfb + x11vnc + 网页查看器（noVNC core），
并预装 **LiteLoaderQQNT 1.4.1 + 琉璃主题（qqnt-liuli-theme `liteloader` 分支 1.3.5）** 作为默认界面。
QQ 登录、消息、好友关系全部走官方 Linux QQ 客户端自己的官方渠道（扫码 / 账密），没有任何第三方协议或破解登录。

![APK 实机画面（横屏铺满，QQ 登录页；截图为旧版工具栏，最新版默认隐藏只留右下角「≡」悬浮球）](docs/screenshot-apk.jpg)

## 功能

- **单 APK 自带运行时**：首次启动自动解压约 1.5GB 环境（约 1–2 分钟），之后直接进 QQ；不依赖 DSH、Termux 或任何其他 App。APK 约 581MB，请保证手机剩余空间 ≥ 3GB。
- **固定横屏**：Activity 锁定横屏 + 全屏沉浸（隐藏状态栏/导航栏），`keepScreenOn`。
- **屏幕 1:1 标准适配**：APK 按手机真实分辨率 ÷ 密度算出 WebView 的 CSS 视口尺寸（本机 1820×833），把 guest 里 Xvfb 的虚拟桌面直接设成同一尺寸；WebView 容器宽高 = 虚拟桌面，画面不缩放不黑边铺满整屏；QQ 窗口由分屏器自动铺满。登录窗/主窗口可自由缩放（已实测 QQ 登录窗会跟随窗口自适应排版）。
- **多窗口分屏适配器**（右下角「分屏」按钮 / 自动监听）：
  - 1 个窗口：自动铺满全屏；
  - 2 个窗口：左右对半；
  - 3 个及以上窗口：`左1｜右上下`（左半大窗 + 右上/右下）⇄ 「分屏」按钮切换为 `左上下｜右1`（左上/左下 + 右半大窗）；
  - 新窗口出现/关闭/被移动时 1.2 秒内自动重排；Python + xdotool 实现（`runtime/viewer/tiler.py`），WebView 里的按钮通过 `/api/tile?mode=toggle` 控制。
- **隐藏式悬浮工具栏**：键盘/分屏/适应/全屏四个按键默认隐藏，右下角只留一个半透明「≡」悬浮小球；点小球才展开工具栏（6 秒无操作或点空白自动收起），小球可按住拖动到屏幕任意位置（自动贴边不跑出屏幕），不挡 QQ 内容。
- **输入**：展开工具栏点「键盘」→ 输入条，直接打字发送到 QQ；中文/长文本点「粘贴」（写入 X 剪贴板 + Ctrl+V）。「适应」切换缩放/1:1；「全屏」。
- **内置诊断**：`/api/tile`、`/api/log?name=qq.log|xvfb.log|x11vnc.log|viewer.log`（仅本机 127.0.0.1:6080）。
- **未改动 QQ 本体与官方登录通道**；LiteLoader + 琉璃以标准方式安装（`resources/app/package.json` 的 `main` 指向 `app_launcher/LiteLoader.js`，插件目录在 `~/.config/QQ/LiteLoaderQQNT/plugins/liuli-dsh-theme`，默认启用）。

## 安装与使用

1. 到本仓库 **Releases** 下载 `QQDesktop-Android.apk`（sha256 见 release 说明）并安装（ARM64，Android 8+；targetSdk 28，会提示「为旧版 Android 构建」，允许即可）。
2. 打开 **QQ琉璃**：首次启动显示「正在准备运行环境…」，解压 1–2 分钟（视手机性能），随后进入 QQ 登录页（横屏铺满）。
3. 登录：
   - 二维码在屏幕上时：用**另一台设备的 QQ 相机扫一扫**；同一台手机用相册/长按识别二维码会被 QQ 拒绝（官方安全限制）。
   - 或者点「账密登录」输入 QQ 号/密码，按提示走「新设备安全验证」（短信验证码或另一台设备扫码）。
4. 登录后主界面加载琉璃主题；开多个聊天窗口时自动分屏，点右下角悬浮球「≡」→「分屏」按钮切换布局。
5. 点「≡」→「键盘」输入文字；悬浮球可拖到任意位置；APK 无前台服务，**建议保持 App 在前台使用**（见限制）。

> 小提示：登录页/窗口都能点；QQ 的二维码约 2 分钟过期，过期点窗口里的「刷新」。

## 仓库结构

```
android-app/          Android 工程源码（无 Gradle；javac + dalvik-dx + 手写 AXML manifest + jarsigner v1）
  src/com/qqport/liuli/MainActivity.java   Activity：WebView、横屏全屏、解压 rootfs、启动 proot、1:1 尺寸、诊断页
  stubs/            编译用 Android API 桩类（仅参与 javac，不进 dex）
  axml_build.py     生成二进制 AndroidManifest.xml（不依赖 aapt）
  build_apk.py      一键构建 APK（需 tools/ 下 JDK17、dalvik-dx.jar；bundle 目录）
runtime/             装进 rootfs 的运行脚本与查看器
  run.sh            启动 Xvfb（-nolock）→ x11vnc（-noshm）→ wsproxy/tiler → QQ（loop）
  LiteLoader.js     resources/app/app_launcher/LiteLoader.js（相对 require LiteLoaderQQNT/src/main.js）
  viewer/           index.html（noVNC 查看器 UI：键盘/粘贴/分屏切换）、wsproxy.py（HTTP+WebSocket→VNC+分屏 API+日志 API）、tiler.py
  start-qq.sh 等    早期在 DSH/宿主 Ubuntu 里直接运行的脚本（开发调试用，APK 不需要）
docs/               截图
tools/              辅助脚本（Ubuntu 依赖解析器、xdotool 假窗口测试脚本）
```

## 从源码重建

APK 构建不需要 Android SDK/aapt/Gradle，只需要：

- Linux arm64（或任意能运行 JDK 的机器）：`tools/jdk/`（OpenJDK 17 arm64）、`tools/dalvik-dx.jar`（`com.jakewharton.android.repackaged:dalvik-dx:9.0.0_r3`）
- `android/bundle/`：
  - `proot`、`libexec/proot/loader`、`lib/libtalloc.so.2`、`lib/libandroid-shmem.so`（来自 Termux `proot`/`libtalloc`/`libandroid-shmem` 包）
  - `rootfs.tar.gz`（约 609MB）：Ubuntu 24.04 arm64 基础系统 + `/opt/qqport/prefix`（官方 `QQ_3.2.36_261216_arm64_01.deb` 解包 + 补充库 + LiteLoaderQQNT 1.4.1 + 琉璃 liteloader 分支） + `overlay.tar.gz`
  - `overlay.tar.gz`：由 `build_apk.py` 从 `android/overlay/` 自动生成（含 `runtime/run.sh`、最新 viewer 脚本、`LiteLoader.js`）
- 运行 `python3 android-app/build_apk.py --bundle <bundle目录>` → `dist/QQDesktop-Android.apk`（v1 JAR 签名，首次会生成 `apk-src/ks.jks`）。

关键修复记录（踩坑）：
1. LiteLoader 1.4.1 在 Node 24 / Electron 40 下 `dirent.path` 已改名 → 补丁 `dirent.parentPath ?? dirent.path`。
2. `LiteLoader.js` 不能写绝对路径（旧工作区路径）→ 改为相对 require。
3. Termux proot 非伪 root 下 Xvfb `-nolock` 仅 root 可用 → proot 加 `-0`。
4. x11vnc 在 Android seccomp 下 `shmget` 被禁（`Function not implemented`）→ 加 `-noshm`。
5. 需把 `/dev/shm` 绑定到可写目录、`/dev/urandom:/dev/random`；Xvfb 需 rootfs 内 `/usr/bin/xkbcomp` 指向 `/opt/qqport/prefix/usr/bin/xkbcomp`。
6. QQ 的 Chromium 会继承代理环境变量 → 运行环境清掉代理变量并加 `--no-proxy-server`。
7. WebView 需等 6080（查看器）与 5900（VNC）都就绪再加载页面，否则首帧连接失败。

## 已知限制（如实说明）

- **Termux:X11**：图上那个 App 本版本**没有集成进 APK**。Termux:X11 由独立 App + 需在 Termux 侧运行的伴侣 X server 组成，无法直接塞进单个 APK；本 APK 已内置同等的 X 显示链路（Xvfb + x11vnc + 内置 WebView noVNC 查看器），用户不需要再装 Termux:X11。Release 附件里放了 `Termux-X11-nightly.apk` 供你单独玩/后续整合（本 APK 不依赖它）。
- **无声音**、无系统通知/托盘；切到后台可能被系统冻结/回收（无前台 Service）；杀 App 即结束 QQ。
- **琉璃主题**作者只保证 Windows QQ 9.9.36；本包在官方 Linux QQ 3.2.36 上已确认 LiteLoader/琉璃注入并渲染登录页（`main loaded`、`renderer ready`），**登录后的聊天主界面未在真机用账号实测**；若主界面异常，可在 issue 反馈截图/诊断日志。
- **LiteLoaderQQNT 风控**：其官方 README 提醒 QQ 安全中心可能视其为外挂并下线设备/封号，请自行评估。
- 多窗口分屏：1 窗/2 窗/3 窗的分区算法、按钮切换与自动重排已用模拟窗口（WM_CLASS=QQ）在 Xvfb 上验证；因未登录账号，**尚未用 3 个真实 QQ 聊天窗口实测**。
- APK 体积大（581MB，首次安装+解压占 ~2.2GB）；未做 APK 增量更新/自动更新；未内置账号数据（干净首次登录）。
- 网络：依赖手机本身网络；部分网络/新设备环境会触发 QQ 新设备安全验证（正常官方风控）。

## 第三方与许可

- QQ / Linux QQ：© Tencent；本 APK 为个人使用打包官方 Linux 安装包，不含任何修改登录/协议逻辑。
- [琉璃 qqnt-liuli-theme](https://github.com/LilycleHeart/qqnt-liuli-theme)（MIT，liteloader 分支）与 [LiteLoaderQQNT](https://github.com/LiteLoaderQQNT/LiteLoaderQQNT)（MIT）。
- [noVNC](https://github.com/novnc/noVNC) core（MPL-2.0）、Termux proot（GPLv2）、Xvfb/x11vnc（各自许可，来自 Ubuntu/Termux 包）。
- 本项目自写代码（android-app、runtime、tools）：MIT。
