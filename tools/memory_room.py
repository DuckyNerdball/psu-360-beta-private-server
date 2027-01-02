"""How much room is left in the game's memory areas, read only (dev tool, added 2026-12-30: may the effects' memory be 2 MB as AOTI's? It is taken from the 32 MB area at 82934690).
The area (825FB900, 825FBA80): +1C its first block, +20 its last; a free block is {itself, next free, bytes}. Effects: 828F7C1C -> +8 their own area {first place, .., 10, ..}, a free block there {next, bytes} (825F2B00).
usage: python -I tools/memory_room.py [seconds]          the running game (Xenia), once, or each second for so long (at most 50) with the smallest room at the end
       python -I tools/memory_room.py <folder>           a saved memory (idx.json, mem.bin)
Nothing is written to the game: it is opened for reading only."""
import bisect, ctypes, json, os, struct, sys, time
AREA, BIG, EFFECTS = 0x82934690, 0x8293466C, 0x828F7C1C
PROCESS, BASE, READ = 'xenia_canary_netplay.exe', 0x100000000, 0x0010 | 0x0400      # PROCESS_VM_READ | PROCESS_QUERY_INFORMATION


def saved(folder):
    ix = sorted(json.load(open(os.path.join(folder, 'idx.json')))); keys = [a for a, _, _ in ix]; f = open(os.path.join(folder, 'mem.bin'), 'rb')
    def read(a, n):
        j = bisect.bisect_right(keys, a) - 1
        if j < 0 or a + n > ix[j][0] + ix[j][1]: return None
        f.seek(ix[j][2] + a - ix[j][0]); return f.read(n)
    return read


def running():
    from ctypes import wintypes as w
    k, p = ctypes.WinDLL('kernel32'), ctypes.WinDLL('psapi'); k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]; ids, got = (w.DWORD * 4096)(), w.DWORD()
    k.ReadProcessMemory.argtypes = [w.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]; k.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, ctypes.c_wchar_p, ctypes.POINTER(w.DWORD)]
    k.CloseHandle.argtypes = [w.HANDLE]; p.EnumProcesses(ids, ctypes.sizeof(ids), ctypes.byref(got))
    for i in ids[:got.value // 4]:
        h = k.OpenProcess(READ, False, i)
        if not h: continue
        name, size = ctypes.create_unicode_buffer(512), w.DWORD(512)
        if k.QueryFullProcessImageNameW(h, 0, name, ctypes.byref(size)) and name.value.lower().endswith(PROCESS):
            def read(a, n):
                b, g = ctypes.create_string_buffer(n), ctypes.c_size_t()
                return b.raw if k.ReadProcessMemory(h, BASE + a, b, n, ctypes.byref(g)) and g.value == n else None
            return read
        k.CloseHandle(h)
    raise SystemExit('the emulator is not running')


def look(read):
    """{area: (all bytes, free bytes, largest free block, how many)}; None where it isn't made yet or changed while it was read"""
    u = lambda a: struct.unpack('>I', read(a, 4) or bytes(4))[0]; out = {}
    for name, at in (('32 MB area', AREA), ('large area', BIG)):
        first, last = u(at + 0x1C), u(at + 0x20); free, b, n = [], u(first + 4) if first else 0, 0
        while b and first < b < last and n < 200000: q = read(b, 12); n += 1; me, b2, size = struct.unpack('>3I', q) if q else (0, 0, 0); free.append(size); ok = me == b and (b2 > b or not b2); b = b2 if ok else 1
        out[name] = (last + 0x10 - first, sum(free), max(free, default=0), len(free)) if first and (b == last or not b) else None
    m = u(EFFECTS); h = u(m + 8) if m else 0; start = u(h) if h else 0
    if start:
        free, b, n = [], u(start), 0
        while b and n < 100000: q = read(b, 8); n += 1; b, size = struct.unpack('>2I', q) if q else (0, 0); free.append(size)
        out['effects'] = (None, sum(free), max(free, default=0), len(free))
    return out


def tell(x): return 'nothing to be read' if x is None else '%sfree %8.1f KB in %d pieces, the largest %8.1f KB' % ('' if x[0] is None else 'of %6.1f MB ' % (x[0] / 1048576), x[1] / 1024, x[3], x[2] / 1024)


def main():
    a = sys.argv[1:]
    if a and not a[0].isdigit():
        for k, v in look(saved(a[0])).items(): print('%-11s %s' % (k, tell(v)))
        return
    read, till, low = running(), time.time() + min(int(a[0]) if a else 0, 50), {}
    while True:
        r = look(read)
        for k, v in r.items():
            if v and (k not in low or v[2] < low[k][2]): low[k] = v
        if time.time() >= till: break
        time.sleep(1)
    for k in r: print('%-11s now     %s' % (k, tell(r[k]))); print('%-11s least   %s' % ('', tell(low.get(k))))
    print('the effects can have 1 MB more: %s' % ('yes, %.1f MB in one piece were always free' % (low['32 MB area'][2] / 1048576) if low.get('32 MB area') and low['32 MB area'][2] >= 0x300000 else 'NO, too little left in one piece' if low.get('32 MB area') else 'cannot be said'))


if __name__ == '__main__': main()
