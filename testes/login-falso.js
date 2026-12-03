/* Só para o check-up (testes/checkup.py): imita o login do Google e a nuvem, para o site abrir sem internet.
   Não é usado pelo site de verdade. */
(function(){if(window.firebase)return;
function ref(p){return{child:c=>ref(p+'/'+c),once:async()=>({val:()=>null}),update:async()=>{},set:async()=>{},remove:async()=>{}}}
const A={onAuthStateChanged(cb){setTimeout(()=>cb({uid:'checkup',email:'jottap1605@gmail.com'}),50)},signInWithPopup:async()=>{},signOut:async()=>{}};
const auth=()=>A;auth.GoogleAuthProvider=function(){};
window.firebase={initializeApp(){},auth,database:()=>({ref})};})();
