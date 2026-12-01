import os, sqlite3, re, uuid
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
app=FastAPI(title='VyaparOS')
DB=os.getenv('DB_PATH','data/shop.db')
Path(DB).parent.mkdir(parents=True,exist_ok=True)
def connect():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
with connect() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,name TEXT,unit TEXT,price INTEGER,cost INTEGER,stock REAL,threshold REAL);
    CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT UNIQUE);
    CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY,customer INTEGER REFERENCES customers(id),total INTEGER,mode TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS items(sale TEXT REFERENCES sales(id),product INTEGER REFERENCES products(id),qty REAL,amount INTEGER,cost INTEGER);
    CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY,customer INTEGER REFERENCES customers(id),amount INTEGER,description TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY,amount INTEGER,description TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY,payload TEXT,done INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS movements(id INTEGER PRIMARY KEY,product INTEGER,qty REAL,description TEXT,created TEXT);''')
    c.executemany('INSERT OR IGNORE INTO products VALUES(?,?,?,?,?,?,?)',[(1,'Rice','kg',7500,5500,50,10),(2,'Cooking oil','L',20000,16000,24,5),(3,'Biscuits','pack',2000,1500,60,10),(4,'Sugar','kg',4500,3500,8,10),(5,'Tea','pack',12000,9000,18,5)])
    c.executemany('INSERT OR IGNORE INTO customers VALUES(?,?)',[(1,'Ramesh'),(2,'Suresh'),(3,'Meena')])
def now(): return datetime.now().isoformat(timespec='seconds')
def rows(c,q,args=()): return [dict(x) for x in c.execute(q,args)]
def fail(s): raise HTTPException(400,s)
@app.get('/api/health')
def health(): return {'status':'ok'}
@app.get('/api/state')
def state():
    with connect() as c:
        products=rows(c,'SELECT * FROM products'); customers=rows(c,'SELECT customers.*,COALESCE(SUM(ledger.amount),0) balance FROM customers LEFT JOIN ledger ON customers.id=ledger.customer GROUP BY customers.id'); sales=rows(c,'SELECT sales.*,customers.name customer_name FROM sales LEFT JOIN customers ON sales.customer=customers.id ORDER BY created DESC'); expenses=rows(c,'SELECT * FROM expenses ORDER BY id DESC'); ledger=rows(c,'SELECT ledger.*,customers.name FROM ledger JOIN customers ON customers.id=ledger.customer ORDER BY ledger.id DESC'); items=rows(c,'SELECT items.*,products.name,products.unit FROM items JOIN products ON products.id=items.product'); movements=rows(c,'SELECT movements.*,products.name FROM movements JOIN products ON products.id=movements.product ORDER BY movements.id DESC');
    return dict(products=products,customers=customers,sales=sales,expenses=expenses,ledger=ledger,items=items,movements=movements)
class Command(BaseModel): text:str
class Action(BaseModel): kind:str; customer:int|None=None; items:list[dict]=[]; mode:str='cash'; amount:int|None=None; description:str=''; product:int|None=None; qty:float|None=None
aliases={1:['rice','chawal','chaval','चावल','ಅಕ್ಕಿ'],2:['cooking oil','oil','tel','तेल','ಎಣ್ಣೆ'],3:['biscuits','biscuit','बिस्किट','ಬಿಸ್ಕತ್ತು'],4:['sugar','chini','चीनी','ಸಕ್ಕರೆ'],5:['tea','chai','चाय','ಚಹಾ']}
def parse(text):
    t=text.lower().translate(str.maketrans('०१२३४५६७८९೦೧೨೩೪೫೬೭೮೯','01234567890123456789'))
    for a,b in [('do','2'),('ek','1'),('teen','3'),('das','10'),('दो','2'),('एक','1'),('तीन','3'),('दस','10')]: t=re.sub(r'(?<!\w)'+a+r'(?!\w)',b,t)
    customer=next((x['id'] for x in state()['customers'] if x['name'].lower() in t),None)
    for name,i in [('रमेश',1),('सुरेश',2),('मीना',3),('ರಮೇಶ್',1),('ಸುರೇಶ್',2),('ಮೀನಾ',3)]:
        if name in t: customer=i
    amount_match=re.search(r'(\d+(?:\.\d+)?)\s*(?:rupees|rupaye|rupay|रुपये|रुपए|रुपया|ರೂಪಾಯಿ|ರೂಪಾಯಿಗಳು|rs\b)',t)
    amount=round(float(amount_match.group(1))*100) if amount_match else None
    s=state(); found=[]
    for pid,names in aliases.items():
        for name in names:
            m=re.search(r'(\d+(?:\.\d+)?)\s*(?:kg|kilos?|kilograms?|litres?|liters?|l\b|packets?|packs?|किलो|लीटर|पैकेट|ಕಿಲೋ|ಲೀಟರ್|ಪ್ಯಾಕೆಟ್)?\s*(?:of\s+)?'+re.escape(name),t)
            if m: found.append({'product':pid,'qty':float(m.group(1))}); break
    if any(w in t for w in ['stock kitna','stock left','स्टॉक कितना','कितना स्टॉक','how much stock','remaining stock','ಎಷ್ಟು ದಾಸ್ತಾನು','ದಾಸ್ತಾನು ಎಷ್ಟು']):
        p=next((p for p in s['products'] if any(n in t for n in aliases[p['id']])),None)
        return {'answer':f"{p['name']}: {p['stock']:g} {p['unit']} available." if p else 'Specify a product to check stock.'}
    if any(w in t for w in ['wapas','वापस','repayment','repaid','paid back','ಮರುಪಾವತಿ','ಹಿಂತಿರುಗಿಸಿ']): return Action(kind='repayment',customer=customer,amount=amount)
    if any(w in t for w in ['expense','kharcha','खर्च','ವೆಚ್ಚ','ಖರ್ಚು']): return Action(kind='expense',amount=amount,description=text)
    if any(w in t for w in ['add','restock','जोड़','बढ़ा','ಸೇರಿಸಿ']) and found: return Action(kind='stock',product=found[0]['product'],qty=found[0]['qty'])
    if found: return Action(kind='sale',customer=customer,items=found,mode='credit' if any(w in t for w in ['udhaar','udhar','उधार','credit','ಸಾಲ','ಉಧಾರ']) else 'cash',amount=amount)
    if any(w in t for w in ['revenue','sale','बिक्री','सेल','ಮಾರಾಟ']): return {'answer':f"Today's sales: ₹{sum(x['total'] for x in s['sales'] if x['created'][:10]==now()[:10])/100:,.2f}."}
    if any(w in t for w in ['owe','udhaar','udhar','उधार','credit','ಸಾಲ','ಉಧಾರ']): return {'answer':f"Outstanding credit: ₹{sum(x['balance'] for x in s['customers'] if customer is None or x['id']==customer)/100:,.2f}."}
    fail('Command not understood. Try a supported example or manual billing.')
import json, math
def validate(c,a):
    if a.kind=='sale':
        if a.mode not in ('cash','credit') or not a.items: fail('Select items and payment mode.')
        if a.mode=='credit' and not a.customer: fail('Choose a customer for credit.')
        if a.customer and not c.execute('SELECT 1 FROM customers WHERE id=?',(a.customer,)).fetchone(): fail('Unknown customer.')
        total=0; details=[]; seen=set()
        for i in a.items:
            pid=i.get('product'); q=i.get('qty'); p=c.execute('SELECT * FROM products WHERE id=?',(pid,)).fetchone()
            if not p or not isinstance(q,(int,float)) or not math.isfinite(q) or q<=0 or q>p['stock'] or pid in seen: fail('Invalid quantity, duplicate item or insufficient stock.')
            seen.add(pid); amount=round(q*p['price']); total+=amount; details.append(dict(product=pid,qty=q,name=p['name'],unit=p['unit'],amount=amount,cost=round(q*p['cost'])))
        if a.amount is not None and a.amount!=total: fail(f'Spoken amount differs from calculated total ₹{total/100:.2f}. Please correct it.')
        return dict(kind=a.kind,customer=a.customer,mode=a.mode,total=total,items=details)
    if a.kind in ('repayment','expense'):
        if not a.amount or a.amount<=0: fail('Enter a positive rupee amount.')
        if a.kind=='repayment':
            if not a.customer: fail('Choose a customer.')
            balance=c.execute('SELECT COALESCE(SUM(amount),0) FROM ledger WHERE customer=?',(a.customer,)).fetchone()[0]
            if a.amount>balance: fail('Repayment exceeds outstanding credit.')
        return a.model_dump()
    if a.kind=='stock':
        if not a.qty or not math.isfinite(a.qty) or a.qty<=0 or not c.execute('SELECT 1 FROM products WHERE id=?',(a.product,)).fetchone(): fail('Invalid stock addition.')
        return a.model_dump()
    fail('Unsupported action.')
@app.post('/api/preview')
def preview(a:Action):
    with connect() as c:
        result=validate(c,a); token=uuid.uuid4().hex; c.execute('INSERT INTO drafts(id,payload) VALUES(?,?)',(token,a.model_dump_json()))
    return {'token':token,'preview':result}
@app.post('/api/command')
def command(cmd:Command):
    a=parse(cmd.text); return a if isinstance(a,dict) else preview(a)
@app.post('/api/confirm/{token}')
def confirm(token:str):
    with connect() as c:
        c.execute('BEGIN IMMEDIATE'); d=c.execute('SELECT * FROM drafts WHERE id=?',(token,)).fetchone()
        if not d: fail('Unknown preview.')
        if d['done']: return {'message':'Already confirmed. No duplicate created.'}
        a=Action.model_validate_json(d['payload']); p=validate(c,a); stamp=now()
        if a.kind=='sale':
            c.execute('INSERT INTO sales VALUES(?,?,?,?,?)',(token,a.customer,p['total'],a.mode,stamp))
            for i in p['items']:
                c.execute('INSERT INTO items VALUES(?,?,?,?,?)',(token,i['product'],i['qty'],i['amount'],i['cost'])); c.execute('UPDATE products SET stock=stock-? WHERE id=?',(i['qty'],i['product'])); c.execute('INSERT INTO movements(product,qty,description,created) VALUES(?,?,?,?)',(i['product'],-i['qty'],'Sale',stamp))
            if a.mode=='credit': c.execute('INSERT INTO ledger(customer,amount,description,created) VALUES(?,?,?,?)',(a.customer,p['total'],'Credit sale',stamp))
            message=f"Sale of ₹{p['total']/100:.2f} recorded. Inventory and ledger updated."
        elif a.kind=='repayment':
            c.execute('INSERT INTO ledger(customer,amount,description,created) VALUES(?,?,?,?)',(a.customer,-a.amount,'Repayment',stamp)); message='Repayment recorded.'
        elif a.kind=='expense':
            c.execute('INSERT INTO expenses(amount,description,created) VALUES(?,?,?)',(a.amount,a.description,stamp)); message='Expense recorded.'
        else:
            c.execute('UPDATE products SET stock=stock+? WHERE id=?',(a.qty,a.product)); c.execute('INSERT INTO movements(product,qty,description,created) VALUES(?,?,?,?)',(a.product,a.qty,'Restock',stamp)); message='Stock updated.'
        c.execute('UPDATE drafts SET done=1 WHERE id=?',(token,))
    return {'message':message}
app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True),name='static')
