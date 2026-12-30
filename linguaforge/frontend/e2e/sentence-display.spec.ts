import {test,expect} from '@playwright/test'
test('example sentences hide romaji and technical source metadata while keeping Vietnamese separately',async({page,request})=>{
  const csv='type,japanese,reading,english,example_ja,example_en,level\nvocab,味,あじ,taste,"このスープは変な味がします。\nKono suupu wa hen na aji ga shimasu.\nMón súp này có vị lạ.",,N5\n'
  await request.post('/import',{multipart:{file:{name:'sentence.csv',mimeType:'text/csv',buffer:Buffer.from(csv)}}})
  await page.goto('/')
  await page.getByRole('button',{name:'Library',exact:true}).click()
  await page.getByLabel('Search library').fill('taste')
  await page.locator('.word-card').filter({hasText:'味'}).first().click()
  const examples=page.locator('.example-box').filter({hasText:'このスープ'})
  await expect(examples.locator('[lang="ja"]')).toHaveText('このスープは変な味がします。')
  await expect(examples.locator('[lang="vi"]')).toHaveText('Món súp này có vị lạ.')
  await expect(examples).not.toContainText('Kono suupu')
  await expect(examples.locator('.small.muted')).toHaveCount(0)
  await expect(page.locator('.item-provenance')).toHaveCount(0)
})
