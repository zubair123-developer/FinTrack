"""Interactive reports for the selected user's date range."""
from collections import defaultdict
from datetime import date
import html
import plotly.graph_objects as go
import streamlit as st

MINT, APRICOT = "#59ead2", "#ffba81"
COLORS = [MINT, "#a598ff", APRICOT, "#72b7ff", "#e888cc", "#a7da83"]

def chart(fig, key, height):
    fig.update_layout(
        template="plotly_dark", height=height, margin=dict(l=5,r=15,t=12,b=15),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif",color="#c9d7e8",size=12),
        hoverlabel=dict(bgcolor="#22324a",font_color="#f4f8ff"),
        legend=dict(orientation="h",y=1.12,x=0))
    st.plotly_chart(fig,key=key,width="stretch",theme=None,config={"displayModeBar":False})

def expense_panel(categories):
    st.subheader("Spending mix")
    if not categories:
        st.info("No expenses in this period.")
        return
    ranked=sorted(categories.items(),key=lambda pair:-pair[1])
    total=sum(categories.values())
    top,value=ranked[0]
    st.caption(f"{top} accounts for {value/total:.1%} of spending.")
    labels=[html.escape(name) for name,_ in ranked]
    amounts=[cents/100 for _,cents in ranked]
    colors=[COLORS[i%len(COLORS)] for i in range(len(labels))]
    figure=go.Figure(go.Pie(labels=labels,values=amounts,hole=.76,sort=False,
        direction="clockwise",rotation=270,showlegend=False,textinfo="none",
        marker=dict(colors=colors,line=dict(color="#131f32",width=3)),
        hovertemplate="<b>%{label}</b><br>PKR %{value:,.2f} · %{percent}<extra></extra>"))
    figure.add_annotation(x=.5,y=.5,xanchor="center",yanchor="middle",showarrow=False,
        text=f"<span style='font-size:11px;color:#a8b8ce'>TOTAL PKR</span><br><b>{total/100:,.2f}</b>",font=dict(size=20))
    chart(figure,"report-mix",205)
    rows="".join(f'<div class="mix-row"><i style="background:{color}"></i><span>{name}</span><b>{val:,.2f}</b><small>{val/(total/100):.1%}</small></div>' for name,val,color in zip(labels,amounts,colors))
    st.markdown(rows,unsafe_allow_html=True)

def flow_panel(rows,start,end):
    st.subheader("Cash flow")
    if not rows:
        st.info("No transactions in this period.")
        return
    mode=st.segmented_control("Chart view",["Running net","Daily activity"],default="Running net",selection_mode="single")
    daily=defaultdict(lambda:{"Income":0,"Expense":0})
    for row in rows:
        daily[date.fromisoformat(row["day"])][row["kind"]]+=row["amount"]
    dates=sorted(daily)
    figure=go.Figure()
    if mode=="Daily activity":
        for kind,color in [("Income",MINT),("Expense",APRICOT)]:
            figure.add_bar(name=kind,x=dates,y=[daily[d][kind]/100 for d in dates],marker_color=color,
                hovertemplate="%{x|%d %b %Y}<br>PKR %{y:,.2f}<extra>"+kind+"</extra>")
        figure.update_layout(barmode="group",bargap=.35)
        st.caption("Income and expenses on each transaction date.")
    else:
        dates=sorted(set(dates)|{start,end})
        running=0
        net=[]
        for d in dates:
            running+=daily[d]["Income"]-daily[d]["Expense"]
            net.append(running/100)
        figure.add_scatter(x=dates,y=net,mode="lines+markers",line=dict(shape="hv",color=MINT,width=3),
            marker=dict(size=6),fill="tozeroy",fillcolor="rgba(89,234,210,.10)",
            hovertemplate="%{x|%d %b %Y}<br>Running net · PKR %{y:,.2f}<extra></extra>")
        st.caption("Accumulated income less expenses within this period.")
    figure.update_xaxes(type="date",tickformat="%d %b",nticks=5,showgrid=False)
    figure.update_yaxes(title_text="PKR",gridcolor="#26364b",zerolinecolor="#41546b",rangemode="tozero")
    chart(figure,"report-flow",290)
