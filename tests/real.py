"""Runs the real program on a folder with known duplicates. Usage: python tests/real.py bdupes.exe"""
import json, os, subprocess, sys, tempfile, shutil
X = os.path.abspath(sys.argv[1])
os.chdir(os.path.dirname(os.path.abspath(__file__)))
base = tempfile.mkdtemp(prefix='bdupes-', dir=os.path.dirname(os.path.abspath(__file__)))
def run(*a):
    r = subprocess.run([X, *a], capture_output=True, timeout=60)
    return r.returncode, r.stdout.decode('utf8'), r.stderr.decode('utf8')
def w(p, data):
    p = '\\\\?\\' + os.path.join(base, p); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f: f.write(data)
bad = 0
def chk(n, c, extra=''):
    global bad
    print('OK ' if c else 'BAD', n, '' if c else extra); bad += not c
try:
    big = os.urandom(3_000_000)
    w('a\\photo.jpg', big); w('b\\photo (1).jpg', big); w('b\\c\\ñandú € 😀.jpg', big)
    w('a\\almost.jpg', big[:-1] + bytes([big[-1] ^ 1]))             # only the last byte differs
    for n in (65535, 65536, 65537):                               # edges of the first read
        d = os.urandom(n); w(f'edge\\{n}-1', d); w(f'edge\\{n}-2', d); w(f'edge\\{n}-3', d[:-1] + bytes([d[-1] ^ 1]))
    w('small\\1', b'x'); w('small\\2', b'x'); w('small\\3', b'y')
    w('empty\\1', b''); w('empty\\2', b'')
    deep = '\\'.join(['long-folder-' + 'z' * 40] * 8)
    w(deep + '\\deep.bin', big[:200_000]); w('a\\deep.bin', big[:200_000])
    w('link\\one', os.urandom(9000)); os.link(base + '\\link\\one', base + '\\link\\two')
    subprocess.run(['cmd', '/c', 'mklink', '/J', base + '\\junction', base + '\\a'], capture_output=True)
    want = {frozenset(x) for x in [
        ('a\\photo.jpg', 'b\\photo (1).jpg', 'b\\c\\ñandú € 😀.jpg'), ('small\\1', 'small\\2'),
        (deep + '\\deep.bin', 'a\\deep.bin'), *[(f'edge\\{n}-1', f'edge\\{n}-2') for n in (65535, 65536, 65537)]]}
    groups = lambda o: {frozenset(p[len(base) + 1:] for p in g['paths']) for g in json.loads(o)['groups']}
    c, o, e = run(base, '--json'); got = groups(o)
    chk('finds exactly the duplicates', c == 0 and got == want, (c, e, got ^ want))
    free = 2 * 3_000_000 + 1 + 200_000 + 65535 + 65536 + 65537
    chk('space to free', json.loads(o)['freeable'] == free, (json.loads(o)['freeable'], free))
    c, o, e = run(base, base + '\\a\\', '--json'); chk('a folder given twice adds no copies', groups(o) == want, groups(o) ^ want)
    c, o, e = run(base, '--json', '--min', '1MB'); chk('--min', len(json.loads(o)['groups']) == 1)
    c, o, e = run(os.path.relpath(base), '--json'); chk('relative path', groups(o) == want)
    c, o, e = run(base); chk('accents and emoji', c == 0 and 'ñandú € 😀.jpg' in o and '6 groups' in o, o)
    c, o, e = run(base + '\\missing'); chk('missing folder', c == 1 and 'not found' in e, (c, e))
    lock = open(base + '\\a\\photo.jpg', 'rb'); import msvcrt
    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1000)
    c, o, e = run(base); chk('locked file: says so and goes on', c == 1 and 'in use' in e and '6 groups' in o, (c, e, o[-200:]))
    lock.close()
    denied = base + '\\b\\photo (1).jpg'; subprocess.run(['icacls', denied, '/deny', '*S-1-1-0:(RD)'], capture_output=True, check=True)
    c, o, e = run(base); chk('access denied: says so and goes on', c == 1 and 'access denied' in e and '6 groups' in o, (c, e, o[-200:]))
    subprocess.run(['icacls', denied, '/remove:d', '*S-1-1-0'], capture_output=True, check=True)
    before = {(d, f) for d, _, fs in os.walk(base) for f in fs}; run(base)
    chk('touches nothing', before == {(d, f) for d, _, fs in os.walk(base) for f in fs})
finally:
    os.path.exists(base + '\\junction') and os.rmdir(base + '\\junction')
    shutil.rmtree('\\\\?\\' + base)
sys.exit(1 if bad else 0)
