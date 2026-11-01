import json,time,os,sys
sys.path.insert(0,'/workspace/tm-bot')
from tmbot.client import TMClient
pid=sys.argv[1]; c=TMClient("https://terraforming-mars.herokuapp.com",pid)
d=os.path.expanduser(f'~/.local/share/tmbot/eric_watch/{pid}/'); os.makedirs(d,exist_ok=True)
last=None
while True:
    try:
        v=c.player(); g=v['game']; tp=v.get('thisPlayer',{})
        snap={'t':time.time(),'gen':g.get('generation'),'phase':g.get('phase'),
              'hand':[x['name'] for x in v.get('cardsInHand',[])],
              'draft':[x['name'] for x in v.get('draftedCards',[])],
              'waitingFor':v.get('waitingFor'),'tableau':[x['name'] for x in tp.get('tableau',[])]}
        key=json.dumps({k:snap[k] for k in ('gen','phase','hand','draft','waitingFor')},sort_keys=True,default=str)
        if key!=last:
            open(d+'snaps.jsonl','a').write(json.dumps(snap,default=str)+'\n'); last=key
        if g.get('phase')=='end': break
    except Exception as e: print(e,flush=True)
    time.sleep(20)
