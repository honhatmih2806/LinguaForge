import {useEffect, useRef, useState} from 'react'
import {Headphones, RotateCcw, Volume2} from 'lucide-react'
import type {Answer, Question} from './api'
import {speak, useVoice} from './hooks'
import EnglishMeaning from './Translation'

export function AnswerInput({question: q, onSubmit, disabled = false}: {question: Question; onSubmit: (answer: Answer) => void; disabled?: boolean}) {
  const [text, setText] = useState('')
  const [selected, setSelected] = useState<number[]>([])
  const [pairs, setPairs] = useState<Record<string,string>>({})
  const [audio, setAudio] = useState('')
  const composing = useRef(false)
  const voice = useVoice()
  useEffect(() => () => {if (audio) URL.revokeObjectURL(audio)}, [audio])
  const dictationBlocked = q.kind === 'dictation' && !voice && !audio
  if (q.kind === 'flashcard') return <button className="button primary reveal" disabled={disabled} onClick={() => onSubmit('')}>Reveal answer <kbd>Space</kbd></button>
  return <div className="exercise-input">
    {q.kind === 'dictation' && <div className="audio-panel">
      <Headphones size={28}/><p>Listen carefully. You can replay as often as you need.</p>
      {voice && <button className="button" type="button" onClick={() => speak(q.metadata.audio_text || '', voice)}><Volume2 size={17}/> Play Japanese audio</button>}
      {!voice && <p className="notice">No offline Japanese voice found. Install a Japanese system voice, or choose your own recording below.</p>}
      <label className="small">Use a local recording <input aria-label="Local recording" type="file" accept="audio/*" onChange={e => {if (e.target.files?.[0]) setAudio(URL.createObjectURL(e.target.files[0]))}}/></label>
      {audio && <audio src={audio} controls/>}
    </div>}
    {q.kind === 'mcq' ? <div className="answer-options">{q.choices.map((choice, i) => <div className="answer-option-row" key={choice}><button disabled={disabled} className="answer-option" onClick={() => onSubmit(choice)}><span>{String.fromCharCode(65+i)}</span><span lang="ja">{choice}</span></button>{q.direction==='ja_en'&&<EnglishMeaning text={choice} buttonOnly/>}</div>)}</div>
    : q.kind === 'matching' ? <form onSubmit={e => {e.preventDefault(); onSubmit(pairs)}}>
      <div className="matching">{q.metadata.left?.map(left => <label key={left.id}><span className="japanese" lang="ja">{left.text}</span><select required aria-label={`Match ${left.text}`} value={pairs[left.id] || ''} onChange={e => setPairs({...pairs, [left.id]: e.target.value})}><option value="">Choose a meaning</option>{q.metadata.right?.map(right => <option key={right} disabled={Object.entries(pairs).some(([id,v]) => id !== left.id && v === right)}>{right}</option>)}</select></label>)}</div>
      <button className="button primary" disabled={disabled}>Check pairs</button>
    </form>
    : q.kind === 'ordering' ? <div>
      <div className="sentence-builder" lang="ja" aria-label="Your sentence">{selected.length ? selected.map((index, pos) => <button disabled={disabled} key={index} onClick={() => setSelected(selected.filter((_,i) => i !== pos))}>{q.choices[index]}</button>) : <span>Tap the fragments to build your sentence</span>}</div>
      <div className="fragments" lang="ja">{q.choices.map((token, index) => <button disabled={disabled || selected.includes(index)} key={index} onClick={() => setSelected([...selected,index])}>{token}</button>)}</div>
      <div className="row"><button className="button primary" disabled={disabled || selected.length !== q.choices.length} onClick={() => onSubmit(selected.map(i => q.choices[i]).join(''))}>Check sentence</button><button className="icon-button" aria-label="Reset sentence" onClick={() => setSelected([])}><RotateCcw size={18}/></button></div>
    </div>
    : <form onSubmit={e => {e.preventDefault(); if (!composing.current && !dictationBlocked) onSubmit(text)}}>
      <label className="sr-only" htmlFor={`answer-${q.id}`}>Your answer</label>
      <input id={`answer-${q.id}`} autoComplete="off" autoFocus className="answer-text" lang={q.direction === 'ja_en' ? 'en' : 'ja'} placeholder="Type your answer…" value={text} disabled={disabled || dictationBlocked} onChange={e => setText(e.target.value)} onCompositionStart={() => {composing.current = true}} onCompositionEnd={() => {composing.current = false}} onKeyDown={e => {if (e.key === 'Enter' && (composing.current || e.nativeEvent.isComposing || e.keyCode === 229)) e.preventDefault()}}/>
      <button className="button primary" disabled={disabled || !text.trim() || dictationBlocked}>Check answer <span>↵</span></button>
    </form>}
  </div>
}

export function AnswerText({answers}: {answers: string[]}) {
  let parsed: Record<string,string> | null = null
  try { const value = JSON.parse(answers[0]); if (typeof value === 'object' && value) parsed = value } catch { /* ordinary text answer */ }
  const text=parsed ? Object.values(parsed).join(' · ') : answers.join(' / ')
  return <p className="answer-reveal" lang="ja">{/[a-zA-Z]/.test(text)&&!/[\u3040-\u30ff\u4e00-\u9fff]/.test(text)?<EnglishMeaning text={text}/>:text}</p>
}
