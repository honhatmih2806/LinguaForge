import {useEffect, useState} from 'react'
import {api} from './api'

export function useData<T>(url: string, revision = 0) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let active = true
    setError('')
    api<T>(url).then(value => {if (active) setData(value)}).catch(err => {if (active) setError(err.message)})
    return () => {active = false}
  }, [url, revision])
  return {data, error}
}

export function useVoice() {
  const [voice, setVoice] = useState<SpeechSynthesisVoice | undefined>()
  useEffect(() => {
    if (!('speechSynthesis' in window)) return
    const update = () => setVoice(speechSynthesis.getVoices().find(v => v.lang.startsWith('ja') && v.localService))
    update()
    speechSynthesis.addEventListener('voiceschanged', update)
    return () => speechSynthesis.removeEventListener('voiceschanged', update)
  }, [])
  return voice
}

export function speak(text: string, voice: SpeechSynthesisVoice) {
  speechSynthesis.cancel()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'ja-JP'
  utterance.voice = voice
  utterance.rate = .8
  speechSynthesis.speak(utterance)
}
