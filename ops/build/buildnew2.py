# full-size, all-photo builder for FB posts. usage: buildnew2.py id...  (all photos)
import json,glob,io,subprocess,sys,csv,re
from PIL import Image
ids=sys.argv[1:]
MAXP=80
P={}
for f in glob.glob('/downloads/repo/data/c*.json'):
    d=json.load(open(f)); items=d if isinstance(d,list) else d.get('items',d.get('products',[]))
    for p in items:
        if str(p['id']) in ids: P[str(p['id'])]=p
SRC={}
def urls(s): return [x for x in re.split(r'[\s,]+(?=http)|\s+',s.strip()) if x.startswith('http')]
for f in glob.glob('/downloads/*.csv'):
    try: rd=list(csv.DictReader(open(f,encoding='utf-8-sig')))
    except Exception: continue
    if not rd: continue
    k=rd[0].keys()
    if 'Shopzawy Product ID' in k: sup,key,col='Dropzawy','Shopzawy Product ID','Images'
    elif 'supplier_id' in k and 'commission' in k: sup,key,col='Vendoor','supplier_id','images'
    elif 'taager_id' in k: sup,key,col='Taager','taager_id','images'
    elif 'brand_label' in k: sup,key,col='TargetAffiliate','id','images'
    else: continue
    for r in rd:
        u=urls(r.get(col,'') or '')
        if u and (sup,r[key]) not in SRC: SRC[(sup,r[key])]=u
TAP=json.load(open('/downloads/ta_photos.json')) if __import__('os').path.exists('/downloads/ta_photos.json') else {}
u=lambda x:x if x.startswith('http') else 'https://ikhtyaratak.github.io/'+x
def get(url):
    r=subprocess.run(['curl','-sfL','--max-time','15',url],capture_output=True)
    return r.stdout
def save(b,path):
    im=Image.open(io.BytesIO(b))
    if im.format=='JPEG': open(path,'wb').write(b); return im.size
    im.convert('RGB').save(path,quality=96,subsampling=0); return im.size
import re as _re
OFFER = ('عروض نوفمبر','عروض ديسمبر','عروض يناير','عروض الأسبوع','عرض خاص','عرض محدود','عروض خاصة',
         'تخفيضات','لفترة محدودة','فترة محدودة','حتى نفاذ','نفاذ الكمية','سارية حتى','اطلب الآن',
         'اشتري الآن','موجود عندنا','اغتنم الفرصة','عرض اليوم فقط','% off','while stock','limited time',
         'order now','discount code','خصومات')
OFFER_RE = (_re.compile(r'خصم\s*\d'), _re.compile(r'\d+\s*%\s*(?:خصم|off)'))
CLAUSE = ('آخر قطعة','الكمية محدودة','كمية محدودة','قبل نفاذ','الآن فقط','لن تتكرر','مش هتتكرر','بادر بالطلب')
def is_offer(sent):
    low = sent.lower()
    if any(k in low for k in OFFER): return True
    return any(r.search(low) for r in OFFER_RE)
def clean_desc(d):
    """drop supplier offer / countdown / urgency wording from a description"""
    d = (d or '').replace('\\',' ').replace('\n',' ')
    d = ' '.join(d.split())
    out = []
    for sent in _re.split(r'(?<=[.!؟])\s+', d):
        if not sent.strip(): continue
        if is_offer(sent): continue
        if any(k in sent for k in CLAUSE):
            keep = [c for c in sent.split('،') if not any(k in c for k in CLAUSE)]
            sent = '، '.join(c.strip() for c in keep if c.strip()).strip(' ،')
            if not sent: continue
        out.append(sent)
    return ' '.join(out).strip()
def tags(p):
    cl=lambda t:_re.sub(r'[^\w\u0600-\u06FF ]','',t or '').split()
    nm=cl(p['name'])
    nm=[w for w in nm if len(w)>1 and not w.isdigit()][:3]
    out=['#اختياراتك']
    if nm: out.append('#'+'_'.join(nm[:2]))
    c=cl(p.get('cat'))
    if c: out.append('#'+'_'.join(c[:3]))
    out.append('#تسوق_اونلاين')
    seen=[];[seen.append(x) for x in out if x not in seen]
    return ' '.join(seen)
for i in ids:
    p=P[i]; g=p.get('gal') or []; g=eval(g) if isinstance(g,str) else g
    store=[p['img']]+g
    orig=(TAP.get(i) or {}).get('urls') or SRC.get((p['supplier'],str(p.get('sid'))))
    cand=[(x,True) for x in orig] if orig else [(u(x),False) for x in store]
    if orig and len(orig)<len(store): cand+= [(u(x),False) for x in store[len(orig):]]
    ok=0; sizes=[]
    for x,_ in cand:
        if ok>=MAXP: break
        try: sizes.append(save(get(x),f'/tmp/postimgs/g{i}_{ok}.jpg')); ok+=1
        except Exception: pass
    if ok==0:
        for x in store[:MAXP]:
            try: sizes.append(save(get(u(x)),f'/tmp/postimgs/g{i}_{ok}.jpg')); ok+=1
            except Exception: pass
    s=int(float(p['base'])+float(p['markup']))
    parts=[p['name']]
    if p.get('desc'):
        d=clean_desc(p.get('desc'))[:200].strip()
        if d and d.strip()==(p['name'] or '').strip(): d=''
        if d and _re.fullmatch(r'\$?\w{1,4}', d.strip()): d=''
        if d: parts.append(d)
    parts += [f"السعر: {s} جنيه", "الدفع عند الاستلام",
              "على الموقع أكتر من 200 منتج في كل الأقسام",
              f"https://ikhtyaratak.github.io/p/{i}/",
              "ابعتلنا رسالة على الصفحة", tags(p)]
    cap=' • '.join(x for x in parts if x)
    open(f'/tmp/postimgs/cap_g{i}.txt','w').write(cap)
    print(i,p['supplier'],'photos',ok,'src','supplier' if orig else 'store','max',max([max(a) for a in sizes]) if sizes else 0,p['name'][:30])
