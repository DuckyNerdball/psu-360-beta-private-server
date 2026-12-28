import os,sys,json; sys.path.insert(0,'E:/psu-work/npcs/repo/tools')
from mission_drops import Mongo
mg=Mongo('127.0.0.1',49709); DB=os.environ.get('PSU_TEST_DB','PSUCopyPsutCards'); assert DB.startswith('PSUCopy'); what=sys.argv[1]
def drop():
    for d in mg.cmd('admin',{'listDatabases':1})['databases']:
        if d['name']==DB or d['name'].startswith(DB+'-'): mg.cmd(d['name'],{'dropDatabase':1}); print('dropped',d['name'])
doc=lambda: next((d for d in mg.find(DB,'mags') if d.get('_id')=='partner cards'),None)
if what=='fill':
    drop(); r=json.load(open('E:/psu-work/lumia/scenes/work/card_rows.json',encoding='utf-8')); K=('The Mask 2 Story','Card Check')
    mg.insert(DB+'-Missions','Missions',[m for m in r['lists']['Missions'] if m['_id'] in K])
    for k,v in r['lists'].items():
        if k.rsplit(' - ',1)[0] in K and v: mg.insert(DB+'-Missions',k,v)
    for k in K:
        if r['boxes'].get(k): mg.insert(DB+'-Boxes',k,r['boxes'][k])
if what=='show': print('in the database:',{k:[(c['kind'],c['name']) for c in v] for k,v in (doc() or {}).get('players',{}).items()})
if what=='mag':
    p=doc()['players']; k=next(iter(p)); mg.cmd(DB,{'update':'mags','updates':[{'q':{'_id':'partner cards'},'u':{'$set':{'players.'+k:[{'name':'AAAA','kind':'mag','form':12,'race':2,'sex':1,'class':0,'comment':'Your partner machine'}]+list(p[k])}}}]}); print('the mag gave its card earlier')
if what=='take':
    p=doc()['players']; k=next(iter(p)); mg.cmd(DB,{'update':'mags','updates':[{'q':{'_id':'partner cards'},'u':{'$set':{'players.'+k:[c for c in p[k] if c['kind']!='story']}}}]}); print('the host took the story card away')
if what=='partner':      # the story card made another person's (PARTNER, their number), and the character level 70 (a save number above the file's on disk, or that wins): from 20 on a partner may call a SUV weapon (added 2026-12-27)
    who=int(os.environ['PARTNER']); p=next(x for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','sheets','story_partners.json'),encoding='utf-8'))['people'] if x['npc']==who); c=doc()['players']; k=next(iter(c)); n=0
    mg.cmd(DB,{'update':'mags','updates':[{'q':{'_id':'partner cards'},'u':{'$set':{'players.'+k:[dict(x,npc=who,name=p['name'],race=int(p['body'][:2],16),sex=int(p['body'][2:4],16)) if x['kind']=='story' else x for x in c[k]]}}}]})
    for q in ({'name':'PSU'},):      # the accounts (Core.cs mongo_collection)
        for x in mg.find(DB,q['name']):
            if isinstance(x.get('characters'),list) and x['characters'] and 'level' in x['characters'][0]: n+=1; mg.cmd(DB,{'update':q['name'],'updates':[{'q':{'_id':x['_id']},'u':{'$set':dict({'characters.%d.%s'%(i,f):v for i in range(len(x['characters'])) for f,v in (('level',70),('exp',5000000))},saveNumber=int(x.get('saveNumber') or 0)+600000)}}]})
    m=next(x for x in mg.find(DB+'-Missions','Missions') if x['_id']=='Card Check'); mg.cmd(DB+'-Missions',{'update':'Missions','updates':[{'q':{'_id':'Card Check'},'u':{'$set':{'ranks':[dict(q,enemyLevel=70,hpPercent=1500) for q in m['ranks']]}}}]})      # with health to spare: as they are each falls to one hit and there is nobody left to fill a gauge on
    assert n,'no account in the database'; print('card of',p['name'],'and level 70 in',n,'account(s)')
if what=='drop': drop()
