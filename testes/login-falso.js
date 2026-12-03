/* Só para testes (testes/checkup.py): imita o login do Google e a nuvem (Firebase), para o site abrir sem internet.
   A "nuvem" de mentira fica guardada no próprio navegador de teste (sobrevive ao recarregar). Não é usada pelo site de verdade. */
(function(){if(window.firebase)return;
const K='__nuvem_teste',ler=()=>{try{return JSON.parse(localStorage.getItem(K))||{}}catch(e){return {}}},gravar=o=>localStorage.setItem(K,JSON.stringify(o));
const partes=p=>String(p||'').split('/').filter(Boolean);
function pega(o,ps){for(const x of ps){if(o==null||typeof o!=='object')return null;o=o[x]}return o===undefined?null:o}
function poe(o,ps,v){let c=o;for(let i=0;i<ps.length-1;i++){if(typeof c[ps[i]]!=='object'||c[ps[i]]===null)c[ps[i]]={};c=c[ps[i]]}if(v===null||v===undefined)delete c[ps[ps.length-1]];else c[ps[ps.length-1]]=v}
function ref(p){const ps=partes(p);return{child:c=>ref(ps.concat(partes(c)).join('/')),
  once:async()=>{const v=pega(ler(),ps);return{val:()=>v==null?null:JSON.parse(JSON.stringify(v))}},
  set:async v=>{const o=ler();if(!ps.length)return;poe(o,ps,v);gravar(o)},
  update:async m=>{const o=ler();for(const k in m)poe(o,ps.concat(partes(k)),m[k]);gravar(o)},
  remove:async()=>{const o=ler();poe(o,ps,null);gravar(o)}}}
const A={onAuthStateChanged(cb){setTimeout(()=>cb({uid:'checkup',email:'jottap1605@gmail.com'}),50)},signInWithPopup:async()=>{},signOut:async()=>{}};
const auth=()=>A;auth.GoogleAuthProvider=function(){};
window.firebase={initializeApp(){},auth,database:()=>({ref})};})();
