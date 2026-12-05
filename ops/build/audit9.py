#!/usr/bin/env python3
"""Full store audit for اختياراتك: 19 batches x 4 checks.
usage: audit9.py [--restart]
Checks
  structure : required fields, unique ids, numeric positive price, numeric stock, known category
  media     : every local image path (img + gal) exists and is non-empty; remote URLs skipped
  catalog   : cats.json counts match the live data, no id in two files, every sub exists under its cat
  build     : index.html DV matches the data sha; a static page p/<id>/index.html exists for every product
Writes /downloads/audit9/batch_XX.txt and /downloads/audit9_state.json.
Prints PASS COMPLETE when all 19 batches have run with zero errors.
"""
import sys, os, json, time
sys.path.insert(0, '/downloads/build')
import storelib as S

OUT = '/downloads/audit9'
STATE = '/downloads/audit9_state.json'
NB = 19
SWEEP_WORDING = [
    (r'100\s*%', '100% claim'),
    (r'بضمان|\bضمان\b', 'warranty'),
    (r'أصلي|اصلي|أوريجينال|اوريجينال|\boriginal\b', 'authenticity'),
    (r'\bJordan\b|\bVersace\b|\bNike\b|\bAdidas\b', 'brand claim'),
]
SWEEP_CODE = __import__('re').compile(r'(?<![A-Za-z])(r\d{2,}|[A-Z]{2,}[-_]?\d{2,})(?![A-Za-z])')

def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE))
        except Exception:
            pass
    return {'done': [], 'errors': 0, 'started': time.strftime('%Y-%m-%d %H:%M:%S')}

def save_state(st):
    json.dump(st, open(STATE, 'w'), ensure_ascii=False, indent=1)

def main():
    if '--restart' in sys.argv and os.path.exists(STATE):
        os.remove(STATE)
    os.makedirs(OUT, exist_ok=True)
    files = S.load_all()
    prods = [(path, p) for path, items in files for p in items]
    n = len(prods)
    size = (n + NB - 1) // NB
    cats = S.load_cats()
    cat_names = {c['n'] for c in cats['cats']}
    sub_names = set()
    for c in cats['cats']:
        for s in c.get('subs', []):
            sub_names.add((c['n'], s['n']))
    id_seen = {}
    name_by_cat = {}
    for _, p in prods:
        pid = str(p.get('id'))
        id_seen[pid] = id_seen.get(pid, 0) + 1
        name_by_cat.setdefault((p.get('cat'), (p.get('name') or '').strip()), []).append(pid)
    exp_top, exp_sub = {}, {}
    for _, p in prods:
        exp_top[p.get('cat')] = exp_top.get(p.get('cat'), 0) + 1
        exp_sub[(p.get('cat'), p.get('sub'))] = exp_sub.get((p.get('cat'), p.get('sub')), 0) + 1
    sha = S.data_sha()
    idx = open(os.path.join(S.REPO, 'index.html'), encoding='utf-8').read()
    dv_ok = ('const DV="%s"' % sha) in idx

    st = load_state()
    t0 = time.time()
    backlog = st.setdefault('backlog', {'wording': 0, 'codes': 0, 'dupnames': 0, 'seen': []})
    for b in range(NB):
        if b in st['done']:
            continue
        chunk = prods[b * size:(b + 1) * size]
        errs = []
        for path, p in chunk:
            pid = str(p.get('id'))
            f = os.path.basename(path)
            for k in ('id', 'supplier', 'name', 'cat', 'base', 'markup', 'img'):
                if k not in p:
                    errs.append(('structure', pid, f, 'missing field %s' % k))
            try:
                if S.price(p) <= 0:
                    errs.append(('structure', pid, f, 'non-positive price'))
            except Exception as e:
                errs.append(('structure', pid, f, 'price not numeric'))
            if p.get('cat') not in cat_names:
                errs.append(('structure', pid, f, 'unknown category %r' % p.get('cat')))
            if id_seen.get(pid, 0) > 1:
                errs.append(('structure', pid, f, 'duplicate id x%d' % id_seen[pid]))
            try:
                if float(p.get('stock') or 0) < 0:
                    errs.append(('structure', pid, f, 'negative stock'))
            except Exception:
                errs.append(('structure', pid, f, 'stock not numeric'))
            paths = [p.get('img') or '']
            gal = p.get('gal') or []
            if isinstance(gal, str):
                errs.append(('media', pid, f, 'gal is a string'))
                gal = []
            paths += list(gal)
            for g in paths:
                g = str(g or '')
                if not g or g.startswith('http'):
                    continue
                fp = os.path.join(S.REPO, g)
                if not os.path.exists(fp):
                    errs.append(('media', pid, f, 'missing %s' % g))
                elif os.path.getsize(fp) == 0:
                    errs.append(('media', pid, f, 'empty %s' % g))
            if p.get('sub') and p.get('cat') in cat_names and (p.get('cat'), p.get('sub')) not in sub_names:
                errs.append(('catalog', pid, f, 'unknown sub %r' % p.get('sub')))
            text = ' '.join([str(p.get('name') or ''), str(p.get('desc') or '')])
            if any(__import__('re').search(rx, text) for rx, _ in SWEEP_WORDING):
                backlog['wording'] += 1
            if SWEEP_CODE.search(str(p.get('name') or '')):
                backlog['codes'] += 1
            if not os.path.exists(os.path.join(S.REPO, 'p', pid, 'index.html')):
                errs.append(('build', pid, f, 'missing static page p/%s/' % pid))
        if b == NB - 1:
            for c in cats['cats']:
                if not c.get('virtual'):
                    if c.get('c') != exp_top.get(c['n'], 0):
                        errs.append(('catalog', '-', 'cats.json', 'category %r count %s != actual %s' % (c['n'], c.get('c'), exp_top.get(c['n'], 0))))
                for s in c.get('subs', []):
                    if s.get('c') != exp_sub.get((c['n'], s['n']), 0):
                        errs.append(('catalog', '-', 'cats.json', 'sub %r count %s != actual %s' % (c['n'] + '/' + s['n'], s.get('c'), exp_sub.get((c['n'], s['n']), 0))))
            backlog['dupnames'] = sum(1 for v in name_by_cat.values() if len(v) > 1)
            if not dv_ok:
                errs.append(('build', '-', 'index.html', 'DV does not match data sha %s' % sha))
        with open(os.path.join(OUT, 'batch_%02d.txt' % b), 'w', encoding='utf-8') as f:
            for chk, pid, src, msg in errs:
                f.write('%s\t%s\t%s\t%s\n' % (chk, pid, src, msg))
        st['done'].append(b)
        st['errors'] = st.get('errors', 0) + len(errs)
        save_state(st)
        print('batch %02d: %d products, %d errors (%.1fs)' % (b, len(chunk), len(errs), time.time() - t0))
        if time.time() - t0 > 35:
            print('RESUME LATER (%d/%d batches done, %d errors so far)' % (len(st['done']), NB, st['errors']))
            return 2
    print('SWEEP BACKLOG (not blocking): wording hits=%d, supplier codes in names=%d, duplicate names in a category=%d' % (backlog['wording'], backlog['codes'], backlog['dupnames']))
    if st['errors'] == 0:
        print('PASS COMPLETE 19/19 batches, 0 errors')
        return 0
    print('FAILED %d errors across %d batches' % (st['errors'], len(st['done'])))
    for b in st['done']:
        p = os.path.join(OUT, 'batch_%02d.txt' % b)
        if os.path.exists(p) and os.path.getsize(p):
            print('-- batch %02d' % b)
            for line in open(p, encoding='utf-8').read().splitlines()[:6]:
                print('   ' + line)
    return 1

if __name__ == '__main__':
    sys.exit(main())
