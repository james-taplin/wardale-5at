"""Reads the catalogue pages out of the installed game into a work folder (never into this project): python read.py WORK_FOLDER"""
import UnityPy,os,sys,pickle,struct
OUT=sys.argv[1]; os.makedirs(OUT+'/spr',exist_ok=True)
D=r"B:\SteamLibrary\steamapps\common\Derail Valley\DerailValley_Data"
env=UnityPy.load(os.path.join(D,'resources.assets'),os.path.join(D,'globalgamemanagers.assets'),os.path.join(D,'sharedassets0.assets')); R=[f for f in env.assets if f.name=='resources.assets'][0]; G=[f for f in env.assets if f.name=='globalgamemanagers.assets'][0]
obj=R.objects; ext=[e.name for e in R.externals]; scripts={}
def script(fid,pid):
    k=(fid,pid)
    if k not in scripts:
        n=ext[fid-1].split('/')[-1] if fid else 'resources.assets'
        try: scripts[k]=[f for f in env.assets if f.name==n][0].objects[pid].peek_name() if n!='globalgamemanagers.assets' else G.objects[pid].peek_name()
        except Exception as e: scripts[k]=f'?{n}:{pid}'
    return scripts[k]
def node(go):
    d=obj[go].read_typetree(); r={'name':d['m_Name'],'on':d['m_IsActive'],'id':go,'mono':[],'kids':[]}
    for c in d['m_Component']:
        pid=c['component']['m_PathID']; o=obj[pid]; t=o.type.name
        if t in('RectTransform','Transform'):
            x=o.read_typetree(); r['tr']={k:x[k] for k in x if k not in('m_Children','m_Father','m_GameObject')}; kids=[q['m_PathID'] for q in x['m_Children']]; r['trid']=pid
        elif t=='MonoBehaviour':
            b=o.get_raw_data(); fid,sp=struct.unpack_from('<iq',b,16); r['mono'].append((script(fid,sp),pid,bytes(b)))
        else: r.setdefault('other',[]).append(t)
    for k in kids:
        g=obj[k].read_typetree()['m_GameObject']['m_PathID']; r['kids'].append(node(g))
    return r
def up(go):
    while 1:
        d=obj[go].read_typetree(); t=obj[d['m_Component'][0]['component']['m_PathID']].read_typetree(); f=t['m_Father']['m_PathID']
        if not f: return go
        go=obj[f].read_typetree()['m_GameObject']['m_PathID']
heads=[23983,24487,30965,45758,48622,51587,61407,63063,63141,64807,69604,97404]; pages={}
for h in heads:
    g=up(h); n=obj[g].peek_name(); print(h,g,n)
    if g not in pages: pages[g]=node(g)
pickle.dump({'pages':pages,'ext':ext},open(OUT+'/pages.pkl','wb'))
root=pages[next(iter(pages))]; ids=set()
def walk(n):
    for k,_,b in n['mono']:
        if k=='Image':
            a,p=struct.unpack_from('<iq',b,72)
            if a==0 and p: ids.add(p)
    for c in n['kids']: walk(c)
walk(root); info={}; off={}
for p in ids:
    d=obj[p].read(); d.image.save(f'{OUT}/spr/{p}.png'); info[p]=(d.m_Name,d.m_Border.x,d.m_Border.y,d.m_Border.z,d.m_Border.w); r=d.m_RD; off[p]=(r.textureRectOffset.x,r.textureRectOffset.y,d.m_Rect.width,d.m_Rect.height,r.textureRect.width,r.textureRect.height)
pickle.dump(info,open(OUT+'/spr/info.pkl','wb')); pickle.dump(off,open(OUT+'/spr/off.pkl','wb')); print(len(pages),'page sets,',len(info),'pictures')
