"""Reconstruct selected texts from the frozen pair list and public debate records."""
from pathlib import Path
import csv, json, urllib.request, time
from html.parser import HTMLParser
class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self,data):
        self.parts.append(data)
def plain(html):
    parser=Text()
    parser.feed(html)
    return ' '.join(''.join(parser.parts).split())

root=Path('/tmp/text-hansard')
root.mkdir(exist_ok=True)
pairs=[[None,None] for _ in range(453)]
cache={}
for row in csv.DictReader(open('debates.csv')):
    if not row['pair']:continue
    debate=row['debate'].split('/')[-1]
    if debate not in cache:
        path=root/(debate+'.json')
        if not path.exists():
            time.sleep(.5)
            with urllib.request.urlopen('https://hansard-api.parliament.uk/debates/debate/'+debate+'.json',timeout=30) as r:
                path.write_bytes(r.read())
        cache[debate]=json.loads(path.read_bytes())['Items']
    passages=[plain(x['Value']) for x in cache[debate] if str(x['MemberId'])==row['member'] and x['Value']
              and x['HRSTag'] in ('hs_Para','Question') and not x['IsReiteration']]
    text='\n\n'.join(filter(bool,passages))
    assert text
    pairs[int(row['pair'])]['FM'.index(row['group'])]={'text':text}
assert all(all(pair) for pair in pairs)
(root/'selected.json').write_text(json.dumps(pairs))
