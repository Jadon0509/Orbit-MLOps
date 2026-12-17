import React, {useState} from 'react'
import {createRoot} from 'react-dom/client'

const styles = `
*{box-sizing:border-box}
body{margin:0;background:#090f19;color:#f3f6fb;font:16px/1.5 system-ui,sans-serif}
main{max-width:1160px;margin:auto;padding:20px 4vw}
header,footer,.row,nav,.actions{display:flex;align-items:center;flex-wrap:wrap;justify-content:space-between;gap:12px}
header,footer{font:13px monospace;color:#a7b9ce;padding:16px 0}
header{border-bottom:1px solid #253347}
a,small,b{color:var(--accent)}
a{text-underline-offset:4px}
small{font:600 12px monospace;letter-spacing:1.5px;text-transform:uppercase}
h1{font-size:clamp(40px,6vw,74px);margin:0;letter-spacing:-.06em;line-height:1.16}
h2{font-size:21px;margin:6px 0 10px}
.hero{padding:30px 0;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap}
.path{display:flex;flex-wrap:wrap;gap:14px;font:13px monospace}
.path span{border-top:2px solid var(--accent);padding:9px 0}
nav,.actions{justify-content:flex-start;gap:7px}
button{border:1px solid #304059;border-radius:8px;background:#151f2e;color:#cbd7e6;padding:10px 14px;font:600 14px system-ui;cursor:pointer}
button[aria-pressed=true],button:hover,.run{color:#07121b;background:var(--accent);border-color:var(--accent)}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:20px 0}
article,aside,section{background:#121c2a;border:1px solid #29384e;border-radius:15px;padding:20px;overflow-wrap:anywhere;min-width:0}
strong{display:block;font-size:clamp(20px,3vw,34px);letter-spacing:-.035em}
.columns{display:grid;grid-template-columns: minmax(0,2fr) minmax(0,3fr);gap:14px}
p,summary{color:#b6c5da;margin:8px 0 14px}
figure{margin:0 0 14px}
figure:last-child{margin-bottom:0}
figure p{font-size:14px;margin:3px 0 8px}
.track{height:6px;background:#2b3a52;border-radius:10px}
.track div{height:100%;border-radius:10px;background:var(--accent);animation:grow .45s ease;transform-origin:left}
@keyframes grow{from{transform:scaleX(0)}}
pre,textarea{background:#080f19;color:#d8e8f7;white-space:pre-wrap;overflow-wrap:anywhere;width:100%;padding:12px;border:1px solid #32455b;border-radius:8px}
textarea{height:140px}
summary{cursor:pointer}
details{margin-top:16px}
@media(max-width:740px){.grid{grid-template-columns:1fr 1fr}.columns{grid-template-columns:1fr}article,aside,section{padding:14px}.path{gap:8px}small{letter-spacing:.5px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
`

function Dashboard({data}){
  const {title,tag,stages,results,local}=data
  const [selected,select]=useState(Object.keys(results)[0])
  const [live,setLive]=useState(null)
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const [repo,accent,initial]={
    Atlas:['Atlas-RAG','#79e7ce',{question:'How many annual leave days do I get?'}],
    Sentinel:['Sentinel-Log-Analytics','#ffbc78',{view:'review'}],
    Orbit:['Orbit-MLOps','#b4adff',{action:'evaluate'}]
  }[title]
  const [input,edit]=useState(JSON.stringify(initial,null,2))
  const result=live || results[selected]
  const url='https://github.com/Jadon0509/'+repo
  async function execute(){
    setBusy(true);setError('')
    try{
      const response=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(JSON.parse(input))})
      const body=await response.json()
      if(!response.ok) throw Error(body.detail)
      setLive(body)
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  return <main style={{'--accent':accent}}>
    <style>{styles}</style>
    <header><a href="https://jadon0509.github.io/">Harshit Singh Jadon</a>
      <span>{live?'LOCAL API RESULT':'RECORDED PYTHON OUTPUT'}</span><a href={url}>Source code ↗</a></header>
    <div className="hero"><div><small>{tag}</small><h1>{title}</h1></div>
      <div className="path">{stages.map((s,i)=><span key={s}>0{i+1} {s}</span>)}</div></div>
    <nav aria-label="Example runs">{Object.keys(results).map(k=><button key={k} disabled={busy} aria-pressed={!live && selected===k}
      onClick={()=>{setLive(null);select(k);setError('')}}>{k}</button>)}</nav>
    <div key={selected} aria-live="polite">
      <div className="grid">{Object.entries(result.stats).map(([k,v])=><article key={k}><small>{k}</small><strong>{v}</strong></article>)}</div>
      <div className="columns"><aside><small>{live?'Inference':selected}</small><h2>{result.title}</h2>
        {result.query&&<b>{result.query}</b>}<p>{result.summary}</p>
        {typeof result.correct==='boolean'&&<p>Fixture check · {result.correct?'Matched':'Mismatch'} · Expected {result.expected||'abstention'}</p>}
        <details><summary>Inspect result JSON</summary><pre>{JSON.stringify(result,null,2)}</pre></details>
        {local&&<details><summary>Run a local API request</summary>
          <textarea aria-label="Request JSON" value={input} onChange={e=>edit(e.target.value)}/>
          <div className="actions"><button className="run" disabled={busy} onClick={execute}>{busy?'Processing…':'Run request'}</button><a href="/docs">API docs</a></div>
          <p role="alert">{error}</p></details>}
      </aside>
      <section>{result.rows.length===0&&<p>No supporting records.</p>}
        {result.rows.map(([label,detail,value],i)=><figure key={i}>
          <div className="row"><span>{label}</span>{typeof value==='number'&&<b>{(value*100).toFixed(1)}%</b>}</div>
          <p>{detail}</p>{typeof value==='number'&&<div className="track"><div style={{width:(100*value)+'%'}}/></div>}
        </figure>)}
      </section></div>
    </div>
    <footer><span>{title==='Atlas'?'Bars · normalized fusion score':title==='Sentinel'?'Bars · percentile or evaluation metric':'Bars · macro F1 or KS distance'}</span>
    {!local&&<a href="./walkthrough.webm">Watch walkthrough</a>}<a href="./results.json">Example data</a></footer>
  </main>
}
fetch('./results.json').then(r=>r.json()).then(data=>createRoot(document.getElementById('root')).render(<Dashboard data={data}/>))
