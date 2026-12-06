import sys,os,json,subprocess,glob,random,re
sys.path.insert(0,'/downloads/build')
import storelib as S
posted=set(l.strip() for l in open('/downloads/posted_master.txt') if l.strip())
BAD=re.compile(r'كريم|ماسك|سيروم|تخسيس|تنحيف|مساج|ضغط الدم|سكر|ألم|الم|بخاخ تكبير|تكبير|حبوب|مكمل|فيتامين|دعامة|لانجيري|بيكيني|مايوه|حمالة|باروكة|شعر مستعار')
cands=[]
for path,p in S.all_products():
    pid=str(p['id'])
    if pid in posted: continue
    nm=p.get('name','')
    if BAD.search(nm): continue
    cands.append((pid,nm))
done=set()
if os.path.exists('/downloads/cand4.json'):
    done|={c['id'] for c in json.load(open('/downloads/cand4.json',encoding='utf-8'))}
if os.path.exists('/downloads/scan_rejected.txt'):
    done|={l.strip() for l in open('/downloads/scan_rejected.txt') if l.strip()}
cands=[c for c in cands if c[0] not in done]
random.seed(5); random.shuffle(cands)
sel=cands[:int(sys.argv[1]) if len(sys.argv)>1 else 50]
out=[]
for pid,nm in sel:
    try:
        r=subprocess.run(['python3','buildnew2.py',pid],capture_output=True,text=True,timeout=60)
        m=re.search(r'photos (\d+)',r.stdout)
        n=int(m.group(1)) if m else 0
    except Exception:
        n=0
    if n>=2:
        out.append({'id':pid,'n':n,'name':nm})
        print('KEEP',pid,n,nm[:45],flush=True)
    else:
        for f in glob.glob('/tmp/postimgs/g%s_*.jpg'%pid):
            os.remove(f)
        try: os.remove('/tmp/postimgs/cap_g%s.txt'%pid)
        except OSError: pass
        open('/downloads/scan_rejected.txt','a').write(pid+'\n')
old=[]
if os.path.exists('/downloads/cand4.json'):
    old=json.load(open('/downloads/cand4.json',encoding='utf-8'))

merged=old+[c for c in out if c['id'] not in {o['id'] for o in old}]
json.dump(merged,open('/downloads/cand4.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('scanned',len(sel),'kept_now',len(out),'shortlist_total',len(merged))
