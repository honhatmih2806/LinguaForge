import {useCallback, useEffect, useRef, useState} from 'react'
import {ArrowLeft, ArrowRight, Check, Flag, PartyPopper} from 'lucide-react'
import {api, directions, kindNames} from './api'
import type {Answer, ExamResult, Feedback, Question, Session} from './api'
import {AnswerInput, AnswerText} from './Exercise'
import {useVoice} from './hooks'
import EnglishMeaning from './Translation'
import WordText from './WordText'
import {dictionaryOpen} from './DictionaryModal'
import FlashcardSetup from './FlashcardSetup'
import type {FlashOptions} from './FlashcardSetup'
import {useCountdown} from './useCountdown'

export default function Study({direction, kind, newLimit, mode, furigana, level='N5', type='', source='', lesson='', done, notify}: {direction: string; kind: string; newLimit: number; mode: string; furigana: boolean; level?:string; type?:string; source?:string;lesson?:string; done: () => void; notify: (s:string) => void}) {
  const [queue, setQueue] = useState<Question[] | null>(null)
  const configured=kind==='flashcard'&&mode==='study'
  const [options,setOptions]=useState<FlashOptions|null>(null)
  const [paused,setPaused]=useState(dictionaryOpen)
  const [notice,setNotice]=useState('')
  const [rated,setRated]=useState(0),[remembered,setRemembered]=useState(0)
  const [index, setIndex] = useState(0)
  const [feedback, setFeedback] = useState<Feedback | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [completed, setCompleted] = useState(false)
  const [correct, setCorrect] = useState(0)
  const [examAnswers, setExamAnswers] = useState<{question_id:number; answer:Answer; ms:number}[]>([])
  const [examResult, setExamResult] = useState<ExamResult | null>(null)
  const retried = useRef(new Set<number>())
  const started = useRef(Date.now())
  const lookupStarted=useRef<number|null>(null)
  const isExam = mode !== 'study'
  const hasVoice = !!useVoice()
  const [initialCount, setInitialCount] = useState(0)
  const lock = useRef(false)
  useEffect(() => {
    if(configured&&!options)return
    let active = true
    const url = configured&&options?`/study-session?${new URLSearchParams({count:String(options.count),direction:options.direction,pool:options.pool,topic:options.topic,level,type,source,lesson})}`:isExam ? `/exam?mode=${mode}&include_audio=${hasVoice}&level=${level}` : `/session/today?new_limit=${newLimit}&direction=${direction}&kind=${kind}&include_audio=${hasVoice}&level=${level}&type=${type}&source=${source}&lesson=${lesson}`
    api<Session&{notice?:string}>(url).then(data => {if (active) {setQueue(data.questions);setNotice(data.notice||''); setInitialCount(data.questions.length); started.current = Date.now()}}).catch(e => {if (active) setError(e.message)})
    return () => {active = false; if ('speechSynthesis' in window) speechSynthesis.cancel()}
  }, [direction, kind, newLimit, isExam, mode, hasVoice, level, type, source, lesson,configured,options])
  useEffect(()=>{const changed=()=>{const open=dictionaryOpen();setPaused(open);if(open&&lookupStarted.current===null)lookupStarted.current=Date.now();if(!open&&lookupStarted.current!==null){started.current+=Date.now()-lookupStarted.current;lookupStarted.current=null}};window.addEventListener('linguaforge:dictionary',changed);return()=>window.removeEventListener('linguaforge:dictionary',changed)},[])
  const q = queue?.[index]
  const submit = useCallback(async (answer: Answer) => {
    if (!q || lock.current || feedback) return
    lock.current = true; setBusy(true); setError('')
    try {
      const body = {question_id:q.id, answer, ms:Math.min(Date.now()-started.current,86400000)}
      if (isExam) {
        const answers = [...examAnswers,body]
        if (index === queue!.length-1) {setExamResult(await api<ExamResult>('/exam','POST',{mode,answers})); setCompleted(true)}
        else {setExamAnswers(answers); setIndex(index+1); started.current = Date.now()}
      } else {
        const result = await api<Feedback>('/answers','POST',body)
        setFeedback(result)
        if (result.correct) setCorrect(c => c+1)
      }
    } catch(e) {setError((e as Error).message)} finally {lock.current = false; setBusy(false)}
  }, [q, feedback, isExam, examAnswers, index, queue, mode])
  const rate = useCallback(async (rating: number) => {
    if (!q || !feedback || lock.current) return
    lock.current = true; setBusy(true); setError('')
    try {
      await api('/reviews','POST',{item_id:q.item_id,direction:q.direction,rating,log_id:feedback.log_id})
      setRated(n=>n+1);if(rating>1)setRemembered(n=>n+1)
      let updated = queue!
      if (!configured&&(feedback.correct === false || rating === 1) && !retried.current.has(q.id)) {
        retried.current.add(q.id); updated = [...queue!,q]; setQueue(updated)
      }
      if (index+1 >= updated.length) setCompleted(true)
      else {setIndex(i => i+1); setFeedback(null); started.current=Date.now()}
    } catch(e) {setError((e as Error).message)} finally {lock.current=false; setBusy(false)}
  }, [q, feedback, queue, index,configured])
  const cardLeft=useCountdown(options?.timer==='card'?options.seconds:null,q?`${q.id}-${index}`:'waiting',()=>{if(q&&!feedback&&!busy)void submit('')},paused||!q||!!feedback||busy||completed)
  const totalLeft=useCountdown(options?.timer==='total'?options.seconds:null,'session',()=>setCompleted(true),paused||!queue||completed)
  useEffect(() => {
    const keydown = (event: KeyboardEvent) => {
      if(dictionaryOpen())return
      if (event.isComposing || event.repeat || ['INPUT','TEXTAREA','SELECT','BUTTON'].includes((event.target as HTMLElement).tagName)) return
      if (event.code === 'Space' && q?.kind === 'flashcard' && !feedback) {event.preventDefault(); void submit('')}
      if (feedback && ['1','2','3','4'].includes(event.key)) {event.preventDefault(); void rate(Number(event.key))}
    }
    window.addEventListener('keydown',keydown)
    return () => window.removeEventListener('keydown',keydown)
  }, [feedback,q,submit,rate])
  if(configured&&!options)return <FlashcardSetup level={level} start={setOptions} cancel={done}/>
  if (completed || queue?.length === 0) return <div className="study-complete panel"><div className="complete-icon"><PartyPopper size={34}/></div><span className="eyebrow">ONE STEP FORWARD</span><h2>{queue?.length === 0 ? 'Your deck is clear.' : 'A little better than yesterday.'}</h2><p>{queue?.length === 0 ? (notice||'No approved questions are available for this selection. Try another exercise or approve questions in Create.') : configured ? `Completed ${rated} / ${initialCount} cards. Self-rated: ${remembered} remembered, ${rated-remembered} to review. Unfinished cards are not counted as incorrect.` : isExam ? `${examResult?.score} / ${examResult?.total} correct. ${examResult?.recommendation}` : `You completed ${queue?.length} reviews${correct ? ` with ${correct} correct exercise answers` : ''}. Your next reviews are scheduled.`}</p>
    {examResult && <div className="exam-results">{examResult.results.map((r,i) => <div key={r.question_id} className={r.correct ? 'result correct' : 'result incorrect'}><strong>{i+1}. {r.correct ? 'Correct' : 'Review this one'}</strong><AnswerText answers={r.answers}/><p>{r.explanation}</p></div>)}</div>}
    <button className="button primary" onClick={done}>Back to today <ArrowRight size={17}/></button></div>
  return <div className="study-wrap">
    <div className="row between"><button className="text-button" onClick={done}><ArrowLeft size={17}/> Leave session</button><span className="muted">{isExam ? 'Assessment' : configured&&options ? options.direction==='mixed'?"Mixed directions":directions[options.direction] : directions[direction]} · {index+1} / {queue?.length || '…'}</span></div>
    <div className="progress-track"><span style={{width:`${queue?.length ? index/queue.length*100 : 0}%`}}/></div>
    {error && <div className="error" role="alert">{error}</div>}
    {!queue && !error && <div className="panel empty">Preparing your session…</div>}
    {notice&&<p className="notice">{notice}</p>}{configured&&(cardLeft!==null||totalLeft!==null)&&<p className="study-timer" role="timer" aria-label="Flashcard timer">{paused?"Paused for dictionary lookup":options?.timer==='card'?`Card time: ${cardLeft}s`:`Session time: ${totalLeft}s`}</p>}
    {q && <div className="study-card panel" key={`${q.id}-${index}`}><div className="row between"><span className="tag">{kindNames[q.kind]}</span><span className="small muted">{level} · {index < initialCount ? 'Practice' : 'Try again'}</span></div>
      <span className="eyebrow study-label">{q.kind === 'flashcard' ? (q.direction === 'reading' ? 'HOW DO YOU READ THIS?' : 'WHAT DOES THIS MEAN?') : kindNames[q.kind].toUpperCase()}</span>
      <h2 className={`question-prompt ${['flashcard','typing','mcq'].includes(q.kind) ? 'large-ja' : ''}`} lang={q.direction === 'en_ja' && ['flashcard','typing','mcq'].includes(q.kind) ? 'en' : 'ja'}>{q.kind === 'dictation' ? 'Listen & write' : <WordText text={q.prompt} lang={q.direction==='en_ja'?'en':'ja'}/>}</h2>
      {furigana && q.metadata.reading && <p className="muted small" lang="ja">{q.metadata.reading.split('|').join(' ・ ')}</p>}
      {q.metadata.hint && <p className="muted"><EnglishMeaning text={q.metadata.hint}/></p>}
      {q.direction==='en_ja'&&['flashcard','typing','mcq'].includes(q.kind)&&<EnglishMeaning text={q.prompt} buttonOnly/>}
      {!feedback ? <AnswerInput question={q} onSubmit={submit} disabled={busy}/> : <div className={`feedback ${feedback.correct === false ? 'incorrect' : 'correct'}`}><span className="eyebrow">{feedback.correct === null ? 'THE ANSWER' : feedback.correct ? '✓ WELL DONE' : 'LET’S REMEMBER THIS'}</span><AnswerText answers={feedback.answers}/><p className="explanation">{feedback.explanation}</p></div>}
      {feedback && <><p className="small muted">How well did you remember?</p><div className="ratings">{['Again','Hard','Good','Easy'].map((label,i) => <button key={label} disabled={busy} onClick={() => rate(i+1)} className={`rating rating-${i+1}`}><span>{label}</span><kbd>{i+1}</kbd></button>)}</div></>}
      <div className="study-footer"><span className="small muted"><Check size={13}/> Saved on this device</span><button className="text-button small" disabled={busy} onClick={async () => {try {await api(`/questions/${q.id}`,'PATCH',{status:'draft'}); notify('Question reported and returned to the draft queue.'); if (index+1 >= queue!.length) setCompleted(true); else {setIndex(i=>i+1);setFeedback(null)}} catch(e) {setError((e as Error).message)}}}><Flag size={13}/> Report question</button></div>
    </div>}
  </div>
}
