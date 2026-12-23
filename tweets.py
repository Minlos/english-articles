"""Compile tweet_tags.swift as /tmp/tweettags first. No individual records saved."""
import csv,re,subprocess,math
from collections import defaultdict, Counter
from compare_essays import WORD
with open('/tmp/cf-tweets.csv',encoding='latin1',newline='') as file:
    accounts={r['name'].lower():r for r in csv.DictReader(file) if r['gender'] in ('male','female') and r['gender:confidence']=='1' and r['name'] and r['text'].strip()}
rows=[]
seen=set()
for r in accounts.values():
    s=' '.join(r['text'].split())
    if re.match(r'(?i)^rt\b',s) or s.lower() in seen:continue
    seen.add(s.lower())
    link=bool(re.search(r'(?i)https?://|www\.',s))
    hashtags=re.findall(r'#\w+',s.lower())
    clean=' '.join(re.sub(r'(?i)https?://\S+|www\.\S+|[@#]\w+',' ',s).split())
    w=WORD.findall(clean.lower())
    if w:rows.append((r['gender'][0],s.startswith('@'),link,hashtags,clean,w))
tags=subprocess.check_output(['/tmp/tweettags'],input=''.join(r[-2]+'\n' for r in rows),text=True).splitlines()
assert len(tags)==len(rows)
data=[]
for (g,reply,link,hashes,s,w),tag in zip(rows,tags):
    n,p,lang=tag.split()
    data.append((g,reply,link,bool(hashes),len(w),lang,hashes,(w.count('the'),w.count('a')+w.count('an'),int(n),int(p),sum(w.count(t) for t in ['i','me','my']))))
print(len(accounts),len(rows),Counter(r[5] for r in data).most_common(4))
def report(title,rs,key=lambda r:r[1:5],minimum=5):
    cells=defaultdict(lambda:{'f':[],'m':[]})
    for r in rs:cells[key(r)][r[0]].append(r)
    groups=[(min(map(len,c.values())),c) for c in cells.values() if min(map(len,c.values()))>=minimum]
    print(title,len(rs),len(groups),[sum(len(c[g]) for w,c in groups) for g in 'fm'])
    if not groups:return
    for i,j,name in [(0,1,'the/(a+an)'),(1,2,'a_an/noun'),(0,None,'the'),(1,None,'a/an'),(2,None,'noun'),(0,2,'the/noun'),(3,None,'pronoun'),(4,None,'I/me/my')]:
        rates=[];var=0
        for g in 'fm':
            parts=[(w/len(c[g]),[(r[-1][i],r[4] if j==None else r[-1][j]) for r in c[g]]) for w,c in groups]
            a=sum(w*sum(x for x,y in vs) for w,vs in parts)
            b=sum(w*sum(y for x,y in vs) for w,vs in parts)
            if not a or not b:break
            rates.append(a/b)
            for w,vs in parts:
                z=[x/a-y/b for x,y in vs]
                avg=sum(z)/len(z)
                var+=w*w*len(z)/(len(z)-1)*sum((v-avg)**2 for v in z)
        if len(rates)==2:
            f,m=rates
            print(name,round(1000*f,2),round(1000*m,2),*[round(100*(f/m*math.exp(k*math.sqrt(var))-1),1) for k in (0,-1.96,1.96)])
en=[r for r in data if r[5]=='en' and r[4]>=5]
report('raw English',en,lambda r:0)
report('matched English',en)
report('no links or initial mention',[r for r in en if not r[1] and not r[2]])
report('links',[r for r in en if r[2]])
report('initial mention',[r for r in en if r[1]])
report('10+', [r for r in en if r[4]>=10])
report('all languages',[r for r in data if r[4]>=5])
report('first hashtag',[r for r in en if r[3]],lambda r:r[6][0],2)

# All tweets in each cell have the same length. Weight rates by matched tokens.
import json
cells=defaultdict(lambda:{'f':[],'m':[]})
for r in en:
    cells[r[1:5]][r[0]].append(r[-1])
with open('twitter.csv','w',newline='') as out:
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['key','weight','group','units','texts','nouns','pronouns','the','a_an'])
    for key,c in sorted(cells.items()):
        size=min(map(len,c.values()))
        if size<5:continue
        for g,values in c.items():
            n=len(values)
            writer.writerow([json.dumps(key),size*key[-1],g.upper(),n,n,
                             *[1000*sum(v[i] for v in values)/(n*key[-1]) for i in [2,3,0,1]]])
