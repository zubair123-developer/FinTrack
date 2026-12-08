import unittest, tempfile, os, time, jwt
from db import Database
from auth import Auth,hash_password,verify_password
from finance import Finance,money,totals,utilization,period

class TestRules(unittest.TestCase):
    def test_amounts(self):
        self.assertEqual(money("12.34"),1234)
        for x in [0,-1,"nan","inf","abc","0.001"]:
            with self.assertRaises(ValueError): money(x)
    def test_totals(self):
        self.assertEqual(totals([])["balance"],0)
        self.assertEqual(totals([{"kind":"Income","amount":100},{"kind":"Expense","amount":120}]),{"income":100,"expenses":120,"balance":-20,"savings":0})
    def test_budget_boundaries(self):
        for spent,status in [(99,"Healthy"),(100,"Reached"),(101,"Exceeded")]: self.assertEqual(utilization(spent,100)[1],status)
        self.assertEqual(utilization(10,0),(0,"Invalid limit"))
    def test_date(self):
        with self.assertRaises(ValueError): period("2026-12-01","2026-11-01")
    def test_hash(self):
        p=hash_password("password123")
        self.assertNotEqual(p,"password123"); self.assertTrue(verify_password("password123",p)); self.assertFalse(verify_password("wrong",p))

class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Database(os.path.join(self.tmp.name,"test.db"))
        self.secret=os.environ.get("JWT_SECRET","test-only-secret-at-least-32-bytes")
        self.auth=Auth(self.db,self.secret); self.s=Finance(self.db,self.auth)
        for name in ["alice","bilal"]: self.auth.register(name,"Password123")
        self.a=self.auth.login("alice","Password123"); self.b=self.auth.login("bilal","Password123")
        self.ac=self.s.categories(self.a)[0]["id"]; self.bc=self.s.categories(self.b)[0]["id"]
    def tearDown(self): self.tmp.cleanup()
    def test_auth(self):
        self.assertEqual(self.auth.user(self.a),1)
        now=int(time.time())
        for token in [None,"bad",jwt.encode({"sub":"1","iat":now-200,"exp":now-1},self.secret,algorithm="HS256"),jwt.encode({"sub":"1","iat":now,"exp":now+100},"wrong-secret-at-least-32-bytes-123",algorithm="HS256")]:
            with self.assertRaises(PermissionError): self.s.transactions(token)
        with self.assertRaises(ValueError): self.auth.register("alice","Password123")
    def test_workflow(self):
        i=self.s.save_transaction(self.a,self.ac,"Expense",150,"2026-12-01","test")
        b=self.s.save_budget(self.a,self.ac,"2026-12-01","2026-12-31",100)
        self.assertEqual(self.s.budgets(self.a)[0]["status"],"Exceeded")
        self.assertEqual(self.s.analytics(self.a,"2026-12-01","2026-12-31")[0]["expenses"],15000)
        self.assertEqual(len(Database(self.db.path).rows("SELECT * FROM transactions")),1)
        self.s.save_transaction(self.a,self.ac,"Expense",50,"2026-12-01","edited",i)
        self.assertEqual(self.s.budgets(self.a)[0]["status"],"Healthy")
        self.s.delete_transaction(self.a,i); self.s.delete_budget(self.a,b)
        self.assertEqual(self.s.transactions(self.a),[])
    def test_isolation(self):
        i=self.s.save_transaction(self.b,self.bc,"Expense",200,"2026-12-01","PRIVATE")
        b=self.s.save_budget(self.b,self.bc,"2026-12-01","2026-12-31",100)
        self.assertEqual(self.s.transactions(self.a),[]); self.assertEqual(self.s.budgets(self.a),[])
        self.assertNotIn("PRIVATE",self.s.export(self.a,"2026-12-01","2026-12-31"))
        for action in [lambda:self.s.delete_transaction(self.a,i),lambda:self.s.save_transaction(self.a,self.ac,"Expense",1,"2026-12-01",id=i),lambda:self.s.save_transaction(self.a,self.bc,"Expense",1,"2026-12-01"),lambda:self.s.delete_budget(self.a,b),lambda:self.s.save_budget(self.a,self.ac,"2026-12-01","2026-12-31",1,b)]:
            with self.assertRaises(PermissionError): action()
    def test_overall_budget(self):
        self.s.save_budget(self.a,None,"2026-12-01","2026-12-31",100)
        for category in self.s.categories(self.a)[:2]:
            self.s.save_transaction(self.a,category["id"],"Expense",55,"2026-12-01")
        self.s.save_transaction(self.b,self.bc,"Expense",99,"2026-12-01")
        row=self.s.budgets(self.a)[0]
        self.assertEqual((row["spent"],row["status"]),(11000,"Exceeded"))
        self.assertEqual(self.s.budgets(self.b),[])
        with self.assertRaises(ValueError): self.s.save_budget(self.a,None,"2026-12-01","2026-12-31",200)

    def test_claims_and_export(self):
        claims=jwt.decode(self.a,self.secret,algorithms=["HS256"])
        self.assertEqual(claims["exp"]-claims["iat"],3600)
        self.assertEqual(claims["sub"],str(self.auth.user(self.a)))
        for key in ("iat","exp","sub"):
            partial={k:v for k,v in claims.items() if k!=key}
            with self.assertRaises(PermissionError):
                self.s.transactions(jwt.encode(partial,self.secret,algorithm="HS256"))
        self.s.save_transaction(self.a,self.ac,"Income","0.01","2026-12-01","ONE_PAISA")
        self.s.save_transaction(self.a,self.ac,"Expense",2,"2026-12-02","OUTSIDE_PERIOD")
        report=self.s.export(self.a,"2026-12-01","2026-12-01")
        self.assertIn("ONE_PAISA",report)
        self.assertNotIn("OUTSIDE_PERIOD",report)
        self.assertIn("0.01",report)

    def test_analytics(self):
        self.s.save_transaction(self.a,self.ac,"Expense",10,"2026-11-30")
        self.s.save_transaction(self.a,self.ac,"Expense",20,"2026-12-01")
        summary,cats,months=self.s.analytics(self.a,"2026-12-01","2026-12-31")
        self.assertEqual(summary["expenses"],2000); self.assertEqual(sum(cats.values()),2000); self.assertEqual(months["2026-12"]["Expense"],2000)

if __name__=="__main__": unittest.main()
