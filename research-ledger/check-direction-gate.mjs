// Independent finite checks for scoped lemmas in the direction-gate pilot.
// Run: node research-ledger/check-direction-gate.mjs
function assert(x, m) { if (!x) throw Error(m); }
function choose(n, k, f, xs=[], start=0) {
  if (!k) return f(xs);
  for (let x=start; x<=n-k; x++) choose(n,k-1,f,[...xs,x],x+1);
}
let moduloCases=0, bijectiveCases=0;
for (let n=1; n<=4; n++) {
  const M=2**n;
  choose(M-1,n,ids=>{
    const a=ids.map(i=>i+1);
    let sums=[0];
    for(const v of a) sums=sums.concat(sums.map(s=>(s+v)%M));
    const injective = new Set(sums).size===M;
    const val = v => { let i=0; while(v%2===0) { v/=2; i++; } return i; };
    assert(injective===(new Set(a.map(val)).size===n), "dyadic criterion");
    moduloCases++; bijectiveCases+=Number(injective);
  });
}
let oneHoleCases=0, injectiveOneHoleCases=0;
for(let n=1;n<=4;n++){
  const m=2**n+1;
  choose(m-1,n,ids=>{
    const a=ids.map(i=>i+1);
    let sums=[0];
    for(const v of a)sums=sums.concat(sums.map(s=>(s+v)%m));
    oneHoleCases++;
    if(new Set(sums).size===2**n){
      assert(3*Math.max(...a)>=m,"one-hole bound");
      injectiveOneHoleCases++;
    }
  });
}
function hasCycle(mask,k) {
  const edge=(a,b) => mask&(1<<(4*a+b));
  let hit=false;
  choose(4,k,ls=>{
    // Fix the ordering of the k left vertices: for k=2 or 3,
    // a cyclic ordering is unique up to reversal and rotation.
    function dfs(i, used) {
      if(i===k) {hit=true; return;}
      for(let r=0;r<4;r++) if(!(used&(1<<r)) &&
        edge(ls[i],r) && edge(ls[(i+1)%k],r)) dfs(i+1,used|(1<<r));
    }
    if(!hit) dfs(0,0);
  });
  return hit;
}
function squares(mask) {
  const out=[];
  choose(4,2,ls=>choose(4,2,rs=>{
    let s=0;for(const l of ls) for(const r of rs) s|=1<<(4*l+r);
    if((mask&s)===s) out.push(s);
  }));
  return out;
}
function pop(m) { let i=0;while(m) {i++;m&=m-1;}return i; }
let c6free=0, hadSquare=0;
for(let g=0; g<65536; g++){
  if(hasCycle(g,3)) continue;
  c6free++;
  const sq=squares(g), hasQ=sq.length>0;
  hadSquare+=Number(hasQ);
  let keep=g;
  while(sq.length){
    let u=sq.pop(), more=true;
    while(more){
      more=false;
      for(let i=sq.length-1;i>=0;i--) if(u&sq[i]){
        u|=sq[i];sq.splice(i,1);more=true;
      }
    }
    const stars=[15,240,3840,61440,4369,8738,17476,34952];
    const s=stars.reduce((best,t)=>pop(t&u)>pop(best)?t&u:best,0);
    assert(2*pop(s)>=pop(u),"component half bound");
    keep=(keep&~u)|s;
  }
  assert((keep&g)===keep && 2*pop(keep)>=pop(g),"retained edges");
  assert(!hasCycle(keep,2)&&!hasCycle(keep,3),"girth");
}
const v=[0,1,2,4,7,13,24,44,84,161,309,594,1164,2284,4484,8807,17305,34301,68008,134852,267420,530356];
for(let n=1;n<v.length;n++){
  let seen=1n;
  for(const x of v.slice(0,n).map(x=>v[n]-x)){
    const copied=seen<<BigInt(x);
    assert((seen&copied)===0n,"reflected sequence collision");
    seen|=copied;
  }
}
console.log(JSON.stringify({moduloCases,bijectiveCases,oneHoleCases,injectiveOneHoleCases,c6free,hadSquare,largestNestedSet:v.length-1,nestedRatio:v.at(-1)/2**(v.length-1)}));
