import {useEffect,useRef,useState} from 'react'
export function useCountdown(seconds:number|null,key:string,onTimeout:()=>void,paused=false){
  const [left,setLeft]=useState<number|null>(seconds)
  const callback=useRef(onTimeout),pause=useRef(paused)
  callback.current=onTimeout;pause.current=paused
  useEffect(()=>{
    setLeft(seconds);if(seconds===null)return
    let remaining=seconds*1000,last=Date.now(),fired=false
    const id=setInterval(()=>{const now=Date.now();if(!pause.current&&!fired){remaining=Math.max(0,remaining-(now-last));setLeft(Math.ceil(remaining/1000));if(remaining===0){fired=true;callback.current()}}last=now},100)
    return()=>clearInterval(id)
  },[seconds,key])
  return left
}
