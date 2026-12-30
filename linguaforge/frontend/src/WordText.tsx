import {useState} from 'react'
import DictionaryModal from './DictionaryModal'
export default function WordText({text,lang='ja'}:{text:string;lang?:'ja'|'en'}){
  const [word,setWord]=useState<string|null>(null)
  const parts=Array.from(new Intl.Segmenter(lang,{granularity:'word'}).segment(text))
  return <>{parts.map((part,i)=>part.isWordLike?<button key={i} type="button" className="lookup-word" aria-label={`Look up ${part.segment}`} onClick={e=>{e.stopPropagation();e.preventDefault();setWord(part.segment)}}>{part.segment}</button>:<span key={i}>{part.segment}</span>)}{word&&<DictionaryModal word={word} lang={lang} context={text} close={()=>setWord(null)}/>}</>
}
