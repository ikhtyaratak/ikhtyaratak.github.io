#!/usr/bin/env python3
"""Move or rename a product: change its category/sub and optionally its name.
Recounts categories, bumps DV, regenerates that product's static page, logs to /downloads/moves.log.
usage: move.py [--dry] ID [ID ...] --cat "CATEGORY" [--sub "SUB"] [--name "NEW NAME"]
"""
import sys, os
sys.path.insert(0, '/downloads/build')
import storelib as S
import og_pages

def opt(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None

def main():
    dry = '--dry' in sys.argv
    cat = opt('--cat')
    sub = opt('--sub')
    newname = opt('--name')
    skip = {cat, sub, newname, None}
    ids = [a for a in sys.argv[1:] if not a.startswith('--') and a not in skip]
    if not ids or (cat is None and sub is None and newname is None):
        print('usage: move.py [--dry] ID [ID ...] --cat "CATEGORY" [--sub "SUB"] [--name "NEW NAME"]')
        return 0
    cats = S.load_cats()
    cat_names = {c['n']: {s['n'] for s in c.get('subs', [])} for c in cats['cats']}
    if cat is not None and cat not in cat_names:
        print('UNKNOWN CATEGORY %r' % cat)
        return 1
    if sub is not None and cat is not None and sub not in cat_names[cat]:
        print('UNKNOWN SUB %r under %r' % (sub, cat))
        return 1
    done = []
    for path, items in S.load_all():
        changed = False
        for p in items:
            if str(p.get('id')) not in ids:
                continue
            before = (p.get('cat'), p.get('sub'), p.get('name'))
            if cat is not None:
                p['cat'] = cat
            if sub is not None:
                p['sub'] = sub
            if newname is not None:
                p['name'] = newname
            print('%s %s | %s/%s/%s -> %s/%s/%s' % ('DRY' if dry else 'MOV', p['id'], before[0], before[1], before[2], p.get('cat'), p.get('sub'), p.get('name')))
            done.append(str(p['id']))
            changed = True
        if changed and not dry:
            S.save_file(path, items)
    for pid in ids:
        if pid not in done:
            print('NOT FOUND %s' % pid)
    if not dry and done:
        S.recount_cats()
        sha = S.bump_dv()
        for pid in done:
            S.log_move('move %s cat=%s sub=%s name=%s' % (pid, cat, sub, newname))
        sys.argv = ['og_pages.py'] + done
        og_pages.main()
        print('moved=%d DV=%s' % (len(done), sha))
    return 0

if __name__ == '__main__':
    sys.exit(main())
