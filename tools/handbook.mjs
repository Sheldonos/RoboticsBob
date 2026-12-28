// Build-only dependency: Marked 17.0.5. The generated handbook needs no runtime library.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const {marked} = await import(process.argv[2] ? pathToFileURL(path.resolve(process.argv[2])) : 'marked');
const root = fileURLToPath(new URL('../projects/bob-for-robotics/', import.meta.url));
const moduleDir = 'modules/RoboticsBob/';
const docs = moduleDir + 'docs/';
const chapters = [
  ['install','Install and verify','INSTALL.md'],
  ['onprem','Disconnected workstation','onprem/README.md'],
  ['bob','IBM Bob workspaces','BOB.md'],
  ['review','Release notes','RELEASE.md'],
  ['class','Classroom exercise','LAB.md'],
  ['shift','First shift','DAY_ONE.md'],
  ['worked','Worked review','examples/worked-review.md'],
  ['diagnostics','Five export diagnostics',moduleDir+'GUIDE.md'],
  ['enterprise','Operations overview',docs+'enterprise.md'],
  ['maintenance','Maintenance',docs+'maintenance.md'],
  ['warehouse','Warehouse dispatch',docs+'warehouse.md'],
  ['assembly','Assembly and teaching',docs+'assembly.md'],
  ['arm','Build an arm',docs+'quickstart.md'],
  ['architecture','Engineering architecture',docs+'architecture.md'],
  ['mechanical','Mechanical design',docs+'mechanical.md'],
  ['controls','Mock controls',docs+'controls.md'],
  ['simulation','Physics and replay',docs+'simulation.md'],
  ['learning','Policy training',docs+'learning.md'],
  ['navigation','Navigation',docs+'navigation.md'],
  ['safety','Safety boundaries',docs+'safety.md'],
  ['governance','Review and governance',docs+'governance.md'],
  ['enterprise-review','Enterprise assessment',docs+'enterprise-readiness.md'],
  ['readiness','Engineering assessment',docs+'readiness.md'],
  ['openshift','OpenShift template',docs+'openshift.md'],
  ['trials','Client trial plan',moduleDir+'TRIALS.md'],
  ['developer','Development and tests',docs+'developer.md'],
  ['notice','License scope',moduleDir+'NOTICE.md']
];
const chapterId = new Map(chapters.map(([id,label,f])=>[f,id]));
const escape = text => text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
let pages='', nav='';
const sections={install:'Get started',class:'Practice',enterprise:'Operations',arm:'Engineering',safety:'Assurance'};
for (const [id,label,f] of chapters) {
  if(sections[id]) nav+='<h2>'+sections[id]+'</h2>';
  nav+='<a href="#'+id+'">'+escape(label)+'</a>\n';
  const renderer=new marked.Renderer();
  renderer.html = ({text})=>escape(text);
  renderer.link = function({href,tokens}){
    const title=this.parser.parseInline(tokens);
    if(/^[a-z]+:|^\/\//i.test(href)) return title+' <span class="ref">[external reference]</span>';
    const local=decodeURIComponent(href.split('#')[0]);
    const target=local ? path.posix.normalize(path.posix.join(path.posix.dirname(f),local)) : f;
    if(target.startsWith('../') || !fs.existsSync(path.join(root,target))) {
      console.error('Unresolved',f,href);return title;
    }
    const file=chapterId.has(target) ? '#'+chapterId.get(target) : encodeURI(target);
    return '<a href="'+escape(file)+'">'+title+'</a>';
  };
  const source=fs.readFileSync(path.join(root,f),'utf8');
  // Name each scrollable table after the heading above it, numbering repeats within a chapter.
  const used=new Map();
  let heading=escape(label);
  const html=marked.parse(source,{renderer}).replace(/<h[1-6][^>]*>([\s\S]*?)<\/h[1-6]>|<table>/g,(match,title)=>{
    if(match!=='<table>'){heading=title.replace(/<[^>]+>/g,'').replaceAll('"','&quot;').trim();return match;}
    const count=(used.get(heading)||0)+1;
    used.set(heading,count);
    return '<div class="table" tabindex="0" role="region" aria-label="Table: '+heading+(count>1?' '+count:'')+'"><table>';
  }).replaceAll('</table>', '</table></div>');
  pages+='<article id="'+id+'" tabindex="-1" aria-label="'+escape(label)+'">'+html+'<footer>Original document &nbsp; <a href="'+f+'">'+f+'</a></footer></article>\n';
}
const frame=fs.readFileSync(new URL('handbook.template',import.meta.url),'utf8');
fs.writeFileSync(path.join(root,'Guide.html'),frame.replace('@@nav@@',()=>nav).replace('@@pages@@',()=>pages));
console.log('Handbook generated',chapters.length,'chapters');
