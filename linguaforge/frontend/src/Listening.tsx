import {useEffect,useRef,useState} from 'react'
import {Check,ExternalLink,FileUp,FolderSync,Headphones,Save} from 'lucide-react'
import {api} from './api'
import type {AudioTrack,Document} from './api'
import {useData} from './hooks'

const sources=[
  {level:'N5',title:"Minna 1 · dialogues & questions",url:'https://www.3anet.co.jp/np/en/resrcs/230020/',note:"Official 3A audio page; check your book edition."},
  {level:'N4',title:"Minna 2 · dialogues & questions",url:'https://www.3anet.co.jp/np/en/resrcs/240020/',note:"The official page offers individual files or an MP3 package."},
  {level:'N5',title:'Minna I · Listening Tasks 25',url:'https://www.3anet.co.jp/np/en/resrcs/234421/',note:"Supplementary audio; use the corresponding exercise book."},
  {level:'N3',title:"JLPT · official samples & audio",url:'https://www.jlpt.jp/e/samples/sampleindex.html',note:"Download permitted files, then import them here."},
]

export default function Listening({level,notify,initialTrackId=null}:{level:string;notify:(s:string)=>void;initialTrackId?:number|null}) {
  const [revision,setRevision]=useState(0)
  const [lesson,setLesson]=useState('')
  const [bookId,setBookId]=useState('')
  const [busy,setBusy]=useState(false)
  const [selected,setSelected]=useState<AudioTrack|null>(null)
  const {data:tracks,error}=useData<AudioTrack[]>(`/media?level=${level}&lesson=${encodeURIComponent(lesson)}${bookId?`&book_id=${bookId}`:''}`,revision)
  const {data:books}=useData<Document[]>(`/documents?level=${level}`)
  const file=useRef<HTMLInputElement>(null)
  useEffect(()=>{setSelected(null);setLesson('');setBookId('')},[level])
  useEffect(()=>{if(initialTrackId&&tracks)setSelected(tracks.find(track=>track.id===initialTrackId)||null)},[initialTrackId,tracks])
  async function upload(files:FileList){setBusy(true);try{let imported=0,skipped=0;for(const item of Array.from(files)){const form=new FormData();form.append('file',item);form.append('level',level);form.append('lesson',lesson);if(bookId)form.append('book_id',bookId);const res=await api<{imported:number;skipped:number;errors:string[]}>('/media/upload','POST',form);imported+=res.imported;skipped+=res.skipped;if(res.errors.length)notify(res.errors.join('; '))}notify(`Imported ${imported} files; skipped ${skipped} duplicates.`);setRevision(r=>r+1)}catch(e){notify((e as Error).message)}finally{setBusy(false);if(file.current)file.current.value=''}}
  async function scan(){setBusy(true);try{const res=await api<{imported:number;skipped:number}>('/media/scan','POST');notify(`Scanned: ${res.imported} new files, ${res.skipped} duplicates.`);setRevision(r=>r+1)}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  return <><div className="page-heading"><div><span className="eyebrow">LISTENING · {level}</span><h1>Listen a little. Understand a little more.</h1><p>Keep lesson audio locally and practice dictation with your own transcripts.</p></div><Headphones size={30}/></div>
    <section className="panel audio-import"><div className="form-grid"><label>Lesson number<input aria-label="Audio lesson" value={lesson} onChange={e=>setLesson(e.target.value)} placeholder="For example: 26"/></label><label>Link to book<select aria-label="Audio book link" value={bookId} onChange={e=>setBookId(e.target.value)}><option value="">No linked book</option>{books?.map(b=><option value={b.id} key={b.id}>{b.title}</option>)}</select></label></div><div className="row wrap"><button className="button primary" disabled={busy} onClick={()=>file.current?.click()}><FileUp size={16}/>{busy?"Processing…":"Import audio / ZIP"}</button><button className="button" disabled={busy} onClick={scan}><FolderSync size={16}/> Scan audio folder</button><input ref={file} hidden type="file" multiple accept=".mp3,.wav,.m4a,.ogg,.flac,.aac,.opus,.zip" aria-label="Import audio" onChange={e=>{if(e.target.files)void upload(e.target.files)}}/></div><p className="small muted">You can place files in <code>data/inbox/{level}/audio</code>, then select Scan. MP3, WAV, M4A, OGG, FLAC, AAC, OPUS; ZIP up to 250 MB. A name such as <code>L26_01.mp3</code> helps detect the lesson.</p></section>
    {error&&<p className="error">{error}</p>}
    <div className="listening-grid"><section className="panel track-list"><div className="section-heading"><h2>Imported audio</h2><span className="tag">{tracks?.length||0} file</span></div>{tracks?.map(t=><button className={`track-row ${selected?.id===t.id?'selected':''}`} key={t.id} onClick={()=>setSelected(t)}><Headphones size={17}/><span><strong>{t.title}</strong><small>{t.lesson?`Lesson ${t.lesson} · `:''}{t.level} {t.has_transcript?"· transcript available":''}</small></span><span>▶</span></button>)}{tracks?.length===0&&<div className="empty"><Headphones size={30}/><p>No audio matches this selection. Download a permitted file from a source below, then import it here.</p></div>}</section>
    {selected?<TrackPlayer key={selected.id} track={selected} notify={notify} refresh={()=>setRevision(r=>r+1)}/>:<section className="panel empty"><Headphones size={35}/><h3>Choose a file to listen.</h3><p>Adjust speed, loop a segment and check your dictation locally.</p></section>}</div>
    <section className="panel resource-section"><h2>Audio sources for manual download</h2><div className="resource-grid">{sources.filter(s=>s.level===level||(s.level==='N3'&&['N2','N1'].includes(level))).map(s=><a key={s.url} href={s.url} target="_blank" rel="noreferrer" className="resource-card"><span className="row between"><strong>{s.title}</strong><ExternalLink size={16}/></span><p className="small muted">{s.note}</p></a>)}</div><p className="small muted">Match the edition and audio scope. Complete vocabulary or sentence packages may require purchase or support streaming only.</p></section>
  </>
}

function TrackPlayer({track,notify,refresh}:{track:AudioTrack;notify:(s:string)=>void;refresh:()=>void}) {
  const player=useRef<HTMLAudioElement>(null)
  const [speed,setSpeed]=useState(1)
  const [start,setStart]=useState(0)
  const [end,setEnd]=useState(0)
  const [loop,setLoop]=useState(false)
  const [answer,setAnswer]=useState('')
  const [result,setResult]=useState<{correct:boolean|null;transcript:string}|null>(null)
  const [editing,setEditing]=useState(false)
  const [transcript,setTranscript]=useState('')
  const [busy,setBusy]=useState(false)
  async function editTranscript(){try{const value=await api<{transcript:string}>(`/media/${track.id}/transcript`);setTranscript(value.transcript);setEditing(!editing)}catch(e){notify((e as Error).message)}}
  async function save(){setBusy(true);try{await api(`/media/${track.id}`,'PATCH',{transcript});setEditing(false);setResult(null);notify("Transcript saved for this file.");refresh()}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  async function check(){setBusy(true);try{setResult(await api(`/media/${track.id}/answer`,'POST',{answer}))}catch(e){notify((e as Error).message)}finally{setBusy(false)}}
  return <section className="panel track-player"><span className="tag">{track.level} {track.lesson?`· Lesson ${track.lesson}`:''}</span><h2>{track.title}</h2><audio ref={player} src={`/media/${track.id}/file`} controls preload="metadata" onTimeUpdate={()=>{const audio=player.current;if(audio&&loop&&end>start&&audio.currentTime>=end)audio.currentTime=start}}/>
    <div className="row wrap audio-controls"><label>Speed<select value={speed} onChange={e=>{const v=Number(e.target.value);setSpeed(v);if(player.current)player.current.playbackRate=v}}>{[.5,.75,1,1.25,1.5].map(v=><option value={v} key={v}>{v}×</option>)}</select></label><button className="button small" onClick={()=>setStart(player.current?.currentTime||0)}>A: {start.toFixed(1)}s</button><button className="button small" onClick={()=>setEnd(player.current?.currentTime||0)}>B: {end.toFixed(1)}s</button><label className="check-row"><input type="checkbox" checked={loop} disabled={end<=start} onChange={e=>setLoop(e.target.checked)}/> Repeat A–B</label></div>
    <label>Your transcription<textarea lang="ja" aria-label="Dictation answer" value={answer} onChange={e=>setAnswer(e.target.value)} placeholder="Listen, then type the Japanese sentence…"/></label><button className="button primary" disabled={busy||!answer.trim()} onClick={check}><Check size={15}/> Check dictation</button>
    {result&&<div className={`feedback ${result.correct===false?'incorrect':'correct'}`}><strong>{result.correct===null?"Dictation saved. This file has no transcript for grading yet.":result.correct?"Matches the saved transcript.":"Not quite the transcript. Listen again and compare."}</strong>{result.transcript&&<p className="japanese" lang="ja">{result.transcript}</p>}</div>}
    <button className="text-button small" onClick={editTranscript}>{editing?"Hide transcript editor":"Add / edit file transcript"}</button>{editing&&<div className="transcript-editor"><label>Original transcript you provide<textarea lang="ja" aria-label="Transcript audio" value={transcript} onChange={e=>setTranscript(e.target.value)}/></label><button className="button small" disabled={busy} onClick={save}><Save size={14}/> Save transcript</button></div>}
  </section>
}
