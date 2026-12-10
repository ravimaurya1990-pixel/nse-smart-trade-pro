import urllib.error, zipfile, csv, io, decimal, os, hmac, datetime as dt, statistics, math, re, json, urllib.request, urllib.parse, threading, time
from flask import Flask, request, jsonify, send_from_directory, Response, session, redirect
app=Flask(__name__)
import hashlib, secrets
app.secret_key=hmac.new(os.environ.get('APP_PASSWORD','').encode(),b'NSE session v1',hashlib.sha256).digest() if os.environ.get('APP_PASSWORD') else secrets.token_bytes(32)
app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict', PERMANENT_SESSION_LIFETIME=dt.timedelta(hours=8))
IST=dt.timezone(dt.timedelta(hours=5,minutes=30))
cache={}
lock=threading.Lock()
@app.before_request
def protect():
    if not os.environ.get('APP_PASSWORD'):
        return Response('Configure APP_PASSWORD in Render Environment first.',503)
    if request.endpoint=='login':return
    if session.get('user')!='ravi':
        if request.path=='/':return redirect('/login')
        return jsonify(error='Please log in again.'),401

@app.route('/login',methods=['GET','POST'])
def login():
    error=''
    if request.method=='POST':
        if not session.get('csrf') or not hmac.compare_digest(request.form.get('csrf',''),session['csrf']):
            return Response('Invalid login request. Reload login page.',400)
        if hmac.compare_digest(request.form.get('username','').encode(),b'ravi') and hmac.compare_digest(request.form.get('password','').encode(),os.environ['APP_PASSWORD'].encode()):
            session.clear()
            session['user']='ravi'
            session.permanent=True
            return redirect('/')
        error='Invalid username or password.'
    session['csrf']=secrets.token_hex(32)
    return Response("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#081322"><title>Sign in | NSE Smart Trade Pro</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100dvh;background:radial-gradient(ellipse at 10% 0%,#123b48,transparent 55%),radial-gradient(ellipse at 100% 80%,#26204e,transparent 55%),#081322;color:#eef5ff;font:16px system-ui,sans-serif;display:grid;place-items:center;padding:24px}main{width:min(100%,440px)}.brand{display:flex;align-items:center;gap:14px;margin-bottom:26px}.logo{width:64px;height:64px;border-radius:20px;background:#142d40;border:1px solid #396177;padding:9px}.brand strong{font-size:22px;letter-spacing:-.6px;display:block}.muted,small{color:#a8b9cf}.tag{font-size:11px;letter-spacing:2px;color:#55e0b4;font-weight:700}.panel{background:#101e30;border:1px solid #31435b;border-radius:24px;padding:28px;box-shadow:0 24px 80px #0005}h1{font-size:30px;letter-spacing:-1px;margin:12px 0 8px}p{line-height:1.5}label{display:block;font-weight:600;margin:20px 0 8px}input{width:100%;border:1px solid #42546b;border-radius:12px;padding:14px;background:#091524;color:white;font:inherit}input:focus,button:focus-visible,summary:focus-visible{outline:2px solid #55e0b4;outline-offset:3px}.pw{position:relative}.pw input{padding-right:75px}.toggle{position:absolute;right:6px;top:6px;background:transparent;border:0;color:#8ce7d2;padding:9px;cursor:pointer}.submit{width:100%;margin-top:24px;padding:15px;border:0;border-radius:12px;background:linear-gradient(110deg,#50e2b3,#52b9f2);color:#07202b;font:700 17px system-ui;cursor:pointer}details{margin-top:20px;color:#b4c8df}summary{cursor:pointer;color:#7de5ce}footer{text-align:center;font-size:12px;color:#9aadc4;margin:24px 0}.error{color:#ff9ca8}.features{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}.features span{font-size:11px;border:1px solid #34485d;border-radius:20px;padding:6px 10px;color:#b4c8df}
</style></head><body><main><header class="brand"><svg class="logo" viewBox="0 0 64 64" role="img" aria-label="Smart Trade candlestick logo"><path d="M12 18v32 M25 8v36 M39 20v34 M52 5v33" stroke="#92a9c4" stroke-width="2"/><rect x="7" y="28" width="10" height="15" rx="2" fill="#36dfad"/><rect x="20" y="15" width="10" height="20" rx="2" fill="#4bbcff"/><rect x="34" y="28" width="10" height="16" rx="2" fill="#fb7185"/><rect x="47" y="10" width="10" height="20" rx="2" fill="#36dfad"/></svg><div><div class="tag">PERSONAL TRADING TERMINAL</div><strong>NSE Smart Trade Pro</strong></div></header><section class="panel"><div class="tag">PRIVATE ACCESS</div><h1>Welcome back.</h1><p class="muted">Sign in to your market analysis workspace.</p><form method="post" action="/login"><input type="hidden" name="csrf" value='""" + session['csrf'] + """'><label for="username">Username</label><input id="username" name="username" autocomplete="username" required placeholder="Enter username"><label for="password">Password</label><div class="pw"><input id="password" type="password" name="password" autocomplete="current-password" required placeholder="Enter password"><button class="toggle" type="button" id="toggle" aria-pressed="false">Show</button></div><button class="submit" type="submit">Sign in &nbsp; →</button></form><p class="error" role="alert">""" + error + """</p><details><summary>Forgot password?</summary><p>This private account is managed by its owner. To reset your password, sign in to your Render account, open this service's Environment settings, change APP_PASSWORD to a new strong password and save/deploy. Existing sessions will be invalidated after restart. No SMS or email reset is configured.</p></details><div class="features"><span>Equity</span><span>Futures</span><span>Options</span><span>Market sentiment</span></div></section><footer>Independent personal analytics tool · Not affiliated with NSE or a broker.<br>Market data may be delayed.</footer></main><script>const p=document.getElementById('password'),b=document.getElementById('toggle');b.addEventListener('click',()=>{const show=p.type==='password';p.type=show?'text':'password';b.textContent=show?'Hide':'Show';b.setAttribute('aria-pressed',String(show));});</script></body></html>""",mimetype='text/html')

@app.post('/logout')
def logout():
    session.clear()
    return redirect('/login',code=303)

@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Content-Type-Options']='nosniff'
    return r
def symbol(q):
    q=q.strip().upper()
    aliases={'NIFTY 50':'^NSEI','NIFTY':'^NSEI','BANK NIFTY':'^NSEBANK','BANKNIFTY':'^NSEBANK','NIFTY BANK':'^NSEBANK'}
    if q in aliases:return aliases[q]
    if not re.fullmatch(r'[A-Z0-9&_-]{1,30}(?:\.NS)?',q):raise ValueError('Enter an NSE trading symbol, e.g. RELIANCE.')
    return q if q.endswith('.NS') else q+'.NS'
def candles(s):
    with lock:
        if s in cache and time.monotonic()-cache[s][0]<60:return cache[s][1]
    url='https://query1.finance.yahoo.com/v8/finance/chart/'+urllib.parse.quote(s,safe='')+'?interval=5m&range=5d'
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=12) as f: data=json.load(f)
    result=data['chart']['result'][0]; q=result['indicators']['quote'][0]
    now=dt.datetime.now(IST); rows=[]
    for i,t in enumerate(result['timestamp']):
        end=dt.datetime.fromtimestamp(t,IST)+dt.timedelta(minutes=5)
        vals=[q[k][i] for k in ('open','high','low','close')]
        if end<=now and end.weekday()<5 and dt.time(9,20)<=end.time()<=dt.time(15,30) and all(isinstance(x,(float,int)) and math.isfinite(x) and x>0 for x in vals):rows.append((end,*vals))
    rows.sort()
    with lock:
        if len(cache)>=100:cache.clear()
        cache[s]=(time.monotonic(),rows)
    return rows
def ema(a,n):
    v=statistics.mean(a[:n])
    for x in a[n:]:v+=(x-v)*2/(n+1)
    return v
def analyse(rows,source):
    if len(rows)<22:raise ValueError('Need at least 22 completed candles.')
    for _,o,h,l,c in rows:
        if not all(math.isfinite(x) and x>0 for x in (o,h,l,c)) or h<max(o,l,c) or l>min(o,h,c):raise ValueError('Invalid OHLC.')
    for a,b in zip(rows[-22:-1],rows[-21:]):
        if a[0].date()==b[0].date() and b[0]-a[0]!=dt.timedelta(minutes=5):raise ValueError('Missing or duplicate candles.')
    now=dt.datetime.now(IST); t=rows[-1][0]; age=(now-t).total_seconds()/60
    c=[r[4] for r in rows]; p=c[-1]; s=min(r[3] for r in rows[-21:-1]); r=max(x[2] for x in rows[-21:-1]); e=ema(c,9); f=ema(c,21)
    d=[b-a for a,b in zip(c[-15:-1],c[-14:])]; g=sum(max(x,0) for x in d); l=sum(max(-x,0) for x in d); rs=100*g/(g+l) if g+l else 50
    fresh=0<=age<=10 and now.date()==t.date() and now.weekday()<5 and dt.time(9,15)<=now.time()<dt.time(15,30)
    direction=1 if fresh and p>r and e>f and rs>55 else -1 if fresh and p<s and e<f and rs<45 else 0
    risk=p-s if direction==1 else r-p if direction==-1 else 0
    levels=[round(p+direction*risk*i,2) for i in (1,2,3)]
    return dict(source=source,timestamp=t.isoformat(),age_minutes=round(age,1),status='Recent but unverified; delay possible' if fresh else 'Delayed / closed / stale — no entry',signal='BUY' if direction==1 else 'SELL' if direction==-1 else 'HOLD',close=round(p,2),support=round(s,2),resistance=round(r,2),ema9=round(e,2),ema21=round(f,2),rsi=round(rs,2),entry=round(p,2) if direction else None,stop=round(p-direction*risk,2) if direction else None,targets=[x if x>0 else None for x in levels] if direction else None)

def contract(j):
    segment=j.get('segment','Equity')
    underlying=str(j.get('symbol','')).strip().upper()
    symbol(underlying)
    if segment not in ('Equity','Futures','Options'):raise ValueError('Invalid segment')
    if segment=='Equity':return underlying
    expiry=dt.date.fromisoformat(j.get('expiry',''))
    if expiry<dt.datetime.now(IST).date():raise ValueError('Expired contract')
    if segment=='Futures':return f'{underlying} {expiry} FUT'
    strike=decimal.Decimal(str(j.get('strike','')))
    if not strike.is_finite() or strike<=0 or strike>10000000:raise ValueError('Invalid strike')
    side=j.get('side')
    if side not in ('CE','PE'):raise ValueError('Select CE or PE')
    return f'{underlying} {expiry} {strike} {side}'
@app.get('/contracts')
def contracts():
    try:
        q=request.args.get('symbol','').strip().upper()
        symbol(q)
        q={'NIFTY 50':'NIFTY','BANK NIFTY':'BANKNIFTY','NIFTY BANK':'BANKNIFTY'}.get(q,q.removesuffix('.NS'))
        segment=request.args.get('segment')
        if segment not in ('Options','Futures'):raise ValueError()
        with lock:
            cached=cache.get('__nfo__')
        if cached and time.monotonic()-cached[0]<3600:
            records=cached[1]
        else:
            req=urllib.request.Request('https://api.kite.trade/instruments/NFO',headers={'User-Agent':'NSE Personal Scanner','X-Kite-Version':'3'})
            with urllib.request.urlopen(req,timeout=20) as f:
                records=list(csv.DictReader(io.StringIO(f.read(25000000).decode('utf-8-sig'))))
            if not records or 'instrument_type' not in records[0]:raise ValueError()
            with lock:cache['__nfo__']=(time.monotonic(),records)
        today=dt.datetime.now(IST).date().isoformat()
        rows=[{'expiry':r['expiry'],'strike':r['strike'],'side':r['instrument_type'],'symbol':r['tradingsymbol']} for r in records if r.get('name')==q and r.get('expiry','')>=today and r.get('instrument_type') in (('CE','PE') if segment=='Options' else ('FUT',))]
        return jsonify(rows=rows,source='Kite instrument directory; contract metadata only, not live prices',retrieved=dt.datetime.now(IST).isoformat())
    except Exception:return jsonify(error='Contract directory unavailable. Enter listed expiry and strike manually from Kite.'),503

def report_records(day):
    key='report:'+day.isoformat()
    with lock: cached=cache.get(key)
    if cached and time.monotonic()-cached[0]<1800:
        records=cached[1]
    else:
        name='BhavCopy_NSE_FO_0_0_0_'+day.strftime('%Y%m%d')+'_F_0000.csv'
        url='https://nsearchives.nseindia.com/content/fo/'+name+'.zip'
        req=urllib.request.Request(url,headers={'User-Agent':'NSE Personal Scanner'})
        with urllib.request.urlopen(req,timeout=15) as f: raw=f.read(20000001)
        if len(raw)>20000000:raise ValueError()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members=[x for x in z.infolist() if x.filename.lower().endswith('.csv')]
            if len(members)!=1 or members[0].file_size>60000000:raise ValueError()
            with z.open(members[0]) as stream:
                records=list(csv.DictReader(io.TextIOWrapper(stream,encoding='utf-8-sig')))
        with lock:
            if len(cache)>=20:cache.clear()
            cache[key]=(time.monotonic(),records)
    return records

def daily_contract(records, day, q, expiry, strike, side):
    matches=[r for r in records if r.get('TckrSymb')==q and r.get('XpryDt')==expiry and r.get('OptnTp')==side and decimal.Decimal(r['StrkPric'])==strike]
    if len(matches)!=1:raise ValueError('Contract missing or duplicate')
    r=matches[0]
    if r['TradDt']!=day.isoformat():raise ValueError('Report date mismatch')
    o,h,l,c=[float(r[k]) for k in ('OpnPric','HghPric','LwPric','ClsPric')]
    vol,oi=int(r['TtlTradgVol']),int(r['OpnIntrst'])
    if not all(math.isfinite(x) and x>0 for x in (o,h,l,c)) or h<max(o,c) or l>min(o,c) or vol<=0 or oi<0:raise ValueError('Invalid or untraded contract')
    return dict(source='NSE F&O UDiFF final bhavcopy — historical daily data, not live',timestamp=dt.datetime.combine(day,dt.time(15,30),IST).isoformat(),report_date=day.isoformat(),historical_daily=True,status='Historical daily report — live premium unavailable',signal='DATA UNAVAILABLE',close=c,open=o,support=l,resistance=h,volume=vol,open_interest=oi,entry=None,stop=None,targets=None)

def previous_option(j):
    q=j.get('symbol','').strip().upper()
    q={'NIFTY 50':'NIFTY','BANK NIFTY':'BANKNIFTY','NIFTY BANK':'BANKNIFTY'}.get(q,q.removesuffix('.NS'))
    today=dt.datetime.now(IST).date()
    for offset in range(1,8):
        day=today-dt.timedelta(days=offset)
        if day.weekday()>=5:continue
        try: records=report_records(day)
        except urllib.error.HTTPError as e:
            if e.code==404:continue
            raise
        return daily_contract(records,day,q,j['expiry'],decimal.Decimal(j['strike']),j['side'])
    raise ValueError('No recent published report')

@app.get('/daily-report')
def daily_report():
    try:
        q=request.args.get('symbol','').strip().upper()
        symbol(q)
        q={'NIFTY 50':'NIFTY','BANK NIFTY':'BANKNIFTY','NIFTY BANK':'BANKNIFTY'}.get(q,q.removesuffix('.NS'))
        expiry=dt.date.fromisoformat(request.args.get('expiry','')).isoformat()
        day=dt.date.fromisoformat(request.args.get('date',''))
        today=dt.datetime.now(IST).date()
        if day>today or day<today-dt.timedelta(days=90):raise ValueError()
        records=report_records(day)
        sums={'CE':0,'PE':0}; volumes={'CE':0,'PE':0}; seen=set(); counts={'CE':0,'PE':0}
        for r in records:
            if r.get('TckrSymb')!=q or r.get('XpryDt')!=expiry or r.get('OptnTp') not in sums:continue
            side=r['OptnTp']; strike=decimal.Decimal(r['StrkPric'])
            k=(side,strike)
            if r['TradDt']!=day.isoformat() or k in seen or not strike.is_finite() or strike<=0:raise ValueError()
            oi=int(r['OpnIntrst']); vol=int(r['TtlTradgVol'])
            if min(oi,vol)<0:raise ValueError()
            seen.add(k); counts[side]+=1; sums[side]+=oi; volumes[side]+=vol
        if not all(counts.values()):raise ValueError()
        return jsonify(source='NSE public F&O UDiFF bhavcopy; end-of-day, not live',date=day.isoformat(),expiry=expiry,symbol=q,call_oi=sums['CE'],put_oi=sums['PE'],call_volume=volumes['CE'],put_volume=volumes['PE'],pcr=round(sums['PE']/sums['CE'],3) if sums['CE'] else None,counts=counts,retrieved=dt.datetime.now(IST).isoformat())
    except Exception:return jsonify(error='NSE report unavailable, blocked, unsupported or no matching contracts. Select a published trading date or import the official CSV manually.'),503

@app.get('/sentiment')
def sentiment():
    try:
        q=request.args.get('symbol','NIFTY 50')
        rows=candles(symbol(q))
        d=analyse(rows,'Yahoo Finance unofficial underlying candles; not exchange-verified')
        recent=d['status'].startswith('Recent')
        d['sentiment']='BULLISH' if d['ema9']>d['ema21'] and d['rsi']>55 else 'BEARISH' if d['ema9']<d['ema21'] and d['rsi']<45 else 'MIXED / SIDEWAYS'
        d['sentiment_scope']='Recent session' if recent else 'Historical candle only — not a current signal'
        return jsonify(d)
    except Exception:return jsonify(error='Underlying sentiment unavailable.'),503

@app.get('/chain')
def chain():
    try:
        label=contract(dict(request.args,segment='Futures'))
        return jsonify(contract=label,source='Unavailable: no supported free NSE derivatives feed',timestamp=None,rows=[],pcr=None,call_oi=None,put_oi=None),503
    except Exception:return jsonify(error='Enter valid underlying and expiry.'),400

@app.get('/analyse')
def automatic():
    try:
        label=contract(request.args)
        if request.args.get('segment')=='Options':
            result=previous_option(request.args); result['contract']=label; return jsonify(result)
        if request.args.get('segment','Equity')!='Equity':return jsonify(error='Automatic contract premiums unavailable. Enter actual contract OHLC in manual fallback; underlying prices are not substituted.',contract=label),503
        result=analyse(candles(symbol(label)),'Yahoo Finance unofficial free feed; not verified NSE live data'); result['contract']=label; return jsonify(result)
    except Exception:return jsonify(error='Automatic data unavailable or insufficient. Try manual fallback. No live signal.'),503
@app.post('/manual')
def manual():
    try:
        j=request.get_json(); label=contract(j); t=dt.datetime.fromisoformat(j['stamp']).replace(tzinfo=IST)
        if t>dt.datetime.now(IST) or t.minute%5 or t.second or not dt.time(9,20)<=t.time()<=dt.time(15,30):raise ValueError()
        raw=[list(map(float,x.split(','))) for x in j['data'].strip().splitlines()]
        if not 22<=len(raw)<=75 or t-dt.timedelta(minutes=5*(len(raw)-1))<t.replace(hour=9,minute=20):raise ValueError()
        result=analyse([(t-dt.timedelta(minutes=5*(len(raw)-1-i)),*v) for i,v in enumerate(raw)],'Manual user-entered contract data; unverified'); result['contract']=label; return jsonify(result)
    except Exception:return jsonify(error='Enter 22–75 valid consecutive same-session OHLC rows and completed candle end time in IST.'),400
@app.get('/')
def home():return send_from_directory(os.path.dirname(os.path.abspath(__file__)),'index.html')
if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT',8000)))
