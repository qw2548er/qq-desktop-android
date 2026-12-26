package com.qqport.liuli;

import android.app.Activity;
import android.content.res.AssetManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.DisplayMetrics;
import android.util.Log;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {
    private static final int PORT = 6080;
    private static final String TAG = "QQPort";
    private static Process prootProcess;
    private WebView web;
    private final Handler ui = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        final Window w = getWindow();
        w.setFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN, WindowManager.LayoutParams.FLAG_FULLSCREEN);
        w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setRequestedOrientation(0);
        web = new WebView(this);
        final WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setWebViewClient(new WebViewClient());
        web.setBackgroundColor(0xFF111111);
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);
        setContentView(web);
        hideSystemUi();
        w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE | WindowManager.LayoutParams.SOFT_INPUT_STATE_UNSPECIFIED);
        showStatus("正在启动电脑端 QQ 环境…<br><small>首次启动需要解压运行环境（约 1GB），请稍候 1–2 分钟。</small>");
        startRuntime();
    }

    private void hideSystemUi() {
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) hideSystemUi();
    }

    @Override
    public void onBackPressed() {
        moveTaskToBack(true);
    }

    private void showStatus(final String html) {
        ui.post(new Runnable() {
            public void run() {
                if (web != null) web.loadDataWithBaseURL(null, "<html><body style=\"margin:0;background:#111;color:#ddd;font-family:sans-serif;padding:24px;font-size:16px\">" + html + "</body></html>", "text/html", "utf-8", null);
            }
        });
    }

    private void startRuntime() {
        final File files = getFilesDir();
        final File bundle = new File(files, "bundle");
        final File rootfs = new File(files, "rootfs");
        final File logs = new File(files, "logs");
        logs.mkdirs();
        new Thread(new Runnable() {
            public void run() {
                try {
                    if (!runtimeReady()) {
                        prepare(files, bundle, rootfs);
                        applyOverlay(files, bundle, rootfs);
                        writeDns(rootfs);
                        startProot(files, bundle, rootfs);
                    }
                    boolean ok = false;
                    for (int i = 0; i < 300; i++) {
                        if (runtimeReady()) { ok = true; break; }
                        if (prootProcess != null) {
                            try {
                                int code = prootProcess.exitValue();
                                writeLog(files, "proot exited early with code " + code);
                                break;
                            } catch (IllegalThreadStateException alive) { }
                        }
                        Thread.sleep(1000);
                    }
                    if (ok) {
                        ui.post(new Runnable() { public void run() { if (web != null) web.loadUrl("http://127.0.0.1:" + PORT + "/"); } });
                    } else {
                        final String tail = tailLog(logs);
                        showStatus("启动失败或超时。日志：<br><pre style=\"font-size:11px;white-space:pre-wrap\">" + escape(tail) + "</pre>");
                    }
                } catch (Throwable t) {
                    writeLog(files, "boot error: " + t);
                    final String tail = tailLog(logs);
                    showStatus("启动失败：" + escape(t.toString()) + "<br><pre style=\"font-size:11px;white-space:pre-wrap\">" + escape(tail) + "</pre>");
                }
            }
        }).start();
    }

    private void prepare(File files, File bundle, File rootfs) throws Exception {
        final File marker = new File(rootfs, "opt/qqport/run.sh");
        final File py = new File(rootfs, "usr/bin/python3.12");
        final File qq = new File(rootfs, "opt/qqport/prefix/opt/QQ/qq");
        if (marker.exists() && py.exists() && qq.exists()) return;
        deleteRec(rootfs);
        showStatus("首次启动：正在准备运行环境…");
        bundle.mkdirs();
        rootfs.mkdirs();
        final File proot = new File(bundle, "proot");
        final File loader = new File(bundle, "libexec/proot/loader");
        copyAsset(files, "bundle/proot", proot, true);
        copyAsset(files, "bundle/libexec/proot/loader", loader, true);
        copyAsset(files, "bundle/lib/libtalloc.so.2", new File(bundle, "lib/libtalloc.so.2"), false);
        copyAsset(files, "bundle/lib/libandroid-shmem.so", new File(bundle, "lib/libandroid-shmem.so"), false);
        final File tar = new File(files, "rootfs.tar.gz");
        if (!tar.exists() || tar.length() < 1000) {
            copyAsset(files, "bundle/rootfs.tar.gz", tar, false);
        }
        showStatus("首次启动：正在解压运行环境（约 1GB）…");
        final String out = runCmd(new String[] { "/system/bin/toybox", "tar", "-x", "-z", "-o", "-f", tar.getAbsolutePath(), "-C", rootfs.getAbsolutePath() });
        writeLog(files, "[tar] " + out);
        if (!marker.exists()) throw new RuntimeException("解压运行环境失败: " + out);
        marker.getParentFile().setExecutable(true, false);
        new File(rootfs, "opt/qqport/run.sh").setExecutable(true, false);
        tar.delete();
    }

    private void deleteRec(File f) {
        if (f == null || !f.exists()) return;
        if (f.isDirectory() && !isSymlink(f)) {
            File[] kids = f.listFiles();
            if (kids != null) for (int i = 0; i < kids.length; i++) deleteRec(kids[i]);
        }
        f.delete();
    }

    private boolean isSymlink(File f) {
        try {
            File parent = f.getParentFile();
            if (parent == null) return false;
            File canon = new File(parent.getCanonicalFile(), f.getName());
            return !canon.getCanonicalFile().equals(canon.getAbsoluteFile());
        } catch (Throwable t) { return false; }
    }

    private void writeDns(File rootfs) throws IOException {
        final File etc = new File(rootfs, "etc");
        etc.mkdirs();
        final File f = new File(etc, "resolv.conf");
        final FileOutputStream o = new FileOutputStream(f);
        o.write("nameserver 223.5.5.5\nnameserver 119.29.29.29\nnameserver 114.114.114.114\noptions timeout:2 attempts:2\n".getBytes("UTF-8"));
        o.close();
    }

    private void applyOverlay(File files, File bundle, File rootfs) throws Exception {
        final File dst = new File(files, "overlay.tar.gz");
        copyAsset(files, "bundle/overlay.tar.gz", dst, false);
        final String out = runCmd(new String[] { "/system/bin/toybox", "tar", "-x", "-z", "-o", "-f", dst.getAbsolutePath(), "-C", rootfs.getAbsolutePath() });
        writeLog(files, "[overlay] " + out);
        dst.delete();
        new File(rootfs, "opt/qqport/run.sh").setExecutable(true, false);
    }

    private void startProot(File files, File bundle, File rootfs) throws Exception {
        if (prootProcess != null) {
            try {
                prootProcess.exitValue();
            } catch (IllegalThreadStateException alive) {
                return; // still running
            }
        }
        final DisplayMetrics dm = getResources().getDisplayMetrics();
        final int pxW = Math.max(dm.widthPixels, dm.heightPixels);
        final int pxH = Math.min(dm.widthPixels, dm.heightPixels);
        float d = dm.density;
        if (d < 0.5f) d = 1.0f;
        final int cssW = Math.round(pxW / d);
        final int cssH = Math.round(pxH / d);
        writeLog(files, "screen px=" + pxW + "x" + pxH + " density=" + d + " css=" + cssW + "x" + cssH);
        final File tmpDir = new File(files, "proot-tmp");
        tmpDir.mkdirs();
        final File shmDir = new File(files, "shm");
        shmDir.mkdirs();
        final List<String> cmd = new ArrayList<String>();
        cmd.add(new File(bundle, "proot").getAbsolutePath());
        cmd.add("-0");
        cmd.add("-r"); cmd.add(rootfs.getAbsolutePath());
        cmd.add("-b"); cmd.add("/dev");
        cmd.add("-b"); cmd.add("/proc");
        cmd.add("-b"); cmd.add("/sys");
        cmd.add("-b"); cmd.add("/dev/urandom:/dev/random");
        cmd.add("-b"); cmd.add(shmDir.getAbsolutePath() + ":/dev/shm");
        cmd.add("-w"); cmd.add("/root");
        cmd.add("/usr/bin/env"); cmd.add("-i");
        cmd.add("HOME=/root"); cmd.add("USER=root");
        cmd.add("PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin");
        cmd.add("LANG=C.UTF-8"); cmd.add("LC_ALL=C.UTF-8");
        cmd.add("TERM=xterm-256color"); cmd.add("TMPDIR=/tmp");
        cmd.add("DISPLAY=:99");
        cmd.add("LITELOADERQQNT_PROFILE=/root/.config/QQ/LiteLoaderQQNT");
        cmd.add("QQP_W=" + cssW); cmd.add("QQP_H=" + cssH);
        cmd.add("LD_LIBRARY_PATH=/opt/qqport/prefix/usr/lib/aarch64-linux-gnu:/opt/qqport/prefix/usr/lib");
        cmd.add("/bin/bash"); cmd.add("/opt/qqport/run.sh");
        final ProcessBuilder pb = new ProcessBuilder(cmd);
        pb.directory(files);
        pb.redirectErrorStream(true);
        pb.redirectOutput(ProcessBuilder.Redirect.appendTo(new File(files, "logs/qq.log")));
        pb.environment().put("LD_LIBRARY_PATH", new File(bundle, "lib").getAbsolutePath());
        pb.environment().put("PROOT_TMP_DIR", tmpDir.getAbsolutePath());
        pb.environment().put("PROOT_LOADER", new File(bundle, "libexec/proot/loader").getAbsolutePath());
        prootProcess = pb.start();
        Log.i(TAG, "proot started pid=" + prootProcess);
    }

    private void copyAsset(File files, String name, File dst, boolean executable) throws IOException {
        dst.getParentFile().mkdirs();
        final AssetManager am = getAssets();
        final InputStream in = am.open(name);
        final FileOutputStream out = new FileOutputStream(dst);
        final byte[] buf = new byte[262144];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        in.close();
        out.close();
        if (executable) dst.setExecutable(true, false);
    }

    private String runCmd(String[] cmd) {
        try {
            final ProcessBuilder pb = new ProcessBuilder(cmd);
            pb.redirectErrorStream(true);
            final Process p = pb.start();
            final InputStream in = p.getInputStream();
            final ByteArrayOutputStream bo = new ByteArrayOutputStream();
            final byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) > 0) {
                if (bo.size() < 65536) bo.write(buf, 0, n);
            }
            in.close();
            p.waitFor();
            return bo.toString("UTF-8");
        } catch (Throwable t) {
            return "runCmd error: " + t;
        }
    }

    private boolean portOpen() {
        return portOpen(PORT);
    }

    private boolean runtimeReady() {
        return portOpen(PORT) && portOpen(5900);
    }

    private boolean portOpen(int port) {
        try {
            final Socket s = new Socket();
            s.connect(new InetSocketAddress("127.0.0.1", port), 300);
            s.close();
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    private String tailLog(File logs) {
        try {
            final File f = new File(logs, "qq.log");
            if (!f.exists()) return "(no log)";
            final java.io.RandomAccessFile raf = new java.io.RandomAccessFile(f, "r");
            long len = raf.length();
            long start = Math.max(0, len - 4000);
            raf.seek(start);
            byte[] b = new byte[(int) (len - start)];
            raf.readFully(b);
            raf.close();
            return new String(b, "UTF-8");
        } catch (Throwable t) {
            return "(log read error " + t + ")";
        }
    }

    private static String escape(String s) {
        if (s == null) return "";
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
    }

    private void writeLog(File files, String line) {
        Log.i(TAG, line);
        try {
            final File dir = new File(files, "logs");
            dir.mkdirs();
            final FileOutputStream o = new FileOutputStream(new File(dir, "boot.log"), true);
            o.write((line + "\n").getBytes("UTF-8"));
            o.close();
        } catch (Throwable ignored) { }
    }
}
