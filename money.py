"""pocketbook: my small local money dashboard. SQLite on disk, CSV import with column mapping and duplicate-transfer
detection, monthly budgets, and an AI check-in that sends only an aggregate summary to a local model (never raw rows).
usage: python money.py serve [--port N] | import FILE | summary"""
import csv, json, os, re, sqlite3, sys, urllib.request, datetime
from flask import Flask, request, jsonify, Response
DB = os.environ.get("MONEY_DB", "data/money.db")
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11500"); MODEL = os.environ.get("MONEY_MODEL", "qwen2.5:3b")
RULES = [(r"rent", "housing"), (r"payroll", "income"), (r"fresh thyme|grocer", "groceries"), (r"transit|shell", "transport"),
         (r"coffee|pho|cafe", "eating out"), (r"streamly|gymbox", "subscriptions"), (r"power|water", "utilities"), (r"target", "shopping")]
MAPPING = {"date": "Posted", "description": "Description", "amount": "Amount", "account": "Account"}   # their columns -> mine

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.executescript("""create table if not exists tx(id integer primary key, date text, description text, amount real, account text,
                         category text, is_transfer integer default 0, seq integer default 0, unique(date, description, amount, account, seq));
                       create table if not exists budget(category text primary key, monthly real);""")
    return c

def categorise(desc):
    return next((cat for pat, cat in RULES if re.search(pat, desc, re.I)), "other")

def import_csv(path, mapping=MAPPING):
    c = db(); added = skipped = 0; seen = {}
    for r in csv.DictReader(open(path)):
        row = {k: r[v] for k, v in mapping.items()}
        key = tuple(row.values()); seq = seen[key] = seen.get(key, -1) + 1   # two identical coffees on one day are two rows, not a duplicate
        transfer = 1 if "transfer" in row["account"].lower() else 0      # the second copy of a payment moved between my own accounts
        cur = c.execute("insert or ignore into tx(date,description,amount,account,category,is_transfer,seq) values(?,?,?,?,?,?,?)",
                        (row["date"], row["description"].strip(), float(row["amount"]), row["account"], categorise(row["description"]), transfer, seq))
        added += cur.rowcount; skipped += 1 - cur.rowcount
    c.commit(); return {"added": added, "skipped_already_imported": skipped}

def summary(month=None):
    c = db(); where = "is_transfer=0" + (" and substr(date,1,7)=?" if month else ""); args = [month] if month else []
    spend = {r["category"]: round(-r["s"], 2) for r in c.execute(f"select category, sum(amount) s from tx where {where} and category!='income' group by category", args)}   # a refund nets off its own category
    income = c.execute(f"select coalesce(sum(amount),0) from tx where {where} and category='income'", args).fetchone()[0]
    budgets = {r["category"]: r["monthly"] for r in c.execute("select * from budget")}
    over = {k: round(v - budgets[k], 2) for k, v in spend.items() if k in budgets and v > budgets[k]}
    transfers = c.execute("select count(*) from tx where is_transfer=1").fetchone()[0]
    return {"month": month or "all", "income": round(income, 2), "spending": dict(sorted(spend.items(), key=lambda x: -x[1])),
            "total_spent": round(sum(spend.values()), 2), "over_budget": over, "transfers_excluded": transfers}

def ask(question, month):
    s = summary(month)       # only these aggregates leave the app; no descriptions, dates or account names
    prompt = (f"Here is a monthly money summary as JSON: {json.dumps(s)}\nAnswer briefly using only these numbers. Question: {question}")
    body = json.dumps({"model": MODEL, "stream": False, "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0.2, "num_predict": 300}}).encode()
    reply = json.load(urllib.request.urlopen(urllib.request.Request(OLLAMA + "/api/chat", body, {"Content-Type": "application/json"}), timeout=900))["message"]["content"]
    return {"sent_to_model": s, "answer": reply.strip()}

app = Flask(__name__)
PAGE = """<!doctype html><meta charset=utf-8><title>pocketbook</title><style>body{font:15px system-ui;max-width:760px;margin:2em auto}
td,th{padding:4px 10px;text-align:left}.over{color:#b00}</style><h1>pocketbook</h1><p>Month: <select id=m></select></p>
<div id=s></div><h2>Ask about this month</h2><input id=q size=60 value="Where did most of my money go, and what's over budget?">
<button id=go>Ask</button><h3>What the model sees</h3><pre id=sent>(nothing sent yet)</pre><h3>Answer</h3><pre id=ans></pre>
<script>const $=i=>document.getElementById(i);
async function load(){const s=await (await fetch('/api/summary?month='+$('m').value)).json();
 $('s').innerHTML=`<p>Income ${s.income} · Spent ${s.total_spent} · transfers excluded: ${s.transfers_excluded}</p><table><tr><th>Category<th>Spent`+
 Object.entries(s.spending).map(([k,v])=>`<tr class="${k in s.over_budget?'over':''}"><td>${k}<td>${v}${k in s.over_budget?' (over by '+s.over_budget[k]+')':''}`).join('')+'</table>';}
(async()=>{const ms=await (await fetch('/api/months')).json();$('m').innerHTML=ms.map(x=>`<option>${x}</option>`).join('');$('m').value=ms[ms.length-1];$('m').onchange=load;load();})();
$('go').onclick=async()=>{$('ans').textContent='thinking…';const r=await (await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:$('q').value,month:$('m').value})})).json();
 $('sent').textContent=JSON.stringify(r.sent_to_model,null,1);$('ans').textContent=r.answer;};</script>"""
@app.get("/")
def home(): return Response(PAGE, mimetype="text/html")
@app.get("/api/months")
def months(): return jsonify([r[0] for r in db().execute("select distinct substr(date,1,7) from tx order by 1")])
@app.get("/api/summary")
def api_summary(): return jsonify(summary(request.args.get("month") or None))
@app.post("/api/ask")
def api_ask(): j = request.get_json(); return jsonify(ask(j["q"], j.get("month")))
@app.post("/api/budget")
def api_budget():
    c = db(); [c.execute("insert or replace into budget values(?,?)", (k, float(v))) for k, v in request.get_json().items()]; c.commit()
    return jsonify({r["category"]: r["monthly"] for r in c.execute("select * from budget")})

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "serve"
    if cmd == "import": print(import_csv(sys.argv[2]))
    elif cmd == "summary": print(json.dumps(summary(sys.argv[2] if len(sys.argv) > 2 else None), indent=1))
    else: app.run(host="127.0.0.1", port=int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 5180)
