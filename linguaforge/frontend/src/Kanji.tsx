import {useEffect, useRef, useState} from 'react'
import {Pencil, Play, RotateCcw} from 'lucide-react'

export default function Kanji({character}: {character:string}) {
  const [paths, setPaths] = useState<string[]>([])
  const [error, setError] = useState('')
  const [replay, setReplay] = useState(0)
  const canvas = useRef<HTMLCanvasElement>(null)
  const drawing = useRef(false)
  useEffect(() => {
    let active = true
    setError(''); setPaths([])
    const hex = character.codePointAt(0)!.toString(16).padStart(5,'0')
    fetch(`/kanji/${hex}.svg`).then(r => {if (!r.ok) throw new Error('Stroke data is not bundled for this character.'); return r.text()}).then(text => {
      const svg = new DOMParser().parseFromString(text,'image/svg+xml')
      const lines = Array.from(svg.querySelectorAll('path')).filter(p => /-s\d+$/.test(p.id)).map(p => p.getAttribute('d') || '')
      if (!lines.length) throw new Error('Stroke data is not available.')
      if (active) setPaths(lines)
    }).catch(e => {if (active) setError(e.message)})
    return () => {active=false}
  },[character])
  function point(event: React.PointerEvent<HTMLCanvasElement>) {
    const rect = event.currentTarget.getBoundingClientRect()
    return [(event.clientX-rect.left)*320/rect.width,(event.clientY-rect.top)*320/rect.height]
  }
  return <section className="kanji-practice"><div className="row between"><h3>Stroke order & writing</h3><span className="tag">KanjiVG</span></div>
    <div className="writing-grids"><div className="writing-cell"><svg key={replay} viewBox="0 0 109 109" aria-label={`Stroke order for ${character}`}><path className="grid-line" d="M54.5 0V109M0 54.5H109M0 0L109 109M109 0L0 109"/>{paths.map((d,i) => <path key={i} d={d} pathLength="1" className="kanji-stroke" style={{animationDelay:`${i*.65}s`}}/>)}</svg></div>
    <div className="writing-cell"><span className="trace-character" lang="ja">{character}</span><canvas ref={canvas} width="320" height="320" aria-label="Kanji writing practice" onPointerDown={e => {drawing.current=true; e.currentTarget.setPointerCapture(e.pointerId); const ctx=e.currentTarget.getContext('2d')!; ctx.strokeStyle=getComputedStyle(document.documentElement).getPropertyValue('--ink');ctx.lineWidth=6;ctx.lineCap='round';ctx.beginPath();const [x,y]=point(e);ctx.moveTo(x,y)}} onPointerMove={e => {if (!drawing.current) return;const ctx=e.currentTarget.getContext('2d')!;const [x,y]=point(e);ctx.lineTo(x,y);ctx.stroke()}} onPointerUp={() => {drawing.current=false}} onPointerCancel={() => {drawing.current=false}}/></div></div>
    {error && <p className="notice">{error}</p>}
    <div className="row between"><button className="text-button" onClick={() => setReplay(r=>r+1)}><Play size={15}/> Replay strokes</button><button className="text-button" onClick={() => canvas.current?.getContext('2d')?.clearRect(0,0,320,320)}><RotateCcw size={15}/> Clear writing</button></div><p className="small muted"><Pencil size={13}/> Trace with your mouse, pen, or finger. Writing is for practice and is not automatically scored.</p>
  </section>
}
