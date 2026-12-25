import { memo, useEffect, useRef, useState, type FormEvent } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { getProfiles, createProfile, getConversations, createConversation, getMessages, sendMessage, getProfileChart, getProfileVargas, getProfileKP, getProfileNumerology, type Person, type Conversation, type ChatMessage, type GenerationMetadata, type ChartContext } from "./api";
import { NatalView, DashaView, ToolView, type ToolKey } from "./ReadingTools";
import TarotWorkspace from "./TarotWorkspace";
import "./App.css";

type Page = "reading" | "kundali" | "dasha" | "tarot" | "tools";
const navigation: { key: Page; name: string; icon: string }[] = [
  {key:"reading",name:"Readings",icon:"✧"}, {key:"kundali",name:"Kundali",icon:"◇"}, {key:"dasha",name:"Dasha",icon:"◷"}, {key:"tarot",name:"Tarot",icon:"♢"}, {key:"tools",name:"More tools",icon:"⊞"},
];
const topics = [
  { icon:"↗", title:"Career & money", hint:"Work, direction and independence", prompt:"Meri kundali ke according career aur financial independence ke baare mein batao." },
  { icon:"♡", title:"Love & marriage", hint:"Relationships and married life", prompt:"Meri kundali ke according meri shaadi aur married life ke baare mein batao." },
  { icon:"◷", title:"Current phase", hint:"Your Dasha and planetary periods", prompt:"Meri current Mahadasha, Antardasha aur transits ka analysis karo." },
  { icon:"✦", title:"Life & education", hint:"Study, strengths and personal growth", prompt:"Meri kundali ke according education aur personal growth ka analysis karo." },
];
const statuses: Record<string,string> = {success:"AI reading",corrected:"AI reading · corrected once",fallback:"Calculated evidence only",deterministic:"Calculated directly",out_of_scope:"Outside supported readings",clarification:"Clarification needed"};
function initials(name:string){return name.trim().split(/\s+/).slice(0,2).map(w=>w[0]?.toUpperCase()).join("")||"?"}
function dateLabel(value:string){const match=value.match(/^(\d{4})-(\d{2})-(\d{2})/);if(!match)return value;const months=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];return Number(match[3])+" "+(months[Number(match[2])-1]||match[2])+" "+match[1]}
function err(error:unknown,fallback:string){return error instanceof Error?error.message:fallback}
function displayTitle(c:Conversation,index:number,total:number){return c.title==="General Life Reading"?"Reading "+(total-index):c.title}
function titleFrom(text:string){const clean=text.replace(/\s+/g," ").trim();return Array.from(clean).length>52?Array.from(clean).slice(0,52).join("")+"…":clean}
function readStored(key:string){try{return localStorage.getItem(key)}catch{return null}}
function saveStored(key:string,value:string){try{localStorage.setItem(key,value)}catch{/* local preference is optional */}}
const Markdown=memo(function Markdown({value}:{value:string}){return <div className="answer-body"><ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml allowedElements={["p","br","strong","em","del","h1","h2","h3","h4","h5","h6","ul","ol","li","blockquote","hr","pre","code","table","thead","tbody","tr","th","td"]} unwrapDisallowed>{value}</ReactMarkdown></div>});
function AstroSeal({large=false}:{large?:boolean}){return <span aria-hidden="true" className={"astro-seal"+(large?" large":"")}><i/><b>✦</b></span>}
function Message({message,metadata,person,copied,onCopy}:{message:ChatMessage;metadata?:GenerationMetadata;person:Person;copied:boolean;onCopy:()=>void}){
  const shownStatus=metadata?.status??(/^(?:AI )?Interpretation temporarily unavailable\./i.test(message.content.trim())?"fallback":undefined);
  if(message.role==="user")return <article className="turn user-turn"><div className="user-bubble">{message.content}</div><span className="speaker-avatar user-avatar" aria-hidden="true">{initials(person.name)}</span></article>;
  return <article className="turn assistant-turn"><div className="speaker-avatar"><AstroSeal/></div><div className="assistant-content"><div className="assistant-heading"><strong>{message.role==="assistant"?"AstroAgent":"System"}</strong>{shownStatus&&statuses[shownStatus]&&<span className={"reading-status"+(shownStatus==="fallback"?" fallback":"")}>{statuses[shownStatus]}</span>}</div><Markdown value={message.content}/><div className="message-actions"><button type="button" onClick={onCopy} aria-label="Copy reading">{copied?"✓ Copied":"▢ Copy"}</button></div></div></article>;
}
export default function App(){
  const [theme,setTheme]=useState<"light"|"dark">(()=>readStored("astroagent.theme")==="dark"?"dark":"light");
  const [people,setPeople]=useState<Person[]>([]);
  const [personId,setPersonId]=useState<string|null>(null);
  const [profileLoading,setProfileLoading]=useState(true);
  const [profileError,setProfileError]=useState("");
  const [profilePicker,setProfilePicker]=useState(false);
  const [profileQuery,setProfileQuery]=useState("");
  const [creatingProfile,setCreatingProfile]=useState(false);
  const [name,setName]=useState("");const [dob,setDob]=useState("");const [time,setTime]=useState("");const [place,setPlace]=useState("");const [unknownTime,setUnknownTime]=useState(false);
  const [savingProfile,setSavingProfile]=useState(false);
  const [formError,setFormError]=useState("");
  const [conversations,setConversations]=useState<Conversation[]>([]);
  const [convId,setConvId]=useState<string|null>(null);
  const [historyLoading,setHistoryLoading]=useState(false);
  const [historyError,setHistoryError]=useState("");
  const [historyQuery,setHistoryQuery]=useState("");
  const [messages,setMessages]=useState<ChatMessage[]>([]);
  const [messageLoading,setMessageLoading]=useState(false);
  const [generation,setGeneration]=useState<Record<string,GenerationMetadata>>({});
  const [draft,setDraft]=useState("");
  const [pending,setPending]=useState("");
  const [sending,setSending]=useState(false);
  const [chatError,setChatError]=useState("");
  const [page,setPage]=useState<Page>("reading");
  const [deskCollapsed,setDeskCollapsed]=useState(false);
  const [mobileOpen,setMobileOpen]=useState(false);
  const [chart,setChart]=useState<ChartContext|null>(null);
  const [chartLoading,setChartLoading]=useState(false);
  const [chartError,setChartError]=useState("");
  const [division,setDivision]=useState("D1");
  const [vargas,setVargas]=useState<unknown>(null);
  const [vargaLoading,setVargaLoading]=useState(false);
  const [vargaError,setVargaError]=useState("");
  const [toolKey,setToolKey]=useState<ToolKey|null>(null);
  const [toolData,setToolData]=useState<unknown>(null);
  const [toolLoading,setToolLoading]=useState(false);
  const [toolError,setToolError]=useState("");
  const [copied,setCopied]=useState<string|null>(null);
  const [nearBottom,setNearBottom]=useState(true);
  const [profileRefresh,setProfileRefresh]=useState(0);
  const [historyRefresh,setHistoryRefresh]=useState(0);
  const [messageRefresh,setMessageRefresh]=useState(0);
  const [chartRefresh,setChartRefresh]=useState(0);
  const scroller=useRef<HTMLDivElement|null>(null);
  const composer=useRef<HTMLTextAreaElement|null>(null);
  const sendLock=useRef(false);
  const toolLock=useRef(false);
  const saveLock=useRef(false);
  const stick=useRef(true);
  const copyTimer=useRef<ReturnType<typeof setTimeout>|null>(null);
  const person=people.find(p=>p.id===personId)??null;
  const busy=sending||savingProfile||toolLoading||vargaLoading;
  const ready=chart?.chart_status==="calculated"&&Boolean(chart.birth_chart);
  const selectedConversation=conversations.find(c=>c.id===convId);
  const filteredHistory=conversations.filter((c,i)=>displayTitle(c,i,conversations.length).toLowerCase().includes(historyQuery.trim().toLowerCase()));
  const filteredPeople=people.filter(p=>p.name.toLowerCase().includes(profileQuery.trim().toLowerCase()));
  useEffect(()=>{saveStored("astroagent.theme",theme);document.documentElement.dataset.astroTheme=theme;},[theme]);
  useEffect(()=>{
    let alive=true;setProfileLoading(true);setProfileError("");
    getProfiles().then(rows=>{if(!alive)return;setPeople(rows);setPersonId(current=>rows.find(p=>p.id===current)?.id??rows.find(p=>p.id===readStored("astroagent.activeProfile"))?.id??rows[0]?.id??null);}).catch(e=>{if(alive)setProfileError(err(e,"Could not load profiles."));}).finally(()=>{if(alive)setProfileLoading(false)});
    return()=>{alive=false};
  },[profileRefresh]);
  useEffect(()=>{
    let alive=true;
    setConversations([]);setConvId(null);setMessages([]);setDraft("");setPending("");setChatError("");setHistoryError("");setHistoryQuery("");
    setVargas(null);setDivision("D1");setVargaError("");setToolData(null);setToolKey(null);setToolError("");
    if(!personId){setHistoryLoading(false);return}
    saveStored("astroagent.activeProfile",personId);
    setHistoryLoading(true);
    getConversations(personId).then(rows=>{if(alive){setConversations(rows); /* New reading is the default; history is opened on demand. */}}).catch(e=>{if(alive)setHistoryError(err(e,"Could not load saved conversations."));}).finally(()=>{if(alive)setHistoryLoading(false)});
    return()=>{alive=false};
  },[personId,historyRefresh]);
  useEffect(()=>{
    let alive=true;setChart(null);setChartError("");setChartLoading(Boolean(personId));
    if(personId)getProfileChart(personId).then(data=>{if(alive)setChart(data)}).catch(e=>{if(alive)setChartError(err(e,"Chart calculation failed."))}).finally(()=>{if(alive)setChartLoading(false)});
    return()=>{alive=false};
  },[personId,chartRefresh]);
  useEffect(()=>{
    let alive=true;
    if(sendLock.current){setMessageLoading(false);return}
    setMessages([]);setChatError("");setMessageLoading(Boolean(convId));stick.current=true;setNearBottom(true);
    if(convId)getMessages(convId).then(rows=>{if(alive)setMessages(rows)}).catch(e=>{if(alive)setChatError(err(e,"Could not open this reading."))}).finally(()=>{if(alive)setMessageLoading(false)});
    return()=>{alive=false};
  },[convId,messageRefresh]);
  useEffect(()=>{
    if(page!=="reading"||!scroller.current||!stick.current)return;
    scroller.current.scrollTop=scroller.current.scrollHeight;
  },[messages,pending,messageLoading,page]);
  useEffect(()=>{
    if(composer.current){composer.current.style.height="0px";composer.current.style.height=Math.min(Math.max(composer.current.scrollHeight,52),160)+"px"}
  },[draft,page]);
  useEffect(()=>()=>{if(copyTimer.current)clearTimeout(copyTimer.current)},[]);
  useEffect(()=>{
    function closeOnEscape(e:KeyboardEvent){if(e.key==="Escape"){setProfilePicker(false);setMobileOpen(false);if(!savingProfile)setCreatingProfile(false)}}
    window.addEventListener("keydown",closeOnEscape);return()=>window.removeEventListener("keydown",closeOnEscape);
  },[savingProfile]);
  function chooseProfile(id:string){if(busy)return;setPersonId(id);setCreatingProfile(false);setProfilePicker(false);setMobileOpen(false);setPage("reading")}
  function openNewReading(){
    if(busy)return;setConvId(null);setMessages([]);setDraft("");setChatError("");setPage("reading");setMobileOpen(false);stick.current=true;setNearBottom(true);
    requestAnimationFrame(()=>composer.current?.focus());
  }
  function openConversation(id:string){if(busy)return;setConvId(id);setDraft("");setChatError("");setPage("reading");setMobileOpen(false)}
  function choosePage(key:Page){setPage(key);setMobileOpen(false)}
  function openForm(){if(busy)return;setProfilePicker(false);setCreatingProfile(true);setMobileOpen(false);setFormError("")}
  async function saveProfile(event:FormEvent<HTMLFormElement>){
    event.preventDefault();if(saveLock.current)return;saveLock.current=true;setSavingProfile(true);setFormError("");
    try{const row=await createProfile({name:name.trim(),dob,birth_time:unknownTime?null:time,birth_time_exact:!unknownTime,birthplace:place.trim()});setPeople(current=>[row,...current]);setPersonId(row.id);setCreatingProfile(false);setPage("reading");setName("");setDob("");setTime("");setPlace("");setUnknownTime(false)}
    catch(e){setFormError(err(e,"Could not create profile."))}finally{saveLock.current=false;setSavingProfile(false)}
  }
  async function send(){
    const text=draft.trim();
    if(!text||!person||sendLock.current||busy||messageLoading||historyLoading||profileLoading)return;
    sendLock.current=true;setSending(true);setPending(text);setDraft("");setChatError("");stick.current=true;setNearBottom(true);
    let id=convId;
    const previous=new Set(messages.map(m=>m.id));
    try{
      if(!id){const row=await createConversation(person.id,titleFrom(text));id=row.id;setConversations(current=>[row,...current]);setConvId(id)}
      const result=await sendMessage(id,text);
      if(result.generation){const meta=result.generation;setGeneration(current=>({...current,[result.assistant_message.id]:meta}))}
      setMessages(current=>{const returned=[result.user_message,result.assistant_message];const ids=new Set(returned.map(m=>m.id));return [...current.filter(m=>!ids.has(m.id)),...returned]});
      setPending("");
      if(id){const activeId=id;setConversations(current=>current.map(c=>c.id===activeId?{...c,updated_at:result.assistant_message.created_at}:c).sort((a,b)=>b.updated_at.localeCompare(a.updated_at)))}
      // No automatic repeat if a provider rejects, times out or reaches quota.
      try{setMessages(await getMessages(id))}catch{/* successful POST already returned the messages */}
    }catch(e){
      setChatError(err(e,"The reading could not be completed. Please try again later."));
      let persisted=false;
      if(id){try{const rows=await getMessages(id);setMessages(rows);persisted=rows.some(m=>m.role==="user"&&m.content===text&&!previous.has(m.id))}catch{/* status unknown; keep draft */}}
      if(!persisted)setDraft(text);
    }finally{sendLock.current=false;setPending("");setSending(false);requestAnimationFrame(()=>composer.current?.focus())}
  }
  async function chooseDivision(key:string){
    setDivision(key);setVargaError("");
    if(key==="D1"||vargas||!personId||toolLock.current)return;
    toolLock.current=true;setVargaLoading(true);
    try{setVargas(await getProfileVargas(personId))}catch(e){setVargaError(err(e,"Could not calculate divisional charts."))}finally{toolLock.current=false;setVargaLoading(false)}
  }
  async function runTool(key:ToolKey){
    if(!personId||busy||toolLock.current)return;
    toolLock.current=true;setToolKey(key);setToolData(null);setToolError("");setToolLoading(true);
    try{const data=key==="vargas"?await getProfileVargas(personId):key==="kp"?await getProfileKP(personId):await getProfileNumerology(personId);setToolData(data);if(key==="vargas")setVargas(data)}
    catch(e){setToolError(err(e,"Calculation failed."))}finally{toolLock.current=false;setToolLoading(false)}
  }
  function usePrompt(text:string){setDraft(text);requestAnimationFrame(()=>composer.current?.focus())}
  function scrollLatest(){stick.current=true;setNearBottom(true);scroller.current?.scrollTo({top:scroller.current.scrollHeight,behavior:"smooth"})}
  async function copyReading(message:ChatMessage){
    try{if(!navigator.clipboard)throw new Error("Clipboard unavailable");await navigator.clipboard.writeText(message.content);setCopied(message.id);if(copyTimer.current)clearTimeout(copyTimer.current);copyTimer.current=setTimeout(()=>setCopied(null),1800)}
    catch{setChatError("Clipboard unavailable. You can select the reading text and copy it manually.")}
  }
  function exportChat(){
    if(!person||!messages.length)return;
    const text=person.name+" — AstroAgent reading\n\n"+messages.map(m=>(m.role==="user"?"You":"AstroAgent")+"\n"+m.content).join("\n\n---\n\n");
    const url=URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="AstroAgent-reading-"+new Date().toISOString().slice(0,10)+".txt";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
  function handleScroll(){const el=scroller.current;if(!el)return;const close=el.scrollHeight-el.scrollTop-el.clientHeight<120;stick.current=close;setNearBottom(close)}
  const pageName=navigation.find(n=>n.key===page)?.name;
  const noPerson=!person&&!profileLoading;
  return <div className={"aa-shell"+(deskCollapsed?" sidebar-collapsed":"")} data-theme={theme}>
    {mobileOpen&&<button type="button" className="mobile-scrim" aria-label="Close sidebar" onClick={()=>setMobileOpen(false)}/>}
    <aside className={"aa-sidebar"+(mobileOpen?" mobile-open":"")} aria-label="Workspace navigation">
      <div className="brand"><AstroSeal/><div><strong>Astro<span>Agent</span></strong><small>Personal astrology</small></div><button className="collapse-button" title="Collapse sidebar" aria-label="Collapse sidebar" type="button" onClick={()=>{setDeskCollapsed(true);setMobileOpen(false)}}>‹</button></div>
      <button type="button" className="new-reading" onClick={openNewReading} disabled={!person||busy}><span>＋</span> New reading</button>
      <div className="sidebar-label">Workspace</div>
      <nav className="main-navigation">{navigation.map(n=><button type="button" key={n.key} className={page===n.key?"nav-active":""} onClick={()=>choosePage(n.key)} disabled={!person&&n.key!=="reading"&&n.key!=="tarot"} aria-current={page===n.key?"page":undefined}><span className="nav-symbol" aria-hidden="true">{n.icon}</span><span>{n.name}</span></button>)}</nav>
      <div className="history-zone"><div className="sidebar-label history-label"><span>Reading history</span>{conversations.length>0&&<span>{conversations.length}</span>}</div>
      {conversations.length>4&&<input aria-label="Search reading history" placeholder="Find a reading…" className="history-search" value={historyQuery} onChange={e=>setHistoryQuery(e.target.value)}/>}
      <div className="history-scroll">{historyLoading?<p className="sidebar-hint">Loading history…</p>:historyError?<div className="sidebar-hint">{historyError}<button type="button" className="side-link" onClick={()=>setHistoryRefresh(n=>n+1)}>Retry</button></div>:filteredHistory.length?filteredHistory.map(c=><button key={c.id} type="button" className={"history-item"+(convId===c.id?" history-active":"")} disabled={busy} onClick={()=>openConversation(c.id)}><span className="history-dot" aria-hidden="true">◌</span><span><strong>{displayTitle(c,conversations.indexOf(c),conversations.length)}</strong><small>{dateLabel(c.updated_at)}</small></span></button>):<p className="sidebar-hint">{historyQuery?"No matching readings.":"Your conversations will appear here."}</p>}</div></div>
      <div className="sidebar-profile"><div className="sidebar-label">Active profile</div><button type="button" className="profile-select" disabled={busy||profileLoading} onClick={()=>{setProfilePicker(true);setProfileQuery("");setMobileOpen(false)}}><span className="side-avatar">{person?initials(person.name):"＋"}</span><span><strong>{person?.name??"Choose or add profile"}</strong><small>{person?.birthplace??"Saved birth details"}</small></span><span className="profile-chevron">⌄</span></button></div>
    </aside>
    <main className="aa-main">
      <header className="topbar"><div className="topbar-left"><button type="button" className="hamburger mobile-toggle" aria-label="Open navigation" onClick={()=>setMobileOpen(true)}>☰</button>{deskCollapsed&&<button type="button" className="hamburger desktop-toggle" aria-label="Expand sidebar" onClick={()=>setDeskCollapsed(false)}>☰</button>}<div className="page-identity"><span>{pageName}</span><small>{page==="reading"?(selectedConversation?displayTitle(selectedConversation,conversations.indexOf(selectedConversation),conversations.length):"New conversation"):person?.name??"AstroAgent"}</small></div></div><div className="topbar-right"><button type="button" className="theme-toggle" title={theme==="light"?"Switch to dark mode":"Switch to light mode"} aria-label={theme==="light"?"Switch to dark mode":"Switch to light mode"} onClick={()=>setTheme(theme==="light"?"dark":"light")}><span aria-hidden="true">{theme==="light"?"☾":"☀"}</span><span>{theme==="light"?"Dark":"Light"}</span></button>{person&&<><button type="button" className={"chart-pill"+(ready?" chart-ready":"")} title="Open calculated chart" onClick={()=>choosePage("kundali")}><i/>{chartLoading?"Calculating":ready?"Chart ready":"Chart needs review"}</button><button type="button" className="top-profile" aria-label="Change active birth profile" disabled={busy} onClick={()=>{setProfilePicker(true);setProfileQuery("")}}><span className="top-avatar">{initials(person.name)}</span><span>{person.name}</span><span aria-hidden="true">⌄</span></button></>}</div></header>
      {profileLoading?<section className="center-state"><span className="loading-ring"/><h2>Opening your workspace</h2></section>:page==="tarot"?null:profileError&&!person?<section className="center-state"><h2>Connection unavailable</h2><p>{profileError}</p><button className="primary-button" onClick={()=>setProfileRefresh(n=>n+1)}>Retry connection</button></section>:noPerson?<section className="center-state no-profile"><AstroSeal large/><h1>Your chart, your questions.</h1><p>Create a birth profile to explore your kundali and start a personal reading.</p><button className="primary-button" onClick={openForm}>＋ Create birth profile</button></section>:person&&page==="reading"?<section className="reading-page">
        <div className="conversation-scroll" ref={scroller} onScroll={handleScroll}>
          {messageLoading?<div className="center-state"><span className="loading-ring"/><p>Opening conversation…</p></div>:messages.length===0&&!pending?<div className="reading-welcome"><div className="welcome-symbol"><AstroSeal large/></div><h1>What’s on your mind, <em>{person.name.trim().split(/\s+/)[0]}?</em></h1><p>Ask naturally in Hindi, Hinglish or English. Your reading uses the selected birth profile.</p><div className="topic-grid">{topics.map(t=><button key={t.title} type="button" onClick={()=>usePrompt(t.prompt)}><span className="topic-icon">{t.icon}</span><span><strong>{t.title}</strong><small>{t.hint}</small></span><span className="topic-arrow">↗</span></button>)}</div><div className="welcome-context"><span>♢</span> {ready?"Your calculated kundali is ready.":chartLoading?"Birth chart is being calculated.":"Some chart details may need verification."}<button type="button" onClick={()=>choosePage("kundali")}>View chart</button></div></div>:<div className="thread">
            <div className="thread-top"><span>{selectedConversation?dateLabel(selectedConversation.created_at):"Today"}</span><button type="button" onClick={exportChat} disabled={!messages.length}>↓ Save reading</button></div>
            {messages.map(m=><Message key={m.id} message={m} metadata={generation[m.id]} person={person} copied={copied===m.id} onCopy={()=>void copyReading(m)}/>)}
            {pending&&<><article className="turn user-turn"><div className="user-bubble">{pending}</div><span className="speaker-avatar user-avatar" aria-hidden="true">{initials(person.name)}</span></article><article className="turn assistant-turn pending-turn"><div className="speaker-avatar"><AstroSeal/></div><div className="assistant-content"><div className="assistant-heading"><strong>AstroAgent</strong></div><div className="waiting"><span/><span/><span/><span className="waiting-label">Preparing your reading…</span></div></div></article></>}
          </div>}
        </div>
        <div className="composer-dock"><div className="composer-limit">{!nearBottom&&<button type="button" className="jump-button" onClick={scrollLatest}>↓ Latest message</button>}
          {chatError&&<div className="chat-error" role="alert"><div>{chatError}{messageLoading===false&&convId&&messages.length===0&&<button type="button" onClick={()=>setMessageRefresh(n=>n+1)}>Reload conversation</button>}</div><button className="error-dismiss" type="button" onClick={()=>setChatError("")} aria-label="Dismiss error">×</button></div>}
          <div className="compose-box"><textarea ref={composer} value={draft} rows={2} onChange={e=>setDraft(e.target.value)} placeholder="Ask about your kundali…" aria-label="Your astrology question" disabled={sending||messageLoading||historyLoading} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();void send()}}}/>
          <div className="compose-bottom"><span className="compose-context"><i className={ready?"dot-green":""}/>{ready?"Chart context connected":"Birth profile connected"}</span><button type="button" className="send" title="Send message" disabled={!draft.trim()||busy||historyLoading||messageLoading} onClick={()=>void send()}><span>{sending?"Sending":"Send"}</span><b aria-hidden="true">↑</b></button></div></div>
          <div className="composer-footer"><span>Traditional symbolic readings, not guaranteed predictions.</span><span className="keyboard-hint">Enter to send · Shift + Enter for a new line</span></div>
          <details className="privacy-note"><summary>About your data</summary>Profiles are stored locally; AI readings send your question, relevant chart facts and recent conversation history to Groq.</details>
        </div></div>
      </section>:person?<section className="detail-page">{page==="tools"?<ToolView active={toolKey} data={toolData} loading={toolLoading} error={toolError} onRun={key=>void runTool(key)}/>:chartLoading?<div className="center-state"><span className="loading-ring"/><p>Calculating your birth chart…</p></div>:chartError?<div className="center-state"><h2>Could not calculate the chart</h2><p>{chartError}</p><button type="button" className="primary-button" onClick={()=>setChartRefresh(n=>n+1)}>Retry</button></div>:!ready||!chart?<div className="center-state"><h2>Chart requires more information</h2><p>{chart?.note??"Check your birth time and birthplace."}</p><button type="button" className="primary-button" onClick={openForm}>Create another profile</button></div>:page==="kundali"?<NatalView context={chart} division={division} onDivision={key=>void chooseDivision(key)} vargas={vargas} loadingVargas={vargaLoading} vargaError={vargaError}/>:<DashaView context={chart}/>}</section>:null}
      {!profileLoading&&<section className="detail-page tarot-page" hidden={page!=="tarot"}><TarotWorkspace active={page==="tarot"} key={personId??"no-profile"}/></section>}
    </main>
    {profilePicker&&<div className="dialog-backdrop" onClick={()=>setProfilePicker(false)}><section className="dialog profile-dialog" role="dialog" aria-modal="true" aria-labelledby="profiles-title" onClick={e=>e.stopPropagation()}><div className="dialog-head"><div><h2 id="profiles-title">Birth profiles</h2><p>Select the person for your reading.</p></div><button className="dialog-close" aria-label="Close profiles" onClick={()=>setProfilePicker(false)}>×</button></div><input autoFocus className="dialog-search" placeholder="Search by name…" value={profileQuery} onChange={e=>setProfileQuery(e.target.value)}/><div className="profile-options">{filteredPeople.length?filteredPeople.map(p=><button type="button" key={p.id} className={"profile-option"+(p.id===personId?" option-selected":"")} onClick={()=>chooseProfile(p.id)}><span className="top-avatar">{initials(p.name)}</span><span><strong>{p.name}</strong><small>{dateLabel(p.dob)} · {p.birthplace}</small></span>{p.id===personId&&<span className="selected-check">✓</span>}</button>):<p className="subtle">No matching profiles.</p>}</div><button type="button" className="primary-button full-width" onClick={openForm}>＋ Add birth profile</button></section></div>}
    {creatingProfile&&<div className="dialog-backdrop" onClick={()=>{if(!savingProfile)setCreatingProfile(false)}}><section className="dialog profile-dialog" role="dialog" aria-modal="true" aria-labelledby="new-profile-title" onClick={e=>e.stopPropagation()}><div className="dialog-head"><div><h2 id="new-profile-title">New birth profile</h2><p>Enter accurate birth details for chart calculation.</p></div><button className="dialog-close" aria-label="Close form" disabled={savingProfile} onClick={()=>setCreatingProfile(false)}>×</button></div><form className="profile-form" onSubmit={saveProfile}><label>Full name<input autoFocus value={name} onChange={e=>setName(e.target.value)} placeholder="Full name" required/></label><div className="form-grid"><label>Date of birth<input type="date" value={dob} onChange={e=>setDob(e.target.value)} required/></label><label>Birth time<input type="time" value={time} onChange={e=>setTime(e.target.value)} required={!unknownTime} disabled={unknownTime}/></label></div><label className="check-row"><input type="checkbox" checked={unknownTime} onChange={e=>{setUnknownTime(e.target.checked);if(e.target.checked)setTime("")}}/>Birth time approximate or unknown</label><label>Birthplace<input value={place} onChange={e=>setPlace(e.target.value)} required placeholder="City, state, country"/></label>{formError&&<p role="alert" className="chat-error">{formError}</p>}<p className="subtle">Saved locally. AI readings send relevant chart and conversation facts to Groq.</p><button className="primary-button full-width" type="submit" disabled={savingProfile||!name.trim()||!place.trim()}>{savingProfile?"Creating…":"Create profile"}</button></form></section></div>}
  </div>;
}
