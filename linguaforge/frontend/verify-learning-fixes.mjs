// Read-only production verification: no answers, meanings or ratings submitted.
import {chromium,expect} from '@playwright/test'
import fs from 'node:fs/promises'
const browser=await chromium.launch({headless:true})
try{
  const context=await browser.newContext({viewport:{width:1440,height:1080}})
  const page=await context.newPage(),errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort())
  const base='http://127.0.0.1:8001'
  await page.goto(base)
  await page.getByRole('combobox',{name:'JLPT level'}).selectOption('N5')
  await page.locator('.preview-word .word-open').first().click()
  await expect(page.getByRole('dialog',{name:'Vietnamese meaning'})).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/lookup-in-place.png',animations:'disabled'})
  await page.getByRole('button',{name:'Close translation'}).click()
  await expect(page.getByRole('heading',{name:'A little practice. A little progress.'})).toBeVisible()
  await page.getByLabel('Practice format').selectOption('flashcard')
  await page.getByRole('button',{name:'Start today’s practice'}).click()
  await expect(page.getByRole('heading',{name:'Flashcard settings'})).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/flashcard-settings.png',animations:'disabled'})
  await page.getByRole('button',{name:'Go back',exact:true}).click()
  await page.getByRole('button',{name:'My Words',exact:true}).click()
  await expect(page.getByRole('heading',{name:'My Words',exact:true})).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/personal-dictionary.png',animations:'disabled'})
  await page.getByRole('button',{name:'Reading & Cloze',exact:true}).click()
  await page.getByRole('heading',{name:'わたしの一日',exact:true}).click()
  await page.locator('.reading-passage').waitFor()
  await expect(page.locator('.reading-results')).toHaveCount(0)
  await page.screenshot({path:'../docs/screenshots/reading-practice.png',animations:'disabled'})
  const config=await(await context.request.get(`${base}/dictionary/config`)).json()
  const reading=await(await context.request.get(`${base}/reading/r001`)).json()
  if('translation_en' in reading||'answer' in reading.questions[0]||'answers' in reading.cloze)throw new Error('Premature answer disclosure')
  if(errors.length)throw new Error(errors.join('\n'))
  const result={production:true,read_only:true,lookup_in_place:true,flashcard_settings:true,personal_dictionary:true,reading:true,solutions_hidden:true,
    meaning_check_configured:config.configured,claude_live_request_performed:false,page_errors:errors}
  await fs.writeFile('../data/LEARNING_FIXES_REPORT.json',JSON.stringify(result,null,2))
  console.log(JSON.stringify(result))
}finally{await browser.close()}
