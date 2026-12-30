import {useEffect,useRef,useState} from 'react'
import {ArrowLeft,ArrowRight,Check,ClipboardList,Clock3,ExternalLink,FileUp} from 'lucide-react'
import {api,kindNames} from './api'
import type {Answer,ExamResult,ExamSet,Question} from './api'
import {useData} from './hooks'
import {AnswerInput,AnswerText} from './Exercise'
import EnglishMeaning from './Translation'

export default function Exams({level,start,notify}:{level:string;start:(id:number)=>void;notify:(s:string)=>void}) {
  const [revision,setRevision]=useState(0)
  const [status,setStatus]=useState('published')
  const [busy,setBusy]=useState(false)
  const file=useRef<HTMLInputElement>(null)
  const {data:exams,error}=useData<ExamSet[]>(`/exam-sets?level=${level}&status=${status}`,revision)
  async function upload(item:File){setBusy(true);try{const form=new FormData();form.append('file',item);const res=await api<{imported:number;duplicate:boolean}>('/question-bank/import','POST',form);notify(res.duplicate?"This question bank has already been imported.":`Imported ${res.imported} draft questions. Review them in Create, then publish the test.`);setStatus('draft');setRevision(r=>r+1)}catch(e){notify((e as Error).message)}finally{setBusy(false);if(file.current)file.current.value=''}}
  async function publish(id:number){setBusy(true);try{await api(`/exam-sets/${id}/publish`,'POST');setRevision(r=>r+1);notify("Test published.");setStatus('published')}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  return <><div className="page-heading"><div><span className="eyebrow">PRACTICE TESTS · {level}</span><h1>Test yourself. Understand what comes next.</h1><p>Timed practice with scores and explanations after submission.</p></div><ClipboardList size={30}/></div>
    {error&&<p className="error">{error}</p>}
    <div className="exam-import-toolbar panel"><div className="row wrap"><button className="button" disabled={busy} onClick={()=>file.current?.click()}><FileUp size={16}/> Import JSON question bank</button><a className="text-button small" href="/question-bank/template" download>Download sample file</a><input ref={file} hidden type="file" accept=".json,application/json" aria-label="Import question bank" onChange={e=>{if(e.target.files?.[0])void upload(e.target.files[0])}}/></div><select aria-label="Test status" value={status} onChange={e=>setStatus(e.target.value)}><option value="published">Published tests</option><option value="draft">Draft tests awaiting review</option></select></div>
    <div className="exam-set-grid">{exams?.map(exam=><article className="panel exam-set-card" key={exam.id}><div className="row between"><span className="tag">{exam.level}</span><ClipboardList size={21}/></div><h2>{exam.title}</h2><p className="small muted">{exam.description}</p><div className="row exam-meta"><span><Check size={14}/> {exam.question_count} questions</span><span><Clock3 size={14}/> {exam.minutes} minutes</span></div>{status==='published'?<button className="button primary" onClick={()=>start(exam.id)}>Start test <ArrowRight size={16}/></button>:<button className="button primary" disabled={busy} onClick={()=>publish(exam.id)}>Publish reviewed questions</button>}</article>)}</div>
    {exams?.length===0&&<div className="panel empty"><h3>No tests for this level yet.</h3><p>You can still work through imported exam files in Books &amp; Workbooks.</p></div>}
    <section className="panel prose resource-section"><h2>Official samples &amp; book exercises</h2><p>The tests above are generated from open data, not official JLPT papers, and have no JLPT score conversion. For official samples or complete book exercises, import a permitted PDF in Books &amp; Workbooks and save your answers by page.</p><a className="button" href="https://www.jlpt.jp/e/samples/sampleindex.html" target="_blank" rel="noreferrer">Official JLPT sample questions <ExternalLink size={15}/></a></section>
  </>
}

type StoredDraft={answers:Record<string,Answer>;index:number;deadline:number;started:number}
export function ExamRunner({id,done}:{id:number;done:()=>void}) {
  const {data:exam,error}=useData<ExamSet&{questions:Question[]}>(`/exam-sets/${id}`)
  const [index,setIndex]=useState(0)
  const [answers,setAnswers]=useState<Record<string,Answer>>({})
  const [deadline,setDeadline]=useState(0)
  const [started,setStarted]=useState(0)
  const [now,setNow]=useState(Date.now())
  const [result,setResult]=useState<ExamResult|null>(null)
  const [busy,setBusy]=useState(false)
  const [submitError,setSubmitError]=useState('')
  const initialized=useRef(false)
  const submitRef=useRef<()=>void>(()=>{})
  const expiryAttempted=useRef(false)
  const storageKey=`lf-exam-draft-${id}`
  useEffect(()=>{
    if(!exam||initialized.current)return
    initialized.current=true
    let previous:StoredDraft|null=null
    try{previous=JSON.parse(localStorage.getItem(storageKey)||'null')}catch{/* ignore an invalid draft */}
    if(previous&&previous.started&&previous.deadline){setAnswers(previous.answers);setIndex(Math.min(previous.index,exam.questions.length-1));setDeadline(previous.deadline);setStarted(previous.started)}
    else{setStarted(Date.now());setDeadline(Date.now()+exam.minutes*60000)}
  },[exam,storageKey])
  useEffect(()=>{if(deadline&&!result)localStorage.setItem(storageKey,JSON.stringify({answers,index,deadline,started}))},[answers,index,deadline,started,result,storageKey])
  useEffect(()=>{const timer=setInterval(()=>setNow(Date.now()),500);return()=>clearInterval(timer)},[])
  async function submit(){if(!exam||busy||result)return;setBusy(true);setSubmitError('');try{const graded=await api<ExamResult>(`/exam-sets/${id}/submit`,'POST',{answers:exam.questions.map(q=>({question_id:q.id,answer:answers[q.id]??''})),elapsed_ms:Math.min(Date.now()-started,86400000)});setResult(graded);localStorage.removeItem(storageKey)}catch(e){setSubmitError((e as Error).message)}finally{setBusy(false)}}
  submitRef.current=()=>void submit()
  useEffect(()=>{if(deadline&&now>=deadline&&!result&&!busy&&!expiryAttempted.current){expiryAttempted.current=true;submitRef.current()}},[deadline,now,result,busy])
  const q=exam?.questions[index]
  const remaining=Math.max(0,Math.ceil((deadline-now)/1000))
  if(result)return <section className="panel exam-finished"><span className="eyebrow">COMPLETED</span><h1>{exam?.title}</h1><div className="exam-score">{result.score}<small> / {result.total}</small></div><p className="muted">Practice score, not an official JLPT score.</p><button className="button primary" onClick={done}>Back to tests <ArrowRight size={16}/></button><div className="exam-results">{result.results.map((r,i)=><div key={r.question_id} className={`result ${r.correct?'correct':'incorrect'}`}><strong>Question {i+1} · {r.correct?"Correct":"Review needed"}</strong><AnswerText answers={r.answers}/><p>{r.explanation}</p></div>)}</div></section>
  return <><div className="row between wrap"><button className="text-button" onClick={done}><ArrowLeft size={16}/> Save draft &amp; leave</button><span className={`exam-timer ${remaining<300?'urgent':''}`}><Clock3 size={17}/>{Math.floor(remaining/60).toString().padStart(2,'0')}:{(remaining%60).toString().padStart(2,'0')}</span></div><div className="reader-heading"><h1>{exam?.title||"Opening test…"}</h1><p className="small muted">Answers and explanations appear after submission. The timer continues while you leave the page.</p></div>
    {(error||submitError)&&<p className="error">{error||submitError}</p>}
    <div className="exam-runner-grid"><aside className="panel question-navigator"><h3>Questions</h3><div className="question-numbers">{exam?.questions.map((question,i)=><button className={`${i===index?'current':''} ${answers[question.id]!==undefined?'answered':''}`} key={question.id} onClick={()=>setIndex(i)}>{i+1}</button>)}</div><p className="small muted">{Object.keys(answers).length} / {exam?.questions.length||0} questions answered</p><button className="button primary" disabled={busy||!exam?.questions.length} onClick={submit}>{busy?"Grading…":"Submit test"}</button></aside>
    {q&&<section className="panel study-card exam-question"><div className="row between"><span className="tag">{kindNames[q.kind]}</span><span className="small muted">Question {index+1}</span></div><h2 className="question-prompt" lang="ja">{q.prompt}</h2>{q.metadata.hint&&<p className="muted"><EnglishMeaning text={q.metadata.hint}/></p>}<AnswerInput key={q.id} question={q} disabled={busy} onSubmit={answer=>{setAnswers(previous=>({...previous,[q.id]:answer}));if(index+1<(exam?.questions.length||0))setIndex(index+1)}}/>{answers[q.id]!==undefined&&<p className="small muted">Saved answer: {typeof answers[q.id]==='string'?String(answers[q.id]):"Matched pairs"}</p>}<div className="row between"><button className="text-button" disabled={index===0} onClick={()=>setIndex(index-1)}>← Previous question</button><button className="text-button" disabled={index+1>=(exam?.questions.length||0)} onClick={()=>setIndex(index+1)}>Next question →</button></div></section>}</div>
  </>
}
