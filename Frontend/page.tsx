"use client";

import { useState } from "react";
import {
  Activity, ArrowUpRight, Bell, Brain, Check, ChevronDown, CircleHelp,
  Command, Home, Layers, ListChecks, MessageSquare, Plus, Plug, Search,
  Settings, Sparkles, Target, TrendingUp, UserRound, WandSparkles
} from "lucide-react";

const nav = [
  { label: "Overview", icon: Home },
  { label: "AI Workspace", icon: MessageSquare },
  { label: "Tasks & Follow-ups", icon: ListChecks },
  { label: "Context", icon: Brain },
  { label: "Integrations", icon: Plug },
];
const activity = [
  { icon: MessageSquare, title: "Workspace ready", detail: "Your AI workspace is ready to explore.", time: "Just now" },
  { icon: ListChecks, title: "Follow-up center", detail: "Keep track of next steps in one place.", time: "Today" },
  { icon: Brain, title: "Context space", detail: "Awaaz context features are coming next.", time: "Today" },
];

export default function Dashboard() {
  const [active, setActive] = useState("Overview");
  const [workspace, setWorkspace] = useState("Personal");
  const [prompt, setPrompt] = useState("");
  const [notice, setNotice] = useState("");
  const [tasks, setTasks] = useState(["Explore your Awaaz workspace", "Add your first important follow-up"]);

  function submitPrompt() {
    if (!prompt.trim()) return;
    setNotice("AI chat connection is the next integration step. Your prompt is ready to connect.");
    setPrompt("");
  }

  function addTask() {
    const task = window.prompt("What should you follow up on?");
    if (task?.trim()) setTasks((old) => [task.trim(), ...old]);
  }

  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Sparkles size={19}/></div><div><b>awaaz</b><span>INTELLIGENCE WORKSPACE</span></div></div>
        <button className="workspace-switch"><div className="ws-icon">A</div><div><strong>{workspace} workspace</strong><small>Starter space</small></div><ChevronDown size={15}/></button>
        <div className="nav-label">WORKSPACE</div>
        <nav>{nav.map(({label,icon:Icon})=><button key={label} onClick={()=>setActive(label)} className={"nav-item "+(active===label?"selected":"")}><Icon size={17}/><span>{label}</span>{label==="Tasks & Follow-ups"&&<span className="nav-count">{tasks.length}</span>}</button>)}</nav>
        <div className="nav-label lower">YOUR SPACE</div>
        <button className="nav-item" onClick={()=>setActive("Projects")}><Layers size={17}/><span>Projects</span></button>
        <button className="nav-item" onClick={()=>setActive("Goals")}><Target size={17}/><span>Goals</span></button>
        <div className="sidebar-bottom">
          <div className="upgrade"><div className="upgrade-icon"><WandSparkles size={16}/></div><b>Make Awaaz yours</b><p>Personal context and connected tools will unlock as we build.</p><button onClick={()=>setNotice("Plans will be introduced after the core product is tested.")}>Explore roadmap <ArrowUpRight size={14}/></button></div>
          <button className="nav-item"><CircleHelp size={17}/><span>Help & feedback</span></button>
          <button className="profile"><div className="avatar">U</div><div><strong>Your profile</strong><small>Starter account</small></div><Settings size={16}/></button>
        </div>
      </aside>

      <section className="main">
        <header className="topbar"><div className="crumb">Workspace <span>/</span> <b>{active}</b></div><div className="top-actions"><button className="icon-button"><Search size={17}/></button><button className="icon-button"><Bell size={17}/></button><div className="avatar small">U</div></div></header>
        <div className="content">
          <div className="welcome-row"><div><div className="eyebrow"><span className="pulse"/> YOUR AI WORKSPACE</div><h1>Make space for <em>what matters.</em></h1><p className="lead">Your thoughts, tasks, and next steps—moving in one direction.</p></div><div className="date-chip"><Activity size={15}/> Preview mode</div></div>
          <div className="hero-card"><div className="hero-orb"><div className="orb-core"><Sparkles size={26}/></div></div><div className="hero-copy"><div className="hero-kicker">AWAaz INTELLIGENCE</div><h2>What's on your mind?</h2><p>Start with a thought, question, plan, or challenge. We'll build your workspace around it.</div><div className="prompt-box"><textarea value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="Tell Awaaz what you're thinking about..." rows={2}/><button onClick={submitPrompt} aria-label="Send prompt"><ArrowUpRight size={18}/></button></div><div className="prompt-hints"><span><Command size={12}/> Your ideas are yours</span><span>Context-aware AI · coming next</span></div></div>
          <div className="section-head"><div><h3>Your overview</h3><p>A calm view of what you can move forward today.</p></div><button className="text-button" onClick={()=>setActive("Tasks & Follow-ups")}>View all <ArrowUpRight size={14}/></button></div>
          <div className="metrics"><div className="metric-card"><div className="metric-top"><span>Open tasks</span><ListChecks size={17}/></div><strong>{tasks.length}</strong><small>In your personal space</small></div><div className="metric-card"><div className="metric-top"><span>Context items</span><Brain size={17}/></div><strong>—</strong><small>Memory setup coming next</small></div><div className="metric-card"><div className="metric-top"><span>Workspace activity</span><TrendingUp size={17}/></div><strong>New</strong><small>Your journey starts here</small></div></div>
          <div className="lower-grid"><div className="panel"><div className="panel-head"><div><h3>Next steps</h3><p>Small actions to get started</p></div><button className="add-button" onClick={addTask}><Plus size={15}/> Add task</button></div><div className="task-list">{tasks.map((t,i)=><div className="task" key={t}><button className="check" onClick={()=>setTasks(old=>old.filter(x=>x!==t))}><Check size={13}/></button><span>{t}</span><small>{i===0?"Getting started":"Personal"}</small></div>)}{tasks.length===0&&<p className="empty">You're all caught up. Add a new task when you're ready.</p>}</div></div><div className="panel activity-panel"><div className="panel-head"><div><h3>Recent activity</h3><p>Updates from your workspace</p></div></div>{activity.map(({icon:Icon,title,detail,time})=><div className="activity" key={title}><div className="activity-icon"><Icon size={16}/></div><div><strong>{title}</strong><p>{detail}</p><small>{time}</small></div></div>)}</div></div>
          {notice&&<div className="notice"><span>{notice}</span><button onClick={()=>setNotice("")}>Dismiss</button></div>}
          <footer>AWAaz preview · Your context stays yours <span>Product foundation in progress</span></footer>
        </div>
      </section>
    </main>
  );
}
