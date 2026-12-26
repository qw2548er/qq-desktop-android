import ctypes, sys, os
from PIL import Image
X = ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype = ctypes.c_void_p
X.XOpenDisplay.argtypes = [ctypes.c_char_p]
X.XDefaultRootWindow.restype = ctypes.c_ulong
X.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
X.XGetImage.restype = ctypes.c_void_p
X.XGetImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
X.XGetPixel.restype = ctypes.c_ulong
X.XGetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
X.XDestroyImage.argtypes = [ctypes.c_void_p]
X.XFree.argtypes = [ctypes.c_void_p]
dpy = X.XOpenDisplay((sys.argv[1] if len(sys.argv)>1 else ":99").encode())
if not dpy: raise SystemExit("cannot open display")
root = X.XDefaultRootWindow(dpy)
geom = ctypes.c_ulong()
# XGetGeometry
X.XGetGeometry.restype = ctypes.c_int
X.XGetGeometry.argtypes=[ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint)]
r=ctypes.c_ulong(); x=ctypes.c_int(); y=ctypes.c_int(); w=ctypes.c_uint(); h=ctypes.c_uint(); bw=ctypes.c_uint(); dep=ctypes.c_uint()
X.XGetGeometry(dpy, root, ctypes.byref(r), ctypes.byref(x), ctypes.byref(y), ctypes.byref(w), ctypes.byref(h), ctypes.byref(bw), ctypes.byref(dep))
W,H=w.value,h.value
ZPixmap=2
img = X.XGetImage(dpy, root, 0, 0, W, H, 0xffffffff, ZPixmap)
im = Image.new("RGB",(W,H))
px = im.load()
for yy in range(H):
    for xx in range(W):
        p = X.XGetPixel(img, xx, yy)
        px[xx,yy] = (p>>16)&255, (p>>8)&255, p&255
X.XDestroyImage(img); X.XFree(dpy)
out = sys.argv[2] if len(sys.argv)>2 else "/root/workspace/qqport/xshot.png"
im.save(out); print("saved", out, W, H)
