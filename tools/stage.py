#!/usr/bin/python3 -I
"""A Wayland compositor of one window, for tests: it runs the calculator, acts on it and keeps pictures.
stage.py PROGRAM[ ARGS] -- ACTION...
  other ACTION... end (in the next window) | type TEXT | text (of the clipboard) | key [ctrl+][alt+][shift+]NAME | click X Y | move X Y | wheel X Y N | size W H | shot FILE.png | mem | serve SECONDS | hold NAME SECONDS | lag NAME (ms until a key shows)"""
import sys, os, socket, struct, mmap, tempfile, subprocess, time, array, select, ctypes
from ctypes import c_void_p as P, c_char_p as S, c_uint32 as U
from PIL import Image
at = sys.argv.index('--'); cmd = sys.argv[1:at]; acts = sys.argv[at + 1:]
X = ctypes.CDLL('libxkbcommon.so.0')
for f in ('xkb_context_new', 'xkb_keymap_new_from_names', 'xkb_keymap_get_as_string'): getattr(X, f).restype = P
class Names(ctypes.Structure): _fields_ = [(n, S) for n in ('rules', 'model', 'layout', 'variant', 'options')]
km = X.xkb_keymap_new_from_names(P(X.xkb_context_new(0)), ctypes.byref(Names(b'evdev', b'pc105', os.environ.get('STAGE_LAYOUT', 'us').encode(), b'', b'')), 0)
KEYMAP = ctypes.string_at(X.xkb_keymap_get_as_string(P(km), 1)) + b'\0'
SYM = {}
X.xkb_keymap_key_get_syms_by_level.argtypes = [P, U, U, U, ctypes.POINTER(ctypes.POINTER(U))]
for k in range(9, 200):
    for lv in (0, 1):
        p = ctypes.POINTER(U)()
        if X.xkb_keymap_key_get_syms_by_level(km, k, 0, lv, ctypes.byref(p)) == 1: SYM.setdefault(p[0], (k - 8, lv))
X.xkb_keysym_from_name.argtypes = [S, U]; X.xkb_utf32_to_keysym.argtypes = [U]; X.xkb_utf32_to_keysym.restype = U
d = tempfile.mkdtemp(prefix='stage'); path = d + '/w'
srv = socket.socket(socket.AF_UNIX); srv.bind(path); srv.listen(1)
app = subprocess.Popen(cmd, env={**os.environ, 'WAYLAND_DISPLAY': path})
srv.settimeout(5); con, _ = srv.accept(); con.setblocking(False)
GLOBALS = [('wl_compositor', 4), ('wl_shm', 1), ('xdg_wm_base', 2), ('wl_seat', 5), ('wp_cursor_shape_manager_v1', 1), ('wl_data_device_manager', 3), ('wp_viewporter', 1), ('wp_fractional_scale_manager_v1', 1)]
kind = {1: 'wl_display'}; pools = {}; bufs = {}; role = {}; inp = b''; fds = []; attached = {}; shown = {}; frames = []; serial = 1; size = [0, 0]; count = 0; dead = False; copied = ''; box = [0, 0, 0, 0]; scale = float(os.environ.get('STAGE_SCALE', 1)); buffers = 0
s4 = lambda s: struct.pack('<I', len(s.encode()) + 1) + s.encode() + b'\0' * (4 - len(s.encode()) % 4)
def ev(o, code, body=b'', fd=None):
    m = struct.pack('<II', o, (len(body) + 8) << 16 | code) + body
    try: con.sendmsg([m], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array('i', [fd]))] if fd is not None else [])
    except OSError: pass
one = lambda k: next((o for o, n in kind.items() if n == k), 0)
def configure():
    global serial; serial += 1; t = one('xdg_toplevel')
    ev(t, 0, struct.pack('<iiII', *size, 4, 4)); ev(one('xdg_surface'), 0, struct.pack('<I', serial))
def handle(o, code, b):
    global count, copied
    k = kind.get(o); u = lambda i: struct.unpack_from('<I', b, 4 * i)[0]
    new = lambda i, n: kind.__setitem__(u(i), n)
    if k == 'wl_display':
        if code == 0: ev(u(0), 0, struct.pack('<I', 0)); ev(1, 1, struct.pack('<I', u(0)))
        else:
            new(0, 'wl_registry')
            for i, (n, v) in enumerate(GLOBALS): ev(u(0), 0, struct.pack('<I', i + 1) + s4(n) + struct.pack('<I', v))
    elif k == 'wl_registry': n = GLOBALS[u(0) - 1][0]; kind[struct.unpack('<I', b[-4:])[0]] = n; n == 'wl_seat' and ev(one(n), 0, struct.pack('<I', 3))
    elif k == 'wl_compositor': new(0, 'wl_surface')
    elif k == 'wl_shm': new(0, 'wl_shm_pool'); pools[u(0)] = (mmap.mmap(fds.pop(0), u(1)))
    elif k == 'wl_shm_pool' and code == 0: new(0, 'wl_buffer'); bufs[u(0)] = (pools[o],) + struct.unpack_from('<iiii', b, 4)
    elif k == 'xdg_wm_base' and code == 2: new(0, 'xdg_surface')
    elif k == 'xdg_surface' and code == 1: new(0, 'xdg_toplevel')
    elif k == 'xdg_surface' and code == 3: box[:] = struct.unpack('<iiii', b)
    elif k == 'wp_fractional_scale_manager_v1': new(0, 'scale'); ev(u(0), 0, struct.pack('<I', round(scale * 120)))
    elif k == 'wl_data_device_manager': new(0, 'wl_data_source' if code == 0 else 'wl_data_device')
    elif k == 'wl_data_device' and code == 1: copied = u(0)
    elif k == 'wl_seat': new(0, 'wl_pointer' if code == 0 else 'wl_keyboard'); code == 1 and keyboard(u(0))
    elif k == 'wl_surface':
        if code == 1: attached[o] = u(0)
        if code == 3: frames.append(u(0)); kind[u(0)] = 'wl_callback'
        if code == 6:
            if o not in attached: configure(); return
            if attached[o]:
                old = shown.get(o); shown[o] = attached[o]; count += 1
                if old and old != shown[o]: ev(old, 0)
            for f in frames: ev(f, 0, struct.pack('<I', 0)); ev(1, 1, struct.pack('<I', f)); kind.pop(f, None)
            frames.clear()
def keyboard(o):
    f = tempfile.TemporaryFile(); f.write(KEYMAP); f.flush(); ev(o, 0, struct.pack('<II', 1, len(KEYMAP)), f.fileno()); ev(o, 5, struct.pack('<ii', 25, 600))
def pump(quiet=.06):
    """Serve until nothing has happened for a while."""
    global inp, dead
    while not dead and select.select([con], [], [], quiet)[0]:
        try: m, anc, _, _ = con.recvmsg(1 << 16, 1024)
        except OSError: m = b''; anc = []
        if not m: dead = True; break
        for _, _, x in anc: a = array.array('i'); a.frombytes(x[:len(x) // 4 * 4]); fds.extend(a)
        inp += m
        while len(inp) >= 8:
            o, h = struct.unpack_from('<II', inp); n = h >> 16
            if len(inp) < n: break
            handle(o, h & 0xffff, inp[8:n]); inp = inp[n:]
def key(name):
    parts = name.split('+') if name != '+' else [name]; mods = 0
    for m in parts[:-1]: mods |= {'shift': 1, 'ctrl': 4, 'alt': 8}[m]
    n = parts[-1]; ks = X.xkb_utf32_to_keysym(ord(n)) if len(n) == 1 else X.xkb_keysym_from_name(n.encode(), 0)
    code, lv = SYM[ks]; mods |= lv; kb = one('wl_keyboard')
    ev(kb, 4, struct.pack('<5I', 1, mods, 0, 0, 0)); ev(kb, 3, struct.pack('<4I', 1, 0, code, 1)); ev(kb, 3, struct.pack('<4I', 1, 0, code, 0)); ev(kb, 4, struct.pack('<5I', 1, 0, 0, 0, 0)); pump(.02)
inside = False
def move(x, y):
    global inside; pt = one('wl_pointer'); x += box[0]; y += box[1]
    if not inside: ev(pt, 0, struct.pack('<IIii', 1, one('wl_surface'), x * 256, y * 256)); inside = True
    else: ev(pt, 2, struct.pack('<Iii', 0, x * 256, y * 256))
def keep(im, name):
    x, y, w, h = [round(v * scale) for v in box]
    if name.endswith('.full.png'): Image.alpha_composite(Image.new('RGBA', im.size, (120, 140, 160, 255)), im).convert('RGB').save(name)
    else: im.crop((x, y, x + w, y + h)).convert('RGB').save(name)
def perform(acts):
    global con, inside, inp, dead, size; it = iter(acts)
    for a in it:
        if dead: break
        if a == 'other':
            # The next window has a connection of its own: another process attends to it.
            end = acts.index('end', acts.index('other')); mine = acts[acts.index('other') + 1:end]; [next(it) for _ in range(len(mine) + 1)]
            if os.fork() == 0:
                con, _ = srv.accept(); con.setblocking(False); inside = False; inp = b''; dead = False; size = [0, 0]
                for d_ in (pools, bufs, role, attached, shown, kind): d_.clear()
                kind[1] = 'wl_display'; pump(.4); perform(mine)
                while not dead: pump(5)
                os._exit(0)
            pump(.8)
        elif a == 'type':
            for c in next(it): key(c)
        elif a == 'key': key(next(it))
        elif a in ('move', 'click', 'wheel'):
            move(int(next(it)), int(next(it)))
            if a == 'click': pump(.02); [ev(one('wl_pointer'), 3, struct.pack('<4I', 7, 0, 0x110, s)) for s in (1, 0)]
            if a == 'wheel': ev(one('wl_pointer'), 4, struct.pack('<IIi', 0, 0, int(next(it)) * 256))
        elif a == 'size': size[:] = int(next(it)), int(next(it)); configure()
        elif a == 'rclick': move(int(next(it)), int(next(it))); pump(.02); [ev(one('wl_pointer'), 3, struct.pack('<4I', 7, 0, 0x111, s)) for s in (1, 0)]
        elif a in ('serve', 'hold', 'lag'):
            name = next(it) if a != 'serve' else ''; n = count; t = time.time(); kb = one('wl_keyboard')
            code = SYM[X.xkb_utf32_to_keysym(ord(name)) if len(name) == 1 else X.xkb_keysym_from_name(name.encode(), 0)][0] if name else 0
            if name: ev(kb, 3, struct.pack('<4I', 1, 0, code, 1))
            if a == 'lag':
                while count == n and not dead and time.time() < t + 2: pump(.0005)
                print(f'lag {(time.time() - t) * 1000:.1f} ms')
            else:
                end = t + float(next(it))
                while time.time() < end and not dead: pump(.01)
            if name: ev(kb, 3, struct.pack('<4I', 1, 0, code, 0))
        elif a == 'wait': time.sleep(float(next(it))); pump()
        elif a == 'text':
            r, w = os.pipe(); m = 'text/plain'; ev(copied, 1, s4(m), w); os.close(w); pump(); print('clipboard:', os.read(r, 9999).decode())
        elif a == 'mem':
            pump(); r = dict(l.split()[:2] for l in open(f'/proc/{app.pid}/smaps_rollup') if ':' in l and 'kB' in l); st = open(f'/proc/{app.pid}/stat').read().split()
            helpers = open(f'/proc/{app.pid}/task/{app.pid}/children').read().split()
            print({k: int(r[k + ':']) for k in ('Pss', 'Private_Dirty', 'Shared_Dirty')}, 'cpu_ms', 10 * (int(st[13]) + int(st[14])), 'pictures', count, 'helpers', len(helpers))
        elif a == 'shot':
            pump(); m, off, w, h, st = bufs[shown[one('wl_surface')]]
            keep(Image.frombuffer('RGBA', (w, h), m[off:off + st * h], 'raw', 'BGRA', st, 1), next(it))
        pump(.03)
pump(.3); perform(acts)
if app.poll() is None and not dead: app.kill()
print('ended by itself' if dead else 'stopped', app.wait())
