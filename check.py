"""Python 3.10+, standard library. Run from the repository root."""
import csv,json
from collections import defaultdict
from statistics import mean

def rates(rows,g):
    group=[r for r in rows if r['group']==g]
    def avg(key):
        return sum(float(r[key])*int(r['weight']) for r in group)/sum(int(r['weight']) for r in group)
    n,t,a=map(avg,['nouns','the','a_an'])
    return t+a,t,a,n,t/n

def gaps(rows):
    return [100*(f/m-1) for f,m in zip(rates(rows,'F'),rates(rows,'M'))]

h=list(csv.DictReader(open('debates.csv')))
assert len(h)==1996
cells=defaultdict(lambda:{'F':[],'M':[]})
for r in h:cells[r['debate'],r['party']][r['group']].append(r['pair'])
pairs=[(f,m) for c in cells.values() for f,m in zip(c['F'],c['M'])]
assert len(pairs)==453 and all(f==m and f for f,m in pairs)
assert len({r['member'] for r in h if r['pair']})==388
print('Sample | all | the | a/an | nouns | the/noun  (% F vs M)')
for name,total in [('Hansard-rates',906),('Essays',15551),('blogs',469607),('pilot',270),('replication',134)]:
    rows=list(csv.DictReader(open(name+'.csv')))
    assert sum(int(r['texts']) for r in rows)==total
    print(name,*['%+.3f'%v for v in gaps(rows)])
    if name=='Essays':
        prompts=defaultdict(list)
        for r in rows:prompts[json.loads(r['key'])[0]].append(r)
        print('Negative the/noun by prompt:',sum(gaps(v)[-1]<0 for v in prompts.values()),'/',len(prompts))
