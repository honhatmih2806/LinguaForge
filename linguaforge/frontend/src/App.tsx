import {useEffect,useRef,useState} from 'react'
import {BookOpen,ChartNoAxesCombined,Check,ChevronRight,CircleHelp,ClipboardList,Download,GraduationCap,Globe,Headphones,Home,LibraryBig,Menu,Moon,Plus,RefreshCw,ShieldCheck,Sun,X} from 'lucide-react'
import {useData} from './hooks'
import type {Stats} from './api'
import {JLPT_LEVELS} from './api'
import Dashboard from './Dashboard'
import Library from './Library'
import Studio from './Studio'
import Progress from './Progress'
import Study from './Study'
import Courses from './Courses'
import type {CourseChoice} from './Courses'
import Books from './Books'
import Listening from './Listening'
import Exams,{ExamRunner} from './Exams'
import About from './About'
import Reading from './Reading'
import PersonalWords from './PersonalWords'
import Resources from './Resources'
import type {OpenAsset} from './Resources'

export default function App(){
  const [page,setPage]=useState('today')
  const [revision,setRevision]=useState(0)
  const [level,setLevelState]=useState(()=>{const saved=localStorage.getItem('lf-level');return saved&&JLPT_LEVELS.includes(saved)?saved:'N5'})
  const [dark,setDark]=useState(()=>localStorage.getItem('lf-dark')==='true')
  const [furigana,setFurigana]=useState(()=>localStorage.getItem('lf-furigana')!=='false')
  const [sidebar,setSidebar]=useState(false)
  const [direction,setDirection]=useState('ja_en')
  const [kind,setKind]=useState('')
  const [itemType,setItemType]=useState('')
  const [libraryType,setLibraryType]=useState('')
  const [contentSource,setContentSource]=useState('')
  const [contentLesson,setContentLesson]=useState('')
  const [newLimit,setNewLimit]=useState(10)
  const [study,setStudy]=useState<string|null>(null)
  const [examId,setExamId]=useState<number|null>(null)
  const [focusedLibraryItem,setFocusedLibraryItem]=useState<number|null>(null)
  const [focusedBook,setFocusedBook]=useState<number|null>(null)
  const [focusedTrack,setFocusedTrack]=useState<number|null>(null)
  const [toast,setToast]=useState('')
  const timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined)
  const {data:stats,error}=useData<Stats>(`/stats?level=${level}`,revision)
  useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light';localStorage.setItem('lf-dark',String(dark))},[dark])
  useEffect(()=>{localStorage.setItem('lf-furigana',String(furigana))},[furigana])
  useEffect(()=>{localStorage.setItem('lf-level',level)},[level])
  useEffect(()=>()=>clearTimeout(timer.current),[])
  useEffect(()=>{const open=(event:Event)=>{const item=(event as CustomEvent<{id:number;level:string}>).detail;navigate('library');setLevelState(item.level);setFocusedLibraryItem(item.id)};window.addEventListener('linguaforge:open-library',open);return()=>window.removeEventListener('linguaforge:open-library',open)},[])
  function notify(message:string){setToast(message);clearTimeout(timer.current);timer.current=setTimeout(()=>setToast(''),6000)}
  function setLevel(value:string){setFocusedLibraryItem(null);setFocusedBook(null);setFocusedTrack(null);setLevelState(value);setStudy(null);setExamId(null);setItemType('');setContentSource('');setContentLesson('');setRevision(r=>r+1)}
  function navigate(value:string){setFocusedLibraryItem(null);setFocusedBook(null);setFocusedTrack(null);setPage(value);setStudy(null);setExamId(null);setSidebar(false);setLibraryType('');setItemType('');setContentSource('');setContentLesson('');window.scrollTo({top:0,behavior:'smooth'})}
  function done(){setStudy(null);setExamId(null);setRevision(r=>r+1)}
  function choose(choice:CourseChoice){setLevelState(choice.level);setSidebar(false);setItemType(choice.type||'');setContentSource(choice.source||'');setContentLesson(choice.lesson||'');if(choice.page==='study'){setKind(choice.kind||'flashcard');setDirection('ja_en');setStudy('study')}else{setLibraryType(choice.type||'');setPage(choice.page)}window.scrollTo(0,0)}
  function openAsset(asset:OpenAsset){navigate(asset.kind==='document'?'books':'listening');setLevelState(asset.level);if(asset.kind==='document')setFocusedBook(asset.id);else setFocusedTrack(asset.id)}
  const nav=[['today','Today',Home],['courses','Courses',GraduationCap],['resources',"Web Resources",Globe],['reading',"Reading & Cloze",BookOpen],['mywords',"My Words",BookOpen],['library','Library',BookOpen],['books',"Books & Workbooks",LibraryBig],['listening','Listening',Headphones],['exams',"Practice Tests",ClipboardList],['create','Create',Plus],['progress','Progress',ChartNoAxesCombined]] as const
  const pageName=nav.find(n=>n[0]===page)?.[1]||'About'
  return <div className="app-shell">
    {sidebar&&<div className="sidebar-scrim" onClick={()=>setSidebar(false)}/>}
    <aside className={`sidebar ${sidebar?'is-open':''}`}><a href="#" className="brand" onClick={e=>{e.preventDefault();navigate('today')}}><span className="brand-mark" lang="ja">言</span><div><strong>LinguaForge<span>2</span></strong><small>A LITTLE JAPANESE, EVERY DAY</small></div></a><div className="sidebar-section-label">YOUR LEARNING SPACE</div>
      <nav>{nav.map(([id,label,Icon])=><button key={id} onClick={()=>navigate(id)} className={`nav-item ${page===id?'active':''}`}><Icon size={19}/><span>{label}</span>{id==='create'&&!!stats?.drafts&&<small>{stats.drafts}</small>}{page===id&&<span className="nav-active-dot"/>}</button>)}</nav>
      <div className="sidebar-level-note"><span className="tag">N5 → N1</span><p lang="ja">少しずつ、毎日。</p></div>
      <div className="sidebar-bottom"><button className="nav-item" onClick={()=>navigate('about')}><CircleHelp size={18}/>About & help</button><a className="nav-item" href="/export" download><Download size={18}/>Back up progress</a><div className="local-status"><span className="online-dot"/><div><strong>Your own quiet space</strong><small>Local storage · No account needed</small></div><ShieldCheck size={16}/></div></div>
    </aside>
    <div className="main-shell"><header className="topbar"><div className="row"><button className="icon-button mobile-menu" aria-label="Open menu" onClick={()=>setSidebar(true)}><Menu size={22}/></button><span className="breadcrumb">My workspace <ChevronRight size={13}/> <strong>{examId?"Test":study?'Practice':pageName}</strong></span></div><div className="topbar-actions"><label className="global-level-label"><span className="sr-only">JLPT level</span><select aria-label="JLPT level" value={level} onChange={e=>setLevel(e.target.value)}>{JLPT_LEVELS.map(l=><option key={l} value={l}>JLPT {l}</option>)}</select></label><button className={`furigana-toggle ${furigana?'on':''}`} aria-label="Toggle furigana" aria-pressed={furigana} title="Show reading hints in the library" onClick={()=>setFurigana(!furigana)}><span lang="ja">あ</span><small>Furigana</small></button><button className="icon-button" aria-label={dark?'Switch to light theme':'Switch to dark theme'} onClick={()=>setDark(!dark)}>{dark?<Sun size={18}/>:<Moon size={18}/>}</button><span className="avatar" lang="ja">学</span></div></header>
      <main>{error&&<div className="error connection-error" role="alert"><strong>Cannot connect to the local server.</strong><p>Start LinguaForge with start.cmd, then try again. {error}</p><button className="button" onClick={()=>setRevision(r=>r+1)}><RefreshCw size={16}/> Retry</button></div>}
        {examId?<ExamRunner key={examId} id={examId} done={done}/>:study?<Study key={`${study}-${level}-${itemType}`} direction={direction} kind={kind} newLimit={newLimit} mode={study} furigana={furigana} level={level} type={itemType} source={contentSource} lesson={contentLesson} done={done} notify={notify}/>:page==='today'&&stats?<Dashboard stats={stats} direction={direction} setDirection={setDirection} kind={kind} setKind={setKind} newLimit={newLimit} setNewLimit={setNewLimit} start={mode=>{setItemType('');setContentSource('');setContentLesson('');setStudy(mode||'study');window.scrollTo(0,0)}} navigate={navigate} furigana={furigana} level={level}/>:page==='courses'?<Courses level={level} setLevel={setLevel} choose={choose}/>:page==='resources'?<Resources level={level} notify={notify} openAsset={openAsset}/>:page==='reading'?<Reading key={level} level={level}/>:page==='mywords'?<PersonalWords/>:page==='library'?<Library key={`${level}-${libraryType}-${contentSource}-${contentLesson}-${focusedLibraryItem}`} furigana={furigana} level={level} initialItemId={focusedLibraryItem} initialType={libraryType} initialSource={contentSource} initialLesson={contentLesson}/>:page==='books'?<Books key={`${level}-${contentLesson}-${focusedBook}`} level={level} notify={notify} initialLesson={contentLesson} initialDocumentId={focusedBook}/>:page==='listening'?<Listening key={`${level}-${focusedTrack}`} level={level} notify={notify} initialTrackId={focusedTrack}/>:page==='exams'?<Exams level={level} start={id=>{setExamId(id);window.scrollTo(0,0)}} notify={notify}/>:page==='create'?<Studio key={level} notify={notify} refresh={()=>setRevision(r=>r+1)} level={level}/>:page==='progress'&&stats?<Progress stats={stats}/>:page==='about'?<About/>:!error?<div className="loading"><span className="brand-mark" lang="ja">言</span><p>Opening your learning space…</p></div>:null}
      </main>
    </div>{toast&&<div className="toast" role="status"><Check size={17}/><span>{toast}</span><button aria-label="Dismiss notification" onClick={()=>setToast('')}><X size={16}/></button></div>}
  </div>
}
