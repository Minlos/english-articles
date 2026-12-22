"""Run from this directory after swiftc -O nouns.swift -o /tmp/tagtext."""
import json,re,html,zipfile,sys,subprocess,csv,multiprocessing as mp
from collections import defaultdict
from statistics import mean
import compare_blogs as b, compare_essays as e
from xml.etree import ElementTree as ET

def init():
    global proc
    proc=subprocess.Popen(['/tmp/tagtext'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)

def measure(text):
    text=' '.join(text.split())
    tokens=e.WORD.findall(text.lower())
    if len(tokens)<30 and mode=='blogs':return None
    proc.stdin.write(text+'\n')
    proc.stdin.flush()
    n,p=map(int,proc.stdout.readline().split())
    return [1000*x/len(tokens) for x in (n,p,tokens.count('the'),tokens.count('a')+tokens.count('an'))]

def author(data):
    vals=[]
    for post in b.POST.findall(data.decode('latin1')):
        m=measure(re.sub(r'\burllink\b',' ',html.unescape(re.sub('<[^>]+>',' ',post)),flags=re.I))
        if m:vals.append(m)
    return len(vals),list(map(mean,zip(*vals)))

mode=sys.argv[1]
if __name__=='__main__' and mode=='blogs':
    with zipfile.ZipFile('/tmp/text-blogs/blogs.zip') as z,mp.Pool(8,initializer=init) as pool,open('/tmp/blogpos.jsonl','w') as out:
        names=[n for n in z.namelist() if b.BLOG_FILE.search(n)]
        for i,(name,(k,v)) in enumerate(zip(names,pool.imap(author,map(z.read,names)))):
            _,g,a,j=b.BLOG_FILE.search(name).groups()
            if k:print(json.dumps([[a,j.lower()],g[0].upper(),k,v]),file=out)
            if i%1000==0:print(i,flush=True)

def report(label,rows,minimum):
    groups=defaultdict(lambda:{'F':[],'M':[]})
    for key,g,k,v in rows:groups[tuple(key)][g].append((k,v))
    cells=[(c,min(map(len,c.values()))) for c in groups.values() if min(map(len,c.values()))>=minimum]
    with open(label+'.csv','w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['key','weight','group','units','texts','nouns','pronouns','the','a_an'])
        for key,c in groups.items():
            w=min(map(len,c.values()))
            if w<minimum:continue
            for g,items in c.items():
                writer.writerow([json.dumps(key),w,g,len(items),sum(k for k,v in items),*[mean(v[i] for k,v in items) for i in range(4)]])
    print(label,len(cells),sum(k for c,w in cells for group in c.values() for k,v in group))
    def scores(g):
        n,p,t,a=[sum(w*mean(v[i] for k,v in c[g]) for c,w in cells)/sum(w for c,w in cells) for i in range(4)]
        return n,p,t,a,t/n,p/n,a/n
    for name,f,m in zip(['noun','pron','the','a/an','the/n','pron/n','a/n'],scores('F'),scores('M')):
        print(name,round(f,4),round(m,4),round(100*(f/m-1),2),flush=True)

if __name__=='__main__' and mode=='texts':
    with mp.Pool(4,initializer=init) as pool:
        h=json.load(open('/tmp/text-hansard/selected.json'))
        rows=[([i],g,1,r['text']) for i,pair in enumerate(h) for g,r in zip('FM',pair)]
        def tag(rows):
            return [(k,g,n,v) for (k,g,n,t),v in zip(rows,pool.imap(measure,(r[-1] for r in rows),chunksize=12))]
        report('Hansard-rates',tag(rows),1)
        seen=set()
        rows=[]
        csv.field_size_limit(2**30)
        with open('/tmp/text-persuade/train',newline='',encoding='utf-8-sig') as file:
            for r in csv.DictReader(file):
                i=r['essay_id']
                if i and i not in seen and r['gender'] in ('F','M','Female','Male') and r['full_text'].strip():
                    rows.append(([r[k] for k in e.STRATUM],r['gender'][0],1,r['full_text']))
                    seen.add(i)
        essays=tag(rows)
        json.dump(essays,open('/tmp/essaypos.json','w'))
        report('Essays',essays,5)
        urls={r[g]:(p,g[0].upper()) for p in ['pilot','replication'] for r in json.load(open('global-voices-'+p+'-pairs.json')) for g in ['female','male']}
        articles=defaultdict(list)
        with zipfile.ZipFile('/tmp/text-globalvoices/eng.zip') as z:
            for name in z.namelist():
                if not name.endswith('.xml'):continue
                node=ET.fromstring(z.read(name))
                u=re.sub(r'^https?://(?:www\.)?globalvoices(?:online)?\.org/', 'https://globalvoices.org/',node.findtext('.//{*}sourceDesc//{*}eAddress') or '')
                if u in urls:
                    articles[(*urls.pop(u),node.findtext('.//{*}sourceDesc//{*}author'))].append(' '.join(' '.join(p.itertext()) for p in node.findall('.//{*}text//{*}p')))
        assert not urls
        for pilot in ['pilot','replication']:
            report(pilot,[([],g,len(ts),list(map(mean,zip(*pool.map(measure,ts))))) for (p,g,a),ts in articles.items() if p==pilot],1)
if __name__=='__main__' and mode in ('blogs','report'):
    report('blogs',map(json.loads,open('/tmp/blogpos.jsonl')),5)
