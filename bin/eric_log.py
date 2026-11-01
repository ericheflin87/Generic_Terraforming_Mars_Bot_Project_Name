import json,time,sys
sys.path.insert(0,'/workspace/tm-bot')
from tmbot.client import TMClient
c=TMClient("https://terraforming-mars.herokuapp.com","p8598d44ac6fe")
d='/root/.local/share/tmbot/gamelog/' if False else __import__('os').path.expanduser('~/.local/share/tmbot/gamelog/')
while True:
    try:
        v=c.player(); g=v['game']
        json.dump(v['players'],open(d+f"players_gen{g.get('generation')}.json",'w'))
        json.dump(c.logs(),open(d+'logs.json','w'))
        if g.get('phase')=='end': break
    except Exception as e: print(e,flush=True)
    time.sleep(300)
