#!/usr/bin/env python3
"""Apply a supplier price/stock pull (CSV) to the store data.
usage: apply_pull.py FILE [FILE ...] [--dry]
Supplier is detected from the CSV header. Prices follow the standing rules:
  Dropzawy  cost + ceil(0.35*cost)
  Vendoor   cost + commission, never below the supplier minimum
  Taager    at least the supplier minimum sale price
  Safka     cost + 35%
  TargetAffiliate  cost + 35%, or cost + 100 when that is higher
  Jammal    cost + 100
  Angazny   portal page price as base, markup 100
  Prof/ProfAffiliate  cost + markup inside the allowed min/max
  Rimonda   portal price is the final store price
A price is never cut because a cost fell: the new cost is recorded and the live price stays.
A price under its floor is raised to the floor. --dry prints the plan without writing.
"""
import sys, os, csv, math
sys.path.insert(0, '/downloads/build')
import storelib as S

def num(v):
    try:
        return float(str(v).replace(',', '').strip())
    except Exception:
        return None

def ceil35(c):
    return int(math.ceil(0.35 * c))

def floor_price(supplier, cost, comm=0, minp=None):
    if cost is None:
        return None
    if supplier == 'Dropzawy':
        return cost + ceil35(cost)
    if supplier == 'Vendoor':
        f = cost + (comm or 0)
        return max(f, minp) if minp else f
    if supplier == 'Taager':
        return max(cost, minp) if minp else cost
    if supplier == 'Safka':
        return cost + int(0.35 * cost)
    if supplier == 'TargetAffiliate':
        return cost + max(100, int(0.35 * cost))
    if supplier == 'Jammal':
        return cost + 100
    if supplier in ('Prof', 'ProfAffiliate'):
        return cost + (comm or 0)
    return cost

def detect(header):
    h = {c.strip().lower(): c for c in header}
    sup = None
    if 'shopzawy product id' in h:
        sup = 'Dropzawy'
    elif 'taager_id' in h:
        sup = 'Taager'
    elif 'brand_label' in h:
        sup = 'TargetAffiliate'
    elif 'supplier_id' in h and 'commission' in h:
        sup = 'Vendoor'
    idcol = None
    for k in ('shopzawy product id', 'supplier_id', 'taager_id', 'id'):
        if k in h:
            idcol = h[k]
            break
    costcol = None
    for k in ('cost', 'cost price', 'price', 'سعر التكلفة', 'supplier price', 'purchase price'):
        if k in h:
            costcol = h[k]
            break
    stockcol = None
    for k in ('stock', 'quantity', 'qty', 'المخزون'):
        if k in h:
            stockcol = h[k]
            break
    commcol = h.get('commission')
    mincol = None
    for k in ('min price', 'min_sale_price', 'minimum price'):
        if k in h:
            mincol = h[k]
            break
    return sup, idcol, costcol, stockcol, commcol, mincol

def main():
    dry = '--dry' in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not files:
        print('usage: apply_pull.py FILE [FILE ...] [--dry]')
        return 0
    by_sup = {}
    for _, p in S.all_products():
        by_sup.setdefault((p.get('supplier'), str(p.get('sid'))), []).append(p)
    plan = []
    for path in files:
        if not os.path.exists(path):
            print('MISSING %s' % path)
            continue
        with open(path, encoding='utf-8-sig', newline='') as f:
            rd = csv.DictReader(f)
            sup, idcol, costcol, stockcol, commcol, mincol = detect(rd.fieldnames or [])
            print('%s: supplier=%s id=%s cost=%s stock=%s' % (os.path.basename(path), sup, idcol, costcol, stockcol))
            if not sup or not idcol:
                print('  cannot map this file, skipped')
                continue
            for row in rd:
                sid = str(row.get(idcol, '')).strip()
                if not sid:
                    continue
                hits = by_sup.get((sup, sid)) or []
                if not hits:
                    continue
                cost = num(row.get(costcol)) if costcol else None
                stock = num(row.get(stockcol)) if stockcol else None
                comm = num(row.get(commcol)) if commcol else None
                minp = num(row.get(mincol)) if mincol else None
                for p in hits:
                    cur = S.price(p)
                    fl = floor_price(sup, cost if cost is not None else float(p.get('base') or 0), comm, minp)
                    newprice = cur
                    if fl is not None and cur < fl:
                        newprice = int(math.ceil(fl))
                    plan.append((p, cost, stock, cur, newprice))
    raised = kept = stocked = 0
    for p, cost, stock, cur, newprice in plan:
        pid = str(p['id'])
        tag = 'KEEP'
        if newprice != cur:
            tag = 'RAISE'
            raised += 1
        elif cost is not None:
            kept += 1
        if stock is not None:
            stocked += 1
        print('%s %s %s base=%s markup=%s price %s -> %s cost=%s stock=%s' % (
            'DRY' if dry else 'SET', tag, pid, p.get('base'), p.get('markup'), cur, newprice, cost, stock))
        if dry:
            continue
        if cost is not None:
            p['base'] = cost
            p['markup'] = max(0, newprice - cost)
        elif newprice != cur:
            p['markup'] = max(0, newprice - float(p.get('base') or 0))
        if stock is not None:
            p['stock'] = int(stock)
    if not dry and plan:
        for path, items in S.load_all():
            S.save_file(path, items)
        sha = S.bump_dv()
        print('applied rows=%d raised=%d kept=%d stocked=%d DV=%s' % (len(plan), raised, kept, stocked, sha))
    else:
        print('plan rows=%d raised=%d kept=%d stocked=%d%s' % (len(plan), raised, kept, stocked, ' (dry)' if dry else ''))
    return 0

if __name__ == '__main__':
    sys.exit(main())
