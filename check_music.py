from matchday import *
rows,err=sources.fetch()
picks=[r for r in rows if r['source']=='ESPNcricinfo' and r['summary']][:4]
print([(r['title'],r['summary']) for r in picks],flush=True)
if picks:
 path=export(picks,[r['summary'] for r in picks],MODE,True,True,lambda x:print(x,flush=True),True,True)
 print(path)
