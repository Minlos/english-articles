"""From this directory run python3 calculate.py fitocracy facebook_congress reddit."""
import sys,csv,math,re,hashlib,html
from pathlib import Path
from collections import defaultdict, Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compare_essays import WORD,SENTENCE_BREAK
root=Path('/tmp/articles3')
csv.field_size_limit(2**30)
sha={'fitocracy':'598a2ec7ec6848499e29a3b6e4711bbda8193c265b971c6836122361cc2d21ad','facebook_congress':'36c944bc630dc2b7d13bd231d6afa1bdbf3e7d228e561e0b1bfff92b45ceb40f','reddit':'a4b38460ef57f2ded0261d4612fb3b0925df8582e5b56196e0827fdd30154139'}
metrics=['articles','the','a_an','I_me_my','words_sentence']
def load(name,clean=False,subtract=False):
    path=root/(name+'.csv')
    with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha[name]
    seen=set()
    gender={}
    conflicts=set()
    cells=defaultdict(dict)
    with path.open(encoding='utf-8-sig',newline='') as f:
        for i,r in enumerate(csv.DictReader(f),1):
            g=r['op_gender']
            u=r['op_id']
            if g not in ('W','M') or not u:continue
            if gender.setdefault(u,g)!=g:conflicts.add(u)
            text=re.sub(r'https?://\S+|www\.\S+|(?<!\w)@\w+',' ',html.unescape(r['post_text']).lower())
            tokens=WORD.findall(text)
            n=len(tokens)
            if n<5:continue
            if clean and (' '.join(tokens[:3]) in ('just joined the','is now known')):continue
            key=(u,hash(' '.join(tokens)))
            if key in seen:continue
            seen.add(key)
            kind=r.get('subreddit',r.get('post_type','all'))
            bucket=n.bit_length()-1
            v=cells[kind,bucket].setdefault(u,[0]*6)
            a=tokens.count('a')+tokens.count('an')
            t=tokens.count('the')
            if subtract and tokens[:3]==["just","joined","the"]:t-=1
            p=sum(tokens.count(x) for x in ('i','me','my'))
            ns=sum(bool(WORD.search(x)) for x in SENTENCE_BREAK.split(text))
            for j,x in enumerate((1,1000*(t+a)/n,1000*t/n,1000*a/n,1000*p/n,n/ns)):v[j]+=x
    print(name,'raw',i,'conflicting',len(conflicts),flush=True)
    return [(u,gender[u],k,v) for k,c in cells.items() for u,v in c.items() if u not in conflicts]
def compare(name,rows,collapse=False):
    cells=defaultdict(lambda:{'W':{},'M':{}})
    for u,g,(kind,k),v in rows:
        c=cells[kind,-1 if collapse else k][g]
        if u in c:c[u]=[x+y for x,y in zip(c[u],v)]
        else:c[u]=v
    kept=[(key,c,min(map(len,c.values()))) for key,c in cells.items() if min(map(len,c.values()))>=5]
    total=sum(w for _,_,w in kept)
    estimates={}
    out=[]
    for g in 'WM':
        scores=defaultdict(lambda:[0.]*5)
        est=[0.]*5
        posts=0
        for key,c,w in kept:
            vs=c[g]
            n=len(vs)
            means=[sum(v[j]/v[0] for v in vs.values())/n for j in range(1,6)]
            posts+=sum(v[0] for v in vs.values())
            out.append([*key,g,w,n,sum(v[0] for v in vs.values()),*means])
            for j,m in enumerate(means):
                est[j]+=w*m/total
                for u,v in vs.items():scores[u][j]+=w*(v[j+1]/v[0]-m)/(total*n)
        estimates[g]=(est,[sum(v[j]**2 for v in scores.values()) for j in range(5)])
        print(g,posts,len(scores),len(kept))
    suffix='context' if collapse else 'matched'
    with open(name+'-'+suffix+'.csv','w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['context','log2length','gender','weight','accounts','posts']+metrics)
        writer.writerows(out)
    for j,key in enumerate(metrics):
        a,b=[estimates[g][0][j] for g in 'WM']
        se=math.sqrt(sum(estimates[g][1][j]/estimates[g][0][j]**2 for g in 'WM'))
        print(key,round(a,3),round(b,3),*[round(100*(a/b*math.exp(z*se)-1),3) for z in [0,-1.96,1.96]])
for name in sys.argv[1:]:
    rows=load(name)
    compare(name,rows)
    compare(name,rows,True)

    if name=='fitocracy':
        rows=load(name,True)
        print('without templates')
        compare('fit-clean',rows)
        compare('fit-clean',rows,True)
        print('without templates, 16+')
        compare('fit-long',[r for r in rows if r[2][1]>=4])
