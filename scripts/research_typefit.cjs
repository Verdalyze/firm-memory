/* Render only locally authored examples. No original image is used in the HTML. */
const {chromium}=require('playwright');
const fs=require('fs'), path=require('path');
const base=path.resolve('corpus/research/rebuild'),out=path.resolve('corpus/research/typefit');
const configs=[
 ['transactions','','.main tbody tr td',6],
 ['bridge','bridge','table.matrix td:not(:first-child)',6],
 ['field','field','table.matrix td:not(:first-child)',9]
];
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const page=await browser.newPage({viewport:{width:1056,height:816}});
 for(const [key,folder,sel,cols] of configs){
  const root=path.join(out,key);fs.mkdirSync(root,{recursive:true});
  await page.goto('file://'+path.join(base,folder,'calibrated.html'));
  const data=await page.evaluate(async({sel,cols})=>{
   await document.fonts.ready;
   return Array.from(document.querySelectorAll(sel),(cell,i)=>{
    const b=cell.getBoundingClientRect(),s=getComputedStyle(cell);
    return {row:Math.floor(i/cols),col:i%cols,x:b.x,y:b.y,w:b.width,h:b.height,text:cell.textContent,size:s.fontSize}
   });
  },{sel,cols});
  const options=[];
  for(const family of ['Arial','Helvetica Neue','Helvetica','Verdana','Tahoma','Trebuchet MS']){
   for(const size of [9,8.75,9.25,9.5]){
    for(const tracking of [0,-0.1,0.1]){
     options.push({family,size,tracking});
    }
   }
  }
  const common=await page.evaluate(sel=>{
   for(const el of document.querySelectorAll(sel)){
    const span=document.createElement('span');span.className='measured';span.textContent=el.textContent;el.replaceChildren(span);
   }
   return '<!doctype html>'+document.documentElement.outerHTML;
  },sel);
  const css=await page.addStyleTag({content:'span{}'});
  const top=Math.floor(Math.min(...data.map(r=>r.y))),bottom=Math.ceil(Math.max(...data.map(r=>r.y+r.h)));
  const clip={x:0,y:top,width:1056,height:bottom-top};
  const style=({family,size,tracking},dx=[],dy=0)=>'.measured{position:relative;font-family:"'+family+'";font-size:'+size+'px;letter-spacing:'+tracking+'px;top:'+dy+'px}'+dx.map((v,i)=>'td:nth-child('+(i+(key==='transactions'?1:2))+') .measured{left:'+v+'px}').join('');
  if(process.argv[2]==='apply'){
   const fits=JSON.parse(fs.readFileSync(path.join(root,'fits.json')));
   for(const [mode,{index,dx,dy}] of Object.entries(fits)){
    const rule=style(options[index],dx,dy);
    await css.evaluate((e,s)=>e.textContent=s,rule);
    const issues=await page.evaluate(({sel,data})=>Array.from(document.querySelectorAll(sel),(cell,i)=>{
      const t=cell.querySelector('span').getBoundingClientRect(),b=cell.getBoundingClientRect();
      return Math.abs(b.top-data[i].y)>.6||Math.abs(b.height-data[i].h)>.6||t.left<b.left-.5||t.right>b.right+.5||t.top<b.top-.5||t.bottom>b.bottom+.5;
    }).filter(Boolean).length,{sel,data});
    console.log(key,mode,issues);
    fs.writeFileSync(path.join(root,mode+'.html'),common.replace('</head>','<style>'+rule+'</style></head>'));
    await page.screenshot({path:path.join(root,mode+'.png')});
   }
  }else{
   fs.writeFileSync(path.join(root,'cases.json'),JSON.stringify({data,options,clip,folder}));
   for(const [i,config] of options.entries()){
    await css.evaluate((e,s)=>e.textContent=s,style(config));
    await page.screenshot({path:path.join(root,i+'.png'),clip});
   }
   console.log(key,data.length,options.length,top,bottom);
  }
 }
 }finally{await browser.close()}
})();
