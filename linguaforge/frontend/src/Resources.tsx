import {useEffect,useRef,useState} from 'react'
import {Bookmark,Check,ExternalLink,FileUp,FolderOpen,Globe,RefreshCw,Search,X} from 'lucide-react'
import {api,JLPT_LEVELS} from './api'
import type {AudioTrack,Document,WebResource} from './api'
import {useData} from './hooks'

const kinds:Record<string,string>={flashcard:'Flashcards',vocabulary:"Vocabulary",grammar:"Grammar",exam:"Exams by year",textbook:"Textbooks"}
type Summary={total:number;by_category:Record<string,number>;years:number[];series:string[];saved:number;completed:number;last_checked:string|null;job:{status:string;message:string}|null}
export type OpenAsset={kind:'document'|'audio';id:number;level:string}

export default function Resources({level,notify,openAsset}:{level:string;notify:(s:string)=>void;openAsset:(asset:OpenAsset)=>void}){
  const [selectedLevel,setSelectedLevel]=useState(level)
  const [category,setCategory]=useState('')
  const [series,setSeries]=useState('')
  const [year,setYear]=useState('')
  const [search,setSearch]=useState('')
  const [saved,setSaved]=useState(false)
  const [status,setStatus]=useState('')
  const [offset,setOffset]=useState(0)
  const [revision,setRevision]=useState(0)
  const [selected,setSelected]=useState<number|null>(null)
  const [refreshing,setRefreshing]=useState(false)
  const {data:summary}=useData<Summary>('/resources/summary',revision)
  const query=new URLSearchParams({level:selectedLevel,category,series,search,saved:String(saved),status,offset:String(offset),limit:'40'})
  if(year)query.set('year',year)
  const {data,error}=useData<{items:WebResource[];total:number}>(`/resources?${query}`,revision)
  useEffect(()=>setSelectedLevel(level),[level])
  useEffect(()=>setOffset(0),[selectedLevel,category,series,year,search,saved,status])
  useEffect(()=>{if(summary?.job?.status!=='running')return;const id=setInterval(()=>setRevision(r=>r+1),4000);return()=>clearInterval(id)},[summary?.job?.status])
  async function refresh(){setRefreshing(true);try{await api('/resources/refresh','POST');notify("Refreshing links from public collection pages.");setRevision(r=>r+1)}catch(e){notify((e as Error).message)}finally{setRefreshing(false)}}
  async function bookmark(resource:WebResource){try{await api(`/resources/${resource.id}`,'PATCH',{bookmarked:!resource.bookmarked});setRevision(r=>r+1)}catch(e){notify((e as Error).message)}}
  return <><div className="page-heading"><div><span className="eyebrow">LEARNING RESOURCES · N5 → N1</span><h1>One place to find and keep track.</h1><p>Links from Tiếng Nhật Đơn Giản, your notes and locally imported files.</p></div><Globe size={30}/></div>
    <section className="panel resource-hub-intro"><div><h3>Reference links and your local library</h3><p>These entries link to the source website. Exam papers, solutions, textbooks and audio have not been copied into the app. Attach your local files to study them in your library.</p></div><button className="button" disabled={refreshing||summary?.job?.status==='running'} onClick={refresh}><RefreshCw size={15}/> {summary?.job?.status==='running'?"Refreshing…":"Refresh links"}</button></section>
    <div className="resource-hub-stats"><span><strong>{summary?.total??'…'}</strong> indexed links</span><span><strong>{summary?.saved??0}</strong> saved</span><span><strong>{summary?.completed??0}</strong> completed</span><span>Article content is not downloaded</span></div>
    <div className="resource-hub-filters panel"><label className="search-field"><Search size={16}/><input aria-label="Search resources" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search Mimikara, exam year, lesson or URL keywords…"/></label><div className="row wrap"><select aria-label="Resource level" value={selectedLevel} onChange={e=>setSelectedLevel(e.target.value)}><option value="">All levels</option>{JLPT_LEVELS.map(l=><option key={l}>{l}</option>)}</select><select aria-label="Resource textbook" value={series} onChange={e=>setSeries(e.target.value)}><option value="">All textbooks</option>{summary?.series.map(s=><option key={s}>{s}</option>)}</select><select aria-label="Exam year" value={year} onChange={e=>setYear(e.target.value)}><option value="">All years</option>{summary?.years.map(y=><option key={y}>{y}</option>)}</select><select aria-label="Resource progress" value={status} onChange={e=>setStatus(e.target.value)}><option value="">All progress</option><option value="new">Not started</option><option value="learning">Learning</option><option value="completed">Completed</option></select><label className="check-row"><input type="checkbox" checked={saved} onChange={e=>setSaved(e.target.checked)}/> Saved only</label></div></div>
    <div className="tabs resource-category-tabs" role="tablist">{[['',"All"],...Object.entries(kinds)].map(([value,label])=><button role="tab" aria-selected={category===value} className={category===value?'active':''} onClick={()=>setCategory(value)} key={value}>{label}</button>)}</div>
    {summary?.job&&<p className="small muted resource-job-status">{`Link index: ${summary.job.status}`}</p>}{error&&<p className="error">{error}</p>}
    <div className="section-heading"><h2>{data?.total??'…'} matching resources</h2><span className="small muted">Source: tiengnhatdongian.com</span></div>
    <div className="web-resource-grid">{data?.items.map(resource=><article className="panel web-resource-card" key={resource.id}><div className="row between"><span className="tag">{resource.level||'N5–N1'} · {kinds[resource.category]}</span><button className={`icon-button ${resource.bookmarked?'is-saved':''}`} aria-label={resource.bookmarked?"Unsave resource":"Save resource"} aria-pressed={!!resource.bookmarked} onClick={()=>bookmark(resource)}><Bookmark size={18} fill={resource.bookmarked?'currentColor':'none'}/></button></div><h3>{resource.title}</h3><p className="resource-path">{decodePath(resource.url)}</p><div className="row wrap"><span className="small muted">{resource.status==='completed'?"✓ Completed":resource.status==='learning'?"Learning":"Not started"}</span>{!!resource.asset_count&&<span className="tag">{resource.asset_count} file local</span>}</div><div className="row between"><a className="button small" href={resource.url} target="_blank" rel="noopener noreferrer">Open source page <ExternalLink size={13}/></a><button className="text-button small" onClick={()=>setSelected(resource.id)}>Notes &amp; files</button></div></article>)}</div>
    {data?.total===0&&<div className="panel empty"><Globe size={30}/><h3>No matching resources.</h3><p>Try All levels, remove filters or refresh the link index.</p></div>}
    {!!data&&data.total>40&&<div className="pagination"><button className="button" disabled={offset===0} onClick={()=>setOffset(Math.max(0,offset-40))}>← Previous</button><span className="small muted">{offset+1}–{Math.min(offset+40,data.total)} / {data.total}</span><button className="button" disabled={offset+40>=data.total} onClick={()=>setOffset(offset+40)}>Next →</button></div>}
    {selected!==null&&<ResourceDetail id={selected} level={selectedLevel||level} notify={notify} close={()=>{setSelected(null);setRevision(r=>r+1)}} openAsset={openAsset}/>}
  </>
}

function decodePath(url:string){try{return decodeURIComponent(new URL(url).pathname)}catch{return url}}

function ResourceDetail({id,level,notify,close,openAsset}:{id:number;level:string;notify:(s:string)=>void;close:()=>void;openAsset:(asset:OpenAsset)=>void}){
  const [revision,setRevision]=useState(0)
  const {data:resource,error}=useData<WebResource>(`/resources/${id}`,revision)
  const {data:books}=useData<Document[]>('/documents')
  const {data:tracks}=useData<AudioTrack[]>('/media')
  const [notes,setNotes]=useState('')
  const [status,setStatus]=useState('new')
  const [asset,setAsset]=useState('')
  const [busy,setBusy]=useState(false)
  const input=useRef<HTMLInputElement>(null)
  const initialized=useRef(false)
  useEffect(()=>{if(resource&&!initialized.current){setNotes(resource.notes);setStatus(resource.status);initialized.current=true}},[resource])
  useEffect(()=>{const before=document.body.style.overflow;document.body.style.overflow='hidden';return()=>{document.body.style.overflow=before}},[])
  async function save(){setBusy(true);try{await api(`/resources/${id}`,'PATCH',{notes,status});notify("Notes and progress saved.");setRevision(r=>r+1)}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  async function attach(){if(!asset)return;setBusy(true);try{const [kind,assetId]=asset.split(':');await api(`/resources/${id}/assets`,'POST',{kind,asset_id:Number(assetId)});setAsset('');setRevision(r=>r+1);notify("File attached to the resource.")}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  async function upload(file:File){setBusy(true);try{const form=new FormData();form.append('file',file);await api(`/resources/${id}/upload`,'POST',form);setRevision(r=>r+1);notify("Local file imported and attached.")}catch(e){notify((e as Error).message)}finally{setBusy(false);if(input.current)input.current.value=''}}
  return <div className="modal-backdrop" onClick={e=>{if(e.target===e.currentTarget)close()}} onKeyDown={e=>{if(e.key==='Escape')close()}}><section className="modal panel resource-detail" role="dialog" aria-modal="true" aria-label="Resource notes"><div className="row between"><span className="tag">{resource?.level||level} · Web reference</span><button autoFocus className="icon-button" aria-label="Close resource" onClick={close}><X size={20}/></button></div>{error&&<p className="error">{error}</p>}<h2>{resource?.title||"Opening…"}</h2>{resource&&<a className="text-button" href={resource.url} target="_blank" rel="noopener noreferrer">Study on the source website <ExternalLink size={14}/></a>}<label>Progress<select aria-label="Set resource progress" value={status} onChange={e=>setStatus(e.target.value)}><option value="new">Not started</option><option value="learning">Learning</option><option value="completed">Completed</option></select></label><label>Your notes<textarea aria-label="Resource notes" value={notes} onChange={e=>setNotes(e.target.value)} maxLength={10000} placeholder="Review topics, completed exercises, your score…"/></label><button className="button primary" disabled={busy||!resource} onClick={save}><Check size={15}/> Save notes</button>
    <div className="resource-asset-section"><h3>Local study files</h3><p className="small muted">Attach an imported book, exam or audio file for quick access in the app.</p>{resource?.assets?.map(item=><button className="resource-asset" key={`${item.kind}-${item.id}`} onClick={()=>{close();openAsset({kind:item.kind,id:item.id,level:item.level})}}><FolderOpen size={17}/><span>{item.title}</span><span className="tag">{item.kind==='document'?"Book/exam":'Audio'}</span></button>)}<div className="row wrap"><select aria-label="Choose imported file" value={asset} onChange={e=>setAsset(e.target.value)}><option value="">Choose imported file…</option><optgroup label="Books & exams">{books?.map(b=><option key={b.id} value={`document:${b.id}`}>{b.level} · {b.title}</option>)}</optgroup><optgroup label="Audio">{tracks?.map(t=><option key={t.id} value={`audio:${t.id}`}>{t.level} · {t.title}</option>)}</optgroup></select><button className="button small" disabled={busy||!asset} onClick={attach}>Attach file</button></div><button className="button" disabled={busy} onClick={()=>input.current?.click()}><FileUp size={15}/>{busy?"Processing…":"Import & attach local file"}</button><input ref={input} hidden type="file" accept=".pdf,.ppt,.pptx,.mp3,.wav,.m4a,.ogg,.flac,.aac,.opus" aria-label="Resource file" onChange={e=>{if(e.target.files?.[0])void upload(e.target.files[0])}}/></div>
    </section></div>
}
