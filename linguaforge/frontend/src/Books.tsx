import {useEffect,useRef,useState} from 'react'
import {ArrowLeft,BookOpen,Check,ChevronLeft,ChevronRight,Download,FileText,FileUp,RefreshCw,Search} from 'lucide-react'
import {api} from './api'
import type {BookDetail,BookPage,Document} from './api'
import {useData} from './hooks'

const categories:Record<string,string>={textbook:"Textbook",vocabulary:"Vocabulary",grammar:"Grammar",kanji:"Kanji",workbook:"Workbook",exam:"Exam"}

export default function Books({level,notify,initialLesson='',initialDocumentId=null}:{level:string;notify:(s:string)=>void;initialLesson?:string;initialDocumentId?:number|null}) {
  const [category,setCategory]=useState('')
  const [search,setSearch]=useState('')
  const [revision,setRevision]=useState(0)
  const [selected,setSelected]=useState<number|null>(initialDocumentId)
  const [uploadCategory,setUploadCategory]=useState('textbook')
  const [busy,setBusy]=useState(false)
  const {data:books,error}=useData<Document[]>(`/documents?level=${level}&category=${category}&search=${encodeURIComponent(search)}&lesson=${initialLesson}`,revision)
  const upload=useRef<HTMLInputElement>(null)
  useEffect(()=>setSelected(initialDocumentId),[level,initialDocumentId])
  async function importBook(file:File) {
    setBusy(true)
    try{const form=new FormData();form.append('file',file);form.append('level',level);form.append('category',uploadCategory);const result=await api<{id:number;added:boolean;message:string}>('/documents/upload','POST',form);setRevision(r=>r+1);notify(result.added?"All book pages have been imported. You can open the document now.":"This document is already in your library.");setSelected(result.id)}catch(e){notify((e as Error).message)}finally{setBusy(false);if(upload.current)upload.current.value=''}
  }
  if(selected!==null)return <BookReader docId={selected} close={()=>{setSelected(null);setRevision(r=>r+1)}} notify={notify} initialLesson={initialLesson}/>
  return <><div className="page-heading"><div><span className="eyebrow">BOOKS &amp; WORKBOOKS · {level}</span><h1>From the page to your practice.</h1><p>Your complete documents, organized by level and content type.</p></div><BookOpen size={30}/></div>
    <div className="book-import panel"><div><h3>Import your textbook or exam paper</h3><p className="small muted">PDF, PPTX, PPT · up to 150 MB. Scanned pages remain fully viewable; OCR helps search and edit text.</p></div><div className="row wrap"><select aria-label="Import document category" value={uploadCategory} onChange={e=>setUploadCategory(e.target.value)}>{Object.entries(categories).map(([v,l])=><option value={v} key={v}>{l}</option>)}</select><button className="button primary" disabled={busy} onClick={()=>upload.current?.click()}><FileUp size={16}/>{busy?"Importing…":`Import file ${level}`}</button><input ref={upload} hidden type="file" aria-label="Import book" accept=".pdf,.pptx,.ppt" onChange={e=>{if(e.target.files?.[0])void importBook(e.target.files[0])}}/></div></div>
    <div className="library-toolbar"><div className="tabs" role="tablist">{[['',"All"],...Object.entries(categories)].map(([v,l])=><button role="tab" aria-selected={category===v} key={v} className={category===v?'active':''} onClick={()=>setCategory(v)}>{l}</button>)}</div><label className="search-field"><Search size={16}/><input aria-label="Search books" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Book or document title…"/></label></div>
    {error&&<p className="error">{error}</p>}
    <div className="book-grid">{books?.map(book=><article className="panel book-card" key={book.id}><div className="row between"><span className="tag">{book.level} · {categories[book.category]||book.category}</span><span className="small muted">{book.format.toUpperCase()}</span></div><div className="book-cover"><FileText size={35}/><span>{book.lesson?`Lesson ${book.lesson}`:book.level}</span></div><h2>{book.title}</h2><p className="small muted">{book.page_count} trang / slide · {book.text_pages} pages with text · {book.answered_pages} pages answered</p><div className="row between"><button className="button primary small" onClick={()=>setSelected(book.id)}>Open &amp; practice <ChevronRight size={15}/></button><a className="icon-button" href={`/documents/${book.id}/file`} aria-label={`Download ${book.title}`} download><Download size={17}/></a></div></article>)}</div>
    {books?.length===0&&<section className="panel empty"><BookOpen size={32}/><h3>No books match this selection.</h3><p>JLPT vocabulary and grammar are still available in Courses. Import your book above to access its full pages and exercises.</p></section>}
    <p className="small muted source-footnote">This library uses only files you provide. Check OCR text against the original page; download older PowerPoint files to see their full layout and illustrations.</p>
  </>
}

function BookReader({docId,close,notify,initialLesson=''}:{docId:number;close:()=>void;notify:(s:string)=>void;initialLesson?:string}) {
  const [page,setPage]=useState(1)
  const [revision,setRevision]=useState(0)
  const [section,setSection]=useState('')
  const [search,setSearch]=useState('')
  const [lesson,setLesson]=useState(initialLesson)
  const initialPageChosen=useRef(false)
  const {data:book,error}=useData<BookDetail>(`/documents/${docId}?section=${section}&search=${encodeURIComponent(search)}&lesson=${encodeURIComponent(lesson)}`,revision)
  const {data:current,error:pageError}=useData<BookPage>(`/documents/${docId}/pages/${page}`,revision)
  const [answer,setAnswer]=useState('')
  const [rating,setRating]=useState<number|null>(null)
  const [text,setText]=useState('')
  const [editedSection,setEditedSection]=useState('reference')
  const [editedLesson,setEditedLesson]=useState('')
  const [busy,setBusy]=useState(false)
  const [saved,setSaved]=useState(true)
  const [showOCR,setShowOCR]=useState(false)
  useEffect(()=>{if(book&&initialLesson&&!initialPageChosen.current){initialPageChosen.current=true;if(book.pages.length)setPage(book.pages[0].page_number)}},[book,initialLesson])
  useEffect(()=>{if(current){setAnswer(current.saved?.answer||'');setRating(current.saved?.rating||null);setText(current.text);setEditedSection(current.section);setEditedLesson(current.lesson);setSaved(true)}},[current])
  async function saveAnswer(){setBusy(true);try{await api(`/documents/${docId}/pages/${page}/answer`,'PUT',{answer,rating});setSaved(true);return true}catch(e){notify((e as Error).message);return false}finally{setBusy(false)}}
  async function go(target:number){if(!saved&&!(await saveAnswer()))return;setPage(target)}
  async function leave(){if(!saved&&!(await saveAnswer()))return;close()}
  async function saveOCR(){setBusy(true);try{await api(`/documents/${docId}/pages/${page}`,'PATCH',{text,lesson:editedLesson,section:editedSection,reviewed:true});setRevision(r=>r+1);notify("Page text and reviewed classification saved.")}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  const lessons=[...new Set(book?.pages.map(p=>p.lesson).filter(Boolean))].sort((a,b)=>Number(a)-Number(b))
  return <div className="book-reader"><div className="row between wrap"><button className="text-button" onClick={leave}><ArrowLeft size={16}/> Back to books</button><div className="row wrap"><button className="text-button small" onClick={async()=>{try{await api(`/documents/${docId}/ocr`,'POST');notify("OCR started. Use Refresh OCR results to load new text.")}catch(e){notify((e as Error).message)}}}><FileText size={14}/> Run page OCR</button><a className="text-button" href={`/documents/${docId}/file`} download><Download size={15}/> Original file</a></div></div>
    <div className="reader-heading"><h1>{book?.title||"Opening document…"}</h1><p className="small muted">Page {page}/{book?.page_count||'…'} · {book?.level} · {book?.format.toUpperCase()}</p></div>
    {(error||pageError)&&<p className="error">{error||pageError}</p>}
    <div className="reader-toolbar panel"><div className="row wrap"><button className="icon-button" aria-label="Previous page" disabled={page<=1||busy} onClick={()=>go(page-1)}><ChevronLeft size={20}/></button><label>Page <select aria-label="Select page" value={page} onChange={e=>go(Number(e.target.value))}>{Array.from({length:book?.page_count||1},(_,i)=><option key={i} value={i+1}>{i+1}</option>)}</select></label><button className="icon-button" aria-label="Trang sau" disabled={page>=(book?.page_count||1)||busy} onClick={()=>go(page+1)}><ChevronRight size={20}/></button></div><div className="row wrap"><select aria-label="Book section filter" value={section} onChange={e=>setSection(e.target.value)}><option value="">All page types</option><option value="exercise">Detected exercises</option><option value="answer-key">Detected answer keys</option><option value="grammar">Grammar</option><option value="reference">Reference</option></select><select aria-label="Book lesson filter" value={lesson} onChange={e=>setLesson(e.target.value)}><option value="">All lessons</option>{lessons.map(l=><option key={l} value={l}>Lesson {l}</option>)}</select><label className="search-field"><Search size={14}/><input value={search} aria-label="Search within book" onChange={e=>setSearch(e.target.value)} placeholder="Search recognized text…"/></label></div></div>
    {(section||search||lesson)&&<div className="page-matches">{book?.pages.length?book.pages.map(p=><button className={`button small ${p.page_number===page?'primary':''}`} key={p.page_number} onClick={()=>go(p.page_number)}>Page {p.page_number}{p.lesson?` · Lesson ${p.lesson}`:''}</button>):<span className="muted small">No matches in the current text layer. You can still open any page by its number.</span>}</div>}
    <div className="reader-grid"><section className="page-image-panel panel"><img src={`/documents/${docId}/pages/${page}/image`} alt={`Page ${page} of ${book?.title||"document"}`} loading="lazy"/><a href={`/documents/${docId}/pages/${page}/image`} target="_blank" rel="noreferrer" className="text-button small">Open full-size image in a new tab ↗</a></section>
    <aside className="reader-workspace panel"><div className="row between"><h2>Your answers</h2><span className="tag">{saved?<><Check size={12}/> Saved</>:"Unsaved"}</span></div><p className="small muted">Answer the page here. Compare with your book's answer key, then self-assess; the app does not infer missing answers from OCR images.</p><label>Answers / notes<textarea className="page-answer" value={answer} onChange={e=>{setAnswer(e.target.value);setSaved(false)}} placeholder="1. …&#10;2. …&#10;Notes for your next review…"/></label><label>Self-assessment<select aria-label="Assess this page" value={rating||''} onChange={e=>{setRating(e.target.value?Number(e.target.value):null);setSaved(false)}}><option value="">Not rated</option>{["Try again","Hard","Good","Easy"].map((l,i)=><option value={i+1} key={l}>{i+1} · {l}</option>)}</select></label><button className="button primary" disabled={busy} onClick={saveAnswer}><Check size={15}/> {busy?"Saving…":"Save answers"}</button>
      <div className="ocr-workspace"><button className="text-button" onClick={()=>setShowOCR(!showOCR)}><FileText size={15}/>{showOCR?"Hide recognized text":"View / edit text and page classification"}</button>{showOCR&&<><p className="small muted">Text layer: {current?.origin==='ocr'?'OCR':current?.origin==='embedded'?"embedded text":"unavailable"}. {current?.confidence!=null?`OCR confidence ${current.confidence}/100 · not a guarantee of accuracy.`:''}</p><label>Page text<textarea lang="ja" value={text} onChange={e=>setText(e.target.value)} className="ocr-text"/></label><div className="form-grid"><label>Lesson number<input value={editedLesson} onChange={e=>setEditedLesson(e.target.value)} maxLength={40}/></label><label>Category<select value={editedSection} onChange={e=>setEditedSection(e.target.value)}><option value="reference">Reference</option><option value="exercise">Workbook</option><option value="answer-key">Answer key</option><option value="grammar">Grammar</option></select></label></div><button className="button small" disabled={busy} onClick={saveOCR}><Check size={14}/> Mark reviewed &amp; save text</button><button className="text-button small" onClick={()=>setRevision(r=>r+1)}><RefreshCw size={14}/> Refresh OCR results</button></>}</div>
    </aside></div>
  </div>
}
