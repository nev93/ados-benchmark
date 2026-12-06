// Certificate for embedding lifted thetas from three BFS-layer cases.
// Builds exact labelled templates and checks injectivity and every required edge.
function assert(x,label){if(!x)throw Error(label);}
function edge(a,b){return [a,b].sort().join("|");}
function template(t,kind){
 const E=new Set(),B=new Map(),link=(a,b)=>E.add(edge(a,b));
 const attach=(z,i)=>{B.set(z,i);link("X","P"+i);link("P"+i,z);};
 const p=kind==="richSpread"?t*t:t;
 attach("v",0);
 for(let j=0;j<p;j++){
    attach("a"+j,kind==="richCluster"?0:1+Math.floor(j/(kind==="richSpread"?t-1:1)));
    link("u","a"+j);link("a"+j,"b"+j);link("b"+j,"v");
 }
 const branches=Array.from({length:p},(_,j)=>j);
 const picks=kind==="richSpread"
   ?branches.filter(j=>j%(t-1)===0&&B.get("a"+j)!==B.get("v")).slice(0,t)
   :branches.slice(0,t);
 assert(picks.length===t,"branch count");
 const theta=new Set(["u","v",...picks.flatMap(j=>["a"+j,"b"+j])]);
 const liftSide=kind==="richCluster"?["u",...picks.map(j=>"b"+j)]:["v",...picks.map(j=>"a"+j)];
 const helpers=[];
 for(const x of liftSide){
   if(kind==="richCluster"){
      const targets=["v",...picks.map(j=>"a"+j),...Array.from({length:t+1},(_,j)=>"r"+j)];
      for(const z of targets){attach(z,0);link(x,z);}
      const z=targets.find(z=>!theta.has(z)&&!helpers.includes(z));helpers.push(z);
   }else helpers.push("P"+B.get(x));
 }
 const hub=kind==="richCluster"?"P0":"X";
 const vertices=[...theta,hub,...helpers];assert(vertices.length===new Set(vertices).size,"injectivity");
 for(const j of picks)for(const [a,b] of [["u","a"+j],["a"+j,"b"+j],["b"+j,"v"]])
    assert(E.has(edge(a,b)),"theta");
 for(let j=0;j<helpers.length;j++){
    assert(E.has(edge(hub,helpers[j])),"hub");
    assert(E.has(edge(helpers[j],liftSide[j])),"leg");
 }
}
let tests=0;
for(let t=2;t<=40;t++)for(const k of ["richCluster","richSpread","lean"]){template(t,k);tests++;}
console.log(JSON.stringify({templates:tests}));
