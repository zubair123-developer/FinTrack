from datetime import date
from decimal import Decimal, InvalidOperation
import csv, io, sqlite3

def money(value):
    try:
        d=Decimal(str(value))
        if not d.is_finite() or d<=0 or d>1000000000 or d!=d.quantize(Decimal(".01")): raise ValueError()
        return int(d*100)
    except (InvalidOperation,ValueError,TypeError): raise ValueError("Amount must be positive, at most 1 billion, with up to two decimals.")

def day(value):
    try: return date.fromisoformat(str(value)).isoformat()
    except (ValueError,TypeError): raise ValueError("Invalid date.")

def period(start,end):
    a,b=day(start),day(end)
    if a>b: raise ValueError("Start must not be after end.")
    return a,b

def totals(rows):
    inc=sum(r["amount"] for r in rows if r["kind"]=="Income")
    exp=sum(r["amount"] for r in rows if r["kind"]=="Expense")
    return {"income":inc,"expenses":exp,"balance":inc-exp,"savings":max(0,inc-exp)}

def utilization(spent,limit):
    if limit<=0: return 0,"Invalid limit"
    return spent/limit*100, "Exceeded" if spent>limit else "Reached" if spent==limit else "Healthy"

class Finance:
    def __init__(self,db,auth): self.db,self.auth=db,auth
    def categories(self,t):
        return self.db.rows("SELECT id,name FROM categories WHERE user_id=? ORDER BY name",(self.auth.user(t),))
    def add_category(self,t,name):
        uid=self.auth.user(t); name=name.strip()
        if not name or len(name)>80: raise ValueError("Enter a category name (1–80 characters).")
        try: return self.db.write("INSERT INTO categories(user_id,name) VALUES (?,?)",(uid,name))[0]
        except sqlite3.IntegrityError: raise ValueError("Category already exists.")
    def rename_category(self,t,cid,name):
        uid=self.auth.user(t); self.category(uid,cid); name=name.strip()
        if not name or len(name)>80: raise ValueError("Enter a category name (1–80 characters).")
        try: self.db.write("UPDATE categories SET name=? WHERE id=? AND user_id=?",(name,cid,uid))
        except sqlite3.IntegrityError: raise ValueError("Category already exists.")
    def delete_category(self,t,cid):
        uid=self.auth.user(t); self.category(uid,cid)
        try: self.db.write("DELETE FROM categories WHERE id=? AND user_id=?",(cid,uid))
        except sqlite3.IntegrityError: raise ValueError("Remove related transactions and budgets first.")
    def category(self,uid,cid):
        if not self.db.rows("SELECT id FROM categories WHERE id=? AND user_id=?",(cid,uid)): raise PermissionError("Category unavailable.")
    def save_transaction(self,t,category_id,kind,amount,date_value,description="",id=None):
        uid=self.auth.user(t); self.category(uid,category_id)
        if kind not in ("Income","Expense"): raise ValueError("Invalid transaction type.")
        values=(category_id,kind,money(amount),day(date_value),str(description).strip()[:250])
        if id is None:
            return self.db.write("INSERT INTO transactions(category_id,kind,amount,day,description,user_id) VALUES (?,?,?,?,?,?)",values+(uid,))[0]
        if not self.db.write("UPDATE transactions SET category_id=?,kind=?,amount=?,day=?,description=? WHERE user_id=? AND id=?",values+(uid,id))[1]: raise PermissionError("Transaction unavailable.")
        return id
    def transactions(self,t,start="1900-01-01",end="9999-12-31"):
        uid=self.auth.user(t); a,b=period(start,end)
        return self.db.rows("SELECT x.id,x.category_id,c.name AS category,x.kind,x.amount,x.day,x.description FROM transactions x JOIN categories c ON c.id=x.category_id AND c.user_id=x.user_id WHERE x.user_id=? AND x.day BETWEEN ? AND ? ORDER BY x.day DESC,x.id DESC",(uid,a,b))
    def delete_transaction(self,t,id):
        if not self.db.write("DELETE FROM transactions WHERE user_id=? AND id=?",(self.auth.user(t),id))[1]: raise PermissionError("Transaction unavailable.")
    def save_budget(self,t,category_id,start,end,amount,id=None):
        uid=self.auth.user(t)
        if category_id is not None: self.category(uid,category_id)
        a,b=period(start,end); amount=money(amount)
        try:
            if id is None: return self.db.write("INSERT INTO budgets(user_id,category_id,start,end,amount) VALUES (?,?,?,?,?)",(uid,category_id,a,b,amount))[0]
            if not self.db.write("UPDATE budgets SET category_id=?,start=?,end=?,amount=? WHERE user_id=? AND id=?",(category_id,a,b,amount,uid,id))[1]: raise PermissionError("Budget unavailable.")
            return id
        except sqlite3.IntegrityError: raise ValueError("A budget for this category and period already exists.")
    def delete_budget(self,t,id):
        if not self.db.write("DELETE FROM budgets WHERE user_id=? AND id=?",(self.auth.user(t),id))[1]: raise PermissionError("Budget unavailable.")
    def budgets(self,t):
        uid=self.auth.user(t)
        rows=self.db.rows("""SELECT b.*, COALESCE(c.name,'All categories') AS category, COALESCE((SELECT SUM(x.amount) FROM transactions x WHERE x.user_id=b.user_id AND (b.category_id IS NULL OR x.category_id=b.category_id) AND x.kind='Expense' AND x.day BETWEEN b.start AND b.end),0) AS spent FROM budgets b LEFT JOIN categories c ON c.id=b.category_id AND c.user_id=b.user_id WHERE b.user_id=? ORDER BY b.start DESC""",(uid,))
        for r in rows: r["percent"],r["status"]=utilization(r["spent"],r["amount"])
        return rows
    def analytics(self,t,start,end):
        rows=self.transactions(t,start,end); cats={}; months={}
        for r in rows:
            m=months.setdefault(r["day"][:7],{"Income":0,"Expense":0}); m[r["kind"]]+=r["amount"]
            if r["kind"]=="Expense": cats[r["category"]]=cats.get(r["category"],0)+r["amount"]
        return totals(rows),cats,dict(sorted(months.items()))
    def export(self,t,start,end):
        output=io.StringIO(); w=csv.writer(output)
        w.writerow(["Date","Category","Type","Amount (PKR)","Description"])
        def safe(s): return "'"+s if s.startswith(("=","+","-","@","\t","\r","\n")) else s
        for r in self.transactions(t,start,end): w.writerow([r["day"],safe(r["category"]),r["kind"],f'{r["amount"]/100:.2f}',safe(r["description"])])
        return output.getvalue()


def grouped_totals(rows, interval):
    """Aggregate the selected records by ISO week or calendar month."""
    buckets = {}
    for row in rows:
        day = date.fromisoformat(row["day"])
        year, week, _ = day.isocalendar()
        key = f"{year}-W{week:02}" if interval == "Week" else day.strftime("%Y-%m")
        bucket = buckets.setdefault(key, {"Income": 0, "Expense": 0})
        bucket[row["kind"]] += row["amount"]
    return [{"Period": key, "Income (PKR)": values["Income"]/100,
             "Expenses (PKR)": values["Expense"]/100,
             "Net (PKR)": (values["Income"]-values["Expense"])/100}
            for key, values in sorted(buckets.items())]
