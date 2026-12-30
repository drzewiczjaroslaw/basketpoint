import os,json,math,statistics as st,datetime as dt,urllib.request,urllib.parse,time
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).parent; TZ=ZoneInfo('Europe/Warsaw'); UTC=dt.timezone.utc
BOOTSTRAP=False
EUROPE_CATALOG=[('AL', 'Albania', 'Superliga'), ('AD', 'Andorra', 'Lliga nacional'), ('AM', 'Armenia', 'A League'), ('AT', 'Austria', 'Basketball Superliga'), ('AZ', 'Azerbaijan', 'Azerbaijan Basketball League'), ('BY', 'Belarus', 'Premier League'), ('BE', 'Belgium', 'BNXT League'), ('BA', 'Bosnia and Herzegovina', 'Prvenstvo BiH'), ('BG', 'Bulgaria', 'NBL'), ('HR', 'Croatia', 'Premijer liga'), ('CY', 'Cyprus', 'Division A'), ('CZ', 'Czech Republic', 'NBL'), ('DK', 'Denmark', 'Basketligaen'), ('EE', 'Estonia', 'Korvpalli Meistriliiga'), ('FI', 'Finland', 'Korisliiga'), ('FR', 'France', 'Betclic Élite'), ('GE', 'Georgia', 'Superliga'), ('DE', 'Germany', 'Basketball Bundesliga'), ('GR', 'Greece', 'Greek Basket League'), ('HU', 'Hungary', 'NB I/A'), ('IS', 'Iceland', 'Úrvalsdeild'), ('IE', 'Ireland', 'Super League'), ('IL', 'Israel', 'Premier League'), ('IT', 'Italy', 'Lega Basket Serie A'), ('XK', 'Kosovo', 'Superliga'), ('LV', 'Latvia', 'LBL'), ('LT', 'Lithuania', 'LKL'), ('LU', 'Luxembourg', 'LBBL'), ('MT', 'Malta', 'Division 1'), ('MD', 'Moldova', 'National Championship'), ('ME', 'Montenegro', 'Prva A Liga'), ('NL', 'Netherlands', 'BNXT League'), ('MK', 'North Macedonia', 'Prva Liga'), ('NO', 'Norway', 'BLNO'), ('PL', 'Poland', 'ORLEN Basket Liga'), ('PT', 'Portugal', 'Liga Portuguesa de Basquetebol'), ('RO', 'Romania', 'Liga Națională'), ('RU', 'Russia', 'VTB United League'), ('SM', 'San Marino', 'Campionato nazionale'), ('RS', 'Serbia', 'KLS'), ('SK', 'Slovakia', 'Extraliga'), ('SI', 'Slovenia', 'Liga Nova KBM'), ('ES', 'Spain', 'Liga ACB'), ('SE', 'Sweden', 'SBL'), ('CH', 'Switzerland', 'SBL'), ('TR', 'Turkey', 'Basketbol Süper Ligi'), ('UA', 'Ukraine', 'SuperLeague'), ('GB', 'United Kingdom', 'Super League Basketball')]
def league_catalog(leagues):
 result=[l for l in leagues if not l.get('placeholder')]
 for code,country,name in EUROPE_CATALOG:
  # Keep provider leagues unchanged; add an informational entry when exact coverage is unknown.
  if any(l.get('country')==country and name.casefold() in l.get('name','').casefold() for l in result):continue
  label=name if code=='PL' else f'{name} ({country})'
  if any(l['name']==label for l in result):continue
  result.append(dict(slug='catalog-'+code.lower(),name=label,country=country,placeholder=True))
 return result

KEY=os.getenv('SPORTAPI_KEY'); usage={}; calls=0

def api(path,**params):
 global calls
 if not KEY: raise RuntimeError('Brak SPORTAPI_KEY')
 if calls>= (110 if BOOTSTRAP else 20) or any(isinstance(usage.get(k),int) and usage[k]<=10 for k in ('dayRemaining','monthRemaining')): raise RuntimeError('Limit ochronny API')
 calls+=1
 req=urllib.request.Request('https://sportapi.ai/api/basketball/'+path+('?' + urllib.parse.urlencode(params) if params else ''),headers={'X-Api-Key':KEY,'User-Agent':'BasketPoint/1.8'})
 with urllib.request.urlopen(req,timeout=30) as r:
  for k,h in [('dayRemaining','X-RateLimit-Remaining'),('monthRemaining','X-RateLimit-Month-Remaining')]:
   if r.headers.get(h):usage[k]=int(r.headers[h])
  x=json.load(r)
 if not x.get('success') or not isinstance(x.get('data'),list):raise RuntimeError('Nieprawidłowa odpowiedź API')
 return x['data']
def parse(g):
 t=dt.datetime.fromisoformat(g['start'].replace('Z','+00:00'));l=t.astimezone(TZ); h,a=g['home'],g['away'];league=g['league']; status=g['status']; score=[h.get('score'),a.get('score')];final=status in ('FT','AOT') and all(isinstance(v,int) for v in score)
 return dict(id=str(g['id']),home=h['name'],away=a['name'],home_id=str(h['id']),away_id=str(a['id']),home_crest=h.get('logo_url'),away_crest=a.get('logo_url'),league=league['name'],slug=league['slug'],date=l.date().isoformat(),local_date=l.date().isoformat(),time=l.strftime('%H:%M'),kickoff=t.astimezone(UTC).isoformat(),status='finished' if final else 'live' if g.get('live') else 'scheduled' if status=='NS' else 'unavailable',live_state='in' if g.get('live') else 'post' if final else 'pre',status_detail=status,quarter=int(status[1:]) if isinstance(status,str) and status in ('Q1','Q2','Q3','Q4') else None,score=score if all(isinstance(v,int) for v in score) else None,actual_corners=score if final else None)
def history(rows,m,team=None):
 rr=[r for r in rows if r['kickoff']<m['kickoff'] and (team in (r['home_id'],r['away_id']) if team else {r['home_id'],r['away_id']}=={m['home_id'],m['away_id']})]
 return rr[-20:][::-1]
def summary(rows):return [dict(date=r['date'],home=r['home'],away=r['away'],corners=':'.join(map(str,r['score']))) for r in rows]
def predict(h,a,m,n,direct):
 h,a=h[:n][::-1],a[:n][::-1]
 if min(len(h),len(a))<5:return None
 def avg(rows,team,idx,home):
  pairs=[(r['score'] if r['home_id']==team else r['score'][::-1],r['home_id']==team) for r in rows];w=[(i+1)*(1.5 if loc==home else 1) for i,(_,loc) in enumerate(pairs)];return sum(x[0][idx]*v for x,v in zip(pairs,w))/sum(w)
 hi,ai=m['home_id'],m['away_id'];mean=(avg(h,hi,0,True)+avg(a,ai,1,False)+avg(a,ai,0,False)+avg(h,hi,1,True))/2
 if len(direct)>=3:mean=.93*mean+.07*st.mean(sum(r['score']) for r in direct[:5])
 # Rest and venue are derived from existing results, without extra API calls.
 mean=round(mean,1);vals=[sum(r['score']) for r in {r['id']:r for r in h+a}.values()];sd=max(10,st.stdev(vals));lo=math.floor(mean-3+1e-8)+.5;up=math.ceil(mean+3-1e-8)+.5
 lines=[]
 for i in range(max(0,math.floor(mean-45)),math.ceil(mean+45)+1):
  l=i+.5;p=max(1,min(99,round(100*(.5+.5*math.erf((l-mean)/(sd*math.sqrt(2)))))));lines.extend([dict(side='Under',line=l,p=p),dict(side='Over',line=l,p=100-p)])
 return dict(mean=mean,sd=round(sd,1),sample=min(len(h),len(a)),reliability='średnia' if min(len(h),len(a))>=8 else 'niska',lines=lines)
def props(q,margin):
 out=[]
 for side,l in [('Under',math.ceil(q['mean']+(margin.get('Under',7.5) if isinstance(margin,dict) else margin)-.5-1e-8)+.5),('Over',math.floor(q['mean']-(margin.get('Over',7.5) if isinstance(margin,dict) else margin)-.5+1e-8)+.5)]:
  out.append(dict(side=side,line=l,p=next((x['p'] for x in q['lines'] if x['side']==side and x['line']==l),None)))
 return out

def calibrate(archive,previous,now):
 groups={}
 for x in archive.values():
  mean=x.get('proposal_means',{}).get('corners');actual=x.get('actual',{}).get('corners')
  if isinstance(mean,(int,float)) and isinstance(actual,(int,float)) and x.get('captured'):
   groups.setdefault(x['league'],[]).append(abs(actual-mean))
 result=dict(previous)
 for league,errors in groups.items():
  count=len(errors);prior=previous.get(league,{});margin=prior.get('margin',10 if league=='NBA' else 7.5);changed=prior.get('changed')
  last=prior.get('calibrated_count',0)
  milestone=100+50*((count-100)//50) if count>=100 else 0
  if milestone>last:
   target=min(40,math.ceil(sorted(errors)[math.ceil(.70*count)-1]*2)/2)
   new=max(0,min(40,margin+max(-2,min(2,target-margin))))
   if new!=margin or not changed:changed=now.date().isoformat()
   margin=new;last=milestone
  result[league]=dict(count=count,margin=margin,changed=changed,calibrated_count=last)
 return result
def model_quality(archive):
 groups={}
 for x in archive.values():
  mean=x.get('proposal_means',{}).get('corners'); actual=x.get('actual',{}).get('corners')
  if x.get('captured') and isinstance(mean,(int,float)) and isinstance(actual,(int,float)):
   groups.setdefault(x['league'],[]).append((x['date'],x['captured'],actual-mean))
 out={}
 for league,rows in groups.items():
  rows.sort(); errors=[r[2] for r in rows]; n=len(errors); cut=100+50*((n-100)//50) if n>=100 else 0
  # Reserve newest 20% of each milestone for chronological validation.
  train=errors[:int(cut*.8)]; test=errors[int(cut*.8):cut]
  bias=max(-8,min(8,st.mean(train))) if train else 0
  if test and st.mean(abs(e-bias) for e in test)>=st.mean(abs(e) for e in test):bias=0
  residual=[e-bias for e in train]
  def quant(v):return max(0,sorted(v)[math.ceil(.70*len(v))-1]) if v else 0
  out[league]=dict(count=n,mae=round(st.mean(map(abs,errors)),1),bias=round(st.mean(errors),1),correction=round(bias,1),under=round(quant(residual),1),over=round(quant([-e for e in residual]),1),milestone=cut,validation=len(test),error_sd=round(st.stdev(residual),1) if len(residual)>1 else 0)
 return out

def adjust(q,m,h,a,quality):
 z=quality.get(m['league'],{}); q['mean']=round(q['mean']+z.get('correction',0),1)
 sd=q['sd']; sd=max(10, .65*sd+.35*z['error_sd']) if z.get('milestone') else sd
 q['sd']=round(sd,1)
 q['reliability']='wysoka' if q['sample']>=10 and z.get('milestone') and sd<=18 else 'średnia' if q['sample']>=8 else 'niska'
 q['rest_days']=[round((dt.datetime.fromisoformat(m['kickoff'])-dt.datetime.fromisoformat(r[0]['kickoff'])).total_seconds()/86400,1) if r else None for r in (h,a)]
 if any(v is not None and v<1.5 for v in q['rest_days']):
  sd*=1.1; q['reliability']='średnia' if q['reliability']=='wysoka' else q['reliability']
 q['sd']=round(sd,1)
 base=10 if m['league']=='NBA' else 7.5
 q['margins185']={side:round(max(3,min(40,.5*base+.5*max(.52*sd,z.get(side.lower(),0))))*2)/2 for side in ('Under','Over')}
 q['lines']=[]
 for i in range(max(0,math.floor(q['mean']-max(45,3*sd))),math.ceil(q['mean']+max(45,3*sd))+1):
  l=i+.5; prob=max(1,min(99,round(100*(.5+.5*math.erf((l-q['mean'])/(sd*math.sqrt(2)))))))
  q['lines'].extend([dict(side='Under',line=l,p=prob),dict(side='Over',line=l,p=100-prob)])
 return q

def build(raw,old,leagues,now):
 rows=[]; countries={l['slug']:l['country'] for l in leagues if not l.get('placeholder')}
 for g in raw.values():
  try:
   m=parse(g);m['country']=countries.get(m['slug'],'Pozostałe');rows.append(m)
  except (KeyError,ValueError,TypeError):continue
 rows.sort(key=lambda r:r['kickoff']); by={}
 for r in rows:
  if r['status']=='finished':by.setdefault(r['slug'],[]).append(r)
 archive=old.get('archive',{});matches=[];today=now.astimezone(TZ).date()
 for m in rows:
  if m['status']=='finished' and m['id'] in archive:archive[m['id']]['actual']={'corners':sum(m['score'])}
 calibration=calibrate(archive,old.get('calibration',{}),now)
 quality=model_quality(archive)
 for m in rows:
  if m['status']=='finished' and (m['id'] in archive or today-dt.timedelta(days=14)<=dt.date.fromisoformat(m['date'])):
   archive.setdefault(m['id'],dict(date=m['date'],league=m['league'],proposals={},actual={}))['actual']={'corners':sum(m['score'])}
  if not (today-dt.timedelta(days=14)<=dt.date.fromisoformat(m['date'])<=today+dt.timedelta(days=7)):continue
  rr=by.get(m['slug'],[]);h=history(rr,m,m['home_id']);a=history(rr,m,m['away_id']);direct=history(rr,m);m['form']={m['home']:summary(h),m['away']:summary(a)};m['h2h']=summary(direct[:10]);m['predictions']={}
  if m['status']=='scheduled' and dt.datetime.fromisoformat(m['kickoff'])>now:
   for n in (5,10,15,20):
    q=predict(h,a,m,n,direct)
    if q:m['predictions'][str(n)]={'corners':adjust(q,m,h,a,quality)}
   q=m['predictions'].get('10',{}).get('corners')
   if q and not archive.get(m['id'],{}).get('captured'):archive[m['id']]=dict(date=m['date'],league=m['league'],proposals={'corners':props(q,q['margins185'])},proposal_means={'corners':q['mean']},actual={},captured=now.isoformat())
  else:
   prior=next((x for x in old.get('matches',[]) if x['id']==m['id']),None)
   if prior:m['predictions']=prior.get('predictions',{})
  matches.append(m)
 return dict(updated=now.isoformat(),matches=matches,archive=archive,leagues=leagues,api=usage,calibration=calibration,quality185=quality)
def main():
 global BOOTSTRAP
 now=dt.datetime.now(UTC);today=now.astimezone(TZ).date();cachefile=P/'history.json';old=json.loads((P/'data.json').read_text());cache=json.loads(cachefile.read_text());raw=cache.get('games',{});leagues=old.get('leagues',[])
 BOOTSTRAP=not raw
 if not leagues or cache.get('leagueDay','')<str(today-dt.timedelta(days=7)):
  country={'USA':'USA','Australia':'Australia','Europe':'Europa','International':'Świat'};leagues=[dict(slug=l['slug'],name=l['name'],country=country.get(l.get('country'),l.get('country') or 'Pozostałe')) for l in api('leagues')];cache['leagueDay']=str(today)
 # initial history: 100 days, one request per date across all leagues; daily thereafter refresh recent results and next 7 days
 offsets=range(-100,8) if not raw else range(-2,8) if cache.get('fullDay')!=str(today) else range(-1,2)
 for i in offsets:
  for g in api('games/date/'+str(today+dt.timedelta(days=i)),tz='Europe/Warsaw'):raw[str(g['id'])]=g
 # Date endpoints already include live status; avoid redundant live request.
 usage['calls']=calls
 # keep history for recent model and archive settlement
 cutoff=(today-dt.timedelta(days=160)).isoformat();raw={k:g for k,g in raw.items() if g.get('start','')[:10]>=cutoff or k in old.get('archive',{}) and g.get('status') not in ('FT','AOT')}
 data=build(raw,old,league_catalog(leagues),now);cache['games']=raw;cache['fullDay']=str(today)
 for path,obj in [(cachefile,cache),(P/'data.json',data)]:
  tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')));tmp.replace(path)
 print(f'API requests: {calls}; matches: {len(data["matches"])}; remaining: {usage}')
if __name__=='__main__':
 try:main()
 except RuntimeError as e:
  if str(e)=='Limit ochronny API':print('Limit ochronny API: zachowano poprzednie dane')
  else:raise
