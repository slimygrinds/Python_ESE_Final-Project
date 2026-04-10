#!/usr/bin/env python3
"""
Personal Finance Tracker — Web GUI
Run:  pip install flask
      python finance_tracker.py
Then open http://localhost:5000
"""

import os, threading, webbrowser
from datetime import datetime
from flask import Flask, request, jsonify, Response

DATA_FILE   = "transactions.txt"
BUDGET_FILE = "budgets.txt"

def load_transactions():
    txns = []
    if not os.path.exists(DATA_FILE):
        return txns
    with open(DATA_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = line.split("|")
            if len(p) == 5:
                txns.append({"id": p[4]+"_"+p[1]+"_"+p[2],
                              "type": p[0], "amount": float(p[1]),
                              "category": p[2], "description": p[3], "date": p[4]})
    return txns

def save_transactions(txns):
    with open(DATA_FILE, "w") as f:
        f.write("# Personal Finance Tracker — Transactions\n")
        f.write("# Format: type|amount|category|description|date\n")
        for t in txns:
            f.write(f"{t['type']}|{t['amount']:.2f}|{t['category']}|{t.get('description','').replace('|','-')}|{t['date']}\n")

def load_budgets():
    b = {}
    if not os.path.exists(BUDGET_FILE):
        return b
    with open(BUDGET_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            p = line.split("|")
            if len(p) == 2:
                b[p[0]] = float(p[1])
    return b

def save_budgets(b):
    with open(BUDGET_FILE, "w") as f:
        f.write("# Personal Finance Tracker — Budgets\n")
        f.write("# Format: category|monthly_limit\n")
        for cat, amt in b.items():
            f.write(f"{cat}|{amt:.2f}\n")

app = Flask(__name__)

@app.route("/api/transactions", methods=["GET"])
def get_txns():
    return jsonify(load_transactions())

@app.route("/api/transactions", methods=["POST"])
def add_txn():
    b = request.get_json()
    txns = load_transactions()
    new_id = str(int(datetime.now().timestamp() * 1000))
    txns.append({"id": new_id, "type": b["type"], "amount": float(b["amount"]),
                 "category": b["category"], "description": b.get("description",""),
                 "date": b.get("date") or datetime.now().strftime("%Y-%m-%d")})
    save_transactions(txns)
    return jsonify({"ok": True})

@app.route("/api/transactions/<txn_id>", methods=["DELETE"])
def del_txn(txn_id):
    txns = [t for t in load_transactions() if t.get("id") != txn_id]
    save_transactions(txns)
    return jsonify({"ok": True})

@app.route("/api/budgets", methods=["GET"])
def get_budgets():
    return jsonify(load_budgets())

@app.route("/api/budgets", methods=["POST"])
def set_budget():
    b = request.get_json()
    budgets = load_budgets()
    budgets[b["category"]] = float(b["amount"])
    save_budgets(budgets)
    return jsonify({"ok": True})

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Personal Finance Tracker</title>
<script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
<script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
<script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Sora:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet"/>
<style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{font-family:'Sora',sans-serif;background:#0d0f14;color:#eef0f6;min-height:100vh}
input,select,button,textarea{font-family:inherit}
input[type=number]::-webkit-inner-spin-button{-webkit-appearance:none}
input[type=date]::-webkit-calendar-picker-indicator{filter:invert(1) opacity(0.4);cursor:pointer}
::-webkit-scrollbar{width:4px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:#2a2f3d;border-radius:4px}
::selection{background:#6c63ff;color:#fff}
.inp{width:100%;padding:10px 13px;border-radius:8px;border:1px solid #2a2f3d;
  background:#0d0f14;color:#eef0f6;font-size:13px;outline:none;transition:border-color .2s}
.inp:focus{border-color:#6c63ff}
.inp::placeholder{color:#353b4d}
@keyframes fadeUp{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
.fade-up{animation:fadeUp .25s ease both}
.tab-btn{flex:1;padding:10px 4px 12px;border:none;cursor:pointer;font-size:11px;
  font-family:'Sora',sans-serif;font-weight:500;background:transparent;color:#4a5070;
  border-bottom:2px solid transparent;transition:color .2s,border-color .2s;white-space:nowrap;letter-spacing:0.02em}
.tab-btn.active{color:#a78bfa;border-bottom-color:#6c63ff}
.tab-btn:hover:not(.active){color:#7a80a0}
</style>
</head>
<body>
<div id="root"></div>
<script type="text/babel">
const {useState,useEffect,useMemo,useRef} = React;

const CAT_COLORS={Food:"#f97316",Rent:"#a855f7",Transport:"#38bdf8",Utilities:"#22d3ee",
  Health:"#f4645f",Entertainment:"#ec4899",Shopping:"#22d3a0",Education:"#6c63ff",
  "Other Expense":"#7a80a0",Salary:"#22d3a0",Freelance:"#34d399",Investment:"#38bdf8",
  Gift:"#c084fc","Other Income":"#94a3b8"};
const CAT_ICONS={Food:"🍜",Rent:"🏠",Transport:"🚗",Utilities:"⚡",Health:"❤️",
  Entertainment:"🎬",Shopping:"🛍️",Education:"📚","Other Expense":"📦",
  Salary:"💼",Freelance:"💻",Investment:"📈",Gift:"🎁","Other Income":"💰"};
const CATEGORIES={
  income:["Salary","Freelance","Investment","Gift","Other Income"],
  expense:["Food","Rent","Transport","Utilities","Health","Entertainment","Shopping","Education","Other Expense"]
};

const fmtRs=n=>"₹"+Number(n).toLocaleString("en-IN",{minimumFractionDigits:2,maximumFractionDigits:2});
const today=()=>new Date().toISOString().slice(0,10);
const curMonth=()=>today().slice(0,7);

async function api(path,method="GET",body){
  const opts={method,headers:{"Content-Type":"application/json"}};
  if(body) opts.body=JSON.stringify(body);
  return (await fetch("/api"+path,opts)).json();
}

function Toast({toast}){
  if(!toast) return null;
  return <div style={{position:"fixed",top:90,left:"50%",transform:"translateX(-50%)",
    background:toast.ok?"linear-gradient(135deg,#22d3a0,#16a37a)":"linear-gradient(135deg,#f4645f,#c0392b)",
    color:"#fff",padding:"9px 20px",borderRadius:999,fontSize:13,fontWeight:500,
    zIndex:999,boxShadow:"0 8px 32px rgba(0,0,0,0.5)",whiteSpace:"nowrap"}}>
    {toast.ok?"✓ ":"✕ "}{toast.msg}
  </div>;
}

function MiniBar({pct,color}){
  return <div style={{background:"#1c202b",borderRadius:999,height:5,overflow:"hidden",flex:1}}>
    <div style={{height:"100%",borderRadius:999,width:Math.min(pct,100)+"%",
      background:color,transition:"width .5s cubic-bezier(.4,0,.2,1)"}}/>
  </div>;
}

/* ── CHARTS VIEW ── */
function ChartsView({transactions}){
  const pieRef=useRef(null);
  const barRef=useRef(null);
  const lineRef=useRef(null);
  const pieChart=useRef(null);
  const barChart=useRef(null);
  const lineChart=useRef(null);

  const expByCat=useMemo(()=>{
    const m={};
    transactions.filter(t=>t.type==="expense").forEach(t=>{m[t.category]=(m[t.category]||0)+t.amount;});
    return Object.entries(m).sort((a,b)=>b[1]-a[1]);
  },[transactions]);

  // last 6 months income vs expense
  const monthly=useMemo(()=>{
    const now=new Date();
    const months=[];
    for(let i=5;i>=0;i--){
      const d=new Date(now.getFullYear(),now.getMonth()-i,1);
      months.push(d.toISOString().slice(0,7));
    }
    const inc={},exp={};
    transactions.forEach(t=>{
      const m=t.date.slice(0,7);
      if(!months.includes(m)) return;
      if(t.type==="income") inc[m]=(inc[m]||0)+t.amount;
      else exp[m]=(exp[m]||0)+t.amount;
    });
    return {months,inc,exp};
  },[transactions]);

  const chartDefaults={
    responsive:true,maintainAspectRatio:false,
    plugins:{legend:{labels:{color:"#7a80a0",font:{family:"Sora",size:11},boxWidth:10,padding:12}}},
  };

  useEffect(()=>{
    if(!pieRef.current||expByCat.length===0) return;
    if(pieChart.current) pieChart.current.destroy();
    pieChart.current=new Chart(pieRef.current,{
      type:"doughnut",
      data:{
        labels:expByCat.map(([c])=>c),
        datasets:[{data:expByCat.map(([,v])=>v),
          backgroundColor:expByCat.map(([c])=>(CAT_COLORS[c]||"#6c63ff")+"cc"),
          borderColor:expByCat.map(([c])=>CAT_COLORS[c]||"#6c63ff"),
          borderWidth:1.5,hoverOffset:6}]
      },
      options:{...chartDefaults,cutout:"65%",
        plugins:{...chartDefaults.plugins,
          tooltip:{callbacks:{label:ctx=>" "+ctx.label+": "+fmtRs(ctx.raw)},
            backgroundColor:"#1c202b",titleColor:"#eef0f6",bodyColor:"#7a80a0",
            borderColor:"#2a2f3d",borderWidth:1}}}
    });
    return ()=>{if(pieChart.current) pieChart.current.destroy();};
  },[expByCat]);

  useEffect(()=>{
    if(!barRef.current||expByCat.length===0) return;
    if(barChart.current) barChart.current.destroy();
    barChart.current=new Chart(barRef.current,{
      type:"bar",
      data:{
        labels:expByCat.map(([c])=>c),
        datasets:[{label:"Amount (₹)",
          data:expByCat.map(([,v])=>v),
          backgroundColor:expByCat.map(([c])=>(CAT_COLORS[c]||"#6c63ff")+"99"),
          borderColor:expByCat.map(([c])=>CAT_COLORS[c]||"#6c63ff"),
          borderWidth:1.5,borderRadius:6,borderSkipped:false}]
      },
      options:{...chartDefaults,
        scales:{
          x:{ticks:{color:"#4a5070",font:{family:"Sora",size:10}},grid:{color:"#1c202b"}},
          y:{ticks:{color:"#4a5070",font:{family:"JetBrains Mono",size:10},callback:v=>"₹"+Number(v).toLocaleString("en-IN")},
            grid:{color:"#1c202b"},border:{dash:[4,4]}}
        },
        plugins:{...chartDefaults.plugins,legend:{display:false},
          tooltip:{callbacks:{label:ctx=>" "+fmtRs(ctx.raw)},
            backgroundColor:"#1c202b",titleColor:"#eef0f6",bodyColor:"#7a80a0",
            borderColor:"#2a2f3d",borderWidth:1}}}
    });
    return ()=>{if(barChart.current) barChart.current.destroy();};
  },[expByCat]);

  useEffect(()=>{
    if(!lineRef.current) return;
    if(lineChart.current) lineChart.current.destroy();
    const {months,inc,exp}=monthly;
    const shortLabels=months.map(m=>{const[y,mo]=m.split("-");return new Date(y,mo-1).toLocaleString("default",{month:"short"})+" '"+y.slice(2);});
    lineChart.current=new Chart(lineRef.current,{
      type:"bar",
      data:{
        labels:shortLabels,
        datasets:[
          {label:"Income",data:months.map(m=>inc[m]||0),
            backgroundColor:"#22d3a044",borderColor:"#22d3a0",borderWidth:2,borderRadius:5,borderSkipped:false},
          {label:"Expenses",data:months.map(m=>exp[m]||0),
            backgroundColor:"#f4645f44",borderColor:"#f4645f",borderWidth:2,borderRadius:5,borderSkipped:false}
        ]
      },
      options:{...chartDefaults,
        scales:{
          x:{ticks:{color:"#4a5070",font:{family:"Sora",size:10}},grid:{color:"#1c202b"}},
          y:{ticks:{color:"#4a5070",font:{family:"JetBrains Mono",size:10},callback:v=>"₹"+Number(v).toLocaleString("en-IN")},
            grid:{color:"#1c202b"},border:{dash:[4,4]}}
        },
        plugins:{...chartDefaults.plugins,
          tooltip:{backgroundColor:"#1c202b",titleColor:"#eef0f6",bodyColor:"#7a80a0",
            borderColor:"#2a2f3d",borderWidth:1,callbacks:{label:ctx=>" "+ctx.dataset.label+": "+fmtRs(ctx.raw)}}}}
    });
    return ()=>{if(lineChart.current) lineChart.current.destroy();};
  },[monthly]);

  const isEmpty=transactions.length===0;
  const noExp=expByCat.length===0;

  const card={background:"#161920",border:"1px solid #2a2f3d",borderRadius:14,padding:"18px",marginBottom:14};

  return <div className="fade-up">
    {isEmpty&&<div style={{...card,textAlign:"center",padding:"3rem"}}>
      <div style={{fontSize:42,marginBottom:12}}>📊</div>
      <p style={{fontWeight:500,color:"#7a80a0"}}>No data yet</p>
      <p style={{fontSize:12,marginTop:6,color:"#4a5070"}}>Add some transactions to see your charts</p>
    </div>}

    {/* Income vs Expense — grouped bar */}
    {!isEmpty&&<div style={card}>
      <p style={{fontSize:12,fontWeight:600,marginBottom:4}}>Income vs Expenses</p>
      <p style={{fontSize:11,color:"#4a5070",marginBottom:14}}>Last 6 months</p>
      <div style={{height:200}}><canvas ref={lineRef}/></div>
    </div>}

    {/* Expense by category — bar */}
    {!noExp&&<div style={card}>
      <p style={{fontSize:12,fontWeight:600,marginBottom:4}}>Spending by Category</p>
      <p style={{fontSize:11,color:"#4a5070",marginBottom:14}}>All time totals</p>
      <div style={{height:200}}><canvas ref={barRef}/></div>
    </div>}

    {/* Pie / Doughnut */}
    {!noExp&&<div style={card}>
      <p style={{fontSize:12,fontWeight:600,marginBottom:4}}>Expense Breakdown</p>
      <p style={{fontSize:11,color:"#4a5070",marginBottom:14}}>Distribution across categories</p>
      <div style={{height:240,position:"relative"}}><canvas ref={pieRef}/></div>
      {/* centre label */}
      <div style={{display:"flex",flexWrap:"wrap",gap:8,marginTop:16}}>
        {expByCat.slice(0,6).map(([cat,amt])=>(
          <div key={cat} style={{display:"flex",alignItems:"center",gap:5,fontSize:11,color:"#7a80a0"}}>
            <span style={{width:8,height:8,borderRadius:"50%",background:CAT_COLORS[cat]||"#6c63ff",flexShrink:0,display:"inline-block"}}/>
            {cat}
          </div>
        ))}
      </div>
    </div>}
  </div>;
}

/* ── DASHBOARD ── */
function Dashboard({transactions}){
  const totalIncome=useMemo(()=>transactions.filter(t=>t.type==="income").reduce((s,t)=>s+t.amount,0),[transactions]);
  const totalExpense=useMemo(()=>transactions.filter(t=>t.type==="expense").reduce((s,t)=>s+t.amount,0),[transactions]);
  const balance=totalIncome-totalExpense;
  const savingsRate=totalIncome>0?((balance/totalIncome)*100).toFixed(1):"0.0";
  const expByCat=useMemo(()=>{const m={};transactions.filter(t=>t.type==="expense").forEach(t=>{m[t.category]=(m[t.category]||0)+t.amount;});return Object.entries(m).sort((a,b)=>b[1]-a[1]);},[transactions]);
  const recent=useMemo(()=>[...transactions].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,7),[transactions]);

  return <div className="fade-up">
    <div style={{background:"linear-gradient(145deg,#1c1f2e,#161920)",border:"1px solid #2a2f3d",
      borderRadius:16,padding:"22px",marginBottom:12,position:"relative",overflow:"hidden"}}>
      <div style={{position:"absolute",top:-50,right:-50,width:160,height:160,borderRadius:"50%",background:"#6c63ff0a"}}/>
      <div style={{position:"absolute",bottom:-40,left:-30,width:120,height:120,borderRadius:"50%",background:"#22d3a00a"}}/>
      <p style={{fontSize:10,color:"#4a5070",margin:"0 0 8px",letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Net Balance</p>
      <p style={{fontSize:38,fontWeight:600,color:balance>=0?"#22d3a0":"#f4645f",
        fontFamily:"'JetBrains Mono',monospace",letterSpacing:"-0.03em",margin:"0 0 6px"}}>
        {fmtRs(balance)}
      </p>
      <p style={{fontSize:12,color:"#4a5070"}}>
        {balance>=0?"↑ Surplus · ":"↓ Deficit · "}Savings rate: <span style={{color:"#a78bfa",fontWeight:500}}>{savingsRate}%</span>
      </p>
    </div>

    <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:10,marginBottom:12}}>
      {[["Income","#22d3a0",totalIncome],["Expenses","#f4645f",totalExpense]].map(([label,color,val])=>(
        <div key={label} style={{background:"#161920",border:"1px solid #2a2f3d",borderRadius:12,padding:"14px 16px",position:"relative",overflow:"hidden"}}>
          <div style={{position:"absolute",top:-16,right:-16,width:64,height:64,borderRadius:"50%",background:color+"14"}}/>
          <p style={{fontSize:10,color:"#4a5070",margin:"0 0 6px",letterSpacing:"0.08em",textTransform:"uppercase",fontWeight:500}}>{label}</p>
          <p style={{fontSize:17,fontWeight:600,color,fontFamily:"'JetBrains Mono',monospace",margin:0}}>{fmtRs(val)}</p>
        </div>
      ))}
    </div>

    {expByCat.length>0&&<div style={{background:"#161920",border:"1px solid #2a2f3d",borderRadius:14,padding:"16px",marginBottom:12}}>
      <p style={{fontSize:12,fontWeight:600,marginBottom:14,letterSpacing:"0.01em"}}>Expense Breakdown</p>
      {expByCat.map(([cat,amt],i)=>(
        <div key={cat} style={{marginBottom:11}} className="fade-up">
          <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:5}}>
            <span style={{fontSize:13,display:"flex",alignItems:"center",gap:7,color:"#d0d4e8"}}>
              <span style={{fontSize:15}}>{CAT_ICONS[cat]||"•"}</span>{cat}
            </span>
            <span style={{fontSize:12,fontFamily:"'JetBrains Mono',monospace",color:"#7a80a0"}}>{fmtRs(amt)}</span>
          </div>
          <div style={{display:"flex",alignItems:"center",gap:8}}>
            <MiniBar pct={totalExpense?(amt/totalExpense)*100:0} color={CAT_COLORS[cat]||"#6c63ff"}/>
            <span style={{fontSize:11,color:"#4a5070",minWidth:30,textAlign:"right"}}>{totalExpense?Math.round(amt/totalExpense*100):0}%</span>
          </div>
        </div>
      ))}
    </div>}

    {transactions.length===0&&<div style={{background:"#161920",border:"1px dashed #2a2f3d",borderRadius:14,
      padding:"3rem",textAlign:"center"}}>
      <div style={{fontSize:42,marginBottom:12}}>💸</div>
      <p style={{fontWeight:500,color:"#7a80a0"}}>No transactions yet</p>
      <p style={{fontSize:12,marginTop:6,color:"#4a5070"}}>Add your first income or expense to get started</p>
    </div>}

    {recent.length>0&&<>
      <p style={{fontSize:10,color:"#4a5070",margin:"4px 0 10px",letterSpacing:"0.08em",textTransform:"uppercase",fontWeight:500}}>Recent Activity</p>
      {recent.map((t,i)=>(
        <div key={t.id||i} className="fade-up" style={{background:"#161920",border:"1px solid #2a2f3d",
          borderRadius:12,padding:"12px 14px",marginBottom:8,display:"flex",alignItems:"center",
          animationDelay:i*0.04+"s",transition:"border-color .15s",cursor:"default"}}
          onMouseEnter={e=>e.currentTarget.style.borderColor="#353b4d"}
          onMouseLeave={e=>e.currentTarget.style.borderColor="#2a2f3d"}>
          <div style={{width:38,height:38,borderRadius:10,background:(CAT_COLORS[t.category]||"#6c63ff")+"22",
            display:"flex",alignItems:"center",justifyContent:"center",marginRight:12,flexShrink:0,fontSize:17}}>
            {CAT_ICONS[t.category]||"•"}
          </div>
          <div style={{flex:1,minWidth:0}}>
            <p style={{margin:0,fontSize:13,fontWeight:500}}>{t.category}</p>
            <p style={{margin:0,fontSize:11,color:"#4a5070",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{t.description||t.date}</p>
          </div>
          <div style={{textAlign:"right",flexShrink:0}}>
            <p style={{margin:0,fontSize:14,fontWeight:600,fontFamily:"'JetBrains Mono',monospace",
              color:t.type==="income"?"#22d3a0":"#f4645f"}}>{t.type==="income"?"+":"-"}{fmtRs(t.amount)}</p>
            <p style={{margin:0,fontSize:10,color:"#4a5070"}}>{t.date}</p>
          </div>
        </div>
      ))}
    </>}
  </div>;
}

/* ── ADD ── */
function AddView({onAdded,showToast}){
  const [addType,setAddType]=useState("expense");
  const [form,setForm]=useState({amount:"",category:CATEGORIES.expense[0],description:"",date:today()});
  useEffect(()=>setForm(f=>({...f,category:CATEGORIES[addType][0]})),[addType]);

  async function handleSubmit(e){
    e.preventDefault();
    const amt=parseFloat(form.amount);
    if(!amt||amt<=0){showToast("Enter a valid positive amount",false);return;}
    await api("/transactions","POST",{...form,amount:amt,type:addType});
    setForm({amount:"",category:CATEGORIES[addType][0],description:"",date:today()});
    showToast(`${addType==="income"?"Income":"Expense"} of ${fmtRs(amt)} saved`);
    onAdded();
  }

  return <div className="fade-up">
    <div style={{display:"flex",background:"#161920",borderRadius:12,padding:4,marginBottom:16,border:"1px solid #2a2f3d"}}>
      {["expense","income"].map(type=>(
        <button key={type} onClick={()=>setAddType(type)} style={{
          flex:1,padding:"10px",borderRadius:9,cursor:"pointer",fontSize:13,fontWeight:600,
          border:"none",transition:"all .2s",
          background:addType===type?(type==="expense"?"linear-gradient(135deg,#f4645f,#c0392b)":"linear-gradient(135deg,#22d3a0,#16a37a)"):"transparent",
          color:addType===type?"#fff":"#4a5070",
          boxShadow:addType===type?"0 4px 14px rgba(0,0,0,0.4)":"none"
        }}>{type==="expense"?"💸 Expense":"💰 Income"}</button>
      ))}
    </div>
    <div style={{background:"#161920",border:"1px solid #2a2f3d",borderRadius:16,padding:"20px",marginBottom:14}}>
      <div style={{marginBottom:20}}>
        <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:6,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Amount</label>
        <div style={{display:"flex",alignItems:"center",gap:8,background:"#0d0f14",borderRadius:10,padding:"12px 16px",border:"1px solid #2a2f3d"}}>
          <span style={{fontSize:22,color:"#353b4d",fontFamily:"'JetBrains Mono',monospace"}}>₹</span>
          <input type="number" min="0.01" step="0.01" placeholder="0.00" value={form.amount}
            onChange={e=>setForm(f=>({...f,amount:e.target.value}))}
            style={{flex:1,fontSize:30,fontWeight:600,border:"none",background:"transparent",
              color:"#eef0f6",outline:"none",fontFamily:"'JetBrains Mono',monospace",letterSpacing:"-0.02em"}}/>
        </div>
      </div>
      <div style={{marginBottom:18}}>
        <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:8,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Category</label>
        <div style={{display:"flex",flexWrap:"wrap",gap:7}}>
          {CATEGORIES[addType].map(cat=>{
            const active=form.category===cat;
            return <button type="button" key={cat} onClick={()=>setForm(f=>({...f,category:cat}))} style={{
              padding:"6px 12px",borderRadius:999,fontSize:12,cursor:"pointer",fontWeight:500,
              border:active?"none":"1px solid #2a2f3d",transition:"all .15s",
              background:active?(CAT_COLORS[cat]||"#6c63ff"):"#1c202b",
              color:active?"#fff":"#7a80a0",
              boxShadow:active?"0 4px 12px "+(CAT_COLORS[cat]||"#6c63ff")+"55":"none",
            }}>{CAT_ICONS[cat]} {cat}</button>;
          })}
        </div>
      </div>
      <div style={{marginBottom:14}}>
        <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:6,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Note</label>
        <input className="inp" type="text" placeholder="Optional description…" value={form.description}
          onChange={e=>setForm(f=>({...f,description:e.target.value}))}/>
      </div>
      <div>
        <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:6,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Date</label>
        <input className="inp" type="date" value={form.date}
          onChange={e=>setForm(f=>({...f,date:e.target.value}))}/>
      </div>
    </div>
    <button onClick={handleSubmit} style={{width:"100%",padding:"14px",borderRadius:12,border:"none",cursor:"pointer",
      fontSize:14,fontWeight:600,letterSpacing:"0.02em",
      background:addType==="expense"?"linear-gradient(135deg,#f4645f,#c0392b)":"linear-gradient(135deg,#22d3a0,#16a37a)",
      color:"#fff",boxShadow:"0 8px 24px rgba(0,0,0,0.35)",transition:"transform .1s"}}
      onMouseDown={e=>e.currentTarget.style.transform="scale(0.98)"}
      onMouseUp={e=>e.currentTarget.style.transform="scale(1)"}>
      Add {addType==="expense"?"Expense":"Income"}
    </button>
  </div>;
}

/* ── HISTORY ── */
function HistoryView({transactions,onDeleted,showToast}){
  const [filterType,setFilterType]=useState("all");
  const [filterMonth,setFilterMonth]=useState("");
  const [confirmId,setConfirmId]=useState(null);

  const filtered=useMemo(()=>{
    let list=[...transactions];
    if(filterType!=="all") list=list.filter(t=>t.type===filterType);
    if(filterMonth) list=list.filter(t=>t.date.startsWith(filterMonth));
    return list.sort((a,b)=>b.date.localeCompare(a.date));
  },[transactions,filterType,filterMonth]);

  async function handleDelete(id){
    await api("/transactions/"+id,"DELETE");
    setConfirmId(null);showToast("Transaction deleted");onDeleted();
  }

  return <div className="fade-up">
    <div style={{display:"flex",gap:6,marginBottom:14,flexWrap:"wrap",alignItems:"center"}}>
      {["all","income","expense"].map(f=>(
        <button key={f} onClick={()=>setFilterType(f)} style={{
          padding:"6px 14px",borderRadius:999,fontSize:12,cursor:"pointer",border:"none",fontWeight:500,transition:"all .15s",
          background:filterType===f?"#6c63ff":"#1c202b",color:filterType===f?"#fff":"#7a80a0",
          boxShadow:filterType===f?"0 4px 12px #6c63ff44":"none"
        }}>{f==="all"?"All":f==="income"?"💰 Income":"💸 Expense"}</button>
      ))}
      <input type="month" value={filterMonth} onChange={e=>setFilterMonth(e.target.value)}
        style={{flex:1,minWidth:120,padding:"6px 10px",borderRadius:8,
          border:"1px solid #2a2f3d",background:"#1c202b",color:"#7a80a0",fontSize:12,outline:"none"}}/>
    </div>
    {filtered.length===0&&<div style={{background:"#161920",border:"1px dashed #2a2f3d",borderRadius:14,
      padding:"2.5rem",textAlign:"center",color:"#4a5070",fontSize:13}}>No transactions match.</div>}
    {filtered.map((t,i)=>(
      <div key={t.id||i} className="fade-up" style={{background:"#161920",border:"1px solid #2a2f3d",
        borderRadius:12,padding:"12px 14px",marginBottom:8,display:"flex",alignItems:"center",
        animationDelay:i*0.03+"s",transition:"border-color .15s"}}
        onMouseEnter={e=>e.currentTarget.style.borderColor="#353b4d"}
        onMouseLeave={e=>e.currentTarget.style.borderColor="#2a2f3d"}>
        <div style={{width:36,height:36,borderRadius:9,background:(CAT_COLORS[t.category]||"#6c63ff")+"22",
          display:"flex",alignItems:"center",justifyContent:"center",marginRight:11,flexShrink:0,fontSize:16}}>
          {CAT_ICONS[t.category]||"•"}
        </div>
        <div style={{flex:1,minWidth:0}}>
          <div style={{display:"flex",alignItems:"center",gap:6,flexWrap:"wrap"}}>
            <span style={{fontSize:13,fontWeight:500}}>{t.category}</span>
            <span style={{fontSize:10,color:"#353b4d",background:"#1c202b",border:"1px solid #2a2f3d",
              borderRadius:4,padding:"1px 5px"}}>{t.date}</span>
          </div>
          {t.description&&<p style={{margin:"2px 0 0",fontSize:11,color:"#4a5070",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{t.description}</p>}
        </div>
        <span style={{fontSize:13,fontWeight:600,fontFamily:"'JetBrains Mono',monospace",
          color:t.type==="income"?"#22d3a0":"#f4645f",marginRight:10,flexShrink:0}}>
          {t.type==="income"?"+":"-"}{fmtRs(t.amount)}
        </span>
        {confirmId===t.id
          ?<div style={{display:"flex",gap:5}}>
            <button onClick={()=>handleDelete(t.id)} style={{padding:"4px 9px",fontSize:11,background:"linear-gradient(135deg,#f4645f,#c0392b)",color:"#fff",border:"none",borderRadius:6,cursor:"pointer",fontWeight:500}}>Yes</button>
            <button onClick={()=>setConfirmId(null)} style={{padding:"4px 9px",fontSize:11,background:"#1c202b",color:"#7a80a0",border:"1px solid #2a2f3d",borderRadius:6,cursor:"pointer"}}>No</button>
          </div>
          :<button onClick={()=>setConfirmId(t.id)} style={{fontSize:18,background:"none",border:"none",cursor:"pointer",
            color:"#2a2f3d",lineHeight:1,padding:"0 3px",transition:"color .15s"}}
            onMouseEnter={e=>e.currentTarget.style.color="#f4645f"}
            onMouseLeave={e=>e.currentTarget.style.color="#2a2f3d"}>×</button>
        }
      </div>
    ))}
    <p style={{fontSize:11,color:"#4a5070",textAlign:"center",marginTop:4}}>{filtered.length} transaction{filtered.length!==1?"s":""}</p>
  </div>;
}

/* ── BUDGET ── */
function BudgetView({transactions,budgets,onSaved,showToast}){
  const [form,setForm]=useState({category:CATEGORIES.expense[0],amount:""});
  const monthlySpent=useMemo(()=>{
    const m={};
    transactions.filter(t=>t.type==="expense"&&t.date.startsWith(curMonth())).forEach(t=>{m[t.category]=(m[t.category]||0)+t.amount;});
    return m;
  },[transactions]);

  async function handleSave(e){
    e.preventDefault();
    const amt=parseFloat(form.amount);
    if(!amt||amt<=0){showToast("Enter a valid budget amount",false);return;}
    await api("/budgets","POST",{category:form.category,amount:amt});
    setForm(f=>({...f,amount:""}));
    showToast("Budget saved for "+form.category);
    onSaved();
  }

  return <div className="fade-up">
    <div style={{background:"#161920",border:"1px solid #2a2f3d",borderRadius:16,padding:"18px",marginBottom:16}}>
      <p style={{fontSize:13,fontWeight:600,marginBottom:14}}>Set Monthly Budget</p>
      <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:6,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Category</label>
      <select value={form.category} onChange={e=>setForm(f=>({...f,category:e.target.value}))} className="inp" style={{marginBottom:12}}>
        {CATEGORIES.expense.map(c=><option key={c} value={c}>{CAT_ICONS[c]} {c}</option>)}
      </select>
      <label style={{fontSize:10,color:"#4a5070",display:"block",marginBottom:6,letterSpacing:"0.1em",textTransform:"uppercase",fontWeight:500}}>Monthly limit (₹)</label>
      <input type="number" min="1" step="1" placeholder="e.g. 5000" value={form.amount}
        onChange={e=>setForm(f=>({...f,amount:e.target.value}))} className="inp" style={{marginBottom:14}}/>
      <button onClick={handleSave} style={{width:"100%",padding:"12px",borderRadius:10,border:"none",cursor:"pointer",
        fontSize:13,fontWeight:600,background:"linear-gradient(135deg,#6c63ff,#a78bfa)",color:"#fff",
        boxShadow:"0 4px 16px #6c63ff44",transition:"transform .1s"}}
        onMouseDown={e=>e.currentTarget.style.transform="scale(0.98)"}
        onMouseUp={e=>e.currentTarget.style.transform="scale(1)"}>Save Budget</button>
    </div>
    <p style={{fontSize:10,color:"#4a5070",margin:"0 0 10px",letterSpacing:"0.08em",textTransform:"uppercase",fontWeight:500}}>Status — {curMonth()}</p>
    {Object.keys(budgets).length===0&&<div style={{background:"#161920",border:"1px dashed #2a2f3d",borderRadius:14,
      padding:"2.5rem",textAlign:"center",color:"#4a5070",fontSize:13}}>No budgets set yet.</div>}
    {Object.entries(budgets).sort().map(([cat,budget],i)=>{
      const spent=monthlySpent[cat]||0;
      const pct=budget?(spent/budget)*100:0;
      const over=spent>budget, near=!over&&pct>80;
      const sc=over?"#f4645f":near?"#fbbf24":"#22d3a0";
      return <div key={cat} className="fade-up" style={{background:"#161920",borderRadius:14,
        border:"1px solid "+(over?"#f4645f33":near?"#fbbf2433":"#2a2f3d"),
        padding:"14px 16px",marginBottom:10,animationDelay:i*0.05+"s"}}>
        <div style={{display:"flex",justifyContent:"space-between",alignItems:"center",marginBottom:10}}>
          <span style={{fontSize:13,fontWeight:500,display:"flex",alignItems:"center",gap:7}}>
            <span style={{fontSize:16}}>{CAT_ICONS[cat]||"•"}</span>{cat}
          </span>
          <span style={{fontSize:11,padding:"3px 9px",borderRadius:999,fontWeight:600,
            background:sc+"1a",color:sc,border:"1px solid "+sc+"33"}}>
            {over?"Over budget":near?"Near limit":"On track"}
          </span>
        </div>
        <div style={{display:"flex",alignItems:"center",gap:8,marginBottom:10}}>
          <MiniBar pct={pct} color={sc}/>
          <span style={{fontSize:11,color:"#4a5070",minWidth:32,textAlign:"right",fontFamily:"'JetBrains Mono',monospace"}}>{Math.round(pct)}%</span>
        </div>
        <div style={{display:"flex",justifyContent:"space-between",fontSize:12}}>
          <span style={{color:"#4a5070"}}>Spent: <span style={{color:"#eef0f6",fontFamily:"'JetBrains Mono',monospace"}}>{fmtRs(spent)}</span></span>
          <span style={{color:"#4a5070"}}>Limit: <span style={{color:"#eef0f6",fontFamily:"'JetBrains Mono',monospace"}}>{fmtRs(budget)}</span></span>
          <span style={{color:sc,fontFamily:"'JetBrains Mono',monospace",fontWeight:500}}>{over?"-":"+"}{fmtRs(Math.abs(budget-spent))}</span>
        </div>
      </div>;
    })}
  </div>;
}

/* ── APP ROOT ── */
function App(){
  const [view,setView]=useState("dashboard");
  const [transactions,setTransactions]=useState([]);
  const [budgets,setBudgets]=useState({});
  const [toast,setToast]=useState(null);

  async function refresh(){
    const [t,b]=await Promise.all([api("/transactions"),api("/budgets")]);
    setTransactions(t);setBudgets(b);
  }
  useEffect(()=>{refresh();},[]);

  function showToast(msg,ok=true){
    setToast({msg,ok});
    setTimeout(()=>setToast(null),2500);
  }

  const navItems=[
    {id:"dashboard",label:"Dashboard",icon:"◈"},
    {id:"add",label:"Add",icon:"+"},
    {id:"history",label:"History",icon:"≡"},
    {id:"charts",label:"Charts",icon:"◑"},
    {id:"budget",label:"Budget",icon:"◎"},
  ];

  return <div style={{maxWidth:600,margin:"0 auto",minHeight:"100vh",background:"#0d0f14"}}>
    <Toast toast={toast}/>

    {/* Sticky header */}
    <div style={{background:"#0d0f14",borderBottom:"1px solid #2a2f3d",position:"sticky",top:0,zIndex:50}}>
      <div style={{padding:"18px 18px 12px"}}>
        <p style={{fontSize:11,color:"#4a5070",margin:"0 0 2px",letterSpacing:"0.12em",textTransform:"uppercase",fontWeight:500}}>Personal Finance</p>
        <h1 style={{margin:0,fontSize:28,fontWeight:700,letterSpacing:"-0.03em",lineHeight:1.1,
          background:"linear-gradient(135deg,#eef0f6 20%,#a78bfa 100%)",
          WebkitBackgroundClip:"text",WebkitTextFillColor:"transparent"}}>
          Personal Finance Tracker
        </h1>
      </div>

      {/* Tab nav — scrollable on small screens */}
      <div style={{display:"flex",padding:"0 4px",overflowX:"auto"}}>
        {navItems.map(n=>(
          <button key={n.id} onClick={()=>setView(n.id)}
            className={"tab-btn"+(view===n.id?" active":"")}>
            <span style={{display:"block",fontSize:14,marginBottom:3}}>{n.icon}</span>
            {n.label}
          </button>
        ))}
      </div>
    </div>

    {/* Content */}
    <div style={{padding:"16px 16px 48px"}}>
      {view==="dashboard"&&<Dashboard transactions={transactions}/>}
      {view==="add"&&<AddView onAdded={()=>{refresh();setView("dashboard");}} showToast={showToast}/>}
      {view==="history"&&<HistoryView transactions={transactions} onDeleted={refresh} showToast={showToast}/>}
      {view==="charts"&&<ChartsView transactions={transactions}/>}
      {view==="budget"&&<BudgetView transactions={transactions} budgets={budgets} onSaved={refresh} showToast={showToast}/>}
    </div>
  </div>;
}

ReactDOM.createRoot(document.getElementById("root")).render(<App/>);
</script>
</body>
</html>"""

@app.route("/")
def index():
    return Response(HTML, mimetype="text/html")

if __name__ == "__main__":
    print("\n  💸 Personal Finance Tracker — Web GUI")
    print(f"  Data : {os.path.abspath(DATA_FILE)}")
    print(f"  Open : http://localhost:5000\n")
    threading.Timer(1.2, lambda: webbrowser.open("http://localhost:5000")).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
