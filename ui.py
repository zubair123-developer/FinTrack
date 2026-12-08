"""Presentation helpers, separate from financial and authentication services."""
import html
import calendar
from datetime import date, timedelta
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

TEAL="#087F73"
NAVY="#d4e4fa"
MUTED="#64748B"
PALETTE=["#087F73","#3982D0","#EBA445","#8B77C8","#53A5AC","#CF7183","#94A3B8"]

def style():
    st.markdown("""<style>
    .stApp {background:#F4F7FA;}
    [data-testid="stSidebar"] {background:#fff;border-right:1px solid #E2E8F0;}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {padding:7px 10px;border-radius:8px;}
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#E8F5F2;}
    .block-container {max-width:1400px;padding-top:2.6rem;padding-bottom:3rem;}
    [data-testid="stHeader"] {background:#F4F7FA;}
    [data-testid="stMetric"] {background:white;border:1px solid #E1E8EF;border-radius:15px;padding:18px;box-shadow:0 3px 12px #18324708;}
    [data-testid="stMetricLabel"] {color:#64748B;}
    [data-testid="stMetricValue"] {font-weight:700;font-size:clamp(1.25rem,2.4vw,2rem);letter-spacing:-.04em;}
    [data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] {border:1px solid #E1E8EF;border-radius:15px;background:#fff;}
    .ft-brand{display:flex;gap:10px;align-items:center;font-weight:800;font-size:25px;color:#163A59;letter-spacing:-1px;}
    .ft-logo{background:#087F73;color:white;border-radius:12px;padding:8px 12px;line-height:1;}
    .ft-kicker{font-size:11px;font-weight:800;letter-spacing:.12em;color:#087F73;text-transform:uppercase;margin-bottom:6px;}
    .ft-hero{background:linear-gradient(115deg,#103E48,#087F73);color:white;padding:30px;border-radius:20px;margin-bottom:15px;min-height:145px;}
    .ft-hero h2{color:white;margin:0 0 8px;padding:0;font-size:30px;font-weight:750;}
    .ft-hero p{color:#D8F1ED;margin:0;font-size:15px;}
    .ft-auth{min-height:340px;padding:36px;background:linear-gradient(135deg,#102F43,#087F73);border-radius:24px;color:white;}
    .ft-auth h1{font-size:47px;line-height:1.05;color:white;margin:16px 0;}
    .ft-auth p{color:#D8F1ED;font-size:17px;line-height:1.6;}
    .ft-tag{display:inline-block;border-radius:30px;background:#FFFFFF20;color:#fff;padding:8px 13px;font-size:12px;font-weight:600;}
    .ft-budget{padding:12px 0 16px;border-bottom:1px solid #EAF0F3;}
    .ft-budget-head{display:flex;justify-content:space-between;gap:8px;align-items:center;font-weight:650;}
    .ft-budget-track{height:9px;background:#E7EEF3;border-radius:20px;overflow:hidden;margin:9px 0;}
    .ft-budget-fill{height:100%;border-radius:20px;}
    .ft-small{font-size:12px;color:#64748B;}
    .ft-status{font-size:11px;font-weight:700;padding:4px 8px;border-radius:20px;}
    .ft-section{font-weight:750;font-size:18px;color:#163A59;margin-bottom:4px;}
    </style>""",unsafe_allow_html=True)

def brand():
    st.markdown('<div class="ft-brand"><span class="ft-logo">F</span> FinTrack</div>',unsafe_allow_html=True)

def heading(title,subtitle):
    st.markdown('<div class="ft-kicker">FINTRACK / WORKSPACE</div>',unsafe_allow_html=True)
    st.title(title)
    st.caption(subtitle)

def rupees(cents):
    return f"Rs. {cents/100:,.2f}"

def period_picker(key):
    today=date.today(); first=today.replace(day=1)
    last=today.replace(day=calendar.monthrange(today.year,today.month)[1])
    choice=st.selectbox("Date range",["This month","Last month","Last 3 months","Last 7 days","Custom"],key=key)
    if choice=="This month": return first,last
    if choice=="Last month":
        end=first-timedelta(days=1); return end.replace(day=1),end
    if choice=="Last 7 days": return today-timedelta(days=6),today
    if choice=="Last 3 months":
        start=first
        for _ in range(2): start=(start-timedelta(days=1)).replace(day=1)
        return start,last
    a,b=st.columns(2)
    start=a.date_input("From",first,key=key+"_start"); end=b.date_input("To",last,key=key+"_end")
    if start>end: st.error("Select a valid date range."); st.stop()
    return start,end

def metrics(summary):
    cols=st.columns(4)
    for c,(label,key) in zip(cols,[("Income","income"),("Expenses","expenses"),("Net balance","balance"),("Savings","savings")]):
        c.metric(label,rupees(summary[key]),border=False)

def chart_layout(fig):
    fig.update_layout(height=290,margin=dict(l=10,r=10,t=10,b=10),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(color=NAVY,size=12),legend=dict(orientation="h",y=-.15),hoverlabel=dict(bgcolor="#172338",font_color=NAVY))
    return fig

def donut(categories):
    if not categories: st.info("No expenses in this period.");return
    labels=list(categories); values=[categories[k]/100 for k in labels]
    fig=go.Figure(go.Pie(labels=labels,values=values,hole=.7,sort=False,marker=dict(colors=PALETTE),textinfo="none",hovertemplate="%{label}<br>Rs. %{value:,.2f}<br>%{percent}<extra></extra>"))
    fig.add_annotation(text=f"<b>Rs. {sum(values):,.0f}</b><br><span style='font-size:11px'>Total spent</span>",x=.5,y=.5,showarrow=False,font=dict(size=16))
    st.plotly_chart(chart_layout(fig),width="stretch",config={"displayModeBar":False})

def trend(months):
    if not months: st.info("No transactions in this period.");return
    fig=go.Figure()
    for k,c in [("Income",TEAL),("Expense","#EBA445")]:
        fig.add_bar(name=k,x=list(months),y=[m[k]/100 for m in months.values()],marker_color=c,hovertemplate="%{x}: Rs. %{y:,.2f}<extra>"+k+"</extra>")
    fig.update_layout(barmode="group",yaxis=dict(gridcolor="#34465b",tickprefix="Rs. "),xaxis=dict(type="category"),bargap=.35)
    st.plotly_chart(chart_layout(fig),width="stretch",config={"displayModeBar":False})

def budget_card(r):
    pct=r["percent"]; color="#DC2626" if pct>100 else "#B56D0B" if pct==100 else TEAL
    bg="#FEE2E2" if pct>100 else "#FFF3D6" if pct==100 else "#DDF5EC"
    name=html.escape(r["category"]); status=html.escape(r["status"])
    remaining=r["amount"]-r["spent"]
    detail=f"{rupees(abs(remaining))} "+("over limit" if remaining<0 else "remaining")
    st.markdown(f'<div class="ft-budget"><div class="ft-budget-head"><span>{name}</span><span class="ft-status" style="background:{bg};color:{color}">{status}</span></div><div class="ft-budget-track"><div class="ft-budget-fill" style="width:{min(pct,100):.2f}%;background:{color}"></div></div><div class="ft-small">{rupees(r["spent"])} / {rupees(r["amount"])} · {pct:.1f}% · {detail}</div><div class="ft-small">{r["start"]} → {r["end"]}</div></div>',unsafe_allow_html=True)

def transaction_table(rows):
    if not rows: st.info("No transactions found.");return
    df=pd.DataFrame([{"Date":r["day"],"Category":r["category"],"Type":r["kind"],"Amount (PKR)":r["amount"]/100,"Description":r["description"]} for r in rows])
    st.dataframe(df,hide_index=True,width="stretch",column_config={"Amount (PKR)":st.column_config.NumberColumn(format="Rs. %.2f")})
