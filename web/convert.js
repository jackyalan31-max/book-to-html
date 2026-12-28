'use strict';
const $=id=>document.getElementById(id);
const statusText=$('msg'), frame=$('preview');
let book=reader[2];
function page(data){
  const title=data.metadata.title.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  return reader[0]+title+'</title>'+reader[1]+'<script id="book-data" type="application/json">'+JSON.stringify(data).replaceAll('<','\\u003c')+'</script>'+reader[3];
}
function preview(data,info){
  $('save').disabled=true;
  frame.onload=()=>{
    if(!frame.contentWindow.readerSettings){statusText.textContent='预览失败，请刷新重试';return}
    book=data;statusText.textContent=info+' · 仅本地处理，不上传';
    $('save').disabled=false;
  };
  frame.srcdoc=page(data);
}
$('save').onclick=()=>{
  book.presentation.reader=frame.contentWindow.readerSettings;
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([page(book)],{type:'text/html;charset=utf-8'}));
  link.download=book.metadata.title.slice(0,90).replace(/[\\/:*?"<>|]/g,'-')+'.html';
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
};
function plain(text){
  const groups=[];
  for(const line of text.replace(/\r\n?/g,'\n').split('\n')){
    if(line.length<130&&/^\s*(?:第[〇零一二两三四五六七八九十百千万\d]+[卷部章节回篇]|chapter\s+[\divxlc]+\b|序章|尾声|前言|后记)/i.test(line)){
      groups.push({title:line.trim(),lines:[]});
    }else if(line.trim()){
      if(!groups.length)groups.push({title:'正文',lines:[]});
      groups.at(-1).lines.push(line);
    }
  }
  return groups.map(g=>({title:g.title,text:g.lines.join('\n')}));
}
async function epub(file){
  if(!window.JSZip)throw Error('EPUB 组件未加载，请刷新网页');
  const zip=await JSZip.loadAsync(file);
  if(zip.file('META-INF/encryption.xml'))throw Error('包含加密资源，网页版仅支持未加密 EPUB');
  let budget=32*1024*1024;
  async function xml(name){
    const entry=zip.file(name);
    if(!entry)throw Error('EPUB 缺少章节或目录文件');
    const bytes=await new Promise((resolve,reject)=>{
      const parts=[],stream=entry.internalStream('uint8array');
      stream.on('data',part=>{
        budget-=part.length;
        if(budget<0){stream.pause();reject(Error('解压后正文超过 32 MB，请使用 Python 版'));return}
        parts.push(part);
      }).on('error',reject).on('end',()=>resolve(new Blob(parts))).resume();
    });
    const source=await bytes.text();
    if(/<!ENTITY/i.test(source))throw Error('不支持自定义 XML 实体');
    const doc=new DOMParser().parseFromString(source.replace(/&nbsp;/g,' '),'application/xml');
    if(doc.querySelector('parsererror'))throw Error('EPUB XML 格式不兼容，请用 Python 版');
    return doc;
  }
  const one=(doc,name)=>doc.getElementsByTagNameNS('*',name)[0];
  const field=(doc,name)=>one(doc,name)?.textContent.trim()||'';
  const path=one(await xml('META-INF/container.xml'),'rootfile')?.getAttribute('full-path');
  const opf=await xml(path),manifest=new Map(),chapters=[];
  for(const item of opf.getElementsByTagNameNS('*','item'))manifest.set(item.getAttribute('id'),item);
  const spine=opf.getElementsByTagNameNS('*','itemref');
  if(spine.length>1500)throw Error('章节过多，请用 Python 版');
  for(const ref of spine){
    const item=manifest.get(ref.getAttribute('idref'));
    if(!item)throw Error('EPUB 目录引用缺失');
    if(!/html/.test(item.getAttribute('media-type')))throw Error('仅支持文字型 EPUB');
    const target=new URL(item.getAttribute('href'),new URL(path,'https://book.invalid/'));
    if(target.origin!=='https://book.invalid')throw Error('不支持外部章节');
    const doc=await xml(decodeURIComponent(target.pathname.slice(1)));
    const body=one(doc,'body');
    if(!body)throw Error('章节缺少正文');
    body.querySelectorAll('script,style,svg,iframe,object').forEach(node=>node.remove());
    const title=body.querySelector('h1,h2,h3')?.textContent.trim()||field(doc,'title')||'章节 '+(chapters.length+1);
    body.querySelectorAll('p,br,li,div,tr,section,h1,h2,h3,h4,blockquote').forEach(node=>node.after('\n'));
    const text=body.textContent.trim();
    if(text)chapters.push({title,text});
  }
  return {title:field(opf,'title'),author:field(opf,'creator'),chapters};
}
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  e.target.disabled=true;$('save').disabled=true;statusText.textContent='正在本地解析…';
  try{
    if(file.size>30*1024*1024)throw Error('文件超过 30 MB，请用 Python 版');
    let doc;
    if(/\.txt$/i.test(file.name)){
      const bytes=await file.arrayBuffer();let text;
      try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}
      catch{text=new TextDecoder('gb18030',{fatal:true}).decode(bytes)}
      doc={chapters:plain(text)};
    }else if(/\.epub$/i.test(file.name))doc=await epub(file);
    else throw Error('请选择 TXT 或未加密 EPUB');
    if(!doc.chapters.some(c=>c.text.trim()))throw Error('未找到可读的文字正文');
    if(doc.chapters.length>1500||doc.chapters.reduce((n,c)=>n+c.text.length,0)>3000000)throw Error('正文过长，请使用 Python 版');
    const metadata={title:doc.title||file.name.replace(/\.[^.]+$/,''),author:doc.author||''};
    const chapters=doc.chapters.map((c,i)=>({...c,id:'ch'+i,word_count:c.text.replace(/\s/g,'').length}));
    preview({metadata,chapters,notice:'仅供个人阅读 · 请勿公开传播受版权保护的全文',presentation:{...reader[2].presentation,reader:frame.contentWindow.readerSettings}},chapters.length+' 章 · 文字版');
  }catch(err){statusText.textContent='导入失败，保留原书。'+err.message;$('save').disabled=false}
  finally{e.target.value='';e.target.disabled=false}
};
preview(book,'试读《局外的灯塔》');
