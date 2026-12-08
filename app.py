import os, secrets, calendar, html
from datetime import date
import streamlit as st
from db import Database
from auth import Auth
from finance import Finance
from seed import seed
from ui import style, brand, heading, period_picker, metrics, donut, trend, budget_card, transaction_table, rupees

st.set_page_config(page_title="FinTrack | Smart Finance",page_icon="💳",layout="wide")
style()
from journal import journal_style, statement, spending_slip
journal_style()
@st.cache_resource
def setup():
    db=Database(os.environ.get("FINTRACK_DB","fintrack.db"))
    auth=Auth(db,os.environ.get("JWT_SECRET") or secrets.token_hex(32))
    service=Finance(db,auth); seed(db,auth,service)
    return auth,service
auth,svc=setup()

def submit(action,message="Changes saved."):
    try:
        action(); st.session_state.flash=message; st.rerun()
    except (ValueError,PermissionError) as e: st.error(str(e)) 

if "token" not in st.session_state:
    brand()
    st.write("")
    left,right=st.columns([1.15,1],gap="large")
    with left:
        st.markdown("""<div class="ft-auth"><span class="ft-tag">FINTRACK</span><h1>Your financial<br>overview.</h1><p>Understand your spending, track your income, and stay on top of your category budgets.</p><p>Accounts are stored locally. Reports cover the dates you choose.</p></div>""",unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.subheader("Welcome to FinTrack")
            st.caption("Sign in or create your personal workspace.")
            if "flash" in st.session_state: st.success(st.session_state.pop("flash"))
            login,register=st.tabs(["Sign in","Create account"])
            with login:
                with st.form("login"):
                    username=st.text_input("Username",placeholder="Enter your username")
                    password=st.text_input("Password",type="password",placeholder="Enter your password")
                    if st.form_submit_button("Sign in",type="primary",width="stretch"):
                        try:
                            st.session_state.token=auth.login(username,password)
                            st.session_state.username=username.strip().lower();st.rerun()
                        except ValueError as e: st.error(str(e))
            with register:
                with st.form("register"):
                    u=st.text_input("New username"); p=st.text_input("New password",type="password")
                    if st.form_submit_button("Create account",type="primary",width="stretch"):
                        submit(lambda:auth.register(u,p),"Account created! Sign in to continue.")
            st.caption("Fictional demo accounts")
            st.code("demo_alice / DemoOnly123!\ndemo_bilal / DemoOnly123!",language=None)
    st.caption("SZABIST University Larkana · Hackathon Fall 2026 · Local prototype")
    st.stop()

t=st.session_state.token
try: auth.user(t)
except PermissionError:
    st.session_state.clear();st.rerun()
with st.sidebar:
    brand()
    
    st.divider()
    
    page=st.radio("Navigation",["Overview","Transactions","Categories","Budgets","Reports"],label_visibility="collapsed")
    st.divider()
    st.write("**"+st.session_state.username+"**")
    st.caption("Fictional demo data • PKR" if st.session_state.username in ("demo_alice","demo_bilal") else "Private account • PKR")
    if st.button("Sign out",width="stretch"): st.session_state.clear();st.rerun()
    st.caption("FinTrack v2.0 · Local application")

if "flash" in st.session_state: st.success(st.session_state.pop("flash"))
today=date.today();first=today.replace(day=1);last=today.replace(day=calendar.monthrange(today.year,today.month)[1])
cats={r["id"]:r["name"] for r in svc.categories(t)}
def select_budget_category(key, selected=None):
    choices = {None: "All categories", **cats}
    return st.selectbox("Budget scope",list(choices),format_func=choices.get,index=list(choices).index(selected),key=key)

def select_cat(label,key,selected=None):
    ids=list(cats)
    return st.selectbox(label,ids,format_func=lambda x:cats[x],index=ids.index(selected) if selected in ids else 0,key=key)

if page=="Overview":
    a,b=period_picker("overview_dates")
    summary,category,months=svc.analytics(t,a,b)
    statement(summary,a,b,svc.transactions(t,a,b))
    left,right=st.columns([1.15,1],gap="large")
    with left:
        st.subheader("Spending by category")
        spending_slip(category)
    with right:
        st.subheader("Budget watch")
        budgets=[r for r in svc.budgets(t) if r["start"]<=str(b) and r["end"]>=str(a)]
        budgets.sort(key=lambda row:row["percent"],reverse=True)
        if not budgets: st.info("No budgets in this period.")
        for entry in budgets[:3]: budget_card(entry)
        active=[entry for entry in budgets if entry["category_id"] is not None and entry["start"]<=str(today)<=entry["end"] and a<=today<=b]
        if active:
            with st.expander("Record an expense against a budget"):
                with st.form("budget_entry",clear_on_submit=True):
                    by_id={entry["id"]:entry for entry in active}
                    selected=st.selectbox("Budget",list(by_id),format_func=lambda key:by_id[key]["category"]+" · "+by_id[key]["end"])
                    value=st.number_input("Expense (PKR)",min_value=0.01,value=500.0,step=100.0)
                    memo=st.text_input("Description",placeholder="e.g. Bus fare")
                    if st.form_submit_button("Record expense",type="primary"):
                        submit(lambda:svc.save_transaction(t,by_id[selected]["category_id"],"Expense",value,today,memo),"Expense recorded. Your ledger and budget are updated.")
    st.subheader("Recent entries")
    transaction_table(svc.transactions(t,a,b)[:5])
elif page=="Transactions":
    heading("Transactions","Add income and expenses, search your history and manage records.")
    with st.expander("Add a transaction",expanded=True):
        with st.form("add",clear_on_submit=True):
            c1,c2,c3=st.columns(3)
            with c1: kind=st.selectbox("Type",["Expense","Income"])
            with c2: cid=select_cat("Category","addcat")
            with c3: amount=st.number_input("Amount (PKR)",min_value=.01,value=100.0,step=100.0)
            c1,c2=st.columns([1,2])
            d=c1.date_input("Date",today);desc=c2.text_input("Description",placeholder="e.g. Grocery shopping")
            if st.form_submit_button("Add transaction",type="primary"):submit(lambda:svc.save_transaction(t,cid,kind,amount,d,desc),"Transaction added.")
    st.subheader("Transaction history")
    a,b=period_picker("transaction_dates")
    c1,c2=st.columns([1,2]);filter_type=c1.selectbox("Filter by type",["All","Expense","Income"]);search=c2.text_input("Search transactions",placeholder="Category or description")
    rows=[r for r in svc.transactions(t,a,b) if (filter_type=="All" or r["kind"]==filter_type) and search.lower() in (r["category"]+" "+r["description"]).lower()]
    st.caption(f"{len(rows)} matching transactions");transaction_table(rows)
    if rows:
        with st.expander("Edit or delete a transaction"):
            byid={r["id"]:r for r in rows};chosen=st.selectbox("Select transaction",list(byid),format_func=lambda i:f'#{i} · {byid[i]["day"]} · {byid[i]["category"]} · {rupees(byid[i]["amount"])}')
            r=byid[chosen]
            with st.form(f"edit{chosen}"):
                c1,c2,c3=st.columns(3)
                with c1: k=st.selectbox("Type",["Expense","Income"],index=["Expense","Income"].index(r["kind"]))
                with c2: c=select_cat("Category",f"editcat{chosen}",r["category_id"])
                with c3: m=st.number_input("Amount (PKR)",min_value=.01,value=r["amount"]/100)
                d=st.date_input("Date",date.fromisoformat(r["day"]));v=st.text_input("Description",r["description"])
                if st.form_submit_button("Save changes",type="primary"):submit(lambda:svc.save_transaction(t,c,k,m,d,v,chosen),"Transaction updated.")
            confirm=st.checkbox("Confirm deletion",key=f"deltrans{chosen}")
            if st.button("Delete transaction",disabled=not confirm):submit(lambda:svc.delete_transaction(t,chosen),"Transaction deleted.")
elif page=="Categories":
    heading("Categories","Organize your transactions using personal spending and income categories.")
    left,right=st.columns([1,1])
    with left:
        with st.container(border=True):
            st.subheader("Your categories")
            for name in cats.values():st.markdown("• "+html.escape(name))
    with right:
        with st.form("category",clear_on_submit=True):
            st.subheader("Create category");name=st.text_input("New category")
            if st.form_submit_button("Add category",type="primary"):submit(lambda:svc.add_category(t,name),"Category created.")
        if cats:
            with st.container(border=True):
                st.subheader("Manage category")
                cid=select_cat("Manage category","managecat")
                with st.form(f"rename{cid}"):
                    name=st.text_input("Category name",cats[cid])
                    if st.form_submit_button("Rename"):submit(lambda:svc.rename_category(t,cid,name),"Category renamed.")
                if len(cats)>1:
                    confirm=st.checkbox("Confirm deletion",key=f"delcat{cid}")
                    if st.button("Delete unused category",disabled=not confirm):submit(lambda:svc.delete_category(t,cid),"Category deleted.")
elif page=="Budgets":
    heading("Budgets","Set category limits and monitor how much of each budget you have used.")
    with st.expander("Create a budget",expanded=True):
        with st.form("budget"):
            c1,c2=st.columns(2)
            with c1:cid=select_budget_category("budgetcat")
            with c2:limit=st.number_input("Budget limit (PKR)",min_value=.01,value=5000.0,step=500.0)
            c1,c2=st.columns(2);start=c1.date_input("Period starts",first);end=c2.date_input("Period ends",last)
            if st.form_submit_button("Create budget",type="primary"):submit(lambda:svc.save_budget(t,cid,start,end,limit),"Budget created.")
    rows=svc.budgets(t)
    visible=st.selectbox("Show budgets",["Current / upcoming","All budgets"])
    shown=[r for r in rows if visible=="All budgets" or r["end"]>=str(today)]
    if not shown:st.info("No budgets found. Create your first category limit.")
    for i in range(0,len(shown),2):
        cols=st.columns(2)
        for c,r in zip(cols,shown[i:i+2]):
            with c:
                with st.container(border=True):budget_card(r)
    if rows:
        with st.expander("Edit or delete a budget"):
            byid={r["id"]:r for r in rows};chosen=st.selectbox("Select budget",list(byid),format_func=lambda i:f'{byid[i]["category"]} — {byid[i]["start"]}');r=byid[chosen]
            with st.form(f"editbudget{chosen}"):
                cid=select_budget_category(f"editbudgetcat{chosen}",r["category_id"])
                a=st.date_input("Start",date.fromisoformat(r["start"]));b=st.date_input("End",date.fromisoformat(r["end"]));m=st.number_input("Limit (PKR)",min_value=.01,value=r["amount"]/100)
                if st.form_submit_button("Update budget",type="primary"):submit(lambda:svc.save_budget(t,cid,a,b,m,chosen),"Budget updated.")
            confirm=st.checkbox("Confirm deletion",key=f"delbudget{chosen}")
            if st.button("Delete budget",disabled=not confirm):submit(lambda:svc.delete_budget(t,chosen),"Budget deleted.")
else:
    heading("Reports & analytics","Explore your finances over time and download the selected period.")
    a,b=period_picker("report_dates");summary,categories,months=svc.analytics(t,a,b)
    from report_charts import expense_panel, flow_panel
    report_rows=svc.transactions(t,a,b)
    st.markdown("""<style>.mix-row{display:grid;grid-template-columns:9px minmax(0,1fr) auto 46px;gap:10px;align-items:center;padding:5px 0;color:#dce7f5;font-size:14px}.mix-row i{height:8px;border-radius:4px}.mix-row small{text-align:right;color:#aabbd0}.mix-row b{font-variant-numeric:tabular-nums}.st-key-report_mix,.st-key-report_flow{background:linear-gradient(150deg,#19283d,#111c2e);border-radius:16px}.st-key-report_metrics [data-testid="stMetric"]{transition:border-color .15s,box-shadow .15s}.st-key-report_metrics [data-testid="stMetric"]:hover{border-color:#57cbbb;box-shadow:0 0 16px #59ead21a}</style>""",unsafe_allow_html=True)
    with st.container(key="report_metrics"): metrics(summary)
    c1,c2=st.columns(2)
    with c1:
        with st.container(border=True,key="report_mix"): expense_panel(categories)
    with c2:
        with st.container(border=True,key="report_flow"): flow_panel(report_rows,a,b)
    st.subheader("Period totals")
    interval=st.radio("Group entries by",["Week","Month"],horizontal=True)
    from finance import grouped_totals
    grouped=grouped_totals(report_rows,interval)
    if grouped: st.dataframe(grouped,hide_index=True,width="stretch")
    else: st.caption("No entries during this period.")
    st.subheader("Detailed report")
    st.download_button("Download CSV report",svc.export(t,a,b),"fintrack-report.csv","text/csv",type="primary")
    transaction_table(report_rows)
