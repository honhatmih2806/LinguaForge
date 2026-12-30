import {cleanup,fireEvent,render,screen} from '@testing-library/react'
import {afterEach,describe,expect,it,vi} from 'vitest'
import {AnswerInput} from './Exercise'
import type {Question} from './api'

afterEach(cleanup)
const question:Question={id:1,item_id:1,kind:'typing',direction:'reading',prompt:'水',choices:[],status:'approved',metadata:{}}
describe('Japanese answer input',()=>{
  it('T09: Enter during IME composition does not submit',()=>{
    const submit=vi.fn()
    render(<AnswerInput question={question} onSubmit={submit}/>)
    const input=screen.getByRole('textbox')
    fireEvent.compositionStart(input)
    fireEvent.change(input,{target:{value:'みず'}})
    expect(fireEvent.keyDown(input,{key:'Enter',code:'Enter',isComposing:true,keyCode:229})).toBe(false)
    fireEvent.submit(input.closest('form')!)
    expect(submit).not.toHaveBeenCalled()
    fireEvent.compositionEnd(input)
    fireEvent.submit(input.closest('form')!)
    expect(submit).toHaveBeenCalledWith('みず')
  })
  it('preserves duplicate fragments independently',()=>{
    const submit=vi.fn()
    render(<AnswerInput question={{...question,kind:'ordering',choices:['私','は','私','。']}} onSubmit={submit}/>)
    const duplicates=screen.getAllByRole('button',{name:'私'})
    fireEvent.click(duplicates[0]);fireEvent.click(duplicates[1])
    fireEvent.click(screen.getByRole('button',{name:'は'}));fireEvent.click(screen.getByRole('button',{name:'。'}))
    fireEvent.click(screen.getByRole('button',{name:'Check sentence'}))
    expect(submit).toHaveBeenCalledWith('私私は。')
  })
})
