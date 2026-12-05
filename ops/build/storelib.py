# shared helpers for the اختياراتك store repo (main branch = published site)
import json, glob, os, hashlib, subprocess, time

REPO = '/downloads/repo'
DATA = os.path.join(REPO, 'data')

def data_files():
    return sorted(glob.glob(os.path.join(DATA, 'c*.json')))

def load_file(path):
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    return d if isinstance(d, list) else d.get('items', d.get('products', []))

def save_file(path, items):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, separators=(',', ':'))

def load_all():
    """returns list of (path, items) in file order"""
    return [(p, load_file(p)) for p in data_files()]

def all_products():
    out = []
    for path, items in load_all():
        for p in items:
            out.append((path, p))
    return out

def cats_path():
    return os.path.join(DATA, 'cats.json')

def load_cats():
    with open(cats_path(), encoding='utf-8') as f:
        return json.load(f)

def save_cats(c):
    with open(cats_path(), 'w', encoding='utf-8') as f:
        json.dump(c, f, ensure_ascii=False, separators=(',', ':'))

def price(p):
    return int(float(p.get('base') or 0) + float(p.get('markup') or 0))

def data_sha():
    h = hashlib.sha1()
    for p in data_files():
        with open(p, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()[:8]

def bump_dv():
    sha = data_sha()
    idx = os.path.join(REPO, 'index.html')
    with open(idx, encoding='utf-8') as f:
        t = f.read()
    import re
    t2, n = re.subn(r'const DV="[0-9a-f]{8}"', 'const DV="%s"' % sha, t, count=1)
    if n:
        with open(idx, 'w', encoding='utf-8') as f:
            f.write(t2)
    return sha

def recount_cats():
    """recompute category and sub counts from live products"""
    c = load_cats()
    top, sub = {}, {}
    for _, p in all_products():
        top[p.get('cat')] = top.get(p.get('cat'), 0) + 1
        sub[(p.get('cat'), p.get('sub'))] = sub.get((p.get('cat'), p.get('sub')), 0) + 1
    for cat in c['cats']:
        if not cat.get('virtual'):
            cat['c'] = top.get(cat['n'], 0)
        for s in cat.get('subs', []):
            s['c'] = sub.get((cat['n'], s['n']), 0)
    save_cats(c)
    return c

def log_move(line):
    path = '/downloads/moves.log'
    with open(path, 'a', encoding='utf-8') as f:
        f.write('%s\t%s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))

def git(*args, check=False):
    return subprocess.run(['git', '-C', REPO] + list(args), capture_output=True, text=True, check=check)

def commit(msg):
    git('add', '-A')
    r = git('commit', '-m', msg)
    return r.returncode, (r.stdout or '') + (r.stderr or '')
