"""Editorial components for the personal ledger."""
from html import escape
from pathlib import Path
import streamlit as st

def journal_style():
    css = Path(__file__).with_name("journal.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def amount(paisa):
    return f"{paisa / 100:,.2f}"

def statement(summary, start, end, rows):
    from datetime import date
    movement = {}
    for row in rows:
        day = date.fromisoformat(row["day"])
        movement[day] = movement.get(day, 0) + row["amount"] * (1 if row["kind"] == "Income" else -1)
    values = [(0, 0)]
    running = 0
    for day, change in sorted(movement.items()):
        running += change
        values.append(((day-start).days+1, running))
    span = (end-start).days+1
    values.append((span, running))
    low, high = min(v for _,v in values), max(v for _,v in values)
    points = " ".join(f"{2+396*x/span:.1f},{77-72*(v-low)/max(1,high-low):.1f}" for x,v in values)
    chart = f'<svg viewBox="0 0 400 82" preserveAspectRatio="none" aria-label="Cumulative net cash flow"><polygon points="2,82 {points} 398,82" fill="#3ee1cf" opacity=".12"/><polyline points="{points}" fill="none" stroke="#55e7d4" stroke-width="2.5" vector-effect="non-scaling-stroke"/></svg>'
    rate = 100*summary["savings"]/summary["income"] if summary["income"] else None
    cells = [("Income",amount(summary["income"])),("Expenses",amount(summary["expenses"])),("Savings",amount(summary["savings"])),("Savings rate",f"{rate:.1f}%" if rate is not None else "—")]
    tiles = "".join(f'<button type="button" class="metric-tile" aria-pressed="false"><span>{key}</span><b>{value}</b></button>' for key,value in cells)
    st.markdown(f'<section class="cockpit"><div><small>FINANCIAL OVERVIEW</small><h1>Net balance</h1><strong id="balance-counter" data-cents="{summary["balance"]}" aria-label="{amount(summary["balance"])} PKR">{amount(summary["balance"])}</strong> <em>PKR</em></div><div class="signal"><small>CUMULATIVE CASH FLOW</small>{chart}<footer>{start:%d %b %Y} — {end:%d %b %Y}</footer></div></section><section class="tiles">{tiles}</section><div class="metric-detail" aria-live="polite"></div>',unsafe_allow_html=True)
    script = Path(__file__).with_name("dashboard.js").read_text(encoding="utf-8")
    st.html("<script>" + script + "</script>", unsafe_allow_javascript=True)

def spending_slip(categories):
    total = sum(categories.values())
    colors = ["#44ded0","#8986ff","#f6af63","#64aaff","#d776bb"]
    items = []
    for index,(name,value) in enumerate(sorted(categories.items(),key=lambda item:-item[1])):
        pct = 100*value/total if total else 0
        color = colors[index % len(colors)]
        items.append(f'<div class="allocation"><header><b>{escape(name)}</b><span>{amount(value)} <small>PKR</small></span></header><div class="rail"><i style="width:{pct:.2f}%;background:{color}"></i></div><small>{pct:.1f}% of spending</small></div>')
    st.markdown('<section class="allocations">' + ("".join(items) or "No spending in this period.") + '</section>',unsafe_allow_html=True)
