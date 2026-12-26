import ctypes, sys, time
X=ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype=ctypes.c_void_p; X.XOpenDisplay.argtypes=[ctypes.c_char_p]
X.XDefaultRootWindow.restype=ctypes.c_ulong; X.XDefaultRootWindow.argtypes=[ctypes.c_void_p]
X.XCreateSimpleWindow.restype=ctypes.c_ulong
X.XCreateSimpleWindow.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_int,ctypes.c_uint,ctypes.c_uint,ctypes.c_uint,ctypes.c_ulong,ctypes.c_ulong]
X.XFlush.argtypes=[ctypes.c_void_p]
X.XMapWindow.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
X.XStoreName.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_char_p]
class XClassHint(ctypes.Structure):
    _fields_=[("res_name",ctypes.c_char_p),("res_class",ctypes.c_char_p)]
X.XSetClassHint.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.POINTER(XClassHint)]
d=X.XOpenDisplay(sys.argv[1].encode()); root=X.XDefaultRootWindow(d)
wins=[]
for i in range(int(sys.argv[2])):
    w=X.XCreateSimpleWindow(d,root,50*i,50*i,300,200,0,0,0xffffff)
    X.XStoreName(d,w,("QQ%d"%(i+1)).encode())
    ch=XClassHint(); ch.res_name=b"qq"; ch.res_class=b"QQ"
    X.XSetClassHint(d,w,ctypes.byref(ch))
    X.XMapWindow(d,w); wins.append(w)
X.XFlush(d)
time.sleep(30)
