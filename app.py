import os, json, gzip, urllib.request, urllib.parse, datetime, statistics
from flask import Flask, request, jsonify, render_template_string
app=Flask(__name__)
BASE='https://api.upstox.com'
TOKEN=os.environ.get('UPSTOX_ACCESS_TOKEN','')
IST=datetime.timezone(datetime.timedelta(hours=5,minutes=30))
def get(path,params=None):
 if not TOKEN: raise ValueError('Set UPSTOX_ACCESS_TOKEN on the server first.')
 url=BASE+path+('?' + urllib.parse.urlencode(params) if params else '')
 req=urllib.request.Request(url,headers={'Authorization':'Bearer '+TOKEN,'Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=15) as r: return json.load(r)['data']
master=None
def instruments():
 global master
 if master is None:
  with urllib.request.urlopen('https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz',timeout=25) as r: master=json.loads(gzip.decompress(r.read()))
 return master
@app.get('/search')
def search():
 try:
  q=request.args.get('q','').upper(); rows=[x for x in instruments() if x.get('segment') in ('NSE_EQ','NSE_INDEX') and q in (x.get('trading_symbol','')+' '+x.get('name','')).upper()]; return jsonify([{'key':x['instrument_key'],'name':x.get('trading_symbol') or x.get('name')} for x in rows[:25]])
 except Exception as e:return jsonify(error=str(e)),503
def candles(key):
 rows=get('/v3/historical-candle/intraday/'+urllib.parse.quote(key,safe='')+'/minutes/5')['candles']; now=datetime.datetime.now(IST); return sorted([r for r in rows if datetime.datetime.fromisoformat(r[0])+datetime.timedelta(minutes=5)<=now],key=lambda r:r[0])
def ema(vals,n):
 v=statistics.mean(vals[:n]); a=2/(n+1)
 for x in vals[n:]:v=x*a+v*(1-a)
 return v
@app.get('/analyse')
def analyse():
 try:
  key=request.args['key']; mode=request.args.get('mode','Options'); rows=candles(key); now=datetime.datetime.now(IST)
  if len(rows)<22: raise ValueError('At least 22 completed five-minute candles required; retry later in the session.')
  last=rows[-1]; ts=datetime.datetime.fromisoformat(last[0]); age=(now-ts).total_seconds(); closes=[r[4] for r in rows]; spot=closes[-1]; support=min(r[3] for r in rows[-21:-1]); resistance=max(r[2] for r in rows[-21:-1]); e9=ema(closes,9); e21=ema(closes,21); changes=[b-a for a,b in zip(closes[-15:-1],closes[-14:])]; gain=sum(max(x,0) for x in changes); loss=sum(max(-x,0) for x in changes); rsi=100*gain/(gain+loss) if gain+loss else 50
  fresh=now.weekday()<5 and datetime.time(9,15)<=now.time()<datetime.time(15,30) and 0<=age<=600 and ts.date()==now.date(); up=spot>resistance and e9>e21 and rsi>55; down=spot<support and e9<e21 and rsi<45
  out=dict(signal='HOLD',spot=spot,support=support,resistance=resistance,ema9=e9,ema21=e21,rsi=rsi,timestamp=last[0],status='Recent completed candle' if fresh else 'Delayed / closed',pcr=None,entry=None,stop=None,targets=None,expiry=None,strike=None,reason='No confirmed breakout or fresh data.')
  if mode=='Options':
   contracts=get('/v2/option/contract',{'instrument_key':key}); dates=sorted({x['expiry'] for x in contracts if x['expiry']>=now.date().isoformat()});
   if not dates: raise ValueError('No listed expiry found.')
   expiry=dates[0]; chain=get('/v2/option/chain',{'instrument_key':key,'expiry_date':expiry}); out['expiry']=expiry
   ce=sum((x.get('call_options',{}).get('market_data',{}).get('oi') or 0) for x in chain); pe=sum((x.get('put_options',{}).get('market_data',{}).get('oi') or 0) for x in chain); out['pcr']=pe/ce if ce else None; out['call_oi']=ce;out['put_oi']=pe
   if fresh and (up or down):
    side='call_options' if up else 'put_options'; pick=min(chain,key=lambda x:abs(x['strike_price']-spot)); opt=pick[side]; op=candles(opt['instrument_key']);
    if not op or (now-datetime.datetime.fromisoformat(op[-1][0])).total_seconds()>600: raise ValueError('Recent option candle unavailable.')
    entry=op[-1][4]; out.update(signal='BUY CE' if up else 'BUY PE',strike=pick['strike_price'],option_timestamp=op[-1][0]);
   else:return jsonify(out)
  else:
   if not fresh or not up:return jsonify(out)
   entry=spot;out['signal']='BUY EQUITY'
  if entry<=0:raise ValueError('Invalid entry premium.')
  risk=entry*.10;out.update(entry=round(entry,2),stop=round(entry-risk,2),targets=[round(entry+risk*i,2) for i in (1,2,3)],reason='Conditional breakout setup; 10% planning stop, 1:1–1:3 targets. Not executable quotes.');return jsonify(out)
 except Exception as e:return jsonify(error=str(e)),503
@app.get('/')
def home():return render_template_string(open(os.path.join(os.path.dirname(__file__),'index.html')).read())
if __name__=='__main__':app.run(host='127.0.0.1',port=8000)
