import {chromium,expect} from '@playwright/test'
import fs from 'node:fs/promises'
const report=JSON.parse(await fs.readFile('../data/IMPORT_BAI2829_REPORT.json','utf8'))
const source=report.result.source_id
const browser=await chromium.launch({headless:true})
try{
  const page=await browser.newPage({viewport:{width:1440,height:1080}})
  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  const base='http://127.0.0.1:8001'
  const result=await(await page.request.get(`${base}/library?level=N4&source=${source}&limit=200`)).json()
  if(result.total!==139)throw new Error('Missing imported source items')
  const grammar=await(await page.request.get(`${base}/library?level=N4&source=${source}&type=grammar`)).json()
  if(grammar.total!==11)throw new Error('Missing grammar entries')
  await page.goto(base)
  await page.getByRole('combobox',{name:'JLPT level'}).selectOption('N4')
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await expect(page.getByLabel('Nguồn dữ liệu').locator(`option[value="${source}"]`)).toHaveCount(0)
  await page.getByLabel('Nguồn dữ liệu').selectOption('local-minna')
  await page.getByLabel('Bài Minna').selectOption('29')
  await page.getByRole('tab',{name:'Grammar',exact:true}).click()
  await expect(page.locator('.word-card')).toHaveCount(6)
  await expect(page.locator('.grammar-card-title').filter({hasText:'Hoàn thành hành động và sự tiếc nuối'})).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/minna2-bai29-grammar.png',animations:'disabled'})
  await page.setViewportSize({width:375,height:812})
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw new Error('Grammar cards overflow')
  await page.screenshot({path:'../docs/screenshots/minna2-bai29-mobile.png',animations:'disabled'})
  await page.locator('.word-card').filter({hasText:'Hoàn thành hành động và sự tiếc nuối'}).click()
  await expect(page.locator('.grammar-formula')).toHaveText('Vて しまいました／Vて しまいます')
  await expect(page.getByText('NGHĨA VIỆT & GHI CHÚ ĐƯỢC NẠP · BÀI 29',{exact:true})).toBeVisible()
  await page.getByText('Xem giải thích / ghi chú gốc',{exact:true}).click()
  await page.screenshot({path:'../docs/screenshots/bai2829-imported.png',animations:'disabled'})
  if(errors.length)throw new Error(errors.join('\n'))
  console.log(JSON.stringify({source,total:result.total,grammar:grammar.total,vocabulary:result.total-grammar.total,merged_into_minna2:true,bai29_grammar:6,named_cards:true,mobile_overflow:false,vietnamese_notes_visible:true,page_errors:errors}))
}finally{await browser.close()}
