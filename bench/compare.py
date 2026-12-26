"""Runs bdupes and dupeGuru on the same folder and compares result, time and peak memory.

set DUPEGURU=<folder with dupeGuru's source>   (needs: pip install xxhash mutagen polib semantic-version Send2Trash)
python bench/compare.py [--cold] ROUNDS FOLDER

--cold empties Windows' file cache for that folder before every run, so the disk has to work.
"""
import subprocess, sys, time, json, os, ctypes as C, statistics as S
from ctypes import wintypes as W
K = C.WinDLL('kernel32', use_last_error=True); K.CreateFileW.restype = C.c_void_p
class PMC(C.Structure):
    _fields_ = [('cb', W.DWORD), ('pf', W.DWORD)] + [(n, C.c_size_t) for n in ('peak','ws','a','b','c','d','pagefile','peakpage')]
def peak(h):
    m = PMC(); m.cb = C.sizeof(m); K.K32GetProcessMemoryInfo(C.c_void_p(h), C.byref(m), m.cb); return m.peak / 2**20
def purge(root):
    for d, _, fs in os.walk(root):
        for f in fs:
            h = K.CreateFileW('\\\\?\\' + os.path.join(d, f), 0x80000000, 7, None, 3, 0x20000000, None)
            if h and h != C.c_void_p(-1).value: K.CloseHandle(C.c_void_p(h))
here = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[1:]; cold = a[0] == '--cold'; a = a[cold:]
n, root = int(a[0]), os.path.abspath(a[1]); tmp = here + '\\out.json'
cmds = {'dupeGuru': [sys.executable, here + r'\dupeguru_engine.py', tmp, root], 'bdupes': [here + r'\..\bdupes.exe', '--json', root]}
res = {k: [] for k in cmds}; sets = {}
if not cold:
    for d, _, fs in os.walk(root):
        for f in fs: open(os.path.join(d, f), 'rb').read()
for i in range(n):
    for k in (list(cmds) if i % 2 else list(cmds)[::-1]):
        if cold: purge(root)
        if os.path.exists(tmp): os.remove(tmp)
        t = time.perf_counter()
        with open(tmp + '.b', 'wb') as o: p = subprocess.Popen(cmds[k], stdout=o); p.wait(); assert p.returncode == 0, (k, 'exit code', p.returncode)
        t = time.perf_counter() - t
        j = json.load(open(tmp if k == 'dupeGuru' else tmp + '.b', encoding='utf8'))
        res[k].append((t, peak(int(p._handle)))); sets[k] = {frozenset(g['paths']) for g in j['groups']}
        files = j['files']
print(root, 'COLD' if cold else 'cached', files, 'files')
for k, v in res.items(): print(f'  {k:9} median {S.median(x[0] for x in v):7.2f} s  (min {min(x[0] for x in v):.2f} max {max(x[0] for x in v):.2f})  memory {max(x[1] for x in v):7.1f} MB  groups {len(sets[k])}')
d = sets['dupeGuru'] ^ sets['bdupes']; print('  SAME RESULT' if not d else f'  DIFFERENT in {len(d)}: {[list(x)[:3] for x in list(d)[:4]]}')
