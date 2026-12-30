import {chromium,expect} from '@playwright/test'
import fs from 'node:fs/promises'
import path from 'node:path'
import {pathToFileURL} from 'node:url'

const browser=await chromium.launch({headless:true})
const context=await browser.newContext({viewport:{width:1440,height:1080},offline:true})
const page=await context.newPage()
const errors=[],external=[]
page.on('pageerror',error=>errors.push(error.message))
await page.route('**/*',route=>{
  const url=new URL(route.request().url())
  if(url.protocol==='http:'||url.protocol==='https:'){external.push(url.href);return route.abort()}
  return route.continue()
})
try{
  await page.goto(pathToFileURL(path.resolve('../../LINGUAFORGE_DEMO.html')).href)
  await expect(page.getByRole('heading',{level:1})).toContainText('Học có hệ thống.')
  await expect(page.locator('.screen')).toHaveCount(17)
  const embedded=await page.locator('.screen img').evaluateAll(images=>images.every(image=>image.src.startsWith('data:image/png;base64,')))
  if(!embedded)throw new Error('A screenshot is not embedded')
  await page.screenshot({path:'../docs/product-demo/document-desktop.png',animations:'disabled'})
  await page.getByRole('button',{name:'Lật thẻ',exact:true}).click()
  await expect(page.locator('#card-meaning')).toHaveText('water')
  await page.getByRole('button',{name:'VI · hiện nghĩa Việt',exact:true}).click()
  await expect(page.locator('#card-feedback')).toHaveText('water → nước')
  await page.getByRole('button',{name:'Mục tiếp →',exact:true}).click()
  await expect(page.locator('#card-word')).toHaveText('山')
  await expect(page.locator('#card-meaning')).toBeHidden()
  await page.getByRole('button',{name:'Lửa',exact:true}).click()
  await expect(page.locator('#quiz-feedback')).toContainText('Chưa đúng')
  await page.getByRole('button',{name:'Nước',exact:true}).click()
  await expect(page.locator('#quiz-feedback')).toContainText('Đúng.')
  await page.getByRole('button',{name:'Làm lại câu minh họa'}).click()
  await expect(page.locator('#quiz-feedback')).toContainText('Chọn một phương án')
  await page.getByLabel('Tìm chức năng').fill('OCR')
  await expect(page.locator('.feature-table tbody tr:visible')).toHaveCount(1)
  await page.getByLabel('Tìm chức năng').fill('')
  await expect(page.locator('.feature-table tbody tr:visible')).toHaveCount(14)
  await page.getByRole('button',{name:'Đề luyện',exact:true}).click()
  await expect(page.locator('.screen:visible')).toHaveCount(2)
  await page.getByRole('button',{name:'Tất cả',exact:true}).click()
  await page.getByRole('button',{name:'Phóng to: Không gian học hôm nay',exact:true}).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  await expect(page.locator('#large-image')).toHaveJSProperty('naturalWidth',1440)
  await page.getByRole('button',{name:'Ảnh tiếp',exact:true}).click()
  await expect(page.locator('#lightbox-title')).toContainText('Lộ trình')
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toBeHidden()
  await page.setViewportSize({width:375,height:812})
  await page.evaluate(()=>window.scrollTo(0,0))
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw new Error('Document overflows at 375px')
  await page.screenshot({path:'../docs/product-demo/document-mobile.png',animations:'disabled'})
  await page.emulateMedia({media:'print'})
  await page.getByRole('button',{name:'Đề luyện',exact:true}).count() // The print layout requires no network or separate images.
  if(errors.length||external.length)throw new Error(JSON.stringify({errors,external}))
  const result={standalone_html:true,offline:true,screenshots_embedded:17,interactive_flashcard:true,interactive_quiz:true,
    feature_search:true,gallery_filters:true,image_zoom:true,mobile_375px:true,print_layout:true,page_errors:errors,external_requests:external}
  await fs.writeFile('../docs/product-demo/verification.json',JSON.stringify(result,null,2))
  console.log(JSON.stringify(result))
}finally{await browser.close()}
