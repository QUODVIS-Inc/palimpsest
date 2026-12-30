"""Verify complete trial coverage, manifest counts and full-group verification logs."""
import csv,collections,json,pathlib,re
r=pathlib.Path(__file__).resolve().parent/'results'
s=json.loads((r/'corpus_summary.json').read_text())
for corp, c in s.items():
    n=c['records'];sizes=[8,64] if corp.startswith('cpython') else [1,8,64,n]
    expected={(i,k,o,0) for i in ('bc','custom') for k in sizes for o in ('FIFO','shortest')}
    sums=collections.defaultdict(lambda:[0,0,0])
    for row in csv.DictReader((r/f'{corp}_trace.csv').open()):
        key=(row['implementation'],int(row['batch_size']),row['order'],int(row['rep']))
        sums[key][0]+=int(row['objects']);sums[key][1]+=int(row['bytes']);sums[key][2]+=1
    assert set(sums)==expected,(corp,'incomplete trace',set(expected)-set(sums))
    for key,(count,total,groups) in sums.items():
        assert count==n and total==c['bytes'] and groups==(n+key[1]-1)//key[1],(corp,key,count,total,groups)
    log=(r/f'{corp}_trace.log').read_text()
    assert 'NEGATIVE valid DER, changed data rejected, wrong imprint rejected' in log
    verified={(i,int(k),o,int(rep)) for i,k,o,rep,g,count in re.findall(r'verified all '+re.escape(corp)+r' (bc|custom) k=(\d+) (\w+) rep=(\d+) groups=(\d+) objects=(\d+)',log) if int(count)==n and int(g)==(n+int(k)-1)//int(k)}
    assert verified==expected,(corp,'missing final validation',expected-verified)
    print(corp,len(expected),'cases, all groups verified')
