/* Jotta's Aline — funcionar sem internet (service worker)
   O que faz: guarda no aparelho uma cópia do site (página, imagens dos mockups, estampas,
   login do Firebase, fontes) para ele abrir mesmo sem internet.
   - Página (index.html): tenta a internet primeiro (para receber versão nova); se não tiver
     ou demorar mais de 4 s, abre a cópia guardada.
   - Arquivos (arquivos/..., Firebase, fontes): usa a cópia guardada; se não tiver, busca e guarda.
   - Nuvem (banco do Firebase, login, Cloudinary): não passa por aqui; o site cuida disso.
   Os dados (peças, fichas, mapas) já ficam no aparelho pelo próprio site. */
const CACHE='aline-v2'; /* v93: nome novo apaga a cópia antiga presa (a v72 guardada como './') */
const BASE=['./','index.html','manifest.webmanifest','arquivos/logo-clara.png','arquivos/alfabeto.json','arquivos/alfabeto.png',
  'arquivos/icones/icone-192.png','arquivos/icones/icone-512.png','arquivos/icones/apple-icone-180.png',
  'arquivos/pdfjs/pdf.min.mjs','arquivos/pdfjs/pdf.worker.min.mjs','arquivos/jspdf/jspdf.umd.min.js',
  'https://www.gstatic.com/firebasejs/10.12.2/firebase-app-compat.js',
  'https://www.gstatic.com/firebasejs/10.12.2/firebase-auth-compat.js',
  'https://www.gstatic.com/firebasejs/10.12.2/firebase-database-compat.js'];
const FORA=['firebaseio.com','firebasedatabase.app','googleapis.com/identitytoolkit','securetoken.googleapis.com','firebaseapp.com','api.cloudinary.com','apis.google.com','accounts.google.com'];

self.addEventListener('install',e=>{self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then(c=>Promise.all(BASE.map(u=>c.add(u).catch(()=>{})))))});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k.startsWith('aline-')&&k!==CACHE)await caches.delete(k);
  await self.clients.claim()})())});

const semBusca=u=>{const x=new URL(u);x.search='';x.hash='';return x.href};
async function guardar(req,res){if(!res||!(res.ok||res.type==='opaque'))return;const c=await caches.open(CACHE);
  await c.put(req,res.clone());
  /* apaga as cópias de versões antigas do mesmo arquivo (?v=70, ?v=71…) */
  const alvo=semBusca(req.url);for(const r of await c.keys())if(r.url!==req.url&&semBusca(r.url)===alvo&&new URL(r.url).origin===self.location.origin)await c.delete(r)}

async function pagina(req){
  const c=await caches.open(CACHE);
  /* v93: a cópia guardada é sempre a do index.html (a mais nova); antes, abrir pelo endereço sem index.html
     achava a cópia da instalação ('./', v72) e mostrava o site antigo, sem fotos, quando a internet demorava */
  const pag=new URL('index.html',self.registration.scope).href,raiz=self.registration.scope;
  const guardada=await c.match(pag)||await c.match(req,{ignoreSearch:true})||await c.match(raiz);
  const rede=fetch(req).then(async r=>{if(r.ok){await c.put(pag,r.clone());await c.put(raiz,r.clone())}return r});
  if(!guardada)return rede;
  const tempo=new Promise(ok=>setTimeout(()=>ok(null),4000));
  try{const r=await Promise.race([rede,tempo]);if(r&&r.ok)return r}catch(e){}
  rede.catch(()=>{});return guardada}

async function arquivo(req){
  const c=await caches.open(CACHE);
  const exata=await c.match(req);if(exata)return exata;
  try{const r=await fetch(req);guardar(req,r.clone());return r}
  catch(e){const qualquer=await c.match(req,{ignoreSearch:true});if(qualquer)return qualquer;throw e}}

self.addEventListener('fetch',e=>{
  const req=e.request;if(req.method!=='GET')return;
  const u=new URL(req.url);
  if(FORA.some(h=>u.href.includes(h)))return;           /* nuvem: direto na internet */
  if(u.searchParams.has('ver'))return;                    /* conferir versão nova: sempre na internet */
  if(u.protocol!=='https:'&&u.protocol!=='http:')return;
  if(req.mode==='navigate'){if(u.origin===self.location.origin)e.respondWith(pagina(req));return}
  if(u.origin===self.location.origin||u.hostname==='www.gstatic.com'||u.hostname==='fonts.googleapis.com'||u.hostname==='fonts.gstatic.com')
    e.respondWith(arquivo(req));
});
