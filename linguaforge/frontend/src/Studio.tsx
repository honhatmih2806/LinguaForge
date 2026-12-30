import {useEffect,useRef,useState} from 'react'
import {Check, ChevronDown, Download, FileUp, Sparkles, X} from 'lucide-react'
import {api, directions, kindNames} from './api'
import type {Item,Question} from './api'
import {useData} from './hooks'
import MarkdownImport from './MarkdownImport'

type ImportResult={imported:number;errors:{line:number;message:string}[]}
export default function Studio({notify,refresh,level='N5'}:{notify:(s:string)=>void;refresh:()=>void;level?:string}) {
  const [revision,setRevision]=useState(0)
  const {data:items}=useData<Item[]>(`/items?level=${level}`,revision)
  const [status,setStatus]=useState('draft')
  const [offset,setOffset]=useState(0)
  useEffect(()=>setOffset(0),[status,level])
  const {data:questions,error}=useData<Question[]>(`/questions?status=${status}&level=${level}&limit=50&offset=${offset}`,revision)
  const [ids,setIds]=useState<number[]>([])
  const [kind,setKind]=useState('mcq')
  const [direction,setDirection]=useState('ja_en')
  const [busy,setBusy]=useState(false)
  const [result,setResult]=useState<ImportResult|null>(null)
  const [errors,setErrors]=useState<string[]>([])
  const fileInput=useRef<HTMLInputElement>(null)
  const reload=()=>{setRevision(r=>r+1);refresh()}
  async function importFile(file:File) {
    setBusy(true);setErrors([])
    try {const form=new FormData();form.append('file',file);const res=await api<ImportResult>('/import','POST',form);setResult(res);reload();notify(`${res.imported} items added to your library.`)} catch(e){setErrors([(e as Error).message])}finally{setBusy(false);if(fileInput.current)fileInput.current.value=''}
  }
  async function generateQuestions() {
    setBusy(true);setErrors([])
    try {const res=await api<{generated:Question[];errors:{item_id:number;kind:string;message:string}[]}>('/questions/generate','POST',{item_ids:ids,kinds:[kind],direction});setErrors(res.errors.map(e=>`Item ${e.item_id}: ${e.message}`));reload();notify(`${res.generated.length} questions are ready for review.`)}catch(e){setErrors([(e as Error).message])}finally{setBusy(false)}
  }
  async function update(q:Question,changes:unknown) {await api(`/questions/${q.id}`,'PATCH',changes);reload()}
  return <><div className="page-heading"><div><span className="eyebrow">MAKE IT YOUR OWN</span><h1>A workshop for learning.</h1><p>Bring your words. Build exercises. Review before you study.</p></div></div>
    <MarkdownImport notify={notify} refresh={reload}/>
    <div className="studio-grid"><section className="panel import-panel"><span className="step-number">01</span><h2>Bring your vocabulary</h2><p className="muted">Import a UTF-8 CSV with vocabulary, kanji, or grammar. Existing items are safely skipped.</p>
      <input hidden ref={fileInput} type="file" accept=".csv,text/csv" aria-label="Import CSV" onChange={e=>{if(e.target.files?.[0])void importFile(e.target.files[0])}}/>
      <button className="upload-zone" disabled={busy} onClick={()=>fileInput.current?.click()} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();if(!busy&&e.dataTransfer.files[0])void importFile(e.dataTransfer.files[0])}}><FileUp size={30}/><strong>{busy?'Working…':'Drop your CSV here'}</strong><span>or click to browse · up to 5 MB</span></button>
      <a className="text-button small" href="/seed.csv" download><Download size={15}/> Download example CSV</a>
      {result && <div className="import-result" role="status"><strong>{result.imported} items imported</strong>{result.errors.map((e,i)=><p className="small" key={i}>Line {e.line}: {e.message}</p>)}</div>}
    </section><section className="panel generator-panel"><span className="step-number">02</span><h2>Turn words into practice</h2><p className="muted">Choose items and a format. Every generated question starts as a draft.</p>
      <div className="form-grid"><label>Exercise<select aria-label="Exercise" value={kind} onChange={e=>setKind(e.target.value)}>{Object.entries(kindNames).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select></label><label>Direction<select aria-label="Direction" value={direction} onChange={e=>setDirection(e.target.value)}>{Object.entries(directions).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select></label></div>
      <details className="item-picker"><summary>{ids.length ? `${ids.length} items selected`:'Choose study items'}<ChevronDown size={16}/></summary><label className="check-row"><input type="checkbox" checked={!!items?.length&&ids.length===items.length} onChange={e=>setIds(e.target.checked?items?.map(i=>i.id)||[]:[])}/> Select all</label><div>{items?.map(i=><label key={i.id} className="check-row"><input type="checkbox" checked={ids.includes(i.id)} onChange={e=>setIds(e.target.checked?[...ids,i.id]:ids.filter(id=>id!==i.id))}/><span lang="ja">{i.japanese}</span><span className="muted small">{i.english}</span></label>)}</div></details>
      <button className="button primary" disabled={busy||!ids.length} onClick={generateQuestions}><Sparkles size={17}/> Generate drafts</button>
    </section></div>
    {(errors.length>0||error)&&<div className="error" role="alert">{error}{errors.map((e,i)=><p key={i}>{e}</p>)}</div>}
    <div className="section-heading"><div><span className="eyebrow">QUALITY BEFORE QUANTITY</span><h2>Question review</h2></div><select aria-label="Question status" value={status} onChange={e=>setStatus(e.target.value)}><option value="draft">Drafts</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select></div>
    {!questions?.length && <div className="panel empty"><Check size={26}/><h3>{status==='draft'?'Your review queue is clear.':'No questions here yet.'}</h3><p>Generate exercises above to add them to your review queue.</p></div>}
    <div className="review-list">{questions?.map(q=><QuestionEditor key={q.id} q={q} update={changes=>update(q,changes)} notify={notify}/>)}</div>
    {(offset>0||(questions?.length||0)>=50)&&<div className="pagination"><button className="button" disabled={offset===0} onClick={()=>setOffset(Math.max(0,offset-50))}>← Previous</button><span className="small muted">Page {Math.floor(offset/50)+1}</span><button className="button" disabled={(questions?.length||0)<50} onClick={()=>setOffset(offset+50)}>Next →</button></div>}
  </>
}

function QuestionEditor({q,update,notify}:{q:Question;update:(changes:unknown)=>Promise<void>;notify:(s:string)=>void}) {
  const [editing,setEditing]=useState(false)
  const [prompt,setPrompt]=useState(q.prompt)
  const [answers,setAnswers]=useState(q.answers?.join('\n')||'')
  const [choices,setChoices]=useState(q.choices.join('\n'))
  const [explanation,setExplanation]=useState(q.explanation||'')
  const [busy,setBusy]=useState(false)
  async function save(status?:string) {
    setBusy(true)
    try {await update({prompt,answers:answers.split('\n').filter(Boolean),choices:choices.split('\n').filter(Boolean),explanation,...(status?{status}:{})});setEditing(false);notify(status==='approved'?'Question approved for study.':'Question saved.')}catch(e){notify((e as Error).message)}finally{setBusy(false)}
  }
  return <article className="panel question-review"><div className="row between wrap"><div className="row"><span className="tag">{kindNames[q.kind]}</span><span className="small muted" lang="ja">{q.japanese} · #{q.id}</span></div><span className={`type-tag ${q.status}`}>{q.status}</span></div>
    {editing ? <div className="edit-fields"><label>Prompt<textarea value={prompt} onChange={e=>setPrompt(e.target.value)}/></label><label>Accepted answers (one per line)<textarea value={answers} onChange={e=>setAnswers(e.target.value)}/></label>{q.choices.length>0&&<label>Choices / fragments (one per line)<textarea value={choices} onChange={e=>setChoices(e.target.value)}/></label>}<label>Explanation<textarea value={explanation} onChange={e=>setExplanation(e.target.value)}/></label></div> : <><h3 lang="ja">{q.prompt}</h3>{q.choices.length>0&&<div className="fragments">{q.choices.map((c,i)=><span key={i} lang="ja">{c}</span>)}</div>}<p className="small"><strong>Answer: </strong><span lang="ja">{q.answers?.join(' / ')}</span></p><p className="small muted explanation">{q.explanation}</p></>}
    <div className="row wrap"><button className="button small" disabled={busy} onClick={()=>editing?void save():setEditing(true)}>{editing?'Save changes':'Edit question'}</button>{q.status!=='approved'&&<button className="button primary small" disabled={busy} onClick={()=>save('approved')}><Check size={15}/> Approve</button>}{q.status!=='rejected'&&<button className="text-button small" disabled={busy} onClick={()=>save('rejected')}><X size={15}/> Reject</button>}{editing&&<button className="text-button small" onClick={()=>setEditing(false)}>Cancel</button>}</div>
  </article>
}
