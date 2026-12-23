import calendar,os,re,io,time,uuid,hashlib,secrets,sqlite3,smtplib,threading,hmac,queue,json,math,base64,urllib.request
from datetime import datetime,timedelta
from functools import wraps
from flask import Flask,request,jsonify,send_file,send_from_directory,g,Response
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash,check_password_hash
import qrcode
import urllib.request
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.chart import BarChart,Reference
os.chdir(os.path.dirname(os.path.abspath(__file__)));DATA=os.path.abspath(os.environ.get('DATA_DIR') or '.');DB=os.path.join(DATA,'data.db');os.makedirs(os.path.join(DATA,'uploads'),exist_ok=True)
app=Flask(__name__,static_folder='public',static_url_path='');app.config['MAX_CONTENT_LENGTH']=12*1024*1024
if os.environ.get('BEHIND_PROXY')=='1': app.wsgi_app=ProxyFix(app.wsgi_app,x_proto=1,x_host=1)
from PIL import Image
Image.MAX_IMAGE_PIXELS=40_000_000
def _secret():
    if os.environ.get('SECRET_KEY'): return os.environ['SECRET_KEY'].encode()
    kf=os.path.join(DATA,'secret.key')
    if not os.path.exists(kf):
        open(kf,'w').write(secrets.token_hex(32))
        try:os.chmod(kf,0o600)
        except OSError:pass
    return open(kf).read().strip().encode()
SECRET=_secret()
PLANS={'starter':{'name':'Starter','price':int(os.environ.get('PRICE_STARTER',499)),'max':15},'pro':{'name':'Pro','price':int(os.environ.get('PRICE_PRO',599)),'max':100}}
TRIAL_DAYS=int(os.environ.get('TRIAL_DAYS',7));GRACE=3
ADMINS={x.strip().lower() for x in os.environ.get('ADMIN_CONTACTS','').split(',') if x.strip()}
RZP_ID,RZP_SECRET,RZP_WH=os.environ.get('RAZORPAY_KEY_ID'),os.environ.get('RAZORPAY_KEY_SECRET'),os.environ.get('RAZORPAY_WEBHOOK_SECRET')
DEMO=os.environ.get('DEMO_PAYMENTS')=='1'
SMTP_USER,SMTP_PASS=os.environ.get('SMTP_USER'),os.environ.get('SMTP_PASS');FULL=('owner','manager')
_c=sqlite3.connect(DB);_c.executescript("""pragma journal_mode=WAL;
create table if not exists rest(id integer primary key,name,slug unique,color default '#d97706');
create table if not exists users(id integer primary key,rid,name,contact unique,role);
create table if not exists otp(contact primary key,code,exp,name,hotel);
create table if not exists sess(token primary key,uid);
create table if not exists items(id integer primary key,rid,name,price real,cat,photo,veg default 1,avail default 1);
create table if not exists orders(id integer primary key,rid,tbl,status default 'new',total real,at text,token,cust);
create table if not exists oi(oid,name,price,qty);
create table if not exists customers(id integer primary key,rid,contact,name,points integer default 0,created text,unique(rid,contact));
create table if not exists csess(token primary key,cid);
create table if not exists pay(id integer primary key,rid,order_id unique,plan,amount integer,status default 'created',created text);
create table if not exists calls(id integer primary key,rid,tbl,kind,at text,status default 'open');""")
for _t,_c2 in [('users','pw'),('otp','pw'),('otp','kind'),('rest','bg'),('rest','tax real default 0'),('rest',"theme default 'dark'"),('items','stock'),('items','info'),('orders','tax real default 0'),('rest',"skin default 'glass'"),('rest','earn real default 5'),('rest',"plan default 'trial'"),('rest','sub_until real'),('rest','tables integer default 10'),('rest','lat real'),('rest','lng real'),('rest','radius integer default 0'),('rest',"approve default 'auto'"),('rest','review'),('rest','pv real default 1'),('orders','cid'),('orders','disc real default 0'),('orders','pts_used integer default 0'),('orders','pts_earned integer default 0')]:
    try:_c.execute(f'alter table {_t} add column {_c2}');_c.commit()
    except sqlite3.OperationalError:pass
_c.execute('update rest set sub_until=? where sub_until is null',(time.time()+TRIAL_DAYS*86400,));_c.commit()
def db():
    if 'd' not in g: g.d=sqlite3.connect(DB,timeout=10);g.d.row_factory=sqlite3.Row
    return g.d
@app.teardown_appcontext
def _close(e):
    d=g.pop('d',None)
    if d: d.close()
def Q(sql,*a): return [dict(r) for r in db().execute(sql,a).fetchall()]
def one(sql,*a): r=Q(sql,*a);return r[0] if r else None
def X(sql,*a): c=db().execute(sql,a);db().commit();return c.lastrowid
bad=lambda m,c=400:(jsonify(err=m),c)
def jb():
    b=request.get_json(silent=True);return b if isinstance(b,dict) else {}
sha=lambda x:hashlib.sha256(str(x).encode()).hexdigest()
norm=lambda c:str(c or '').strip().lower()
EMAIL=re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
valid_email=lambda c:len(c)<=120 and bool(EMAIL.match(c))
hashpw=lambda p:generate_password_hash(p,method='pbkdf2:sha256:600000')
DUMMY_PW=hashpw('dummy-password-for-timing')
lf={}
def lfail(k,lim):
    t=time.time();l=[x for x in lf.get(k,[]) if t-x<900];lf[k]=l;return len(l)>=lim
now=lambda back=0:(datetime.now()-timedelta(seconds=back)).strftime('%Y-%m-%dT%H:%M:%S')
def num(v,d=0):
    try:return max(0.0,float(v))
    except(TypeError,ValueError):return d
def A(*roles):
    def deco(f):
        @wraps(f)
        def w(*a,**k):
            t=request.cookies.get('tok')
            u=t and one('select u.*,r.name hotel,r.color,r.slug,r.bg,r.tax,r.theme,r.skin,r.earn,r.pv,r.plan,r.sub_until,r.tables,r.lat,r.lng,r.radius,r.approve,r.review from sess s join users u on u.id=s.uid join rest r on r.id=u.rid where token=?',sha(t))
            if not u or (roles and u['role'] not in roles): return bad('Not allowed',401)
            g.u=u;return f(*a,**k)
        return w
    return deco
@app.get('/')
def home(): return app.send_static_file('index.html')
@app.get('/uploads/<path:n>')
def uploads(n): return send_from_directory(os.path.join(DATA,'uploads'),n)
# ---- security, live updates, subscription helpers
hits={}
def rl(key,limit,win):
    t=time.time();l=[x for x in hits.get(key,[]) if t-x<win]
    if len(l)>=limit: hits[key]=l;return True
    l.append(t);hits[key]=l
    if len(hits)>5000:
        for k in [k for k,v in hits.items() if not v or t-v[-1]>3600]: hits.pop(k,None)
CSP="default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'self' 'unsafe-inline' https://checkout.razorpay.com; frame-src https://api.razorpay.com https://checkout.razorpay.com; connect-src 'self' https://lumberjack.razorpay.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
@app.before_request
def guard():
    if request.path.startswith('/api/'):
        if rl(('api',request.remote_addr),600,60): return bad('Too many requests. Please slow down.',429)
        o=request.headers.get('Origin')
        if request.method in('POST','PUT','DELETE') and o and o.split('://',1)[-1]!=request.host and request.path!='/api/billing/webhook': return bad('Blocked',403)
@app.after_request
def sec(r):
    r.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'same-origin','Permissions-Policy':'geolocation=(self), camera=(), microphone=()','Content-Security-Policy':CSP})
    if request.is_secure: r.headers['Strict-Transport-Security']='max-age=31536000'
    if request.path.startswith('/api/'): r.headers['Cache-Control']='no-store'
    return r
@app.errorhandler(Exception)
def oops(x):
    from werkzeug.exceptions import HTTPException
    if isinstance(x,HTTPException): return x
    if isinstance(x,OverflowError): return bad('Not found',404)
    print('ERROR',repr(x),flush=True);return bad('Something went wrong. Please try again.',500)
def sign(rid,t): return hmac.new(SECRET,f'{rid}:{t}'.encode(),'sha256').hexdigest()[:12]
def table_ok(rid,tbl,k):
    r=one('select tables from rest where id=?',rid);t=str(tbl or '')
    return t.isdigit() and 1<=int(t)<=(r['tables'] or 10) and hmac.compare_digest(str(k or ''),sign(rid,t))
def subinfo(r):
    u=r.get('sub_until') or 0;n=time.time();st='active' if u>=n else 'grace' if u+GRACE*86400>=n else 'expired'
    return {'sub_state':st,'days_left':max(0,math.ceil((u-n)/86400)),'grace_left':max(0,math.ceil((u+GRACE*86400-n)/86400)),'max_tables':PLANS['pro']['max'] if r.get('plan')=='pro' else PLANS['starter']['max']}
def dist(a,b,c,d):
    p1,p2=math.radians(a),math.radians(c);x=math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(d-b)/2)**2;return 12742000*math.asin(math.sqrt(x))
def clean_review(u):
    from urllib.parse import urlparse
    u=(u or '').strip()
    if not u: return None
    p=urlparse(u);h=(p.hostname or '').lower()
    return u[:300] if p.scheme=='https' and (h in('g.page','g.co','goo.gl','maps.app.goo.gl','search.google.com','google.com') or h.endswith('.google.com')) else False
subs={};sse_ips={};MAXS=int(os.environ.get('MAX_STREAMS_PER_IP',100))
def publish(rid=None,tok=None):
    for k in ([rid] if rid else [])+([('o',tok)] if tok else []):
        for q in list(subs.get(k,())): q.put(1)
def stream(key,maxsec=600):
    ip=request.remote_addr
    if sse_ips.get(ip,0)>=MAXS: return bad('Too many open connections',429)
    sse_ips[ip]=sse_ips.get(ip,0)+1
    q=queue.Queue();subs.setdefault(key,set()).add(q)
    def gen():
        end=time.time()+maxsec
        try:
            yield 'retry: 2000\n\n'
            while time.time()<end:
                try:q.get(timeout=15);yield 'data: u\n\n'
                except queue.Empty:yield ': ka\n\n'
        finally: subs.get(key,set()).discard(q);sse_ips[ip]=max(0,sse_ips.get(ip,1)-1)
    return Response(gen(),mimetype='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
def backup_loop():
    while True:
        try:
            BK=os.path.join(DATA,'backups');os.makedirs(BK,exist_ok=True);d=sqlite3.connect(DB);b=sqlite3.connect(os.path.join(BK,f'data-{datetime.now():%Y%m%d}.db'));d.backup(b);b.close();d.close()
            for f in sorted(os.listdir(BK))[:-14]: os.remove(os.path.join(BK,f))
        except Exception as x: print('Backup error:',x,flush=True)
        time.sleep(86400)
@app.get('/api/stream')
@A()
def sse(): return stream(g.u['rid'])
@app.get('/api/order/<t>/stream')
def sse_order(t):
    if not one('select 1 x from orders where token=?',t): return bad('Order not found',404)
    return stream(('o',t),300)
# ---- email OTP (register / forgot password) and email+password login
def send_otp(c,code,purpose='verification'):
    if os.environ.get('SHOW_OTP')=='1': print(f'OTP for {c}: {code}',flush=True)
    api_key = os.environ.get('BREVO_API_KEY', '').strip()
    if api_key and '@' in c:
        def run():
            try:
                data = json.dumps({
                    "sender": {"name": "digi restro", "email": "ceo.yogesh0@gmail.com"},
                    "to": [{"email": c}],
                    "subject": f"{code} is your TableQR OTP",
                    "textContent": f"Your TableQR OTP for {purpose} is: {code}"
                }).encode('utf-8')
                req = urllib.request.Request(
                    "https://api.brevo.com"  "/v3/smtp/email",
                    data=data,
                    headers={"api-key": api_key, "content-type": "application/json", "accept": "application/json"}
                )
                urllib.request.urlopen(req, timeout=15)
            except urllib.error.HTTPError as e:
                print('Mail error:', e.code, e.read().decode(), flush=True)
            except Exception as x:
                print('Mail error:', x, flush=True)
        threading.Thread(target=run, daemon=True).start()


@app.post('/api/otp')
def otp():
    b=jb();c=norm(b.get('contact'));mode=b.get('mode');name=str(b.get('name') or '').strip();hotel=str(b.get('hotel') or '').strip();pw=str(b.get('password') or '')
    if mode not in('register','reset'): return bad('Please sign in with your email and password')
    if not valid_email(c): return bad('Please enter a valid email address')
    if rl(('otp',request.remote_addr),40,3600): return bad('Too many OTP requests. Try again later.',429)
    ex=one('select 1 x from users where contact=?',c)
    if mode=='register':
        if ex: return bad('Already registered. Please sign in.')
        if not(name and hotel): return bad('Enter your name and hotel name')
        if len(pw)<8: return bad('Password must be at least 8 characters')
    if throttle(c): return bad('Please wait 30 seconds before asking for another OTP')
    code=str(secrets.randbelow(900000)+100000);sent=mode=='register' or bool(ex)
    if sent:
        X('insert or replace into otp(contact,code,exp,name,hotel,pw,kind) values(?,?,?,?,?,?,?)',c,sha(code),time.time()+300,name,hotel,hashpw(pw) if mode=='register' else None,mode)
        send_otp(c,code,'registration' if mode=='register' else 'password reset')
    return jsonify(ok=1,dev=code if sent and os.environ.get('SHOW_OTP')=='1' else None)
fails={}
lastsend={}
def throttle(k):
    t=time.time()
    if t-lastsend.get(k,0)<30: return True
    lastsend[k]=t
def start_session(uid):
    t=secrets.token_hex(24);X('insert into sess values(?,?)',sha(t),uid)
    r=jsonify(ok=1);r.set_cookie('tok',t,httponly=True,samesite='Lax',max_age=2592000,secure=request.is_secure);return r
@app.post('/api/verify')
def verify():
    b=jb();c=norm(b.get('contact'));o=one('select * from otp where contact=?',c)
    if not o or o['exp']<time.time() or o.get('kind') not in('register','reset'): return bad('OTP expired. Request a new one.')
    if not hmac.compare_digest(o['code'],sha(b.get('code'))):
        fails[c]=fails.get(c,0)+1
        if fails[c]>=5: X('delete from otp where contact=?',c);fails[c]=0
        return bad('Wrong OTP')
    if o['kind']=='reset':
        pw=str(b.get('password') or '')
        if len(pw)<8: return bad('Password must be at least 8 characters')
        X('delete from otp where contact=?',c);u=one('select * from users where contact=?',c)
        if u: X('update users set pw=? where id=?',hashpw(pw),u['id']);X('delete from sess where uid=?',u['id'])
        return jsonify(ok=1)
    X('delete from otp where contact=?',c)
    if one('select 1 x from users where contact=?',c): return bad('Already registered. Please sign in.')
    slug=(re.sub(r'[^a-z0-9]+','-',o['hotel'].lower()).strip('-') or 'hotel')+'-'+str(secrets.randbelow(900)+100)
    rid=X('insert into rest(name,slug) values(?,?)',o['hotel'],slug);X('update rest set sub_until=? where id=?',time.time()+TRIAL_DAYS*86400,rid)
    return start_session(X('insert into users(rid,name,contact,role,pw) values(?,?,?,?,?)',rid,o['name'],c,'owner',o['pw']))
@app.post('/api/login')
def login():
    b=jb();c=norm(b.get('contact'));pw=str(b.get('password') or '');ip=request.remote_addr
    if lfail(('lu',c,ip),10) or lfail(('lu',c),50): return bad('Too many attempts. Please try again in a few minutes.',429)
    u=one('select * from users where contact=?',c)
    ok=check_password_hash(u['pw'] if u and u['pw'] else DUMMY_PW,pw)
    if not(u and u['pw'] and ok):
        lf.setdefault(('lu',c,ip),[]).append(time.time());lf.setdefault(('lu',c),[]).append(time.time())
        return bad('Incorrect email or password. If you have not set a password yet, use Forgot password.',401)
    lf.pop(('lu',c,ip),None);return start_session(u['id'])
@app.get('/api/me')
@A()
def me():
    u=dict(g.u);u.pop('pw',None);u.update(subinfo(u));u['admin']=u['contact'] in ADMINS;return jsonify(u)
@app.post('/api/logout')
@A()
def logout(): X('delete from sess where uid=?',g.u['id']);return jsonify(ok=1)
# ---- customer (public)
class Short(Exception):pass
def place(rid,tbl,lst,cust,cu=None,use=False,staff=False,geo=None):
    rr=one('select * from rest where id=?',rid);tbl=str(tbl or '')[:10]
    if subinfo(rr)['sub_state']=='expired': raise Short('Ordering is paused at this restaurant right now. Please ask the staff.')
    if not staff:
        if rl(('ord',request.remote_addr,rid,tbl),4,600) or rl(('ordr',rid),80,600): raise Short('Too many orders from this table. Please ask the waiter.')
        if one("select count(*) n from orders where rid=? and tbl=? and status in ('hold','new')",rid,tbl)['n']>=4: raise Short('This table already has several orders in progress. Please ask the waiter.')
        if rr['radius'] and rr['lat'] is not None:
            try:gl,gn,ac=float(geo['lat']),float(geo['lng']),min(float(geo.get('acc') or 0),100)
            except Exception: raise Short('Please allow location access and try again.')
            if dist(rr['lat'],rr['lng'],gl,gn)>rr['radius']+ac: raise Short('You seem to be away from the restaurant. Please order from your table.')
    rows=[]
    for l in (lst if isinstance(lst,list) else []):
        if not isinstance(l,dict): continue
        i=one('select * from items where id=? and rid=? and avail=1',l.get('id'),rid)
        if not i: continue
        q=min(50,max(1,int(num(l.get('qty'),1)) or 1))
        if i['stock'] is not None and q>i['stock']: raise Short(f"Sorry, {i['name']} is not available in that quantity. Please reduce it.")
        i['qty']=q;rows.append(i)
    if not rows: return None
    sub=sum(i['price']*i['qty'] for i in rows);rate=rr['tax'] or 0;tk=secrets.token_hex(8);used=0;disc=0
    if cu and use and cu['points']>0:
        pv=max(0.01,rr['pv'] or 1);used=min(cu['points'],int(sub//pv));disc=round(min(sub,used*pv),2)
    tax=round((sub-disc)*rate/100,2)
    status='hold' if (not staff and (rr['approve']=='all' or (rr['approve']=='guests' and not cu))) else 'new'
    oid=X('insert into orders(rid,tbl,status,total,tax,at,token,cust,cid,disc,pts_used) values(?,?,?,?,?,?,?,?,?,?,?)',rid,tbl,status,round(sub-disc+tax,2),tax,now(),tk,str(cust or '')[:80],cu['id'] if cu else None,disc,used)
    if used: X('update customers set points=points-? where id=?',used,cu['id'])
    for i in rows:
        X('insert into oi values(?,?,?,?)',oid,i['name'],i['price'],i['qty'])
        if i['stock'] is not None: X('update items set stock=max(stock-?,0) where id=?',i['qty'],i['id'])
    publish(rid);return {'id':oid,'token':tk}
@app.get('/api/public/<slug>')
def pub(slug):
    r=one('select id,name,color,bg,theme,skin,tax,earn,pv,radius,lat from rest where slug=?',slug)
    if not r: return bad('Restaurant not found',404)
    return jsonify(name=r['name'],color=r['color'],bg=r['bg'],theme=r['theme'],tax=r['tax'] or 0,skin=r['skin'] or 'glass',geo=bool(r['radius'] and r['lat'] is not None),earn=r['earn'] or 0,pv=r['pv'] or 1,items=[{**{k:v for k,v in i.items() if k!='stock'},'soldout':i['stock']==0} for i in Q('select id,name,price,cat,photo,veg,stock,info from items where rid=? and avail=1 order by cat,name',r['id'])])
@app.post('/api/public/<slug>/order')
def pub_order(slug):
    r=one('select id from rest where slug=?',slug);b=jb()
    if not r: return bad('Restaurant not found',404)
    if not table_ok(r['id'],b.get('tbl'),b.get('k')): return bad('Invalid table QR. Please scan the QR code on your table again.')
    try:o=place(r['id'],b.get('tbl'),b.get('items'),b.get('cust'),cuser(r['id']),bool(b.get('use_points')),False,b.get('geo'))
    except Short as x:return bad(str(x))
    return jsonify(o) if o else bad('Your cart is empty or items are sold out')
@app.get('/api/order/<t>')
def order_by_token(t):
    o=one('select o.*,r.name hotel,r.color,r.theme,r.bg,r.skin,r.review from orders o join rest r on r.id=o.rid where token=?',t)
    if not o: return bad('Order not found',404)
    o['items']=Q('select * from oi where oid=?',o['id']);o.pop('rid',None);o.pop('cid',None);return jsonify(o)
# ---- customer accounts (OTP) and loyalty points
def cuser(rid):
    t=request.cookies.get('ctok');return t and one('select c.* from csess s join customers c on c.id=s.cid where token=? and c.rid=?',sha(t),rid)
@app.post('/api/public/<slug>/cotp')
def cotp(slug):
    r=one('select id from rest where slug=?',slug)
    if not r: return bad('Restaurant not found',404)
    b=jb();c=norm(b.get('contact'));k=f"c{r['id']}:{c}"
    if not valid_email(c): return bad('Please enter a valid email address')
    if rl(('otp',request.remote_addr),40,3600): return bad('Too many OTP requests. Try again later.',429)
    if throttle(k): return bad('Please wait 30 seconds before asking for another OTP')
    code=str(secrets.randbelow(900000)+100000);X('insert or replace into otp(contact,code,exp,name,hotel,kind) values(?,?,?,?,?,?)',k,sha(code),time.time()+300,str(b.get('name') or '').strip()[:40],None,'cust');send_otp(c,code,'login')
    return jsonify(ok=1,dev=code if os.environ.get('SHOW_OTP')=='1' else None)
@app.post('/api/public/<slug>/cverify')
def cverify(slug):
    r=one('select id from rest where slug=?',slug)
    if not r: return bad('Restaurant not found',404)
    b=jb();c=norm(b.get('contact'));k=f"c{r['id']}:{c}";o=one('select * from otp where contact=?',k)
    if not o or o['exp']<time.time(): return bad('OTP expired. Request a new one.')
    if not hmac.compare_digest(o['code'],sha(b.get('code'))):
        fails[k]=fails.get(k,0)+1
        if fails[k]>=5: X('delete from otp where contact=?',k);fails[k]=0
        return bad('Wrong OTP')
    X('delete from otp where contact=?',k);cu=one('select * from customers where rid=? and contact=?',r['id'],c)
    if not cu: cu={'id':X('insert into customers(rid,contact,name,created) values(?,?,?,?)',r['id'],c,o['name'] or '',now())}
    elif o['name'] and not cu['name']: X('update customers set name=? where id=?',o['name'],cu['id'])
    t=secrets.token_hex(24);X('insert into csess values(?,?)',sha(t),cu['id'])
    res=jsonify(ok=1);res.set_cookie('ctok',t,httponly=True,samesite='Lax',max_age=7776000,secure=request.is_secure);return res
@app.get('/api/public/<slug>/cme')
def cme(slug):
    r=one('select id from rest where slug=?',slug);cu=r and cuser(r['id'])
    if not cu: return jsonify(**{'in':False})
    t=one("select count(*) n,coalesce(sum(total),0) t from orders where cid=? and status='done'",cu['id'])
    return jsonify(**{'in':True,'id':cu['id'],'name':cu['name'],'contact':cu['contact'],'points':cu['points'],'visits':t['n'],'spent':t['t']})
@app.post('/api/public/<slug>/clogout')
def clogout(slug):
    t=request.cookies.get('ctok')
    if t: X('delete from csess where token=?',sha(t))
    return jsonify(ok=1)
@app.get('/api/customers')
@A(*FULL)
def customers():
    return jsonify(Q("select c.id,c.name,c.contact,c.points,(select count(*) from orders o where o.cid=c.id and o.status='done') visits,(select coalesce(sum(total),0) from orders o where o.cid=c.id and o.status='done') spent from customers c where c.rid=? order by c.points desc,c.id",g.u['rid']))
# ---- waiter / water / bill calls from the table
@app.post('/api/public/<slug>/call')
def call(slug):
    r=one('select id from rest where slug=?',slug);b=jb();k=b.get('kind');t=str(b.get('tbl') or '')[:10]
    if not r or k not in('waiter','water','bill') or not t: return bad('Invalid request')
    if not table_ok(r['id'],t,b.get('k')): return bad('Invalid table QR. Please scan the QR code on your table again.')
    if throttle(f"call:{r['id']}:{request.remote_addr}:{t}:{k}"): return jsonify(ok=1)
    if not one("select 1 x from calls where rid=? and tbl=? and kind=? and status='open'",r['id'],t,k): X('insert into calls(rid,tbl,kind,at) values(?,?,?,?)',r['id'],t,k,now());publish(r['id'])
    return jsonify(ok=1)
@app.get('/api/calls')
@A(*FULL,'waiter')
def calls(): return jsonify(Q("select * from calls where rid=? and status='open' order by id",g.u['rid']))
@app.post('/api/calls/<int:i>/done')
@A(*FULL,'waiter')
def call_done(i): X("update calls set status='done' where id=? and rid=?",i,g.u['rid']);publish(g.u['rid']);return jsonify(ok=1)
# ---- orders (staff)
@app.get('/api/orders')
@A()
def orders():
    os_=Q('select * from orders where rid=? and at>=? order by id desc limit 200',g.u['rid'],now(86400))
    for o in os_: o['items']=Q('select * from oi where oid=?',o['id'])
    return jsonify(os_)
@app.post('/api/orders')
@A(*FULL,'waiter')
def new_order():
    b=jb()
    try:o=place(g.u['rid'],b.get('tbl'),b.get('items'),'',None,False,True)
    except Short as x:return bad(str(x))
    return jsonify(o) if o else bad('Your cart is empty or items are sold out')
@app.post('/api/orders/<int:i>/done')
@A(*FULL,'kitchen')
def done(i):
    o=one('select * from orders where id=? and rid=?',i,g.u['rid'])
    if o and o['status']=='new':
        X("update orders set status='done' where id=?",i);publish(o['rid'],o['token'])
        if o['cid']:
            pts=int((o['total']-o['tax'])*(one('select earn from rest where id=?',o['rid'])['earn'] or 0)/100)
            if pts>0: X('update customers set points=points+? where id=?',pts,o['cid']);X('update orders set pts_earned=? where id=?',pts,i)
    return jsonify(ok=1)
@app.post('/api/orders/<int:i>/approve')
@A(*FULL,'waiter')
def approve(i):
    o=one('select * from orders where id=? and rid=?',i,g.u['rid'])
    if o and o['status']=='hold': X("update orders set status='new' where id=?",i);publish(o['rid'],o['token'])
    return jsonify(ok=1)
@app.post('/api/orders/<int:i>/reject')
@A(*FULL,'waiter')
def reject(i):
    o=one('select * from orders where id=? and rid=?',i,g.u['rid'])
    if o and o['status']=='hold':
        X("update orders set status='rejected' where id=?",i)
        for x in Q('select name,qty from oi where oid=?',i): X('update items set stock=stock+? where rid=? and name=? and stock is not null',x['qty'],o['rid'],x['name'])
        if o['cid'] and o['pts_used']: X('update customers set points=points+? where id=?',o['pts_used'],o['cid'])
        publish(o['rid'],o['token'])
    return jsonify(ok=1)
# ---- menu
def fld(f):
    st=f.get('stock','');return (f.get('name','').strip(),num(f.get('price')),(f.get('cat') or 'General').strip(),0 if f.get('veg')=='0' else 1,0 if f.get('avail')=='0' else 1,None if st=='' else int(num(st)),(f.get('info') or '').strip()[:120])
def photo(field='photo'):
    f=request.files.get(field)
    if not f or not f.filename: return None
    try:
        im=Image.open(f.stream);im.load();im=im.convert('RGB');im.thumbnail((1600,1600))
    except Exception: return None
    n=uuid.uuid4().hex+'.jpg';im.save(os.path.join(DATA,'uploads',n),'JPEG',quality=85);return '/uploads/'+n
@app.get('/api/items')
@A()
def items():
    r=Q('select * from items where rid=? order by cat,name',g.u['rid'])
    if g.u['role'] not in FULL: r=[{k:v for k,v in i.items() if k!='stock'} for i in r if i['stock']!=0]
    return jsonify(r)
@app.post('/api/items')
@A(*FULL)
def add_item():
    f=fld(request.form)
    if not f[0]: return bad('Enter item name')
    X('insert into items(rid,name,price,cat,veg,avail,stock,info,photo) values(?,?,?,?,?,?,?,?,?)',g.u['rid'],*f,photo());return jsonify(ok=1)
@app.put('/api/items/<int:i>')
@A(*FULL)
def edit_item(i):
    X('update items set name=?,price=?,cat=?,veg=?,avail=?,stock=?,info=?,photo=coalesce(?,photo) where id=? and rid=?',*fld(request.form),photo(),i,g.u['rid']);return jsonify(ok=1)
@app.post('/api/items/<int:i>/stock')
@A(*FULL)
def set_stock(i):
    v=(jb()).get('stock');X('update items set stock=? where id=? and rid=?',None if v in(None,'') else int(num(v)),i,g.u['rid']);return jsonify(ok=1)
@app.delete('/api/items/<int:i>')
@A(*FULL)
def del_item(i): X('delete from items where id=? and rid=?',i,g.u['rid']);return jsonify(ok=1)
# ---- staff & settings
@app.get('/api/staff')
@A(*FULL)
def staff(): return jsonify(Q('select id,name,contact,role from users where rid=?',g.u['rid']))
@app.post('/api/staff')
@A(*FULL)
def add_staff():
    b=jb();c=norm(b.get('contact'));pw=str(b.get('password') or '')
    if b.get('role') not in('manager','kitchen','waiter') or not valid_email(c) or not b.get('name'): return bad('Enter name, email and role')
    if pw and len(pw)<8: return bad('Password must be at least 8 characters')
    if one('select 1 x from users where contact=?',c): return bad('This email is already registered')
    X('insert into users(rid,name,contact,role,pw) values(?,?,?,?,?)',g.u['rid'],b['name'],c,b['role'],hashpw(pw) if pw else None);return jsonify(ok=1)
@app.delete('/api/staff/<int:i>')
@A(*FULL)
def del_staff(i): X('delete from sess where uid=?',i);X("delete from users where id=? and rid=? and role!='owner'",i,g.u['rid']);return jsonify(ok=1)
@app.post('/api/settings')
@A(*FULL)
def settings():
    f=request.form;n=f.get('name','').strip();c=f.get('color') or ''
    if not n: return bad('Enter hotel name')
    bg=photo('bg') or (None if f.get('rm_bg')=='1' else g.u['bg']);rv=clean_review(f.get('review'))
    if rv is False: return bad('Enter a valid Google review link (it starts with https://g.page or https://search.google.com)')
    def fl(v):
        try:return float(v)
        except(TypeError,ValueError):return None
    ap=f.get('approve') if f.get('approve') in('auto','guests','all') else 'auto'
    X('update rest set name=?,color=?,theme=?,tax=?,bg=?,earn=?,pv=?,skin=? where id=?',n,c if re.fullmatch(r'#[0-9a-fA-F]{6}',c) else '#d97706','light' if f.get('theme')=='light' else 'dark',min(40,num(f.get('tax'))),bg,min(100,num(f.get('earn'),5)),max(0.01,num(f.get('pv'),1)),'flame' if f.get('skin')=='flame' else 'glass',g.u['rid'])
    X('update rest set approve=?,review=?,radius=?,lat=coalesce(?,lat),lng=coalesce(?,lng) where id=?',ap,rv,int(min(2000,num(f.get('radius')))),fl(f.get('lat')),fl(f.get('lng')),g.u['rid']);return jsonify(ok=1)
# ---- tables, subscription billing, admin
@app.post('/api/tables')
@A(*FULL)
def set_tables():
    n=int(num((jb()).get('n'),0));mx=subinfo(g.u)['max_tables']
    if n<1: return bad('Enter the number of tables')
    if n>mx: return bad(f"Your plan allows up to {mx} tables. Subscribe to the Pro plan for up to {PLANS['pro']['max']} tables.")
    X('update rest set tables=? where id=?',n,g.u['rid']);return jsonify(ok=1)
def activate(rid,plan,days=30):
    r=one('select sub_until from rest where id=?',rid);X('update rest set plan=?,sub_until=? where id=?',plan,max(time.time(),r['sub_until'] or 0)+days*86400,rid)
def settle(p):
    c=db().execute("update pay set status='paid' where id=? and status!='paid'",(p['id'],));db().commit()
    if c.rowcount: activate(p['rid'],p['plan'])
def rzp(path,payload):
    req=urllib.request.Request('https://api.razorpay.com/v1/'+path,json.dumps(payload).encode(),{'Content-Type':'application/json','Authorization':'Basic '+base64.b64encode(f'{RZP_ID}:{RZP_SECRET}'.encode()).decode()})
    return json.load(urllib.request.urlopen(req,timeout=15))
@app.get('/api/billing')
@A('owner')
def billing():
    return jsonify(plans=PLANS,key=RZP_ID,mode='razorpay' if RZP_ID and RZP_SECRET else 'demo' if DEMO else 'off',payments=Q('select plan,amount,status,created from pay where rid=? order by id desc limit 12',g.u['rid']))
@app.post('/api/billing/order')
@A('owner')
def bill_order():
    plan=(jb()).get('plan');P=PLANS.get(plan);tb=g.u['tables'] or 10
    if not P: return bad('Choose a plan')
    if tb>P['max']: return bad(f"You have {tb} tables. Choose the Pro plan or reduce your tables.")
    if RZP_ID and RZP_SECRET:
        try:o=rzp('orders',{'amount':P['price']*100,'currency':'INR','receipt':f"r{g.u['rid']}-{int(time.time())}",'notes':{'rid':g.u['rid'],'plan':plan}})
        except Exception as x: print('Razorpay error',repr(x),flush=True);return bad('Could not start the payment. Try again.',502)
        X('insert into pay(rid,order_id,plan,amount,created) values(?,?,?,?,?)',g.u['rid'],o['id'],plan,P['price'],now())
        return jsonify(mode='razorpay',key=RZP_ID,order_id=o['id'],amount=P['price']*100,name=g.u['hotel'])
    if DEMO:
        X("insert into pay(rid,order_id,plan,amount,status,created) values(?,?,?,?,'paid',?)",g.u['rid'],'demo_'+secrets.token_hex(6),plan,P['price'],now());activate(g.u['rid'],plan);return jsonify(mode='demo',ok=1)
    return bad('Online payment is not set up yet. Please contact support.',503)
@app.post('/api/billing/confirm')
@A('owner')
def bill_confirm():
    b=jb();oid=str(b.get('razorpay_order_id'));pid=str(b.get('razorpay_payment_id'));sig=str(b.get('razorpay_signature') or '')
    p=one('select * from pay where order_id=? and rid=?',oid,g.u['rid'])
    if not p or not RZP_SECRET: return bad('Payment not found')
    if not hmac.compare_digest(hmac.new(RZP_SECRET.encode(),f'{oid}|{pid}'.encode(),'sha256').hexdigest(),sig): return bad('Payment could not be verified',400)
    settle(p);return jsonify(ok=1)
@app.post('/api/billing/webhook')
def bill_hook():
    raw=request.get_data();sig=request.headers.get('X-Razorpay-Signature','')
    if not RZP_WH or not hmac.compare_digest(hmac.new(RZP_WH.encode(),raw,'sha256').hexdigest(),sig): return bad('bad signature',400)
    try:e=json.loads(raw);oid=e['payload']['payment']['entity']['order_id']
    except Exception: return jsonify(ok=1)
    p=e.get('event') in('payment.captured','order.paid') and one('select * from pay where order_id=?',oid)
    if p: settle(p)
    return jsonify(ok=1)
@app.get('/api/admin/rests')
@A('owner')
def adm_rests():
    if g.u['contact'] not in ADMINS: return bad('Not allowed',403)
    return jsonify(Q("select r.id,r.name,r.plan,r.sub_until,r.tables,(select contact from users u where u.rid=r.id and u.role='owner' limit 1) owner,(select count(*) from orders o where o.rid=r.id) orders from rest r order by r.id desc"))
@app.post('/api/admin/extend')
@A('owner')
def adm_extend():
    if g.u['contact'] not in ADMINS: return bad('Not allowed',403)
    b=jb();rid=int(num(b.get('rid')));d=int(num(b.get('days')))
    if not one('select 1 x from rest where id=?',rid): return bad('Restaurant not found',404)
    if d>0: activate(rid,b.get('plan') if b.get('plan') in PLANS else (one('select plan from rest where id=?',rid)['plan'] or 'starter') if one('select plan from rest where id=?',rid)['plan']!='trial' else 'starter',min(d,366))
    else: X('update rest set sub_until=? where id=?',time.time()-GRACE*86400-1,rid)
    return jsonify(ok=1)
# ---- revenue, Excel report, QR
def daily(r,days):
    m={x['d']:x for x in Q("select substr(at,1,10) d,sum(total) t,count(*) n from orders where rid=? and status='done' and at>=? and at<? group by d",r,days[0],days[-1]+'~')}
    return [{'d':d,'t':m.get(d,{}).get('t',0),'n':m.get(d,{}).get('n',0)} for d in days]
def topitems(r,L): return Q("select oi.name,sum(qty) q,sum(qty*price) amt from oi join orders o on o.id=oi.oid where o.rid=? and o.status='done' and o.at like ? group by oi.name order by q desc",r,L)
@app.get('/api/stats')
@A(*FULL)
def stats():
    r=g.u['rid'];f=lambda w='',p=():one(f"select coalesce(sum(total),0) rev,count(*) n from orders where rid=? and status='done' {w}",r,*p)
    days=[(datetime.now()-timedelta(days=13-i)).strftime('%Y-%m-%d') for i in range(14)]
    return jsonify(today=f('and at like ?',(now()[:10]+'%',)),month=f('and at like ?',(now()[:7]+'%',)),all=f(),pending=one("select count(*) n from orders where rid=? and status='new'",r)['n'],
      days=daily(r,days),top=topitems(r,now()[:7]+'%')[:5],stock=Q('select name,stock from items where rid=? and stock is not null order by stock limit 10',r))
def month_arg():
    m=request.args.get('month','');return m if re.fullmatch(r'(19|20)\d\d-(0[1-9]|1[0-2])',m) else now()[:7]
def rep(r,m):
    n=calendar.monthrange(int(m[:4]),int(m[5:]))[1]
    if m==now()[:7]: n=int(now()[8:10])
    dy=daily(r,[f'{m}-{d:02d}' for d in range(1,n+1)]);L=m+'%';tot=sum(x['t'] for x in dy);cnt=sum(x['n'] for x in dy)
    return dict(month=m,days=dy,top=topitems(r,L),total=tot,n=cnt,avg=tot/cnt if cnt else 0,tax=one("select coalesce(sum(tax),0) x from orders where rid=? and status='done' and at like ?",r,L)['x'])
@app.get('/api/report.json')
@A(*FULL)
def report_json(): return jsonify(rep(g.u['rid'],month_arg()))
HF=PatternFill('solid',fgColor='1F2937');MON='"₹"#,##0.00'
def table(w,r0,cols,rows,fmt={}):
    for j,c in enumerate(cols,1):
        x=w.cell(r0,j,c[0]);x.fill=HF;x.font=Font(bold=True,color='FFFFFF');x.alignment=Alignment(horizontal='center');w.column_dimensions[chr(64+j)].width=c[2] if len(c)>2 else 16
    for i,r in enumerate(rows,r0+1):
        for j,c in enumerate(cols,1):
            x=w.cell(i,j,r[c[1]])
            if isinstance(x.value,str) and x.value[:1] in('=','+','-','@'): x.data_type='s'
            if c[1] in fmt: x.number_format=fmt[c[1]]
    e=r0+len(rows)+1;L=chr(64+len(cols));w.cell(e,1,'TOTAL').font=Font(bold=True)
    x=w.cell(e,len(cols),f'=SUM({L}{r0+1}:{L}{e-1})');x.font=Font(bold=True);x.number_format=fmt.get(cols[-1][1],'General');w.freeze_panes=w.cell(r0+1,1);return e
@app.get('/api/report.xlsx')
@A(*FULL)
def report():
    m=month_arg();r=g.u['rid'];d=rep(r,m)
    os_=Q("select id,substr(replace(at,'T',' '),1,16) d,tbl t,total-tax sub,tax,total from orders where rid=? and status='done' and at like ? order by id",r,m+'%')
    wb=Workbook();w=wb.active;w.title='Summary';w['A1']=g.u['hotel'];w['A1'].font=Font(size=18,bold=True);w['A2']=f'Monthly report - {m}'
    for i,(k,v,f) in enumerate([('Total revenue',d['total'],MON),('Orders',d['n'],'0'),('Average order',d['avg'],MON),('Tax collected',d['tax'],MON)],4):
        w.cell(i,1,k).font=Font(bold=True);x=w.cell(i,2,v);x.number_format=f;x.alignment=Alignment(horizontal='left')
    end=table(w,10,[('Date','d',14),('Orders','n',12),('Revenue','t',16)],d['days'],{'t':MON})
    ch=BarChart();ch.title='Daily revenue';ch.height=8;ch.width=18;ch.legend=None
    ch.add_data(Reference(w,min_col=3,min_row=10,max_row=max(end-1,11)),titles_from_data=True);ch.set_categories(Reference(w,min_col=1,min_row=11,max_row=max(end-1,11)));w.add_chart(ch,'E3')
    table(wb.create_sheet('Orders'),1,[('Order #','id',10),('Date','d',18),('Table','t',10),('Subtotal','sub'),('Tax','tax',12),('Total','total')],os_,{'sub':MON,'tax':MON,'total':MON})
    table(wb.create_sheet('Items sold'),1,[('Item','name',30),('Qty sold','q',12),('Amount','amt',16)],d['top'],{'amt':MON})
    b=io.BytesIO();wb.save(b);b.seek(0)
    return send_file(b,as_attachment=True,download_name=f'report-{m}.xlsx',mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
@app.get('/api/qr/<t>')
@A(*FULL)
def qr(t):
    r=one('select tables from rest where id=?',g.u['rid'])
    if not t.isdigit() or not 1<=int(t)<=(r['tables'] or 10): return bad('Table number is outside your table count')
    base=os.environ.get('BASE_URL') or request.host_url.rstrip('/')
    b=io.BytesIO();qrcode.make(f"{base}/?r={g.u['slug']}&t={t}&k={sign(g.u['rid'],t)}",box_size=8,border=2).save(b,'PNG');b.seek(0);return send_file(b,mimetype='image/png')
if __name__=='__main__':
    port=int(os.environ.get('PORT',3000));print(f'TableQR running -> http://localhost:{port}',flush=True)
    try:
        threading.Thread(target=backup_loop,daemon=True).start()
        from waitress import serve;T=int(os.environ.get('THREADS',200));kw={}
        if os.environ.get('BEHIND_PROXY')=='1': kw=dict(trusted_proxy='*',trusted_proxy_count=1,trusted_proxy_headers={'x-forwarded-for','x-forwarded-proto','x-forwarded-host','x-forwarded-port'},clear_untrusted_proxy_headers=True)
        serve(app,host='0.0.0.0',port=port,threads=T,connection_limit=T*4,send_bytes=1,**kw)
    except ImportError: app.run(host='0.0.0.0',port=port)
