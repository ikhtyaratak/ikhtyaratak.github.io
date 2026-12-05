#!/usr/bin/env python3
"""Hide products from the live store: remove the product object from its data file,
recount categories, bump DV, drop its static page, and log the action to /downloads/moves.log.
Never deletes images. usage: hide.py [--dry] ID [ID ...]
"""
import sys, os, shutil
sys.path.insert(0, '/downloads/build')
import storelib as S

def main():
    dry = '--dry' in sys.argv
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not ids:
        print('usage: hide.py [--dry] ID [ID ...]')
        return 0
    want = set(ids)
    found = {}
    for path, items in S.load_all():
        keep = []
        for p in items:
            pid = str(p.get('id'))
            if pid in want:
                found[pid] = (path, p)
            else:
                keep.append(p)
        if len(keep) != len(items) and not dry:
            S.save_file(path, keep)
    for pid in ids:
        if pid not in found:
            print('NOT FOUND %s' % pid)
            continue
        path, p = found[pid]
        print('%s hide %s | %s | %s | %d EGP' % ('DRY' if dry else 'HID', pid, p.get('supplier'), p.get('name'), S.price(p)))
        if dry:
            continue
        S.log_move('hide %s (%s) %s | %s | %d EGP' % (pid, p.get('supplier'), p.get('sid'), p.get('name'), S.price(p)))
        d = os.path.join(S.REPO, 'p', pid)
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
            S.log_move('hide %s: removed static page p/%s/' % (pid, pid))
    if not dry and found:
        S.recount_cats()
        sha = S.bump_dv()
        print('hidden=%d DV=%s' % (len(found), sha))
    return 0

if __name__ == '__main__':
    sys.exit(main())
