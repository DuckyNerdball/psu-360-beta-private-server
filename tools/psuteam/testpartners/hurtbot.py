"""What creatures' blows do to a story partner, block by block (added 2026-12-27; damage_rules partners_fall 1): the player and so their partners at LEVEL (50), each kind of creature in the block strikes 40 times, misses and all.
fallrun.sh with BOT=hurtbot FOE_DAMAGE=100. usage: hurtbot.py <account> <rows> <mission> <rank>. Prints one line of json a block: partner, health, the mean of a blow."""
import json,os,subprocess,sys,time
HOME=os.environ['MELTY_NET_DIR']; XUID_='feedfacebeef%04x'%(int(time.time()*10)&0xFFFF)
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); from savefile import read_save, write_save
_s=open('E:/psu-work/lumia/scenes/tools/trialbot.py',encoding='utf-8').read(); _s=_s[_s.index('import re\n'):_s.index('NAT=None')]
if 'AGAIN' not in os.environ:      # once in to make the character, then its level set in the save, then in again
    os.environ['PSU_BOT_XUID']=XUID_; exec(_s); g.close(); time.sleep(4); p=os.path.join(HOME,'accounts',XUID_+'.json'); d=read_save(p); import re as _r
    d=_r.sub(r'"SaveNumber":(\d+)',lambda m:'"SaveNumber":%d'%(int(m[1])+100000),d); d,n=_r.subn(r'"Level":1,','"Level":%d,'%int(os.environ.get('LEVEL','50')),d,1); assert n; write_save(p,d); time.sleep(.5)
    sys.exit(subprocess.call([sys.executable,'-B','-X','utf8']+sys.argv,env=dict(os.environ,AGAIN='1',PSU_BOT_BACK='1')))
exec(_s); HA,HS=0x38,0x50; TE=json.load(open(T+'../sheets/story_partners.json',encoding='utf-8'))['rows']
def blows(a,t,k=20):
    del seen[:]; q=bytearray(HA+HS*k); struct.pack_into('<I',q,0,len(q)); q[4]=0x0E; q[6]=2; struct.pack_into('<I',q,0x2C,k)
    for i in range(k): struct.pack_into('<III',q,HA+i*HS+0xC,a,t,1)
    g.sendall(q); quiet(.08); return [(struct.unpack_from('<I',p,0x30+i*0x68+4)[0],struct.unpack_from('<I',p,0x30+i*0x68+0x3C)[0]) for p in seen if cmd(p)=='0E07' for i in range(struct.unpack_from('<I',p,0x2C)[0]) if struct.unpack_from('<I',p,0x30+i*0x68+0x18)[0]==t]
for n in range(1,len(blocks)+1):
    del seen[:]; got=enter(n,None if n==1 else 0); team=next((x['npcs'] for x in TE if x['mission']==NAME and x['block']==n),[])
    if any(x.get('then')=='next' and x['place']=='%s-%d'%(sl,n) for x in json.load(open(T+'../sheets/story_scenes.json',encoding='utf-8'))['rows'] if x['kind']=='script'): continue
    for x in [x for x in json.load(open(T+'../sheets/story_scenes.json',encoding='utf-8'))['rows'] if x['kind']=='script' and x['place']=='%s-%d'%(sl,n)]:      # the scene's people come and go first
        for c in json.load(open(W+'out/scripts/%s.json'%x['script'],encoding='utf-8'))['cast']:
            c=c['npc'] if isinstance(c,dict) else c; q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',c); del seen[:]; g.sendall(q); quiet(.15); p=next((p for p in seen if cmd(p)=='100F'),None)
            if p: q=packet(0x10,7,0x70); q[0x2C]=p[0x2F]; g.sendall(q); quiet(.05)
    for npc in team:
        q=packet(8,0xC,648); q[0x30:0x32]=struct.pack('<H',npc); del seen[:]; g.sendall(q); quiet(.2); p=next((p for p in seen if cmd(p)=='100F'),None)
        if not p: continue
        lid=struct.unpack_from('<I',p,0x30)[0]; hits=[]; full=0; at=0
        for waves in got:
            count=sum(c for w in waves for _,c in w); most=max(sum(c for _,c in w) for w in waves)
            for e in range(min(count,3)):      # a few of each group
                for _ in range(3):
                    r=blows(0x401+at+e,lid,6); hits+=[x[0] for x in r if x[1]>0 or x[0]]
                    q=packet(1,0x10,0x3C); struct.pack_into('<II',q,0x2C,npc+1,lid); q[0x34]=4; g.sendall(q); quiet(.05); full=max([full]+[struct.unpack_from('<I',p,0x38)[0] for p in seen if cmd(p)=='0E09' and struct.unpack_from('<I',p,0x2C)[0]==lid]+[x[1]+x[0] for x in r])
            at+=30 if (count if len(waves)>1 else most)>9 else 10
        print('HURT',json.dumps({'mission':NAME,'rank':RANK,'block':n,'npc':npc,'full':full,'blows':len(hits),'mean':round(sum(hits)/len(hits),1) if hits else 0}))
print('PASS')
