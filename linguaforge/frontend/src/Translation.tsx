import {useState} from 'react'
import {Languages} from 'lucide-react'
import DictionaryModal from './DictionaryModal'
export default function EnglishMeaning({text,className='',buttonOnly=false}:{text:string;className?:string;buttonOnly?:boolean}){
  const [open,setOpen]=useState(false)
  return <><span className={`english-meaning ${className}`}>{!buttonOnly&&<span>{text}</span>}<button type="button" className="translate-button" title="Translate meaning into Vietnamese" aria-label={`Translate ${text.slice(0,80)} into Vietnamese`} onClick={e=>{e.preventDefault();e.stopPropagation();setOpen(true)}}><Languages size={12}/><span>VI</span></button></span>{open&&<DictionaryModal word={text} close={()=>setOpen(false)}/>}</>
}
