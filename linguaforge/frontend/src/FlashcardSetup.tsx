import {useState} from 'react'
import {useData} from './hooks'
export type FlashOptions={count:number;direction:'ja_en'|'en_ja'|'mixed';pool:'due'|'new'|'wrong'|'topic';topic:string;timer:'none'|'card'|'total';seconds:number}
export default function FlashcardSetup({level,start,cancel}:{level:string;start:(options:FlashOptions)=>void;cancel:()=>void}){
  const [count,setCount]=useState(10),[direction,setDirection]=useState<FlashOptions['direction']>('ja_en'),[pool,setPool]=useState<FlashOptions['pool']>('due'),[topic,setTopic]=useState(''),[time,setTime]=useState('none')
  const {data:topics}=useData<string[]>(`/study-session/topics?level=${level}`)
  const valid=Number.isInteger(count)&&count>=1&&count<=500&&(pool!=='topic'||!!topic)
  return <section className="panel flash-setup"><span className="eyebrow">BEFORE YOU START · {level}</span><h1>Flashcard settings</h1><div className="form-grid">
    <label>Word count<input aria-label="Flashcard word count" type="number" min={1} max={500} value={count} onChange={e=>setCount(Number(e.target.value))}/></label><div className="row wrap">{[5,10,20,50].map(n=><button className={`button small ${count===n?'primary':''}`} key={n} onClick={()=>setCount(n)}>{n}</button>)}</div>
    <label>Time<select aria-label="Flashcard time" value={time} onChange={e=>setTime(e.target.value)}><option value="none">Unlimited</option>{[5,10,20].map(n=><option key={n} value={`card:${n}`}>{n} seconds per card</option>)}<option value="total:300">5 minutes total</option><option value="total:600">10 minutes total</option></select></label>
    <label>Direction<select aria-label="Flashcard direction" value={direction} onChange={e=>setDirection(e.target.value as FlashOptions['direction'])}><option value="ja_en">Japanese → English</option><option value="en_ja">English → Japanese</option><option value="mixed">Mixed directions</option></select></label>
    <label>Source<select aria-label="Flashcard session source" value={pool} onChange={e=>setPool(e.target.value as FlashOptions['pool'])}><option value="due">Due cards</option><option value="new">New words</option><option value="wrong">Previously incorrect</option><option value="topic">Topic</option></select></label>
    {pool==='topic'&&<label>Topic<select aria-label="Flashcard topic" value={topic} onChange={e=>setTopic(e.target.value)}><option value="">Choose a topic</option>{topics?.map(t=><option key={t}>{t}</option>)}</select></label>}</div>
    <p className="small muted">If fewer words match, use those available and show a notice. A card timeout only reveals the answer; you rate it yourself. Timers pause during dictionary lookup.</p><div className="row wrap"><button className="button primary" disabled={!valid} onClick={()=>start({count,direction,pool,topic,timer:time==='none'?'none':time.startsWith('card')?'card':'total',seconds:time==='none'?0:Number(time.split(':')[1])})}>Start flashcards</button><button className="button" onClick={cancel}>Go back</button></div></section>
}
