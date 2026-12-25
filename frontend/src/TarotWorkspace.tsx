import { useEffect, useRef, useState, type FormEvent } from "react";
import { getTarotWorkspaceDeck, drawTarotWorkspace, interpretTarotWorkspace, type TarotWorkspaceCard, type TarotWorkspaceResult } from "./api";

const SPREADS = [
  {key:"custom",title:"Custom spread",count:10,positions:[]},
  {key:"one",title:"One card",count:1,positions:["Focus"]},
  {key:"three",title:"Three cards",count:3,positions:["Situation","Challenge","Guidance"]},
  {key:"past_present_future",title:"Past / present / future",count:3,positions:["Past","Present","Future reflection"]},
  {key:"five",title:"Five cards",count:5,positions:["Situation","Obstacle","Resource","Action","Reflection"]},
  {key:"celtic_cross",title:"Celtic Cross",count:10,positions:["Present","Challenge","Foundation","Past","Focus","Near-term reflection","Self","Environment","Hopes and fears","Reflection"]},
];
const suits=["Wands","Cups","Swords","Pentacles"];
function cardGlyph(name:string){return name.endsWith("Wands")?"✧":name.endsWith("Cups")?"♡":name.endsWith("Swords")?"◇":name.endsWith("Pentacles")?"✪":"✦"}
function getError(e:unknown){return e instanceof Error?e.message:"Unable to complete the request."}
export default function TarotWorkspace({active}:{active:boolean}){
  const [question,setQuestion]=useState("");
  const [spread,setSpread]=useState("custom");
  const [deck,setDeck]=useState<string[]>([]);
  const [cards,setCards]=useState<TarotWorkspaceCard[]>([]);
  const [cardName,setCardName]=useState("");
  const [orientation,setOrientation]=useState<"Upright"|"Reversed">("Upright");
  const [allowReversed,setAllowReversed]=useState(true);
  const [loadingDeck,setLoadingDeck]=useState(false);
  const [deckError,setDeckError]=useState("");
  const deckStarted=useRef(false);
  const [busy,setBusy]=useState<"draw"|"interpret"|null>(null);
  const [error,setError]=useState("");
  const [result,setResult]=useState<TarotWorkspaceResult|null>(null);
  const lock=useRef(false);
  const resultRef=useRef<HTMLElement|null>(null);
  const config=SPREADS.find(s=>s.key===spread)??SPREADS[0];
  const left=config.count-cards.length;
  const filled=spread==="custom"?cards.length>0:cards.length===config.count;
  const available=deck.filter(name=>!cards.some(card=>card.card===name));
  const groups:[string,string[]][]=[["Major Arcana",available.filter(c=>!suits.some(s=>c.endsWith(" of "+s)))],...suits.map(s=>[s,available.filter(c=>c.endsWith(" of "+s))] as [string,string[]])];
  useEffect(()=>{
    if(!active||deckStarted.current)return;
    deckStarted.current=true;
    void loadDeck();
  },[active]);
  async function loadDeck(){
    if(loadingDeck)return;setLoadingDeck(true);setDeckError("");
    try{setDeck((await getTarotWorkspaceDeck()).cards)}catch(e){setDeckError(getError(e))}finally{setLoadingDeck(false)}
  }
  function updateCards(next:TarotWorkspaceCard[]){setCards(next);setResult(null);setError("");}
  function selectSpread(key:string){
    setSpread(key);setError("");setResult(null);
    const next=SPREADS.find(s=>s.key===key);
    if(next&&cards.length>next.count){setSpread("custom");setError("Remove extra cards before selecting this smaller spread. Your cards have been kept.")}
  }
  function addCard(e:FormEvent<HTMLFormElement>){
    e.preventDefault();
    if(!cardName||!available.includes(cardName)||left<=0||lock.current)return;
    updateCards([...cards,{card:cardName,orientation}]);setCardName("");
  }
  async function draw(count:number){
    if(count<1||count>left||lock.current)return;lock.current=true;setBusy("draw");setError("");setResult(null);
    try{
      const data=await drawTarotWorkspace(count,cards.map(c=>c.card),allowReversed);
      if(data.cards.length!==count||data.cards.some(c=>cards.some(old=>old.card===c.card))||new Set(data.cards.map(c=>c.card)).size!==count)throw new Error("Draw returned unexpected cards. Try again.");
      updateCards([...cards,...data.cards]);setCardName("");
    }catch(e){setError(getError(e))}finally{lock.current=false;setBusy(null)}
  }
  async function interpret(){
    if(!question.trim()||!filled||lock.current)return;lock.current=true;setBusy("interpret");setError("");setResult(null);
    const snapshot=cards.map(c=>({...c}));
    try{
      const reading=await interpretTarotWorkspace(question.trim(),spread,snapshot);
      if(reading.cards.length!==snapshot.length||reading.cards.some((c,i)=>c.card!==snapshot[i].card||c.orientation!==snapshot[i].orientation))throw new Error("Reading did not match your selected cards.");
      setResult(reading);
      setTimeout(()=>resultRef.current?.scrollIntoView({behavior:"smooth",block:"start"}),50);
    }catch(e){setError(getError(e))}finally{lock.current=false;setBusy(null)}
  }
  function reset(){if(lock.current)return;setQuestion("");setCards([]);setCardName("");setSpread("custom");setResult(null);setError("")}
  return <div className="studio-stack tarot-workspace">
    <div className="tarot-intro"><div><h2>Tarot reading</h2><p>Ask your question, choose your own cards or draw a simulated spread.</p></div><button type="button" className="quiet-button" disabled={!!busy} onClick={reset}>Start over</button></div>
    <section className="studio-card tarot-question"><label htmlFor="tarot-question">Your question</label><textarea id="tarot-question" rows={3} maxLength={2000} placeholder="e.g. Mere career ke next steps ke liye tarot guidance do…" value={question} disabled={!!busy} onChange={e=>{setQuestion(e.target.value);setResult(null)}}/><div className="tarot-question-footer"><span>Hindi, Hinglish or English</span><span>{question.length}/2000</span></div></section>
    <section className="studio-card tarot-controls">
      <div className="section-head"><div><h2>Build your spread</h2><p>{cards.length} selected{spread==="custom"?" / 10 maximum":" / "+config.count+" required"}</p></div></div>
      <label className="tarot-field">Spread type<select value={spread} disabled={!!busy} onChange={e=>selectSpread(e.target.value)}>{SPREADS.map(s=><option key={s.key} value={s.key}>{s.title}</option>)}</select></label>
      <div className="tarot-entry">
        <div className="tarot-manual"><h3>Add your own card</h3><form onSubmit={addCard}><label className="tarot-field">Card<select value={cardName} disabled={!!busy||loadingDeck||left<=0||!deck.length} onChange={e=>setCardName(e.target.value)}><option value="">Select from the 78-card deck</option>{groups.map(([group,names])=><optgroup label={group} key={group}>{names.map(n=><option key={n} value={n}>{n}</option>)}</optgroup>)}</select></label><label className="tarot-field">Orientation<select value={orientation} disabled={!!busy||left<=0} onChange={e=>setOrientation(e.target.value as "Upright"|"Reversed")}><option>Upright</option><option>Reversed</option></select></label><button type="submit" className="primary-button" disabled={!cardName||!!busy||left<=0}>＋ Add card</button></form>{deckError&&<div className="studio-error"><p>{deckError}</p><button className="quiet-button" onClick={()=>void loadDeck()}>Reload deck</button></div>}</div>
        <div className="tarot-draw"><h3>Draw a card</h3><p className="subtle">A random simulated draw without duplicates.</p><label className="check-row"><input type="checkbox" checked={allowReversed} disabled={!!busy} onChange={e=>setAllowReversed(e.target.checked)}/>Include reversed cards</label><div className="tarot-draw-actions"><button className="primary-button" type="button" disabled={!!busy||left<1} onClick={()=>void draw(1)}>{busy==="draw"?"Drawing…":"Draw one card"}</button>{left>1&&<button className="quiet-button" type="button" disabled={!!busy} onClick={()=>void draw(spread==="custom"?Math.min(3,left):left)}>{spread==="custom"?"Draw "+Math.min(3,left):"Complete spread"}</button>}</div></div>
      </div>
    </section>
    <section className="studio-card tarot-selection"><div className="section-head"><div><h2>Your cards</h2><p>{cards.length?"Change orientation or remove a card before generating your reading.":"Add a card or draw one to begin."}</p></div>{cards.length>0&&<button className="quiet-button" type="button" disabled={!!busy} onClick={()=>updateCards([])}>Clear cards</button>}</div>
      {cards.length?<div className="tarot-dealt">{cards.map((card,i)=><article className="tarot-dealt-card" key={card.card}><div className="tarot-position">{config.positions[i]??"Card "+(i+1)}<button type="button" aria-label={"Remove "+card.card} title="Remove card" disabled={!!busy} onClick={()=>updateCards(cards.filter(c=>c.card!==card.card))}>×</button></div><div className={"tarot-art"+(card.orientation==="Reversed"?" reversed":"")}><span className="tarot-card-mark">{cardGlyph(card.card)}</span><strong>{card.card}</strong></div><label className="tarot-orientation"><span>Orientation</span><select value={card.orientation} disabled={!!busy} onChange={e=>updateCards(cards.map((c,j)=>j===i?{...c,orientation:e.target.value as "Upright"|"Reversed"}:c))}><option>Upright</option><option>Reversed</option></select></label></article>)}</div>:<div className="tarot-empty"><span>♢</span> Your spread will appear here.</div>}
      {error&&<p className="studio-error" role="alert">{error}</p>}
      <div className="tarot-read-actions"><span className="subtle">{!question.trim()?"Enter your question above.":!filled?"Complete your selected spread.":"Only the displayed cards will be interpreted."}</span><button className="primary-button" type="button" disabled={!!busy||!question.trim()||!filled} onClick={()=>void interpret()}>{busy==="interpret"?"Preparing your reading…":"Interpret selected cards →"}</button></div>
    </section>
    {result&&<section className="studio-card tarot-result" ref={resultRef}><div className="section-head"><div><h2>Your Tarot interpretation</h2><p>{result.question}</p></div></div>{result.interpretations.map((row,i)=><div className="tarot-reading-row" key={row.index}><div className="tarot-reading-icon">{cardGlyph(result.cards[i].card)}</div><div><h3>{result.cards[i].card} · {result.cards[i].orientation}</h3><span>{result.cards[i].position}</span><p>{row.reflection}</p></div></div>)}<div className="tarot-summary"><h3>Overall reflection</h3><p>{result.summary}</p></div><p className="subtle">{result.limitations}</p></section>}
    <p className="subtle">Tarot provides symbolic self-reflection, not guaranteed events. Questions and chosen cards are sent to Groq only when you request interpretation.</p>
  </div>
}
