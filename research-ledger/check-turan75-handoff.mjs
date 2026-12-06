// Verify the local counts in the 7/5 operator proof on small bipartite hosts.
// Run: node research-ledger/check-turan75-handoff.mjs
function ok(x,msg){if(!x)throw Error(msg);}
function check(N,M,p,g){
 const e=(x,y)=>((g>>>(x*M+y))&1)!==0;
 const L=Array.from({length:N},(_,x)=>Array.from({length:M},(_,y)=>y).filter(y=>e(x,y)));
 const R=Array.from({length:M},(_,y)=>Array.from({length:N},(_,x)=>x).filter(x=>e(x,y)));
 const codeg=(ns,u,v)=>ns[u].filter(w=>ns[v].includes(w)).length;
 const lists=Array.from({length:N},()=>Array.from({length:M},()=>[]));
 for(let a=0;a<N;a++) for(let b=0;b<M;b++)
   for(const y of L[a])if(y!==b)for(const x of R[b])if(x!==a&&e(x,y))lists[a][b].push([x,y]);
 function match(es,i=0,xs=0,ys=0,k=0){
   if(k===p)return true;
   for(let j=i;j<es.length;j++){
     const [x,y]=es[j];
     if(!(xs&(1<<x))&&!(ys&(1<<y))&&match(es,j+1,xs|(1<<x),ys|(1<<y),k+1))return true;
   }
   return false;
 }
 if(lists.some(row=>row.some(es=>match(es))))return false;
 let good=0,lower=0;
 for(let x=0;x<N;x++) for(const y of L[x]){
   ok(R[y].filter(a=>a!==x&&codeg(L,a,x)>p).length<=p-1,"left bad count");
   ok(L[x].filter(b=>b!==y&&codeg(R,b,y)>p).length<=p-1,"right bad count");
   lower+=Math.max(L[x].length-p,0)*Math.max(R[y].length-p,0);
 }
 for(let a=0;a<N;a++)for(let b=0;b<M;b++){
   const count=lists[a][b].filter(([x,y])=>codeg(L,a,x)<=p&&codeg(R,b,y)<=p).length;
   ok(count<=2*p*(p-1),"fixed endpoints good count"); good+=count;
 }
 ok(good>=lower,"central edge lower bound");
 return true;
}
for(const [n,m,p] of [[4,4,2],[4,4,3]]){
 let count=0;
 for(let g=0;g<2**(n*m);g++)count+=Number(check(n,m,p,g));
 console.log(JSON.stringify({n,m,p,tested:2**(n*m),thetaFree:count}));
}
for(const [name,vertices,edges,internals] of [
 ["five-arm spider",11,Array.from({length:5},(_,i)=>[[0,i+1],[i+1,i+6]]).flat(),6],
 ["three-vertex comb",6,[[0,1],[1,2],[0,3],[1,4],[2,5]],3],
]){
 let tested=0;
 for(let mask=1;mask<1<<internals;mask++){
   let k=0;for(let i=0;i<internals;i++)k+=Number(Boolean(mask&(1<<i)));
   const hit=edges.filter(([a,b])=>Boolean(mask&((1<<a)|(1<<b)))).length;
   ok(3*hit>=5*k,name+" balance");tested++;
 }
 console.log(JSON.stringify({name,vertices,tested}));
}
