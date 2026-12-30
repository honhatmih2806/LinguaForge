import {useEffect,useRef,useState} from 'react'
import {ArrowRight, BookOpen, Search, Volume2, X} from 'lucide-react'
import {directions} from './api'
import type {Item, ItemDetail} from './api'
import {speak, useData, useVoice} from './hooks'
import Kanji from './Kanji'
import EnglishMeaning from './Translation'

export function Japanese({item, furigana}: {item: Pick<Item,'japanese'|'reading'> & {type?:string;english?:string;display_title?:string}; furigana:boolean}) {
  if(item.type==='grammar')return <span className="grammar-card-title">{item.english||item.display_title||item.japanese}</span>
  return <span lang="ja" className="japanese"><ruby>{item.japanese}{furigana && item.reading && <rt>{item.reading.split('|').join('・')}</rt>}</ruby></span>
}

const lessons = [
  {name:'Everyday essentials',description:'Food, drinks, and the words around you.',match:(i:Item)=>i.type==='vocab'&&i.tags==='food'},
  {name:'People & companions',description:'Family, friends, names, and animals.',match:(i:Item)=>i.type==='vocab'&&['people','animals'].includes(i.tags)},
  {name:'School & getting around',description:'Your classroom, your town, your next journey.',match:(i:Item)=>i.type==='vocab'&&['school','places','travel'].includes(i.tags)},
  {name:'A sense of time',description:'Today, tomorrow, and your daily routine.',match:(i:Item)=>i.type==='vocab'&&i.tags==='time'},
  {name:'Make things happen',description:'Read, write, listen, and speak.',match:(i:Item)=>i.type==='vocab'&&i.tags==='verb'},
  {name:'Describe your world',description:'Big and small. New and old.',match:(i:Item)=>i.type==='vocab'&&i.tags==='adjective'},
  {name:'The shapes of meaning',description:'Explore kanji, readings, and Japanese stroke order.',match:(i:Item)=>i.type==='kanji'},
  {name:'Put it all together',description:'Particles, polite requests, and sentence patterns.',match:(i:Item)=>i.type==='grammar'},
]

export default function Library({furigana,level='N5',initialType='',initialSource='',initialLesson='',initialItemId=null}: {furigana:boolean;level?:string;initialType?:string;initialSource?:string;initialLesson?:string;initialItemId?:number|null}) {
  const [search,setSearch] = useState('')
  const [type,setType] = useState(initialType)
  const [source,setSource] = useState(initialSource)
  const [chapter,setChapter] = useState(initialLesson)
  const [offset,setOffset] = useState(0)
  const [lesson,setLesson] = useState<number|null>(null)
  const [selected,setSelected] = useState<number|null>(initialItemId)
  useEffect(()=>{setOffset(0);setLesson(null)},[search,source,level,chapter])
  useEffect(()=>setOffset(0),[type])
  const {data:result, error} = useData<{items:Item[];total:number}>(`/library?search=${encodeURIComponent(search)}&type=${type==='lessons'?'':type}&level=${level}&source=${source}&lesson=${chapter}&offset=${offset}&limit=60`)
  const {data:pathItems}=useData<Item[]>(`/items?level=${level}&limit=${type==='lessons'?10000:1}`)
  const data=type==='lessons'?pathItems:result?.items
  const visible=lesson===null?data:data?.filter(lessons[lesson].match)
  return <><div className="page-heading"><div><span className="eyebrow">YOUR GROWING COLLECTION</span><h1>A world in words.</h1><p>Explore vocabulary, kanji, and the patterns that connect them.</p></div><span className="tag">JLPT {level}</span></div>
    <div className="library-toolbar"><div className="tabs" role="tablist">{[['','All items'],['vocab','Vocabulary'],['kanji','Kanji'],['grammar','Grammar'],['lessons','Learning path']].map(([v,label])=><button role="tab" aria-selected={type===v} className={type===v?'active':''} key={v} onClick={()=>{setType(v);setLesson(null)}}>{label}</button>)}</div><label className="search-field"><Search size={17}/><input aria-label="Search library" placeholder="Search Japanese or English…" value={search} onChange={e=>setSearch(e.target.value)}/></label></div>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="row between library-source-filter"><div className="row wrap"><label className="row">Source <select aria-label="Data sources" value={source} onChange={e=>{setSource(e.target.value);setChapter('')}}><option value="">All sources</option><option value="openjlpt">OpenJLPT</option><option value="minna-n5">Minna 1</option><option value="local-minna">Minna 2</option><option value="starter">Your imports / starter set</option></select></label>{['minna-n5','local-minna'].includes(source)&&<select aria-label="Minna lesson" value={chapter} onChange={e=>setChapter(e.target.value)}><option value="">All lessons</option>{Array.from({length:25},(_,i)=>i+(source==='minna-n5'?1:26)).map(n=><option key={n} value={n}>Lesson {n}</option>)}</select>}</div><span className="small muted">Use VI beside an English meaning for Vietnamese lookup</span></div>
    {type==='lessons'?<><p className="muted small">Eight gentle chapters through the starter collection. Explore them at your own pace; completion tracks items studied in at least one direction.</p><div className="lesson-grid">{lessons.map((l,index)=>{const group=data?.filter(l.match)||[];const learned=group.filter(i=>i.studied).length;return <button key={l.name} className="panel lesson-card" onClick={()=>{setLesson(index);setType('')}}><div className="row between"><span className="step-number">CHAPTER {String(index+1).padStart(2,'0')}</span><ArrowRight size={17}/></div><h2>{l.name}</h2><p className="small muted">{l.description}</p><div className="progress-track"><span style={{width:`${group.length?learned/group.length*100:0}%`}}/></div><span className="small muted">{learned} / {group.length} items explored</span></button>})}</div></>:<>
    {lesson!==null&&<div className="row between lesson-filter"><strong>{lessons[lesson].name}</strong><button className="text-button" onClick={()=>{setLesson(null);setType('lessons')}}>Back to learning path</button></div>}
    <p className="small muted">{lesson===null?(result?.total??'…'):(visible?.length??'…')} items in your library</p>
    <div className="library-grid">{visible?.map(item=><article className="word-card panel" key={item.id} onClick={()=>setSelected(item.id)}><button className="word-open" aria-label={`Details ${item.japanese}`} onClick={()=>setSelected(item.id)}><div className="row between"><span className={`type-tag ${item.type}`}>{item.type==='vocab'?'VOCABULARY':item.type.toUpperCase()}</span><span className={`status-dot ${item.studied?'learned':''}`} title={item.studied?'Studied':'New'}/></div><Japanese item={item} furigana={furigana}/></button><strong><EnglishMeaning text={item.english} buttonOnly={item.type==='grammar'}/></strong><div className="row between"><span className="small muted">{item.tags.includes('ai-markdown')?"Awaiting review":item.tags || 'General'}</span><span className="small muted">{item.level} ↗</span></div></article>)}</div>
    {lesson===null&&!!result&&result.total>60&&<div className="pagination"><button className="button" disabled={offset===0} onClick={()=>{setOffset(Math.max(0,offset-60));window.scrollTo(0,0)}}>← Previous</button><span className="small muted">{offset+1}–{Math.min(offset+60,result.total)} / {result.total}</span><button className="button" disabled={offset+60>=result.total} onClick={()=>{setOffset(offset+60);window.scrollTo(0,0)}}>Next →</button></div>}
    {visible?.length===0 && <div className="panel empty"><BookOpen/><h3>No matching items</h3><p>Try another search, or add your own CSV in Create.</p></div>}</>}
    {selected!==null && <Detail id={selected} furigana={furigana} close={()=>setSelected(null)}/>}
  </>
}

function Detail({id,furigana,close}:{id:number;furigana:boolean;close:()=>void}) {
  const {data:item,error}=useData<ItemDetail>(`/items/${id}`)
  const voice=useVoice()
  const dialog=useRef<HTMLDivElement>(null)
  useEffect(()=>{const previous=document.body.style.overflow;const previousFocus=document.activeElement as HTMLElement;document.body.style.overflow='hidden';return()=>{document.body.style.overflow=previous;previousFocus?.focus()}},[])
  return <div className="modal-backdrop" onClick={e=>{if(e.target===e.currentTarget)close()}} onKeyDown={e=>{if(e.key==='Escape')close();if(e.key==='Tab'){const nodes=dialog.current?.querySelectorAll<HTMLElement>('button:not(:disabled),a,input,select,textarea');if(nodes?.length){const first=nodes[0],last=nodes[nodes.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}}}}><div ref={dialog} className="modal panel" role="dialog" aria-modal="true" aria-label="Study item details"><div className="row between"><span className="tag">{item?.type} · {item?.level}</span><button autoFocus className="icon-button" aria-label="Close details" onClick={close}><X size={20}/></button></div>{error && <p className="error">{error}</p>}{item ? <><div className="detail-title"><Japanese item={item} furigana={furigana}/><h2><EnglishMeaning text={item.english} buttonOnly={item.type==='grammar'}/></h2>{voice && <button className="text-button" onClick={()=>speak(item.japanese,voice)}><Volume2 size={17}/> Listen</button>}</div>
      {item.grammar&&<section className="grammar-guide"><span className="eyebrow">FORMATION</span><p lang="ja">{item.grammar.formation}</p>{item.grammar.notes&&<p><EnglishMeaning text={item.grammar.notes}/></p>}</section>}
      {item.kanji && <div className="kanji-info">{[['On’yomi',item.kanji.onyomi],['Kun’yomi',item.kanji.kunyomi],['Sino-Vietnamese',item.kanji.han_viet],['Strokes',item.kanji.strokes],['Radical',item.kanji.radical]].map(([label,value])=><div key={label}><span className="small muted">{label}</span><strong lang="ja">{value || '—'}</strong></div>)}</div>}
      {item.sentences.map((s,i)=><div className="example-box" key={i}><span className="eyebrow">EXAMPLES</span><p className="japanese" lang="ja">{s.ja}</p>{s.vi&&<p className="example-translation" lang="vi">{s.vi}</p>}{s.en&&<p><EnglishMeaning text={s.en}/></p>}</div>)}
      {item.type==='kanji' && <Kanji character={item.japanese}/>}
      {item.type==='grammar'&&<section><span className="eyebrow">PATTERN</span><p className="grammar-formula" lang="ja">{item.japanese}</p></section>}
      {item.sources?.filter(s=>s.details).map((s,i)=><section className="example-box" key={`md-${i}`}><span className="eyebrow">VIETNAMESE MEANING &amp; NOTES · LESSON {s.lesson}</span><p>{s.details?.vietnamese}</p>{s.details?.notes&&<details><summary>Show explanation / original notes</summary><p className="small" style={{whiteSpace:'pre-wrap'}}>{s.details.notes}</p></details>}<p className="small muted">{s.title} · {s.details?.page} · Check against the source</p></section>)}
      <h3>Your next reviews</h3>{item.reviews.length ? item.reviews.map(r=><p className="row between small" key={r.direction}><span>{directions[r.direction]}</span><span>{new Date(r.due).toLocaleString()}</span></p>) : <p className="muted small">A fresh start. Study this item to schedule its first review.</p>}
    </> : !error && <p>Loading item…</p>}</div></div>
}
