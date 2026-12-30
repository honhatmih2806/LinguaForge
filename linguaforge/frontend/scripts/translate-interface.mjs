// One-time source migration using TypeScript node ranges, never learning data or DOM rewriting.
import ts from 'typescript'
import fs from 'node:fs'
const originals=JSON.parse(fs.readFileSync('ui-vi-strings.json','utf8'))
const translations=Object.fromEntries(fs.readFileSync('ui-en-translations.txt','utf8').trim().split(/\r?\n/).map(line=>{const split=line.indexOf('|');return [originals[Number(line.slice(0,split))],line.slice(split+1)]}))
Object.assign(translations,{'Nghe':'Listening','Anh':'English','Trang':'Page','Sau →':'Next →','Ô':'Blank'})
function edit(code,filename){
 const tree=ts.createSourceFile(filename,code,ts.ScriptTarget.Latest,true,filename.endsWith('tsx')?ts.ScriptKind.TSX:ts.ScriptKind.TS),changes=[]
 function visit(node){
  const eligible=ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node)||ts.isTemplateHead(node)||ts.isTemplateMiddle(node)||ts.isTemplateTail(node)||ts.isJsxText(node)
  if(eligible){const key=node.text.trim(),value=translations[key];if(value!==undefined){const raw=node.text,leading=raw.match(/^\s*/)[0],trailing=raw.match(/\s*$/)[0];let start=node.getStart(tree),end=node.end,text
    const translated=leading+value+trailing
    if(ts.isJsxText(node)){start=node.pos;text=translated.replace(/&/g,'&amp;').replace(/>/g,'&gt;')}
    else if(ts.isStringLiteral(node))text=JSON.stringify(translated)
    else {start++;end-=ts.isTemplateHead(node)||ts.isTemplateMiddle(node)?2:1;text=translated.replace(/\\/g,'\\\\').replace(/`/g,'\\`').replace(/\$\{/g,'\\${')}
    changes.push({start,end,text})
  }}
  ts.forEachChild(node,visit)
 }
 visit(tree)
 for(const change of changes.sort((a,b)=>b.start-a.start))code=code.slice(0,change.start)+change.text+code.slice(change.end)
 return code
}
const files=fs.readdirSync('src').filter(f=>/\.(tsx|ts)$/.test(f)&&!f.includes('.test')).map(f=>'src/'+f)
// Update accessibility assertions to use the same English UI labels; actual lesson strings stay unchanged.
files.push(...fs.readdirSync('e2e').filter(f=>f.endsWith('.ts')).map(f=>'e2e/'+f))
for(const file of files){const original=fs.readFileSync(file,'utf8');fs.writeFileSync(file,edit(original,file))}
fs.writeFileSync('ui-en-map.json',JSON.stringify(translations,null,2))
console.log(`Applied ${Object.keys(translations).length} English UI translations.`)
