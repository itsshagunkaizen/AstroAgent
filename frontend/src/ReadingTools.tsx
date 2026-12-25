import { type ReactNode } from "react";
import type { ChartContext } from "./api";

export type ToolKey = "vargas" | "kp" | "numerology";
const toolCatalog: { key: ToolKey; title: string; detail: string; glyph: string }[] = [
  { key: "vargas", title: "Divisional charts", detail: "Explore calculated Vargas", glyph: "◈" },
  { key: "kp", title: "KP astrology", detail: "Cusps and sub-lords", glyph: "◎" },
  { key: "numerology", title: "Numerology", detail: "Name and birth numbers", glyph: "№" },
];
const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
const SHORT: Record<string,string> = { Sun:"Su", Moon:"Mo", Mars:"Ma", Mercury:"Me", Jupiter:"Ju", Venus:"Ve", Saturn:"Sa", Rahu:"Ra", Ketu:"Ke", Ascendant:"Asc" };

export function record(value: unknown): Record<string,unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value) ? value as Record<string,unknown> : {};
}
function scalar(value: unknown): string {
  return value === null || value === undefined ? "—" : typeof value === "boolean" ? (value ? "Yes" : "No") : typeof value === "string" || typeof value === "number" ? String(value) : "—";
}
function pretty(value: string): string {
  return value.replace(/_/g," ").replace(/([a-z])([A-Z])/g,"$1 $2").replace(/^./,s=>s.toUpperCase());
}
function day(value: unknown) {
  if (typeof value !== "string") return "—";
  const date = value.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!date) return value;
  const month = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][Number(date[2])-1];
  return month ? Number(date[3])+" "+month+" "+date[1] : value;
}
type Placement = { name: string; sign: string; house?: number; retrograde?: boolean };
function houseNumber(v: unknown) {
  return typeof v==="number" && Number.isInteger(v) && v>=1 && v<=12 ? v : undefined;
}
function placementList(value: unknown): Placement[] {
  return Object.entries(record(value)).flatMap(([name,v])=>{
    const p=record(v);
    const sign=typeof p.sign==="string" ? p.sign : typeof v==="string" ? v : "";
    if (!SIGNS.includes(sign)) return [];
    return [{ name, sign, house:houseNumber(p.house ?? p.whole_sign_house), retrograde: p.retrograde===true }];
  });
}
const getDivisions = (data: unknown) => {
  const root=record(data);
  const charts=record(root.charts ?? root.vargas ?? root.divisional_charts ?? root);
  return Object.entries(charts).filter(([key,value])=>/^D\d+$/i.test(key) && Object.keys(record(value)).length>0);
};
function Metric({label,value,detail,icon}:{label:string;value:ReactNode;detail?:ReactNode;icon?:string}) {
  return <div className="studio-metric">{icon && <span className="metric-icon" aria-hidden="true">{icon}</span>}<span>{label}</span><strong>{value}</strong>{detail && <small>{detail}</small>}</div>;
}
function deriveHouseSigns(placements:Placement[], supplied:Record<string,string>={}, deriveFromAscendant=false){
  const output:Record<string,string>={};
  for(const [h,sign] of Object.entries(supplied)){if(houseNumber(Number(h))&&SIGNS.includes(sign))output[h]=sign;}
  const asc=placements.find(p=>p.name==="Ascendant"||p.name==="Lagna"||p.house===1);
  const seed=placements.find(p=>p.house&&SIGNS.includes(p.sign));
  const start=asc?SIGNS.indexOf(asc.sign):seed&&seed.house?(SIGNS.indexOf(seed.sign)-seed.house+13)%12:-1;
  if(deriveFromAscendant&&start>=0)for(let h=1;h<=12;h++){output[String(h)]??=SIGNS[(start+h-1)%12];}
  for(const p of placements){if(p.house)output[String(p.house)]??=p.sign}
  return output;
}
function divPlacements(raw:unknown):Placement[]{
  const d=record(raw);
  let rows=placementList(d.placements??d.planets);
  const a=record(d.ascendant);
  if(rows.length&&!rows.some(p=>p.name==="Ascendant"||p.name==="Lagna")&&typeof a.sign==="string"&&SIGNS.includes(a.sign))
    rows=[{name:"Ascendant",sign:a.sign,house:1},...rows];
  return rows;
}
function ChartBoard({placements,houseSigns={},title,wholeSign=false}:{placements:Placement[];houseSigns?:Record<string,string>;title:string;wholeSign?:boolean}) {
  const mapping=deriveHouseSigns(placements,houseSigns,wholeSign);
  const items=placements.map(p=>({...p,house:p.name==="Ascendant"||p.name==="Lagna"?1:p.house??(wholeSign?houseNumber(Number(Object.keys(mapping).find(h=>mapping[h]===p.sign))):undefined)}));
  const houses=[
    [1,50,24],[2,25,9],[3,9,25],[4,24,50],[5,9,75],[6,25,91],
    [7,50,76],[8,75,91],[9,91,75],[10,76,50],[11,91,25],[12,75,9],
  ] as const;
  if (!placements.length) return <p className="studio-notice">Chart placements are unavailable in this response.</p>;
  return <div className="north-chart-wrap">
    <div className="north-chart-caption"><strong>{title}</strong><span>North Indian · fixed houses</span></div>
    <div className="north-chart-scroll"><div className="north-chart" role="group" aria-label={title+" North Indian chart, house one at the top, numbered counterclockwise"}>
      <div className="north-diamond" aria-hidden="true"/>
      {houses.map(([h,x,y])=>{
        const sign=mapping[String(h)];const occupants=items.filter(p=>p.house===h);
        const wide=[1,4,7,10].includes(h);const side=[3,5,9,11].includes(h);const count=wide?6:side?2:3;
        return <div key={h} className={"north-house"+(wide?" diamond-house":side?" side-house":" corner-house")+(h===1?" lagna-house":"")} style={{left:x+"%",top:y+"%"}} aria-label={"House "+h+", "+(sign??"sign unavailable")+", "+occupants.map(p=>p.name).join(", ")} title={"House "+h+" · "+(sign??"sign unavailable")+" · "+occupants.map(p=>p.name+(p.retrograde?" retrograde":"")).join(", ")}>
          <div className="north-house-label"><span>H{h}</span>{sign&&<strong>{SIGNS.indexOf(sign)+1} {sign.slice(0,3)}</strong>}</div>
          <div className="north-occupants">{occupants.slice(0,count).map(p=><span key={p.name} className={p.name==="Ascendant"||p.name==="Lagna"?"north-planet north-lagna":"north-planet"} title={p.name+(p.retrograde?" retrograde":"")}>{SHORT[p.name]??p.name}{p.retrograde?"℞":""}</span>)}{occupants.length>count&&<span className="north-extra">+{occupants.length-count}</span>}</div>
        </div>;
      })}
    </div></div>
    <p className="north-note">H = house. Sign numbers run Aries (1) to Pisces (12). ℞ = retrograde. Full planet names and any extra occupants appear in the table.</p>
    {items.some(p=>!p.house)&&<p className="subtle">Some house placements were not supplied; see the source data below.</p>}
  </div>;
}
function PlacementTable({placements}:{placements:Placement[]}) {
  return <div className="studio-table-scroll"><table className="studio-table"><thead><tr><th>Planet</th><th>Sign</th><th>House</th></tr></thead><tbody>{placements.map(p=><tr key={p.name}><td>{p.name}{p.retrograde?" ℞":""}</td><td>{p.sign}</td><td>{p.house??"—"}</td></tr>)}</tbody></table></div>;
}
export function NatalView({context,division,onDivision,vargas,loadingVargas,vargaError}:{context:ChartContext;division:string;onDivision:(d:string)=>void;vargas:unknown;loadingVargas:boolean;vargaError:string}) {
  const chart=context.birth_chart;
  if (!chart) return <p className="studio-notice">A calculated chart requires verified birth details.</p>;
  const divisions=getDivisions(vargas);
  const div=record(divisions.find(([key])=>key.toUpperCase()===division)?.[1]);
  const natal:Placement[] = [{name:"Ascendant",sign:chart.ascendant.sign,house:1},...placementList(chart.planets)];
  const placements=division==="D1"?natal:divPlacements(div);
  const tabs=[...new Set(["D1","D9","D10",...divisions.map(([k])=>k.toUpperCase())])];
  return <div className="studio-stack">
    <div className="studio-metrics"><Metric label="Ascendant" value={chart.ascendant.sign} detail={chart.ascendant.nakshatra+" · Pada "+chart.ascendant.pada} icon="◈"/><Metric label="Moon sign" value={chart.planets.Moon?.sign??"—"} detail={chart.planets.Moon?.nakshatra} icon="☾"/><Metric label="Sun sign" value={chart.planets.Sun?.sign??"—"} detail={chart.planets.Sun?.nakshatra} icon="☉"/></div>
    <section className="studio-card">
      <div className="section-head"><div><h2>North Indian kundali</h2><p>Fixed-house diamond layout · select your divisional chart below.</p></div></div>
      <div className="division-tabs" aria-label="Divisional charts">{tabs.map(tab=><button key={tab} type="button" aria-pressed={division===tab} className={division===tab?"selected":""} disabled={loadingVargas} onClick={()=>onDivision(tab)}>{tab}</button>)}</div>
      {loadingVargas && division!=="D1"?<div className="studio-notice" role="status">Calculating divisional charts…</div>:vargaError&&division!=="D1"?<div role="alert" className="studio-error">{vargaError}<button type="button" className="quiet-button" onClick={()=>onDivision(division)}>Retry</button></div>:<div className="chart-layout"><ChartBoard title={division==="D1"?"D1 · Rashi":division} placements={placements} houseSigns={division==="D1"?chart.house_signs:{}} wholeSign={true}/><div className="chart-key"><h3>{division==="D1"?"Natal placements":division+" placements"}</h3>{placements.length?<PlacementTable placements={placements}/>:<p className="studio-notice">No verified placements were returned for {division}.</p>}{division!=="D1"&&typeof div.method==="string"&&<p className="subtle">{div.method}</p>}</div></div>}
      {division==="D1"&&<p className="subtle">{chart.calculation_settings?.zodiac} zodiac · {chart.calculation_settings?.ayanamsha} ayanamsha · {chart.calculation_settings?.house_system} houses{context.birth_details?.timezone?' · '+context.birth_details.timezone:''}</p>}
    </section>
    <section className="studio-card"><div className="section-head"><div><h2>Natal planetary details</h2><p>Signs, Nakshatras and Padas from the deterministic engine.</p></div></div><div className="studio-table-scroll"><table className="studio-table"><thead><tr><th>Planet</th><th>Sign</th><th>Nakshatra</th><th>Pada</th><th>Degree</th><th>House</th></tr></thead><tbody>{Object.entries(chart.planets).map(([planet,p])=><tr key={planet}><td><strong>{planet}</strong>{p.retrograde?" ℞":""}</td><td>{p.sign}</td><td>{p.nakshatra}</td><td>{p.pada}</td><td>{p.degrees_in_sign}°</td><td>{p.whole_sign_house??"—"}</td></tr>)}</tbody></table></div></section>
  </div>;
}
type Period={lord:string;start:string;end:string};
function PeriodCard({label,period}:{label:string;period?:Period|null}) {
  const start=period?Date.parse(period.start):NaN;
  const end=period?Date.parse(period.end):NaN;
  const now=Date.now();
  const elapsed=Number.isFinite(start)&&Number.isFinite(end)&&end>start&&now>=start&&now<=end?Math.round((now-start)/(end-start)*100):null;
  return <div className="period-card"><div className="period-head"><div><span>{label}</span><strong>{period?.lord??"Unavailable"}</strong></div><span className="period-icon" aria-hidden="true">◴</span></div>{period&&<><div className="period-dates"><span>{day(period.start)}</span><span>{day(period.end)}</span></div>{elapsed!==null&&<><div className="period-track" aria-label={elapsed+" percent elapsed"}><div style={{width:elapsed+"%"}}/></div><small>{elapsed}% of calculated interval elapsed</small></>}<details className="exact-time"><summary>Exact boundaries</summary><small>{period.start}<br/>{period.end} (exclusive)</small></details></>}</div>;
}
export function DashaView({context}:{context:ChartContext}) {
  return <div className="studio-stack"><div className="section-head"><div><h2>Vimshottari Dasha</h2><p>Calculated major, sub- and sub-sub-periods.</p></div></div><div className="period-grid"><PeriodCard label="Mahadasha" period={context.current_mahadasha}/><PeriodCard label="Antardasha" period={context.current_antardasha?{...context.current_antardasha,lord:context.current_antardasha.antardasha_lord}:null}/><PeriodCard label="Pratyantardasha" period={context.current_pratyantardasha?{...context.current_pratyantardasha,lord:context.current_pratyantardasha.pratyantardasha_lord}:null}/></div><section className="studio-card"><h2>Birth periods</h2><div className="period-grid birth-periods"><PeriodCard label="Mahadasha at birth" period={context.birth_mahadasha}/><PeriodCard label="Antardasha at birth" period={context.birth_antardasha?{...context.birth_antardasha,lord:context.birth_antardasha.antardasha_lord}:null}/></div></section><p className="subtle">Period dates are calculated intervals, not guaranteed event dates. Display dates use the local calendar in the returned record.</p></div>;
}
function DataView({value,depth=0}:{value:unknown;depth?:number}) {
  if (depth>5) return <p className="subtle">Expand calculated source data for additional detail.</p>;
  if(Array.isArray(value)){
    if(!value.length)return <p className="subtle">No entries returned.</p>;
    if(value.every(v=>v!==null&&typeof v==="object"&&!Array.isArray(v))){
      const rows=value.map(record);
      const keys=[...new Set(rows.flatMap(Object.keys))];
      const columns=keys.filter(k=>rows.every(r=>r[k]===null||r[k]===undefined||typeof r[k]!=="object")).slice(0,10);
      if(columns.length>0)return <div className="studio-table-scroll"><table className="studio-table"><thead><tr>{columns.map(k=><th key={k}>{pretty(k)}</th>)}</tr></thead><tbody>{rows.slice(0,120).map((r,i)=><tr key={i}>{columns.map(k=><td key={k}>{scalar(r[k])}</td>)}</tr>)}</tbody></table>{rows.length>120&&<p className="subtle">Showing 120 of {rows.length} rows. Full response below.</p>}</div>;
    }
    return <div className="data-list">{value.slice(0,120).map((v,i)=><div key={i}><DataView value={v} depth={depth+1}/></div>)}</div>;
  }
  if(value!==null&&typeof value==="object"){
    const entries=Object.entries(record(value));
    const leaves=entries.filter(([,v])=>v===null||typeof v!=="object");
    const complex=entries.filter(([,v])=>v!==null&&typeof v==="object");
    return <div className="data-structure">{leaves.length>0&&<dl className="data-pairs">{leaves.map(([k,v])=><div key={k}><dt>{pretty(k)}</dt><dd>{scalar(v)}</dd></div>)}</dl>}{complex.map(([k,v])=><details key={k} open={depth<1}><summary>{pretty(k)}</summary><DataView value={v} depth={depth+1}/></details>)}</div>;
  }
  return <p>{scalar(value)}</p>;
}
export function ToolView({active,data,loading,error,onRun}:{active:ToolKey|null;data:unknown;loading:boolean;error:string;onRun:(key:ToolKey)=>void}) {
  return <div className="studio-stack"><div className="section-head"><div><h2>Reading tools</h2><p>Calculate with your saved profile. These tools do not use an AI reading request.</p></div></div><div className="tool-grid">{toolCatalog.map(tool=><button type="button" key={tool.key} className={"tool-tile"+(active===tool.key?" selected":"")} disabled={loading} onClick={()=>onRun(tool.key)}><span className="tool-glyph" aria-hidden="true">{tool.glyph}</span><span><strong>{tool.title}</strong><small>{tool.detail}</small></span><span aria-hidden="true">→</span></button>)}</div>
    {loading&&<div className="studio-card studio-notice" role="status"><span className="loading-dot"/> Calculating {toolCatalog.find(t=>t.key===active)?.title}…</div>}
    {error&&<div className="studio-error" role="alert">{error}</div>}
    {active&&data!=null&&!loading&&<section className="studio-card tool-output"><div className="section-head"><div><h2>{toolCatalog.find(t=>t.key===active)?.title}</h2><p>Calculated result</p></div><button className="quiet-button" type="button" onClick={()=>onRun(active)}>Recalculate</button></div>
    {active==="vargas"&&getDivisions(data).length>0?<div className="varga-output">{getDivisions(data).map(([key,v])=>{const d=record(v);const rows=divPlacements(d);return <details key={key}><summary>{key}</summary><ChartBoard title={key} placements={rows} wholeSign={true}/><PlacementTable placements={rows}/><DataView value={d}/></details>;})}</div>:<DataView value={data}/>}
    <details className="raw-source"><summary>View complete calculated response</summary><pre>{JSON.stringify(data,null,2)}</pre></details></section>}
  </div>;
}
