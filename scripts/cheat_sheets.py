"""Reddit cheat sheets (Chris, Dec 31): one 1200x1350 card a sport for r/RunToYourBets, the 10 best first-segment bets on
today's games by last 10, with last 5, the season, the running streak and the best odds. Never part of the site build.
  python3 scripts/cheat_sheets.py OUT_DIR [first start time ET, 24h, e.g. 14:00]
Needs Playwright and Chrome (a Claude session has both). Prints every row so the post can be written from it."""
import json,os,sys,base64,datetime
from zoneinfo import ZoneInfo
from collections import defaultdict
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ET=ZoneInfo('America/New_York');NOW=datetime.datetime.now(ET).replace(tzinfo=None);DAY=NOW.date()
OUT=os.path.abspath(sys.argv[1]) if len(sys.argv)>1 else '/tmp/cs';os.makedirs(OUT,exist_ok=True)
FROM=datetime.datetime.combine(DAY,datetime.time.fromisoformat(sys.argv[2])) if len(sys.argv)>2 else NOW+datetime.timedelta(hours=1)
et=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(ET).replace(tzinfo=None)
CFG={'nhl':('nhl/sport.json','NHL','1st Period',['1p'],{'1p':'1P'}),'nba':('nba/data.json','NBA','1st Quarter & 1st Half',['1q','1h'],{'1q':'1Q','1h':'1H'}),'ncaab':('college-basketball/data.json','College Basketball','1st Half',['1h'],{'1h':'1H'})}
sg=lambda x:('PK' if x==0 else f'{x:+g}')
def bets(key,g,s,side,o):
    od=(g.get('odds')or{}).get(s)or{};sc=((g.get('res')or{}).get(s)or{}).get('sc');i=0 if side=='away' else 1;out={}
    d=sc and sc[i]-sc[1-i]
    if not sc: d=None
    def add(k,label,price,v): out[k]=(label,price,None if v is None else 1 if v>0 else 0 if v<0 else None)
    t=od.get('total')or{};L=CFG[key][4][s]
    if t.get('line') is not None:
        x=sum(sc)-t['line'] if sc else None
        add('over',f"{L} Over {t['line']:g}",t.get('over'),x);add('under',f"{L} Under {t['line']:g}",t.get('under'),None if x is None else -x)
    if key=='nhl':
        b=od.get('btts')or{}
        if b: y=None if not sc else 1 if min(sc)>0 else -1;add('btts',f'{L} Both Teams Score',b.get('yes'),y);add('nobtts',f'{L} Both Teams Score: No',b.get('no'),None if y is None else -y)
        m=od.get('ml')or{}
        if m.get(side):add('ml',f'{L} Moneyline',m[side],d)
    else:
        a=(od.get('ats')or{}).get(side)or{}
        if a.get('line') is not None:add('ats',f"{L} {sg(a['line'])}",a.get('price'),None if d is None else d+a['line'])
    q=(od.get('tt')or{}).get(side)or{}
    if q.get('line') is not None:add('tto',f"{L} Team Total Over {q['line']:g}",q.get('over'),sc[i]-q['line'] if sc else None);add('ttu',f"{L} Team Total Under {q['line']:g}",q.get('under'),q['line']-sc[i] if sc else None)
    return out
def rows(key,n=10):
    f,_,_,segs,_=CFG[key];D=json.load(open(f));G=D['games'];G=G if isinstance(G,list) else [g for r in G.values() for g in r]
    by={}
    for g in G:
        if g['id'] not in by or g['state']=='final':by[g['id']]=g
    G=sorted(by.values(),key=lambda g:g['start']);T=D['teams'];H=defaultdict(list);RUN=defaultdict(int);out=[]
    for g in G:
        if g['state']=='final':
            for s in segs:
                for sd,o in(('away','home'),('home','away')):
                    got=bets(key,g,s,sd,o)
                    for k in ('over','under','btts','nobtts','ml','ats','tto','ttu'):   # no saved line ends a streak; a push doesn't
                        if k not in got:RUN[(g[sd],s,k)]=0
                    for k,(l,p,v) in got.items():
                        if v is not None:H[(g[sd],s,k)].append(v);RUN[(g[sd],s,k)]=RUN[(g[sd],s,k)]+1 if v else 0
    for g in G:
        if g['state']=='final' or et(g['start']).date()!=DAY or et(g['start'])<FROM:continue
        if key=='ncaab' and (g.get('nb') or 0)<2:continue
        for s in segs:
            for sd,o in(('away','home'),('home','away')):
                if g[sd] not in T:continue
                for k,(l,p,v) in bets(key,g,s,sd,o).items():
                    h=H[(g[sd],s,k)]
                    if len(h)<10 or not p or p<-200:continue
                    w5,w10,w=sum(h[-5:]),sum(h[-10:]),sum(h)
                    if w10<6 or w/len(h)<.5:continue
                    run=RUN[(g[sd],s,k)]
                    out.append(dict(t=g[sd],o=g[o],at=sd=='away',bet=l,p=p,w5=w5,w10=w10,w=w,n=len(h),k=k,s=s,g=g['id'],st=g['start'],run=run))
    out.sort(key=lambda r:(-r['w10'],-r['w']/r['n'],-r['w5']));seen=defaultdict(int);use=set();keep=[]
    near={'tto':'over','over':'tto','ttu':'under','under':'ttu','nobtts':'under'};OP={'over':'under','under':'over','btts':'nobtts','nobtts':'btts'}
    for r in out:
        if seen[r['t']]>=2 or seen[r['g']]>=4 or (r['g'],r['s'],r['k']) in use:continue
        if near.get(r['k']) and (r['t'],r['s'],near[r['k']]) in use:continue
        if OP.get(r['k']) and (r['g'],r['s'],OP[r['k']]) in use:continue
        seen[r['t']]+=1;seen[r['g']]+=1;use.add((r['t'],r['s'],r['k']))
        if r['k'] in OP:use.add((r['g'],r['s'],r['k']))
        keep.append(r)
        if len(keep)==n:break
    return keep,T
b64=lambda p:base64.b64encode(open(p,'rb').read()).decode()
def logo(key,T,c):
    p=f'assets/logos/{c}_dark.svg' if key=='nhl' else f'assets/logos/{key}/{c}{"-dark" if os.path.exists(f"assets/logos/{key}/{c}-dark.png") else ""}.png'
    if not os.path.exists(p):print('NO LOGO',key,c);return '<i class="nl"></i>'
    return f'<img src="data:image/{"svg+xml" if p.endswith("svg") else "png"};base64,{b64(p)}">'
def cell(w,n):
    r=w/n;c='g' if r>=.7 else 'y' if r>=.55 else 'n';return f'<td class="{c}"><b>{w}-{n-w}</b><i>{round(100*r)}%</i></td>'
FF=''
CSS=FF+'''*{box-sizing:border-box;margin:0}body{width:1200px;min-height:1350px;background:#0B0F15;color:#E8EDF3;font-family:"Source Sans 3",Arial,sans-serif;padding:36px 40px 28px;display:flex;flex-direction:column}
.k{font:700 30px/1 "Source Sans 3",Arial;letter-spacing:1.5px;text-transform:uppercase;color:#F5C542;margin-bottom:10px}h1{font:800 62px/1 "Source Sans 3",Arial;letter-spacing:.3px;white-space:nowrap}h1 em{font-style:normal;color:#F5C542}.sub{font-size:27px;color:#A3AFBE;margin:10px 0 14px;display:flex;justify-content:space-between}
table{width:100%;border-collapse:separate;border-spacing:0 8px;flex:1}th{font-size:20px;letter-spacing:.8px;text-transform:uppercase;color:#A3AFBE;font-weight:600;text-align:center;padding:0 6px 2px;height:28px}th:first-child{text-align:left;padding-left:18px}
td{background:#131921;height:90px;text-align:center;padding:0 10px}td:first-child{border-radius:14px 0 0 14px;text-align:left;padding-left:18px;width:640px}td:last-child{border-radius:0 14px 14px 0;font-size:30px;font-weight:600;width:128px}
.t{display:flex;align-items:center;gap:18px}.t img,.nl{width:58px;height:58px;object-fit:contain;flex:none}.t b{display:block;font-size:31px;font-weight:700;line-height:1.15;white-space:nowrap}.t span{font-size:22px;color:#A3AFBE}.t u{text-decoration:none;display:inline-block;margin-left:10px;background:#F5C542;color:#0B0F15;font-weight:700;font-size:19px;border-radius:7px;padding:1px 9px}
td.g,td.y,td.n{width:136px;border-left:8px solid #0B0F15}td.g{background:#12402A}td.y{background:#4A3B10}td.n{background:#1A212B}td b{font-size:30px;font-weight:700;display:block;line-height:1.1}td i{font-style:normal;font-size:22px;color:#D5DCE5}
.f{display:flex;align-items:center;justify-content:space-between;color:#A3AFBE;font-size:22px;margin-top:12px}.f svg{width:66px;height:62px}.br{display:flex;align-items:center;gap:14px;color:#E8EDF3;font:700 31px/1 "Source Sans 3",Arial;letter-spacing:.4px}.br small{display:block;font:600 22px/1.2 "Source Sans 3";color:#F5C542;letter-spacing:0;margin-top:4px}'''
def html(key):
    ks,T=rows(key);word='Tonight' if ks and sum(et(r['st']).hour>=17 for r in ks)*2>len(ks) else 'Today';_,lab,seg,_,_=CFG[key];tr=''
    for r in ks:
        t=T[r['t']];O=T.get(r['o'])or{};o=O.get('short') or r['o'];tm=et(r['st']).strftime('%-I:%M %p')
        tag=f'<u>{r["run"]} straight</u>' if r['run']>=3 else ''
        tr+=f'<tr><td><div class="t">{logo(key,T,r["t"])}<div><b>{t["short"]} {r["bet"]}</b><span>{"at" if r["at"] else "vs"} {o} · {tm}</span>{tag}</div></div></td>{cell(r["w5"],5)}{cell(r["w10"],10)}{cell(r["w"],r["n"])}<td>{r["p"]:+d}</td></tr>'
    return f'<html><head><meta charset=utf-8><style>{CSS}</style></head><body><div class="k">Cheat Sheets for {word}</div><h1>{lab} <em>{seg}</em></h1><div class="sub"><span>Notable streaks for {DAY.strftime("%A, %B")} {DAY.day}</span><span>Times ET</span></div><table><tr><th>Bet</th><th>Last 5</th><th>Last 10</th><th>Season</th><th>Odds</th></tr>{tr}</table><div class="f"><span>Each game counts at its own closing line, pushes left out.<br>Best odds at {NOW.strftime("%-I:%M %p")} ET. 21+</span><div class="br"><small>runtoyourbets.com</small><img style="height:74px" src="data:image/png;base64,{b64("assets/email/logo.png")}"></div></div></body></html>',ks
if __name__=='__main__':
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for k in CFG:
        h,ks=html(k)
        if len(ks)<6:print(k,'skipped: only',len(ks),'bets');continue
        pg=b.new_page(viewport={'width':1200,'height':1350});pg.set_content(h);pg.wait_for_timeout(500)
        print(k,pg.evaluate("[document.documentElement.scrollWidth,document.documentElement.scrollHeight]"),len(ks));pg.screenshot(path=f'{OUT}/{k}-cheat-sheet.png')
        for r in ks:print('  ',r['t'],'@' if r['at'] else 'v',r['o'],r['bet'],r['p'],r['w5'],r['w10'],f"{r['w']}/{r['n']}",'run',r['run'],et(r['st']).strftime('%H:%M'))
