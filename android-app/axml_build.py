#!/usr/bin/env python3
"""Build a binary AndroidManifest.xml (AXML) from a tiny structured description."""
import struct

NS = "http://schemas.android.com/apk/res/android"
ATTR_IDS = {
    "name": 0x01010003, "label": 0x01010001, "icon": 0x01010002, "theme": 0x01010000,
    "screenOrientation": 0x0101001e, "configChanges": 0x0101001f, "exported": 0x01010010,
    "launchMode": 0x0101001d, "versionCode": 0x0101021b, "versionName": 0x0101021c,
    "minSdkVersion": 0x0101020c, "targetSdkVersion": 0x01010270,
    "hardwareAccelerated": 0x010102d3, "allowBackup": 0x01010280,
    "usesCleartextTraffic": 0x010104ec,
}

# value helpers: ('str', s) / ('ref', 0x0103000a) / ('int', n) / ('hex', n) / ('bool', True)
def S(v): return ('str', v)
def R(v): return ('ref', v)
def I(v): return ('int', v)
def H(v): return ('hex', v)

def build_manifest():
    android = {"name": S("com.qqport.liuli"),
               "versionCode": I(1),
               "versionName": S("1.0.0")}
    root = ("manifest", [("package", "plain", S("com.qqport.liuli")), ("versionCode", "android", I(1)), ("versionName", "android", S("1.0.0"))], [
        ("uses-sdk", [("minSdkVersion", "android", I(26)), ("targetSdkVersion", "android", I(28))], []),
        ("uses-permission", [("name", "android", S("android.permission.INTERNET"))], []),
        ("application", [
            ("label", "android", S("QQ琉璃")),
            ("theme", "android", R(0x0103000a)),          # @android:style/Theme.Black.NoTitleBar.Fullscreen
            ("hardwareAccelerated", "android", ('bool', True)),
            ("allowBackup", "android", ('bool', False)),
            ("usesCleartextTraffic", "android", ('bool', True)),
        ], [
            ("activity", [
                ("name", "android", S(".MainActivity")),
                ("screenOrientation", "android", I(0)),   # landscape
                ("configChanges", "android", H(0x0FA0)),  # orientation|screenLayout|uiMode|keyboardHidden|screenSize|smallestScreenSize
                ("exported", "android", ('bool', True)),
                ("launchMode", "android", I(2)),          # singleTask
            ], [
                ("intent-filter", [], [
                    ("action", [("name", "android", S("android.intent.action.MAIN"))], []),
                    ("category", [("name", "android", S("android.intent.category.LAUNCHER"))], []),
                ]),
            ]),
        ]),
    ])
    return root

def collect(node, attr_set):
    name, attrs, children = node
    for a in attrs:
        an, ns, v = a
        if ns == "android":
            attr_set.add(an)
    for c in children:
        collect(c, attr_set)

def build_axml(root):
    attr_used = set()
    collect(root, attr_used)
    attr_names = [n for n in ATTR_IDS if n in attr_used]
    resmap = [ATTR_IDS[n] for n in attr_names]

    strings = list(attr_names)
    sidx = {s: i for i, s in enumerate(strings)}
    def inter(s):
        if s not in sidx:
            sidx[s] = len(strings)
            strings.append(s)
        return sidx[s]
    inter(NS)
    # pre-register all strings in document order
    def walk(node):
        name, attrs, children = node
        inter(name)
        for an, ns, v in attrs:
            if ns == "android": inter(an)
            elif ns == "plain": inter(an)
            if v[0] == 'str': inter(v[1])
        for c in children: walk(c)
    inter("android")
    walk(root)
    n = len(strings)
    # string pool (UTF-16LE)
    offsets = []
    data = bytearray()
    for s in strings:
        offsets.append(len(data))
        enc = s.encode('utf-16-le')
        data += struct.pack('<H', len(enc) // 2) + enc + b'\x00\x00'
    while len(data) % 4: data += b'\x00'
    sp_header = 28
    sp_size = sp_header + 4 * n + len(data)
    sp = struct.pack('<HHIIIIII', 0x0001, sp_header, sp_size, n, 0, 0, sp_header + 4 * n, 0)
    sp += b''.join(struct.pack('<I', o) for o in offsets) + bytes(data)
    # resource map
    rmap = struct.pack('<HHI', 0x0180, 8, 8 + 4 * len(resmap)) + b''.join(struct.pack('<I', r) for r in resmap)

    out = bytearray()
    out += struct.pack('<HHII', 0x0100, 16, 24, 1) + struct.pack('<II', 0xFFFFFFFF, 0) + struct.pack('<II', inter("android"), inter(NS))
    # (placeholder lineNumber/comment patched below with proper node header)
    out = bytearray()
    def node_start(t, body):
        size = 16 + len(body)
        return struct.pack('<HHIII', t, 16, size, 1, 0xFFFFFFFF) + body

    def val_of(v):
        k = v[0]
        if k == 'str': return inter(v[1]), 0x03, inter(v[1])
        if k == 'ref': return 0xFFFFFFFF, 0x01, v[1]
        if k == 'int': return 0xFFFFFFFF, 0x10, v[1] & 0xFFFFFFFF
        if k == 'hex': return 0xFFFFFFFF, 0x11, v[1] & 0xFFFFFFFF
        if k == 'bool': return 0xFFFFFFFF, 0x12, 0xFFFFFFFF if v[1] else 0
        raise ValueError(v)

    def start_el(name, attrs):
        body = bytearray()
        body += struct.pack('<II', 0xFFFFFFFF, inter(name))
        body += struct.pack('<HHHHHH', 20, 20, len(attrs), 0, 0, 0)
        for an, ns, v in attrs:
            ns_i = inter(NS) if ns == "android" else 0xFFFFFFFF
            raw, typ, data = val_of(v)
            body += struct.pack('<III', ns_i, inter(an), raw)
            body += struct.pack('<HBBI', 8, 0, typ, data)
        return node_start(0x0102, bytes(body))

    def end_el(name):
        return node_start(0x0103, struct.pack('<II', 0xFFFFFFFF, inter(name)))

    chunks = [sp, rmap]
    chunks.append(node_start(0x0100, struct.pack('<II', inter("android"), inter(NS))))
    def emit(node):
        name, attrs, children = node
        chunks.append(start_el(name, attrs))
        for c in children: emit(c)
        chunks.append(end_el(name))
    emit(root)
    chunks.append(node_start(0x0101, struct.pack('<II', inter("android"), inter(NS))))
    body = b''.join(chunks)
    return struct.pack('<HHI', 0x0003, 8, 8 + len(body)) + body

if __name__ == '__main__':
    import sys
    data = build_axml(build_manifest())
    open(sys.argv[1] if len(sys.argv) > 1 else 'AndroidManifest.xml', 'wb').write(data)
    print('wrote', len(data), 'bytes')
