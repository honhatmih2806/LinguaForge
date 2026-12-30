import {act,renderHook} from '@testing-library/react'
import {afterEach,expect,it,vi} from 'vitest'
import {useCountdown} from './useCountdown'
afterEach(()=>vi.useRealTimers())
it('pauses remaining time for a dictionary, resets for a new card, and fires once',()=>{
  vi.useFakeTimers();const timeout=vi.fn()
  const hook=renderHook(({paused,key}:{paused:boolean;key:string})=>useCountdown(10,key,timeout,paused),{initialProps:{paused:false,key:'card1'}})
  act(()=>vi.advanceTimersByTime(4000));expect(hook.result.current).toBe(6)
  hook.rerender({paused:true,key:'card1'});act(()=>vi.advanceTimersByTime(20000));expect(hook.result.current).toBe(6)
  hook.rerender({paused:false,key:'card1'});act(()=>vi.advanceTimersByTime(6000));expect(timeout).toHaveBeenCalledTimes(1)
  act(()=>vi.advanceTimersByTime(5000));expect(timeout).toHaveBeenCalledTimes(1)
  hook.rerender({paused:false,key:'card2'});expect(hook.result.current).toBe(10)
})
