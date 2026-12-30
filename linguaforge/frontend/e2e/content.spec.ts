import {test,expect} from '@playwright/test'
import path from 'node:path'

test('Courses separates levels and opens the selected vocabulary branch',async({page,request})=>{
  const csv='type,japanese,reading,english,level\nvocab,確認,かくにん,confirmation,N3\n'
  await request.post('/import',{multipart:{file:{name:'n3.csv',mimeType:'text/csv',buffer:Buffer.from(csv)}}})
  await page.goto('/')
  await page.getByRole('button',{name:'Courses',exact:true}).click()
  await page.getByRole('combobox',{name:'JLPT level'}).selectOption('N3')
  await expect(page.locator('.level-card.selected')).toContainText('N3')
  await page.locator('.branch-card').filter({hasText:"Vocabulary"}).first().click()
  await expect(page.locator('.word-card')).toHaveCount(1)
  await expect(page.locator('.word-card')).toContainText('確認')
})

test('Vietnamese button opens offline meaning without opening the item card',async({page,request})=>{
  await request.put('/translations',{data:{english:'water',vietnamese:'nước'}})
  const external:string[]=[]
  await page.route('**/*',route=>{const url=new URL(route.request().url());if(url.hostname==='127.0.0.1')void route.continue();else{external.push(url.href);void route.abort()}})
  await page.goto('/')
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await page.getByRole('button',{name:'Translate water into Vietnamese',exact:true}).first().click()
  const dialog=page.getByRole('dialog',{name:"Vietnamese meaning"})
  await expect(dialog).toBeVisible()
  await expect(dialog.getByText('nước',{exact:true})).toBeVisible()
  await expect(page.getByRole('dialog',{name:'Study item details'})).toHaveCount(0)
  await page.getByRole('button',{name:"Close translation"}).click()
  expect(external).toEqual([])
})

test('book upload renders every page and persists answers by page',async({page})=>{
  await page.setViewportSize({width:375,height:812})
  await page.goto('/')
  await page.getByRole('button',{name:'Open menu'}).click()
  await page.getByRole('button',{name:"Books & Workbooks",exact:true}).click()
  await page.getByLabel("Import document category").selectOption('workbook')
  await page.getByLabel("Import book",{exact:true}).setInputFiles(path.resolve('e2e/fixtures/original-workbook.pdf'))
  await expect(page.getByRole('heading',{name:'original-workbook',exact:true})).toBeVisible()
  await expect(page.getByAltText('Page 1 of original-workbook')).toBeVisible()
  await page.locator('textarea.page-answer').fill('1. 私は学生です。')
  await page.getByRole('button',{name:"Save answers",exact:true}).click()
  await page.getByRole('button',{name:'Trang sau',exact:true}).click()
  await expect(page.getByAltText('Page 2 of original-workbook')).toBeVisible()
  await expect(page.locator('textarea.page-answer')).toHaveValue('')
  await page.getByRole('button',{name:"Previous page",exact:true}).click()
  await expect(page.locator('textarea.page-answer')).toHaveValue('1. 私は学生です。')
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy()
  await page.screenshot({path:'test-results/book-reader-mobile.png',fullPage:true})
})

test('audio upload links a lesson, saves a transcript and checks dictation',async({page})=>{
  await page.goto('/')
  await page.getByRole('combobox',{name:'JLPT level'}).selectOption('N4')
  await page.getByRole('button',{name:'Listening',exact:true}).click()
  await page.getByLabel("Audio lesson").fill('26')
  await page.getByLabel("Import audio",{exact:true}).setInputFiles(path.resolve('e2e/fixtures/original-audio.wav'))
  await expect(page.locator('.track-row')).toHaveCount(1)
  await page.locator('.track-row').first().click()
  await expect(page.locator('.track-player audio')).toHaveAttribute('src',/\/media\/\d+\/file/)
  await page.getByRole('button',{name:"Add / edit file transcript"}).click()
  await page.getByLabel('Transcript audio',{exact:true}).fill('水を飲みます。')
  await page.getByRole('button',{name:"Save transcript",exact:true}).click()
  await page.getByLabel("Dictation answer",{exact:true}).fill('水を飲みます。')
  await page.getByRole('button',{name:"Check dictation"}).click()
  await expect(page.getByText("Matches the saved transcript.",{exact:true})).toBeVisible()
})

test('question bank follows draft approval, publication, timed exam and saved score',async({page,request})=>{
  const template=await(await request.get('/question-bank/template')).json()
  template.title='Bộ đề UI N3'
  template.level='N3'
  template.questions[0].prompt='水 · UI exam'
  await page.goto('/')
  await page.getByRole('combobox',{name:'JLPT level'}).selectOption('N3')
  await page.getByRole('button',{name:"Practice Tests",exact:true}).click()
  await page.getByLabel("Import question bank",{exact:true}).setInputFiles({name:'bank.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(template))})
  await expect(page.locator('.exam-set-card').filter({hasText:'Bộ đề UI N3'})).toBeVisible()
  await page.getByRole('button',{name:'Create',exact:true}).click()
  const draft=page.locator('.question-review').filter({hasText:'水 · UI exam'})
  await draft.getByRole('button',{name:'Approve',exact:true}).click()
  await page.getByRole('button',{name:"Practice Tests",exact:true}).click()
  await page.getByLabel("Test status").selectOption('draft')
  await page.getByRole('button',{name:"Publish reviewed questions"}).click()
  await page.getByRole('button',{name:"Start test"}).click()
  await expect(page.locator('.exam-timer')).toBeVisible()
  await expect(page.locator('.answer-reveal')).toHaveCount(0)
  await page.locator('.answer-option').filter({hasText:'water'}).click()
  await expect(page.getByText('Saved answer: water',{exact:true})).toBeVisible()
  await page.getByRole('button',{name:"Save draft & leave"}).click()
  await page.getByRole('button',{name:"Start test"}).click()
  await expect(page.getByText('Saved answer: water',{exact:true})).toBeVisible()
  await page.getByRole('button',{name:"Submit test",exact:true}).click()
  await expect(page.locator('.exam-score')).toContainText('1 / 1')
  await expect(page.locator('.exam-results')).toContainText('Question 1 · Correct')
})

test('all new sections fit 375px and expose distinct level controls',async({page})=>{
  await page.setViewportSize({width:375,height:812})
  await page.goto('/')
  for(const name of ['Courses',"Books & Workbooks",'Listening',"Practice Tests"]){
    await page.getByRole('button',{name:'Open menu'}).click()
    await page.getByRole('button',{name,exact:true}).click()
    await expect(page.getByRole('combobox',{name:'JLPT level'})).toBeVisible()
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy()
  }
})
