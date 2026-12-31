// Optional Node 20+ controller tests. No browser, network, or user files.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'), vm=require('node:vm'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const code=source.split('<script>')[1].split('</script>')[0];
class Element {
  constructor(tag=''){
    this.tag=tag;this.children=[];this.dataset={};this._value='';this.textContent='';
    this.classList={contains:()=>false,toggle:()=>{}};
  }
  set value(x){this._value=String(x)}
  get value(){return this._value}
  get valueAsNumber(){return Number(this._value)}
  append(...nodes){this.children.push(...nodes)}
  add(o){if(!this.children.length)this.value=o.value;this.append(o)}
  replaceChildren(...nodes){this.children=[];this.value='';for(const n of nodes)this.add(n)}
  prepend(o){this.children.unshift(o)}
  showModal(){this.open=true}
  close(){this.open=false}
}
class Option extends Element {
  constructor(text,value){super('option');this.textContent=text;this.value=value}
}
const newElement=x=>new Element(x);
const next=()=>new Promise(resolve=>setImmediate(resolve));
async function run(practice){
  const items={};
  for (const id of source.matchAll(/\bid="([^"]+)"/g)){
    assert(!items[id[1]],'Duplicate '+id[1]);items[id[1]]=new Element();
  }
  const id=k=>{assert(items[k],'Missing '+k);return items[k]};
  const guest={space:0,name:'',instructions:'',revision:0,facts:[]};
  let review,finish=0;
  let companion,approved=true,drop=false,sendCount=0,request,confirmations=[];
  const state=space=>({servers:practice?{Custom:38201}:{Tandem:47831,Custom:8080},windows:false,practice,
    items:[],catalog:companion?[{id:1,name:'Finn'}]:[],state:space?companion:guest});
  async function fetch(url,opts){
    assert.equal(opts.headers['X-Hearth'],'mock');
    const d=JSON.parse(opts.body);let value;
    switch(url){
      case '/init':case '/space':value=state(d.space);break;
      case '/companion':companion={...guest,space:1,revision:1,name:d.name,instructions:d.instructions};value=1;break;
      case '/models':value=['demo'];break;
      case '/preview':value={notice:'reviewed',messages:[{role:'user',content:d.message}]};break;
      case '/branchPreview':
        review=d;value={ticket:'shown',kept:[1],warnings:['Repeated term'],notice:'Included exchanges: 1',messages:[
          ...d.history.slice(0,2),{role:'user',content:d.message}]};break;
      case '/finishBranch':
        assert.equal(d.receipt,'complete');finish++;
        value={id:2,parent:1,kept:[1],items:[{id:2,kind:'chat',title:'New'},{id:1,kind:'chat',title:'Old'}],
          history:[...review.history.slice(0,2),{role:'user',content:review.message},{role:'assistant',content:'Done'}]};break;
      case '/load':value={kind:'chat',data:{history:review.history,profile:review.profile,revision:1}};break;
      case '/plan':value={omitted:0,cap:1024};break;
      case '/chat':++sendCount;request=d;value={text:'<img src=x>'};break;
      case '/stream':{
        ++sendCount;request=d;
        if(d.branchTicket){
          assert.equal(d.branchTicket,'shown');
          if(drop){const e=Error('Stop');e.name='AbortError';throw e}
          return new Response('{"value":{"text":"Done","branchReceipt":"complete"}}\n');
        }
        return new Response('{"draft":"partial"}\n'+(drop?'':'{"value":{"text":"Done"}}\n'));
      }
      case '/remember':
        assert.equal(d.approved,true);assert.equal(d.space,1);
        companion={...companion,revision:companion.revision+1,facts:[{id:1,text:d.text}]};
        value=companion;break;
      case '/fact':value={text:companion.facts[0].text,excerpt:'Original',earlier:[]};break;
      default:throw Error('Unexpected mock operation '+url);
    }
    return {ok:true,json:async()=>({value})};
  }
  const ctx=vm.createContext({Element,Option,window:{},location:{hash:'#mock'},history:{replaceState(){}},
    document:{getElementById:id,createElement:newElement,createTextNode:text=>({text})},
    innerWidth:1400,AbortController,performance,fetch,TextDecoder,
    confirm:q=>{confirmations.push(q);return approved},setInterval:()=>0,clearInterval:()=>{}});
  vm.runInContext(code,ctx);
  const check=expr=>vm.runInContext(expr,ctx);
  async function click(k){assert(!id(k).disabled,k+' disabled');await id(k).onclick();await next()}
  await next();
  assert.equal(id('port').value,practice?'38201':'47831',id('notice').textContent);
  assert.equal(!!id('port').disabled,practice);
  assert.equal(id('welcome').hidden,practice);
  await click('discover');
  assert(id('welcome').hidden);
  id('message').value='offline preview';
  await click('review');
  assert.match(id('desc').textContent,/offline preview/);assert.equal(sendCount,0);
  await click('ok');
  await click('send');
  assert.equal(request.space,0);assert.equal(id('log').children.length,2);
  assert.equal(id('log').children[1].children[1].text,'<img src=x>');
  id('instructions').value='TEMP';id('key').value='TEMP';id('alias').value='TEMP';
  await click('addPerson');id('name').value='Finn';id('text').value='Be kind';await click('ok');
  assert.equal(check('space'),1);assert.equal(check('turns.length'),0);
  assert.equal(id('key').value,'');assert.equal(id('instructions').value,'');
  assert.equal(id('alias').value,'local-model');assert(id('send').disabled);
  await click('discover');id('message').value='Original';await click('send');
  await click('remember');assert.equal(id('text').value,'Original');
  id('text').value='Shelf seven';await click('ok');
  await id('facts').children[0].onclick();await next();
  id('text').value='Shelf six';await click('ok');
  assert.match(check('fullContext()'),/Shelf six/);assert.doesNotMatch(check('fullContext()'),/Shelf seven/);
  id('message').value='again';approved=false;
  await click('send');assert.equal(sendCount,2);assert.match(confirmations.at(-1),/predates/);
  assert.equal(id('message').value,'again');
  approved=true;drop=true;id('stream').checked=true;
  await click('send');assert.equal(check('turns.length'),2);assert(id('draft').hidden);
  assert.match(id('notice').textContent,/Interrupted reply/);
  drop=false;await click('send');assert.equal(check('turns.length'),4);
  id('message').value='Ask again';await click('branch');
  assert(id('branchDialog').open);assert.equal(id('pairList').children.length,2);
  assert(check('choices.every(c=>!c.checked)'));
  check('choices[0].checked=true;choices[0].onchange()');
  await click('branchPreview');
  assert.deepEqual(review.picks,[1]);assert.equal(review.space,1);assert(!('key' in review));
  assert.match(id('wire').textContent,/Original/);assert.doesNotMatch(id('wire').textContent,/Done/);
  assert.equal(id('echo').textContent,'Repeated term');
  id('needle').value='original';id('needle').oninput();assert.match(id('found').textContent,/question 1/);
  id('needle').value='Repeated term';id('needle').oninput();assert.match(id('found').textContent,/No exact/);
  id('branchMessage').value='New question';id('branchMessage').oninput();
  assert(id('branchSend').disabled);assert.equal(id('wire').textContent,'');
  drop=true;await click('branchPreview');await click('branchSend');
  assert(id('branchDialog').open);assert.equal(finish,0);assert(check('choices[0].checked'));
  assert.equal(id('branchMessage').value,'New question');assert(id('branchSend').disabled);
  drop=false;await click('branchPreview');await click('branchSend');
  assert.equal(finish,1);assert(!id('branchDialog').open);assert.equal(check('currentCopy'),2);
  assert.match(id('lineage').textContent,/Branch #2 from #1/);
  assert.match(id('log').children[1].children[0].textContent,/Copied from #1/);
  assert.match(id('log').children[3].children[0].textContent,/First turn/);
  assert.equal(check('turns[2].content'),'New question');assert(!check('dirty'));
  const old=id('library').children.find(n=>n.textContent==='Old');await old.onclick();
  assert(!id('copyBranch').hidden);assert.match(id('desc').textContent,/changed/);
  await click('copyBranch');assert.equal(check('sourceChat.id'),1);assert(check('choices.every(c=>!c.checked)'));
  id('branchMessage').value='Draft';await click('branchCancel');assert.equal(id('message').value,'Draft');
  id('person').value='0';id('person').onchange();await next();
  assert.equal(check('fullContext()'),'');assert.equal(check('turns.length'),0);
  assert.equal(id('lineage').textContent,'');assert.equal(id('needle').value,'');assert.equal(id('echo').textContent,'');
  assert.equal(check('sourceChat'),null);assert.equal(check('ticket'),null);
  assert.equal(id('branchMessage').value,'');assert.equal(id('pairList').children.length,0);
  assert.equal(id('desc').textContent,'');assert.equal(id('facts').children.length,0);assert(id('send').disabled);
}
run(false).then(()=>run(true)).then(()=>console.log('Controller checks passed for practice and standard mode.'))
  .catch(e=>{console.error(e);process.exitCode=1});
