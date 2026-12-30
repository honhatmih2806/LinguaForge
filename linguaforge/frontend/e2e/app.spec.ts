import {test,expect} from '@playwright/test'

test('dashboard loads and a flashcard schedules its next review',async({page})=>{
  await page.setViewportSize({width:1440,height:1100})
  await page.goto('/')
  await expect(page.getByRole('heading',{name:'A little practice. A little progress.'})).toBeVisible()
  await page.screenshot({path:'test-results/dashboard-desktop.png',fullPage:true})
  await page.getByLabel('Practice format').selectOption('flashcard')
  await page.getByRole('button',{name:'Start today’s practice'}).click()
  await page.getByLabel("Flashcard session source").selectOption('new')
  await page.getByRole('button',{name:"Start flashcards",exact:true}).click()
  await expect(page.getByRole('button',{name:'Reveal answer'})).toBeVisible()
  await page.keyboard.press('Space')
  await expect(page.getByRole('button',{name:'Good 3'})).toBeVisible()
  const saved=page.waitForResponse(r=>r.url().includes('/reviews')&&r.request().method()==='POST')
  await page.keyboard.press('3')
  expect((await saved).ok()).toBeTruthy()
  await expect(page.getByRole('button',{name:'Reveal answer'})).toBeVisible()
})

test('T08: all app requests stay local with external network blocked',async({page})=>{
  const external:string[]=[]
  await page.route('**/*',route=>{const url=new URL(route.request().url());if(url.hostname==='127.0.0.1')void route.continue();else{external.push(url.href);void route.abort()}})
  await page.goto('/')
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await page.getByRole('tab',{name:'Kanji',exact:true}).click()
  await page.locator('.word-card').first().click()
  await expect(page.getByLabel('Stroke order for 山')).toBeVisible()
  await expect(page.locator('.kanji-stroke')).toHaveCount(3)
  expect(external).toEqual([])
})

test('T10: main screens and details fit a 375px viewport',async({page})=>{
  await page.setViewportSize({width:375,height:812})
  await page.goto('/')
  for(const name of ['Today','Library','Create','Progress','About & help']){
    await page.getByRole('button',{name:'Open menu'}).click()
    await page.getByRole('button',{name,exact:true}).click()
    await page.waitForTimeout(150)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy()
  }
  await page.getByRole('button',{name:'Open menu'}).click()
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await page.getByRole('tab',{name:'Kanji',exact:true}).click()
  await page.locator('.word-card').first().click()
  await expect(page.getByRole('dialog')).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy()
  await page.screenshot({path:'test-results/kanji-mobile.png',fullPage:true})
})

test('CSV import reports missing fields and duplicates, generated drafts require approval',async({page})=>{
  await page.goto('/')
  await page.getByRole('button',{name:'Create',exact:true}).click()
  await page.getByLabel('Import CSV').setInputFiles({name:'test.csv',mimeType:'text/csv',buffer:Buffer.from('type,japanese,reading,english\nvocab,試験用,しけんよう,for testing\nvocab,不足,,\n')})
  await expect(page.getByText('1 items imported',{exact:true})).toBeVisible()
  await expect(page.getByText('Line 3: Missing: english',{exact:true})).toBeVisible()
  await page.locator('.item-picker summary').click()
  await page.locator('.check-row').filter({hasText:'試験用'}).getByRole('checkbox').check()
  await page.getByLabel('Exercise',{exact:true}).selectOption('flashcard')
  await page.getByRole('button',{name:'Generate drafts'}).click()
  const draft=page.locator('.question-review').filter({hasText:'試験用'}).first()
  await expect(draft).toBeVisible()
  await draft.getByRole('button',{name:'Approve',exact:true}).click()
  await expect(draft).toHaveCount(0)
  await page.getByLabel('Question status').selectOption('approved')
  await expect(page.locator('.question-review').filter({hasText:'試験用'})).toHaveCount(1)
})

test('multiple choice, typing, cloze, matching and ordering work end to end',async({page,request})=>{
  for(const kind of ['mcq','typing','cloze','matching','ordering']){
    await page.goto('/')
    await page.getByLabel('Practice format').selectOption(kind)
    const session=page.waitForResponse(r=>r.url().includes('/session/today'))
    await page.getByRole('button',{name:'Start today’s practice'}).click()
    const q=(await (await session).json()).questions[0]
    expect(q).toBeTruthy()
    const all=await (await request.get('/questions?status=approved')).json()
    const expected=all.find((x:{id:number})=>x.id===q.id)
    if(kind==='mcq')await page.getByRole('button').filter({hasText:expected.answers[0]}).last().click()
    if(kind==='typing'||kind==='cloze'){await page.getByRole('textbox').fill(expected.answers[0]);await page.getByRole('button',{name:'Check answer'}).click()}
    if(kind==='matching'){
      const pairs=JSON.parse(expected.answers[0])
      for(const left of q.metadata.left)await page.getByLabel(`Match ${left.text}`,{exact:true}).selectOption(pairs[left.id])
      await page.getByRole('button',{name:'Check pairs'}).click()
    }
    if(kind==='ordering'){
      let remainder=expected.answers[0]
      const remaining=[...q.choices]
      while(remainder){const index=remaining.findIndex((c:string)=>c&&remainder.startsWith(c));expect(index).toBeGreaterThanOrEqual(0);const token=remaining[index];await page.locator('.fragments button:enabled').filter({hasText:token}).first().click();remainder=remainder.slice(token.length);remaining[index]=''}
      await page.getByRole('button',{name:'Check sentence'}).click()
    }
    await expect(page.getByText('✓ WELL DONE',{exact:true})).toBeVisible()
  }
})

test('theme and furigana preferences persist after reload',async({page})=>{
  await page.goto('/')
  await page.getByRole('button',{name:'Switch to dark theme'}).click()
  await page.getByRole('button',{name:'Toggle furigana'}).click()
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme','dark')
  await expect(page.getByRole('button',{name:'Toggle furigana'})).toHaveAttribute('aria-pressed','false')
})

test('learning path opens a chapter and audio has a local-file fallback',async({page})=>{
  await page.goto('/')
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await page.getByRole('tab',{name:'Learning path'}).click()
  await expect(page.locator('.lesson-card')).toHaveCount(8)
  await page.locator('.lesson-card').first().click()
  await expect(page.locator('.word-card')).toHaveCount(5)
  await page.getByRole('button',{name:'Today',exact:true}).click()
  await page.getByLabel('Practice format').selectOption('dictation')
  await page.getByRole('button',{name:'Start today’s practice'}).click()
  await expect(page.getByLabel('Local recording')).toBeAttached()
  const voice=await page.evaluate(()=>speechSynthesis.getVoices().some(v=>v.lang.startsWith('ja')&&v.localService))
  if(!voice){
    await expect(page.getByRole('textbox')).toBeDisabled()
    await page.getByLabel('Local recording').setInputFiles({name:'local.wav',mimeType:'audio/wav',buffer:Buffer.from('RIFF')})
    await expect(page.getByRole('textbox')).toBeEnabled()
  }
})

test('placement assessment hides answers until completion and saves the score',async({page,request})=>{
  const approved=await(await request.get('/questions?status=approved')).json()
  // Restrict this assessment to typing to exercise completion without relying on random formats.
  await page.route('**/exam?*',async route=>{const response=await route.fetch();const data=await response.json();const selected=approved.filter((q:{kind:string})=>q.kind==='typing').slice(0,3);data.questions=selected.map((q:Record<string,unknown>)=>{const result={...q};delete result.answers;delete result.explanation;return result});await route.fulfill({response,json:data})})
  await page.goto('/')
  await page.getByRole('button',{name:'Placement check'}).click()
  for(let index=0;index<3;index++){
    await expect(page.locator('.answer-reveal')).toHaveCount(0)
    await page.getByRole('textbox').fill('wrong')
    await page.getByRole('button',{name:'Check answer'}).click()
  }
  await expect(page.getByText(/0 \/ 3 correct/)).toBeVisible()
  expect((await(await request.get('/stats')).json()).exams[0].total).toBe(3)
})
