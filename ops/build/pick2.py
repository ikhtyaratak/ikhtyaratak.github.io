#!/usr/bin/env python3
"""Pick the next rows of a category for the sweep.
usage: pick2.py "CATEGORY" [--start N] [--count N] [--sub "SUB"]
Prints: id | sub | price | name
"""
import sys
sys.path.insert(0, '/downloads/build')
import storelib as S

def opt(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default

def main():
    cat = opt('--cat')
    if cat is None:
        args = [a for a in sys.argv[1:] if not a.startswith('--')]
        cat = args[0] if args else None
    if not cat:
        print('usage: pick2.py "CATEGORY" [--start N] [--count N] [--sub "SUB"]')
        return 0
    start = int(opt('--start', 0))
    count = int(opt('--count', 40))
    sub = opt('--sub')
    rows = [(str(p['id']), p.get('sub'), S.price(p), p.get('name'), p.get('supplier'))
            for _, p in S.all_products()
            if p.get('cat') == cat and (sub is None or p.get('sub') == sub)]
    print('category %r: %d rows, showing %d..%d' % (cat, len(rows), start, min(start + count, len(rows))))
    for pid, s, pr, nm, sup in rows[start:start + count]:
        print('%s | %s | %d | %s | %s' % (pid, s, pr, nm, sup))
    return 0

if __name__ == '__main__':
    sys.exit(main())
