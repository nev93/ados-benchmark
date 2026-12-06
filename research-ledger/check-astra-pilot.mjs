// Finite pilot checks, not certificates for the full conjecture.
// Run: node research-ledger/check-astra-pilot.mjs
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a;}
function route(p,q){
  if(!p)return [];
  const L=Math.ceil(q/(2*p));
  if(!(2*L*p>=q && L*p<q)) throw Error("selector");
  const x=2*L*p-q,y=L*p,g=gcd(x,y);
  return [...route(x/g,y/g),L];
}
let checked=0,maxSteps=0;
for(let q=2;q<=250;q++)for(let p=1;p<q;p++)if(gcd(p,q)===1){
  const steps=route(p,q);let a=0n,b=1n;
  for(const L of steps)[a,b]=[b,BigInt(L)*(2n*b-a)];
  if(a*BigInt(q)!==b*BigInt(p))throw Error(p+"/"+q);
  checked++;maxSteps=Math.max(maxSteps,steps.length);
}
console.log(JSON.stringify({checked,maxSteps}));
for(const q of [2,3,5,7]){
  const N=q*q*q, mod=x=>(x%q+q)%q, adj=Array.from({length:N},()=>[]);
  for(let a=0;a<q;a++)for(let b=0;b<q;b++)for(let c=0;c<q;c++){
    const l=(a*q+b)*q+c;
    for(let x=0;x<q;x++){
      const y=mod(a*x-b),z=mod(a*x*x-c),p=(x*q+y)*q+z;
      adj[p].push(l);
    }
  }
  const meet=Array.from({length:N},()=>new Int16Array(N).fill(-1));
  for(let i=0;i<N;i++)for(let j=i+1;j<N;j++){
    const common=adj[i].filter(x=>adj[j].includes(x));
    if(common.length>1)throw Error("unexpected C4");
    if(common.length)meet[i][j]=common[0];
  }
  for(let i=0;i<N;i++)for(let j=i+1;j<N;j++)if(meet[i][j]>=0)
    for(let k=j+1;k<N;k++){
      const a=meet[i][j],b=meet[i][k],c=meet[j][k];
      if(b>=0&&c>=0&&a!==b&&b!==c&&a!==c)throw Error("C6");
    }
  if(adj.some(row=>row.length!==q))throw Error("degree");
  console.log(JSON.stringify({q,vertices:2*N,edges:N*q}));
}
const M=4172701,offsets=[0,1,2,4,7,13,24,44,84,161,309,594,1164,2284,4484,8807,17305,34301,68008,134852,267420,530356,1051905,2095003];
let seen=1n;
for(const off of offsets) {
  const shifted=seen<<BigInt(M-off);
  if((seen&shifted)!==0n)throw Error("subset-sum collision");
  seen|=shifted;
}
console.log(JSON.stringify({distinctSubsetSums:2**offsets.length,largestWeight:M,ratio:M/2**offsets.length}));
