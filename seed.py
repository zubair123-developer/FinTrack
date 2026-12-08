from datetime import date, timedelta
from auth import Auth
from finance import Finance
from db import Database
import os
def seed(db,auth,service):
    if db.rows("SELECT id FROM users"): return
    for username,scale in [("demo_alice",1),("demo_bilal",2)]:
        auth.register(username,"DemoOnly123!")
        t=auth.login(username,"DemoOnly123!")
        cats={r["name"]:r["id"] for r in service.categories(t)}
        for offset in range(3):
            first=date.today().replace(day=1)
            for _ in range(offset): first=(first-timedelta(days=1)).replace(day=1)
            last=(first.replace(day=28)+timedelta(days=4)).replace(day=1)-timedelta(days=1)
            for name,amount,kind,d in [("Salary",65000*scale,"Income",1),("Housing",18000*scale,"Expense",2),("Food",10500*scale,"Expense",5),("Transport",4500*scale,"Expense",7),("Shopping",2500*scale,"Expense",8)]:
                service.save_transaction(t,cats[name],kind,amount - (offset * 500 * scale if name in ("Food","Shopping") else 0),first.replace(day=d),{"Salary":"Monthly salary","Food":"Grocery shop","Shopping":"Stationery and supplies","Transport":"Monthly travel pass","Housing":"Apartment rent"}[name])
            service.save_budget(t,cats["Food"],first,last,10000*scale)
            service.save_budget(t,cats["Transport"],first,last,6000*scale)
if __name__=="__main__":
    db=Database(); auth=Auth(db,os.environ.get("JWT_SECRET") or os.urandom(32).hex()); seed(db,auth,Finance(db,auth))
