#!/usr/bin/env python3
"""Build the QQDesktop Android APK (javac + dx + handcrafted AXML + v1 signing)."""
import os, sys, shutil, subprocess, zipfile, time

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
TOOLS = os.path.join(ROOT, 'tools')
JAVA = os.path.join(TOOLS, 'jdk/usr/lib/jvm/java-17-openjdk-arm64/bin/java')
JAVAC = os.path.join(TOOLS, 'jdk/usr/lib/jvm/java-17-openjdk-arm64/bin/javac')
KEYTOOL = os.path.join(TOOLS, 'jdk/usr/lib/jvm/java-17-openjdk-arm64/bin/keytool')
JARSIGNER = os.path.join(TOOLS, 'jdk/usr/lib/jvm/java-17-openjdk-arm64/bin/jarsigner')
DX_JAR = os.path.join(TOOLS, 'dalvik-dx.jar')
BUNDLE = os.path.join(ROOT, 'android/bundle')
BUILD = os.path.join(BASE, 'build')
DIST = os.path.join(ROOT, 'dist')
KS = os.path.join(BASE, 'ks.jks')
PASS = 'qqport123'

def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        print('FAIL:', ' '.join(args))
        print(r.stdout[-4000:]); print(r.stderr[-4000:])
        sys.exit(1)
    return r.stdout

def main():
    # optional --bundle DIR override
    bundle = BUNDLE
    for i, a in enumerate(sys.argv):
        if a == '--bundle' and i + 1 < len(sys.argv):
            bundle = sys.argv[i + 1]
    shutil.rmtree(BUILD, ignore_errors=True)
    stubs_out = os.path.join(BUILD, 'stubs')
    app_out = os.path.join(BUILD, 'classes')
    os.makedirs(stubs_out); os.makedirs(app_out); os.makedirs(DIST, exist_ok=True)

    stub_files = []
    for dp, dn, fn in os.walk(os.path.join(BASE, 'stubs')):
        for f in fn:
            if f.endswith('.java'): stub_files.append(os.path.join(dp, f))
    run([JAVAC, '--release', '8', '-d', stubs_out] + stub_files)
    app_files = []
    for dp, dn, fn in os.walk(os.path.join(BASE, 'src')):
        for f in fn:
            if f.endswith('.java'): app_files.append(os.path.join(dp, f))
    run([JAVAC, '--release', '8', '-cp', stubs_out, '-d', app_out] + app_files)
    dex = os.path.join(BUILD, 'classes.dex')
    run([JAVA, '-cp', DX_JAR, 'com.android.dx.command.Main', '--dex', '--output=' + dex, app_out])
    print('[+] classes.dex', os.path.getsize(dex))

    # manifest
    sys.path.insert(0, BASE)
    import axml_build
    manifest = axml_build.build_axml(axml_build.build_manifest())
    mf = os.path.join(BUILD, 'AndroidManifest.xml')
    open(mf, 'wb').write(manifest)

    # overlay (small runtime scripts refreshed on every launch)
    import tarfile
    overlay_dir = os.path.join(ROOT, 'android/overlay')
    overlay_tgz = os.path.join(bundle, 'overlay.tar.gz')
    with tarfile.open(overlay_tgz, 'w:gz') as tf:
        for dp, dn, fn in os.walk(overlay_dir):
            for f in fn:
                full = os.path.join(dp, f)
                rel = os.path.relpath(full, overlay_dir)
                ti = tf.gettarinfo(full, arcname=rel)
                ti.mode = 0o755 if (f == 'run.sh' or f.endswith('.py')) else 0o644
                with open(full, 'rb') as fh:
                    tf.addfile(ti, fh)

    # keystore
    if not os.path.exists(KS):
        run([KEYTOOL, '-genkeypair', '-alias', 'qqport', '-keyalg', 'RSA', '-keysize', '2048',
             '-validity', '10000', '-keystore', KS, '-storepass', PASS, '-keypass', PASS,
             '-dname', 'CN=QQPort, OU=DSH, O=QQPort, L=CN, ST=CN, C=CN'])
        print('[+] keystore created')

    raw_apk = os.path.join(BUILD, 'raw.apk')
    with zipfile.ZipFile(raw_apk, 'w') as z:
        def add(name, path, compress=True):
            zi = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
            zi.external_attr = 0o644 << 16
            with open(path, 'rb') as f:
                if os.path.getsize(path) > 4 * 1024 * 1024:
                    with z.open(zi, 'w') as dst:
                        while True:
                            buf = f.read(1024 * 1024)
                            if not buf:
                                break
                            dst.write(buf)
                else:
                    z.writestr(zi, f.read())
        z.writestr(zipfile.ZipInfo('AndroidManifest.xml', date_time=(2026, 1, 1, 0, 0, 0)), manifest)
        add('classes.dex', dex)
        for rel in ['proot', 'libexec/proot/loader', 'lib/libtalloc.so.2', 'lib/libandroid-shmem.so', 'rootfs.tar.gz', 'overlay.tar.gz']:
            p = os.path.join(bundle, rel)
            if not os.path.exists(p):
                print('[!] missing bundle file', p)
                sys.exit(1)
            add('assets/bundle/' + rel, p, not rel.endswith('.gz'))
        add('assets/bundle/build.txt', os.path.join(ROOT, 'apk-src/build.txt')) if os.path.exists(os.path.join(ROOT, 'apk-src/build.txt')) else None
    out = os.path.join(DIST, 'QQDesktop-Android.apk')
    shutil.copy(raw_apk, out)
    run([JARSIGNER, '-sigalg', 'SHA256withRSA', '-digestalg', 'SHA-256',
         '-keystore', KS, '-storepass', PASS, '-keypass', PASS, out, 'qqport'])
    print('[+] built', out, os.path.getsize(out), 'bytes')

if __name__ == '__main__':
    main()
