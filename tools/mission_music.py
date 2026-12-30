"""The music of the online missions' rooms, as their own scripts name it (added 2026-12-27: the user heard the RELICS theme in Scarred Planet, a ruined city).
Every mission script of the online version holds Sega's rule (cwBgm_Area_All: the area, then the map's number); its tracks from 1000 on are named by the online
program's table. The rooms below were matched with their own mission's script; ours had been chosen by the area's name at the import (2026-12-22).
usage: mission_music.py check | go | undo <file>   [--mongo host:port, else 127.0.0.1:27017] [--db PSU-Missions]   go keeps the old values in E:/PSU backups first"""
import json,os,re,sys,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
#        mission (without its number, "(Free)", "(Online)" ...), map, what the import gave, the script's track (sheets/music_tracks.json)
RULES=[(r'Scarred Planet',r'sl01\d\d',63,101),      # 1003 xa_AREA_RUINED_PALM, Ruined Parum
       (r'The Holy Ground',r'sr2\d\d\d',63,64),     # xa_AREA_RELICS2
       (r'Citadel of Sand',r'sr3\d\d\d',63,64),
       (r'Moonlight Beast',r'bs0110',66,67),        # xa_BOSS_DRAGON
       (r'Desert Goliath',r'bs0501',66,72),         # xa_BOSS_MACHINE
       (r'(White Beast|Castle of Monsters)',r'bs1500',137,135)]      # 1006 xa_BOSS_DRAGON2
def track(name,code,given):
    """The script's track for a room of an online mission, or the given one where no rule speaks"""
    n=re.sub(r'( Route \d+)?( \d)?( \((Free|Online|Packs|Ultimate)\))*$','',name)
    return next((new for m,c,old,new in RULES if re.fullmatch(m,n) and re.match(c,code) and given==old),given)
def main():
    from mission_drops import Mongo
    A=sys.argv[1:]; at='127.0.0.1:27017'; DB='PSU-Missions'
    if '--db' in A: i=A.index('--db'); DB=A[i+1]; del A[i:i+2]
    if '--mongo' in A: i=A.index('--mongo'); at=A[i+1]; del A[i:i+2]
    what=A[0] if A else 'check'; assert what in('check','go','undo'),__doc__
    h,p=at.split(':'); mg=Mongo(h,int(p))
    if what=='undo': todo=[(c,i,b,a) for c,i,a,b in json.load(open(A[1],encoding='utf-8'))['changes']]
    else:
        todo=[]
        for m in mg.find(DB,'Missions'):
            n=m['_id']
            if '(Infinity)' in n: continue
            for b in mg.find(DB,n+' - Blocks'):
                old=b.get('music'); code=b['map'].replace('xf_sn_','')[:6]
                if isinstance(old,int) and track(n,code,old)!=old: todo.append((n+' - Blocks',b['_id'],old,track(n,code,old)))
    print(len(todo),'rooms in',len({c for c,*_ in todo}),'missions')
    if what=='check' or not todo:
        for x in todo[:60]: print('  ',*x)
        return
    read=lambda:{c:{r['_id']:dict(r) for r in mg.find(DB,c)} for c in {c for c,*_ in todo}}; now=read()
    bad=[(c,i) for c,i,a,b in todo if now[c].get(i,{}).get('music') not in ((a,b) if what=='undo' else (a,))]
    if bad: sys.exit('STOPPED, nothing written: changed since: %s'%bad[:6])
    if what=='go':
        f='E:/PSU backups/mission-music-%s.json'%time.strftime('%Y%m%d-%H%M%S'); json.dump({'changes':todo},open(f,'w',encoding='utf-8')); assert len(json.load(open(f,encoding='utf-8'))['changes'])==len(todo); print('old values, for undo:',f)
    for c,i,a,b in todo: mg.set(DB,c,i,{'music':b}); now[c][i]['music']=b
    print(len(todo),'rooms written; read back right, nothing else changed:',read()==now)
if __name__=='__main__': main()
