"""REST API. Every number the assistant speaks is calculated from saved records."""
from datetime import date, timedelta
import re
from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash
import database as D
import voice_utils as V

bp = Blueprint("api", __name__, url_prefix="/api")
_CTX = {}


class _Ctx:                                   # conversational memory, kept separately for each shopkeeper
    def _d(self):
        return _CTX.setdefault(session.get("uid"), {"customer": None, "topic": None, "period": "today"})
    def __getitem__(self, k): return self._d()[k]
    def __setitem__(self, k, v): self._d()[k] = v
    def update(self, **kw): self._d().update(kw)
    def get(self, k, d=None): return self._d().get(k, d)


CTX = _Ctx()
TYPES = ("sale", "expense", "credit", "payment", "purchase")
PERIODS = ["today", "yesterday", "week", "month"]


# ---------- login ----------
OPEN = {"api.login", "api.register", "api.logout", "api.me"}


@bp.before_request
def guard():
    if request.endpoint not in OPEN and not session.get("uid"):
        return jsonify(error="auth"), 401


def _user(row):
    return {"name": row["name"], "shop": row["shop"], "phone": row["phone"]}


@bp.get("/auth/me")
def me():
    if not session.get("uid"):
        return jsonify(user=None)
    a = D.auth_db()
    row = a.execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()
    a.close()
    return jsonify(user=_user(row) if row else None)


@bp.post("/auth/login")
def login():
    j = request.get_json() or {}
    a = D.auth_db()
    row = a.execute("SELECT * FROM users WHERE phone=?", ((j.get("phone") or "").strip(),)).fetchone()
    a.close()
    if not row or not check_password_hash(row["pin_hash"], str(j.get("pin") or "")):
        return jsonify(error="That mobile number and PIN do not match. Check both and try again."), 401
    session.permanent = True
    session["uid"] = row["id"]
    D.init_shop(row["id"])
    return jsonify(user=_user(row))


@bp.post("/auth/register")
def register():
    j = request.get_json() or {}
    name, shop = (j.get("name") or "").strip(), (j.get("shop") or "").strip()
    phone, pin = (j.get("phone") or "").strip(), str(j.get("pin") or "")
    if not name or not shop:
        return jsonify(error="Enter your name and your shop name."), 400
    if not re.fullmatch(r"\d{10}", phone):
        return jsonify(error="Mobile number must be 10 digits."), 400
    if not re.fullmatch(r"\d{4,6}", pin):
        return jsonify(error="PIN must be 4 to 6 digits."), 400
    a = D.auth_db()
    try:
        cur = a.execute("INSERT INTO users(name,shop,phone,pin_hash) VALUES(?,?,?,?)",
                        (name, shop, phone, generate_password_hash(pin)))
        a.commit()
        uid = cur.lastrowid
    except Exception:
        return jsonify(error="This mobile number already has an account. Sign in instead."), 409
    finally:
        a.close()
    session.permanent = True
    session["uid"] = uid
    D.init_shop(uid)
    return jsonify(user={"name": name, "shop": shop, "phone": phone})


@bp.post("/auth/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


# ---------- calculations ----------
def rng(p):
    t = date.today()
    if p == "yesterday":
        return t - timedelta(1), t - timedelta(1)
    return {"week": (t - timedelta(6), t), "month": (t - timedelta(29), t)}.get(p, (t, t))


def totals(a, b):
    r = {x["type"]: x["s"] for x in D.query(
        "SELECT type,SUM(amount) s FROM transactions WHERE date BETWEEN ? AND ? GROUP BY type",
        (a.isoformat(), b.isoformat()))}
    s = r.get("sale", 0) + r.get("credit", 0)
    e = r.get("expense", 0) + r.get("purchase", 0)
    return {"sales": s, "expenses": e, "profit": s - e}


def balances():
    return D.query("""SELECT c.id,c.name,c.phone,COALESCE(SUM(CASE t.type WHEN 'credit' THEN t.amount
        WHEN 'payment' THEN -t.amount ELSE 0 END),0) balance FROM customers c
        LEFT JOIN transactions t ON t.customer_id=c.id GROUP BY c.id ORDER BY balance DESC, c.name""")


def balance_of(cid):
    return next(b["balance"] for b in balances() if b["id"] == cid)


def low_stock():
    return D.query("SELECT * FROM products WHERE qty<=low_threshold ORDER BY qty")


def tx_list(limit=100):
    return D.query("""SELECT t.*,c.name customer FROM transactions t LEFT JOIN customers c ON c.id=t.customer_id
        ORDER BY t.date DESC,t.id DESC LIMIT ?""", (limit,))


def cust_id(name):
    r = D.query("SELECT id FROM customers WHERE lower(name)=lower(?)", (name,), one=True)
    return r["id"] if r else D.execute("INSERT INTO customers(name) VALUES(?)", (name,))


def stock(i):
    q = i.get("qty")
    if not q or i["type"] not in ("sale", "credit", "purchase"):
        return
    p = D.query("SELECT * FROM products WHERE lower(?) LIKE '%'||lower(name)||'%' OR lower(name) LIKE '%'||lower(?)||'%'",
                (i["item"], i["item"]), one=True)
    delta = q if i["type"] == "purchase" else -q
    if p:
        D.execute("UPDATE products SET qty=MAX(qty+?,0) WHERE id=?", (delta, p["id"]))
    elif i["type"] == "purchase":
        D.execute("INSERT INTO products(name,qty,unit) VALUES(?,?,?)", (i["item"], q, i.get("unit") or "kg"))


# ---------- validation / speech ----------
def need(items):
    for idx, it in enumerate(items):
        if it.get("type") not in TYPES:
            return {"idx": idx, "field": "type"}
        try:
            ok = float(it.get("amount") or 0) > 0
        except (TypeError, ValueError):
            ok = False
        if not ok:
            return {"idx": idx, "field": "amount"}
        if it["type"] in ("credit", "payment") and not (it.get("customer") or "").strip():
            return {"idx": idx, "field": "customer"}
    return None


def summary(items, lang):
    n = need(items)
    if n:
        return V.tr(lang, {"type": "ask_type", "amount": "ask_amt", "customer": "ask_name"}[n["field"]])
    lab = V.tr(lang, "types").split("|")
    parts = []
    for i in items:
        s = f"{i['item']}, {V.inr(float(i['amount']))} {lab[TYPES.index(i['type'])]}"
        parts.append(f"{i['customer']}: {s}" if i.get("customer") else s)
    tot = sum(float(i["amount"]) for i in items if i["type"] in ("sale", "credit")) or \
        sum(float(i["amount"]) for i in items)
    return V.tr(lang, "heard", list="; ".join(parts), total=V.inr(tot))


def answer(text, lang, known):
    tl = V.norm(text).lower()
    topic, period = V.query_topic(tl), V.period_of(tl)
    cust = next((n for n in known if n.lower() in tl), None)
    if not cust and V.has_pronoun(tl):
        cust = CTX["customer"]
    if topic is None and not cust:
        topic = CTX["topic"] or "profit"                 # follow-up: reuse the earlier subject
    period = period or ("today" if topic else CTX["period"])
    if cust and topic in (None, "credit"):
        b = next((x for x in balances() if x["name"].lower() == cust.lower()), None)
        if b:
            CTX.update(customer=b["name"], topic="credit")
            return {"speak": V.tr(lang, "cust_bal", name=b["name"], bal=V.inr(b["balance"]))}
    CTX.update(topic=topic, period=period)
    a, b = rng(period)
    lab = V.tr(lang, "periods").split("|")[PERIODS.index(period)]
    tt = totals(a, b)
    if topic == "stock":
        low = low_stock()
        return {"speak": V.tr(lang, "low", list=", ".join(f"{p['name']} {p['qty']:g} {p['unit']}" for p in low))
                if low else V.tr(lang, "no_low")}
    if topic == "credit":
        owing = [x for x in balances() if x["balance"] > 0]
        if not owing:
            return {"speak": V.tr(lang, "none_owe")}
        return {"speak": V.tr(lang, "owe", n=len(owing), t=V.inr(sum(x["balance"] for x in owing)),
                              list=", ".join(f"{x['name']} {V.inr(x['balance'])}" for x in owing))}
    if topic == "expense":
        return {"speak": V.tr(lang, "ans_exp", period=lab, e=V.inr(tt["expenses"]))}
    if topic == "sales":
        return {"speak": V.tr(lang, "ans_sales", period=lab, s=V.inr(tt["sales"]))}
    return {"speak": V.tr(lang, "ans_profit", period=lab, s=V.inr(tt["sales"]),
                          e=V.inr(tt["expenses"]), p=V.inr(tt["profit"]))}


# ---------- voice endpoints ----------
@bp.post("/parse")
def parse():
    j = request.get_json() or {}
    text, lang, conf = (j.get("text") or "").strip(), j.get("lang", "en"), j.get("conf")
    if len(text) < 2 or (conf is not None and 0 < conf < 0.4):   # unclear speech: ask, never guess
        return jsonify(kind="unclear", speak=V.tr(lang, "repeat"))
    known = [c["name"] for c in D.query("SELECT name FROM customers")]
    if V.is_query(text):
        return jsonify(kind="query", **answer(text, lang, known))
    items = V.parse_tx(text, known, CTX)
    if not items:
        return jsonify(kind="unclear", speak=V.tr(lang, "repeat"))
    return jsonify(kind="tx", items=items, need=need(items), speak=summary(items, lang))


@bp.post("/check")
def check():
    j = request.get_json() or {}
    items, lang, say = j.get("items", []), j.get("lang", "en"), (j.get("say") or "").strip()
    n, changed = need(items), False
    if say and n:
        it, f = items[n["idx"]], n["field"]
        if f == "type" and V.detect_type(V.norm(say).lower()):
            it["type"], changed = V.detect_type(V.norm(say).lower()), True
        elif f == "amount" and V.find_amount(say):
            it["amount"], changed = V.find_amount(say), True
        elif f == "customer" and len(say.split()) <= 3 and not V.is_query(say):
            it["customer"], changed = say.strip(" .,!?").title(), True
        n = need(items)
    return jsonify(items=items, need=n, changed=changed, speak=summary(items, lang))


@bp.get("/phrase")
def phrase():
    return jsonify(speak=V.tr(request.args.get("lang", "en"), request.args.get("k", "repeat")))


# ---------- transactions ----------
def _insert(i):
    cid = cust_id(i["customer"].strip()) if i["type"] in ("credit", "payment") else None
    D.execute("INSERT INTO transactions(date,type,item,amount,qty,unit,customer_id) VALUES(?,?,?,?,?,?,?)",
              (i.get("date") or date.today().isoformat(), i["type"], i["item"].strip() or "General",
               float(i["amount"]), i.get("qty"), i.get("unit"), cid))
    stock(i)
    return cid


@bp.get("/transactions")
def list_tx():
    return jsonify(tx_list(int(request.args.get("limit", 100))))


@bp.post("/transactions")
def add_tx():
    j = request.get_json() or {}
    items, lang = j.get("items", []), j.get("lang", "en")
    n = need(items)
    if n or not items:
        return jsonify(error="incomplete", need=n, speak=summary(items, lang) if items else V.tr(lang, "repeat")), 400
    msgs = []
    for i in items:
        cid = _insert(i)
        if cid:
            CTX["customer"] = i["customer"].strip()
            msgs.append(V.tr(lang, "credit_added" if i["type"] == "credit" else "pay_recv",
                             amt=V.inr(float(i["amount"])), name=i["customer"].strip(), bal=V.inr(balance_of(cid))))
    return jsonify(ok=True, speak=" ".join(msgs) if msgs else V.tr(lang, "saved"))


@bp.put("/transactions/<int:tid>")
def edit_tx(tid):
    i, lang = request.get_json() or {}, (request.get_json() or {}).get("lang", "en")
    n = need([i])
    if n:
        return jsonify(error="incomplete", need=n, speak=summary([i], lang)), 400
    cid = cust_id(i["customer"].strip()) if i["type"] in ("credit", "payment") else None
    D.execute("UPDATE transactions SET type=?,item=?,amount=?,customer_id=?,date=COALESCE(?,date) WHERE id=?",
              (i["type"], i["item"].strip() or "General", float(i["amount"]), cid, i.get("date"), tid))
    return jsonify(ok=True, speak=V.tr(lang, "saved"))


@bp.delete("/transactions/<int:tid>")
def del_tx(tid):
    D.execute("DELETE FROM transactions WHERE id=?", (tid,))
    return jsonify(ok=True)


# ---------- dashboard, customers, inventory, reports ----------
@bp.get("/dashboard")
def dashboard():
    t = date.today()
    y = t - timedelta(1)
    return jsonify(today=totals(t, t), yesterday=totals(y, y),
                   credit=sum(max(b["balance"], 0) for b in balances()),
                   low=low_stock(), recent=tx_list(7),
                   debtors=[b for b in balances() if b["balance"] > 0][:5])


@bp.get("/customers")
def customers():
    return jsonify(balances())


@bp.get("/customers/<int:cid>")
def customer(cid):
    return jsonify(D.query("SELECT id,date,type,item,amount FROM transactions WHERE customer_id=? "
                           "ORDER BY date DESC,id DESC", (cid,)))


@bp.post("/customers/<int:cid>/payment")
def payment(cid):
    amt = float((request.get_json() or {}).get("amount") or 0)
    if amt <= 0:
        return jsonify(error="amount"), 400
    D.execute("INSERT INTO transactions(date,type,item,amount,customer_id) VALUES(?,?,?,?,?)",
              (date.today().isoformat(), "payment", "Payment received", amt, cid))
    return jsonify(ok=True, balance=balance_of(cid))


@bp.get("/inventory")
def inventory():
    return jsonify(D.query("SELECT * FROM products ORDER BY name"))


@bp.post("/inventory")
def add_product():
    j = request.get_json() or {}
    if not (j.get("name") or "").strip():
        return jsonify(error="name"), 400
    D.execute("INSERT OR IGNORE INTO products(name,qty,unit,low_threshold) VALUES(?,?,?,?)",
              (j["name"].strip(), float(j.get("qty") or 0), j.get("unit") or "kg", float(j.get("low_threshold") or 5)))
    return jsonify(ok=True)


@bp.put("/inventory/<int:pid>")
def upd_product(pid):
    j = request.get_json() or {}
    D.execute("UPDATE products SET qty=MAX(qty+?,0) WHERE id=?", (float(j.get("delta") or 0), pid))
    return jsonify(ok=True)


@bp.delete("/inventory/<int:pid>")
def del_product(pid):
    D.execute("DELETE FROM products WHERE id=?", (pid,))
    return jsonify(ok=True)


@bp.get("/reports")
def reports():
    days = min(int(request.args.get("days", 7)), 90)
    t = date.today()
    start = (t - timedelta(days - 1)).isoformat()
    series = [{"date": (t - timedelta(k)).isoformat(), **totals(t - timedelta(k), t - timedelta(k))}
              for k in range(days - 1, -1, -1)]
    top = lambda types: D.query(f"SELECT item,SUM(amount) amount FROM transactions WHERE type IN {types} AND date>=? "
                                "GROUP BY lower(item) ORDER BY amount DESC LIMIT 5", (start,))
    return jsonify(series=series, totals=totals(t - timedelta(days - 1), t),
                   top_sales=top("('sale','credit')"), top_expenses=top("('expense','purchase')"))
