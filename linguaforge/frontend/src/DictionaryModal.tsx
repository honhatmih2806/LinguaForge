import {useEffect,useRef,useState} from 'react'
import {createPortal} from 'react-dom'
import {api} from './api'
let opened=0
export function dictionaryOpen(){return opened>0}
type UserEntry={word:string;lang:'en'|'ja';meaning_vi:string;context:string;status:string;reason:string;suggestion:string;in_deck:number}
type Result={found:boolean;mode:string;entries:{headword:string;pos?:string;vietnamese:string[];english?:string;source:string}[];user:UserEntry|null;items:{id:number;level:string}[]}
export default function DictionaryModal({word,lang='en',context='',close}:{word:string;lang?:'en'|'ja';context?:string;close:()=>void}){
  const [data,setData]=useState<Result|null>(null),[meaning,setMeaning]=useState(''),[savedContext,setSavedContext]=useState(context)
  const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
  const container=useRef<HTMLElement>(null),button=useRef<HTMLButtonElement>(null)
  const initialized=useRef(false)
  useEffect(()=>{if(data&&!initialized.current){initialized.current=true;if(data.user&&!context)setSavedContext(data.user.context)}},[data,context])
  async function load(){setError('');try{setData(await api<Result>(`/dictionary/${lang}/${encodeURIComponent(word)}`))}catch(e){setError((e as Error).message)}}
  useEffect(()=>{void load()},[word,lang])
  useEffect(()=>{opened++;window.dispatchEvent(new CustomEvent('linguaforge:dictionary',{detail:opened}));const focus=document.activeElement as HTMLElement,overflow=document.body.style.overflow;document.body.style.overflow='hidden';button.current?.focus();return()=>{opened=Math.max(0,opened-1);window.dispatchEvent(new CustomEvent('linguaforge:dictionary',{detail:opened}));document.body.style.overflow=overflow;focus?.focus()}},[])
  useEffect(()=>{if(data?.user&&!data.user.reason){const id=setTimeout(()=>void load(),1500);return()=>clearTimeout(id)}},[data])
  async function save(){setBusy(true);setError('');try{setData(await api<Result>('/dictionary/user','PUT',{word,lang,meaning_vi:meaning,context:savedContext}));setMeaning('');setNotice("Your meaning has been saved locally.");window.dispatchEvent(new Event('linguaforge:meaning-saved'))}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  async function deck(){setBusy(true);try{await api('/dictionary/cards','POST',{word,lang});setNotice("Added to your personal flashcards. Open My Words to review.");await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  async function check(){if(!data?.user)return;setBusy(true);try{await api('/dictionary/user/check','POST',{word,lang,meaning_vi:data.user.meaning_vi,context:data.user.context});setNotice("Check requested; your current meaning is unchanged.");setTimeout(()=>void load(),1500)}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  return createPortal(<div className="modal-backdrop translation-backdrop" onClick={e=>{e.stopPropagation();if(e.target===e.currentTarget)close()}} onKeyDown={e=>{e.stopPropagation();if(e.key==='Escape')close();if(e.key==='Tab'){const nodes=container.current?.querySelectorAll<HTMLElement>('button:not(:disabled),a,input,textarea');if(nodes?.length){const first=nodes[0],last=nodes[nodes.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}}}}>
    <section ref={container} className="modal panel translation-modal" role="dialog" aria-modal="true" aria-label="Vietnamese meaning"><div className="row between"><span className="tag">DICTIONARY {lang==='ja'?"JAPANESE":'ENGLISH'}–VIETNAMESE</span><button ref={button} className="icon-button" aria-label="Close translation" onClick={close}>✕</button></div><h2>{word}</h2>
    {error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice" role="status">{notice}</p>}{!data&&!error&&<p>Looking up locally…</p>}
    {data?.mode==='missing'&&<p className="notice">No match found. You can save your own meaning below.</p>}{data?.mode==='glossary'&&<p className="notice">No complete phrase match. This is a word-by-word glossary, not a full translation.</p>}
    <div className="translation-entries">{data?.entries.map((entry,i)=><article key={i}><strong>{entry.headword}</strong>{entry.vietnamese.length>0&&<ul>{entry.vietnamese.slice(0,7).map((v,j)=><li key={j}>{v}</li>)}</ul>}{entry.english&&<p>English meaning: {entry.english}</p>}<small className="muted">{entry.source}</small></article>)}</div>
    {data?.user&&<div className="dictionary-user-status"><strong>Your meaning</strong><p className="small">{data.user.status==='verified'?"Automatically checked; please still verify the result.":data.user.status==='needs_review'?"Your saved meaning needs review.":"Saved locally."} {data.user.reason}</p>{data.user.suggestion&&<p>Suggestion: {data.user.suggestion}</p>}<div className="row wrap"><button className="button small" disabled={busy||!!data.user.in_deck} onClick={deck}>{data.user.in_deck?"Already in flashcards":"Add to flashcards"}</button><button className="button small" disabled={busy} onClick={check}>Check again via API</button></div></div>}
    <details className="custom-translation" open={data?.mode==='missing'}><summary>Save your own Vietnamese meaning</summary><label>Adjust for context<textarea aria-label="Your Vietnamese meaning" value={meaning} onChange={e=>setMeaning(e.target.value)} maxLength={3000}/></label><label>Context<textarea aria-label="Meaning context" value={savedContext} onChange={e=>setSavedContext(e.target.value)} maxLength={4000}/></label><button className="button primary small" disabled={busy||!meaning.trim()} onClick={save}>Save meaning</button></details>
    {!!data?.items?.length&&<button className="text-button" onClick={()=>{const item=data.items[0];close();window.dispatchEvent(new CustomEvent('linguaforge:open-library',{detail:item}))}}>View in Library →</button>}
    <p className="small muted">Your meanings take priority and do not overwrite the source dictionary. Words, meanings and context are sent for checking only when the backend is configured.</p>
    </section></div>,document.body)
}
