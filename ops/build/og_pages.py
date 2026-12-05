#!/usr/bin/env python3
"""Regenerate the static product pages p/<id>/index.html (OG cards) from the live data.
usage: og_pages.py [--dry] [--only ID ...]
Prints how many pages were written, unchanged, and how many stale dirs were removed.
"""
import sys, os, shutil, json
sys.path.insert(0, '/downloads/build')
import storelib as S

BASE = 'https://ikhtyaratak.github.io'
TRUNC = 160

def clean_desc(d):
    d = (d or '').replace('\\n', ' ').replace('\\', ' ').replace('\n', ' ')
    d = ' '.join(d.split())
    if len(d) > TRUNC:
        cut = d[:TRUNC]
        if ' ' in cut:
            cut = cut[:cut.rfind(' ')]
        d = cut.rstrip(' ،,.') + '…'
    return d

def pick_image(p, pid):
    for i in range(1, 9):
        rel = 'img/%s/%d.jpg' % (pid, i)
        if os.path.exists(os.path.join(S.REPO, rel)):
            return BASE + '/' + rel
    img = p.get('img') or ''
    if img.startswith('http'):
        return img
    if img:
        return BASE + '/' + img
    return BASE + '/img/%s/1.jpg' % pid

def render(p):
    pid = str(p['id'])
    name = p.get('name') or ''
    desc = clean_desc(p.get('desc'))
    price = S.price(p)
    img = pick_image(p, pid)
    url = '%s/p/%s/' % (BASE, pid)
    t = []
    t.append('<!doctype html>')
    t.append('<html lang="ar" dir="rtl"><head>')
    t.append('<meta charset="utf-8">')
    t.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    t.append('<title>%s | اختياراتك</title>' % name)
    t.append('<meta name="description" content="%s">' % desc)
    t.append('<link rel="canonical" href="%s">' % url)
    t.append('<meta property="og:type" content="product">')
    t.append('<meta property="og:site_name" content="اختياراتك">')
    t.append('<meta property="og:locale" content="ar_EG">')
    t.append('<meta property="og:title" content="%s">' % name)
    t.append('<meta property="og:description" content="%s">' % desc)
    t.append('<meta property="og:image" content="%s">' % img)
    t.append('<meta property="og:url" content="%s">' % url)
    t.append('<meta property="product:price:amount" content="%d">' % price)
    t.append('<meta property="product:price:currency" content="EGP">')
    t.append('<meta name="twitter:card" content="summary_large_image">')
    t.append('<meta name="twitter:title" content="%s">' % name)
    t.append('<meta name="twitter:description" content="%s">' % desc)
    t.append('<meta name="twitter:image" content="%s">' % img)
    t.append('<meta http-equiv="refresh" content="0;url=/?p=%s">' % pid)
    t.append("<script>location.replace('/?p=%s')</script>" % pid)
    t.append('</head><body style="background:#0c1118;color:#f3ecdd;font-family:Tahoma,Arial,sans-serif;padding:24px">')
    t.append('<h1 style="font-size:20px">%s</h1>' % name)
    t.append('<p>%s</p>' % desc)
    t.append('<p><strong>%d جنيه</strong> — الدفع عند الاستلام</p>' % price)
    t.append('<p><a style="color:#f0c778" href="/?p=%s">افتح المنتج على اختياراتك</a></p>' % pid)
    t.append('</body></html>')
    return '\n'.join(t)

def main():
    dry = '--dry' in sys.argv
    allp = '--all' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    only = set(args) if args else None
    if only is None and not allp:
        print('usage: og_pages.py ID [ID ...]   (rewrite just these pages)')
        print('       og_pages.py --all        (rewrite every page that differs)')
        return 0
    live = {}
    for _, p in S.all_products():
        live[str(p['id'])] = p
    written = unchanged = removed = 0
    for pid, p in live.items():
        if only and pid not in only:
            continue
        d = os.path.join(S.REPO, 'p', pid)
        f = os.path.join(d, 'index.html')
        html = render(p)
        old = None
        if os.path.exists(f):
            old = open(f, encoding='utf-8').read()
        if old == html:
            unchanged += 1
            continue
        written += 1
        if dry:
            if written <= 3:
                print('would write p/%s/ (%d bytes -> %d)' % (pid, len(old or ''), len(html)))
            continue
        os.makedirs(d, exist_ok=True)
        with open(f, 'w', encoding='utf-8') as fh:
            fh.write(html)
    if allp:
        pdir = os.path.join(S.REPO, 'p')
        for pid in sorted(os.listdir(pdir)):
            if pid not in live:
                removed += 1
                S.log_move('og_pages: removed stale page p/%s/' % pid)
                if not dry:
                    shutil.rmtree(os.path.join(pdir, pid), ignore_errors=True)
    print('written=%d unchanged=%d stale_removed=%d live=%d%s' % (written, unchanged, removed, len(live), ' (dry)' if dry else ''))
    return 0

if __name__ == '__main__':
    sys.exit(main())
