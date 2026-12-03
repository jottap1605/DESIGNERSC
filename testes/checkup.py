"""Check-up do Jotta's Aline — rodar SEMPRE antes de publicar.
Uso (na pasta do site):  python3 testes/checkup.py
Abre o site com um login de mentira (testes/login-falso.js), em celular, tablet e computador:
- passa por todos os artigos x frontal/mini/mini-d x nuca/costas e abre a Ficha técnica em cada caso;
- abre todas as abas;
- abre as 6 partes da Biblioteca e o "Ajustar onde ficam as estampas" de cada mockup (abrir e cancelar não pode mudar nada);
- confere "Nova peça" (Cancelar não perde a peça; OK salva e começa outra) e o botão Ampliar da ficha;
- ANTES x DEPOIS: compara onde cada estampa cai no desenho de cada mockup com testes/referencia-desenho.json
  (tirada da versão aprovada). Qualquer diferença = falha, para nenhuma versão nova mudar sozinha a escala ou o lugar.
  Quando ele aprovar uma mudança de lugar/escala de propósito: python3 testes/checkup.py --novo-padrao
- mockup criado no site (foto no aparelho) não pode mudar de escala sozinho ao reabrir o site (erro da v78);
- falha com qualquer erro na página, arquivo que não carrega (404) ou rolagem para o lado.
Se passar uma pasta como argumento, guarda uma imagem de cada aba nela."""
import asyncio,sys,os,threading,http.server,functools
from playwright.async_api import async_playwright
AQUI=os.path.dirname(os.path.abspath(__file__));RAIZ=os.path.dirname(AQUI)
NOVO='--novo-padrao' in sys.argv;ARGS=[a for a in sys.argv[1:] if not a.startswith('--')]
FOTOS=ARGS[0] if ARGS else None
REF=os.path.join(os.path.dirname(os.path.abspath(__file__)),'referencia-desenho.json')
import json
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
H=functools.partial(Q,directory=RAIZ)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/index.html'
FALSO=open(os.path.join(AQUI,'login-falso.js'),encoding='utf-8').read()
CHROME=os.environ.get('CHROME','/opt/pw-browsers/chromium')
async def abrir(b,w,h,erros,n404):
  ctx=await b.new_context(viewport={'width':w,'height':h},service_workers='block');pg=await ctx.new_page()
  async def rota(r):
    u=r.request.url
    if 'gstatic.com/firebasejs' in u:return await r.fulfill(body=FALSO if 'app-compat' in u else '',content_type='text/javascript')
    if u.startswith(URL.split('/index')[0]):return await r.continue_()
    return await r.abort()   # internet de fora (fontes, Cloudinary): fica de fora do teste
  await pg.route('**/*',rota)
  pg.on('pageerror',lambda e:erros.append(f'{w}px: {e}'))
  pg.on('response',lambda r:n404.append(r.url.split('?')[0]) if r.status>=400 else None)
  pg.on('dialog',lambda d:asyncio.ensure_future(d.dismiss()))
  await pg.goto(URL+'#peca');await pg.wait_for_timeout(3000)
  return ctx,pg

DESENHO="""()=>{const {ART,IMG}=__t(),r={};for(const k of Object.keys(ART).sort()){if(!IMG[k+'-frente-peca']&&!IMG[k+'-costas-peca'])continue;
  for(const pos of['frontal','mini']){const q={...novaPeca(),artigo:k};q.fr={...q.fr,pos,dist:ART[k].frontal};q.co={...q.co,dist:ART[k].nuca};
    for(const l of['frente','costas']){try{r[k+'|'+pos+'|'+l]=posicoes(q,l).map(e=>[e.papel,Math.round(e.x),Math.round(e.y),Math.round(e.w),Math.round(e.h)])}catch(e){r[k+'|'+pos+'|'+l]='ERRO '+e.message}}}}return r}"""
async def mais(pg,falhas):
  # 1) antes x depois: lugar e tamanho de cada estampa no desenho de cada mockup
  d=await pg.evaluate(DESENHO)
  if NOVO or not os.path.exists(REF):
    open(REF,'w',encoding='utf-8').write('{\n'+',\n'.join(json.dumps(k,ensure_ascii=False)+': '+json.dumps(d[k]) for k in sorted(d))+'\n}\n');print('referência do desenho guardada:',len(d),'casos')
  else:
    r=json.load(open(REF,encoding='utf-8'))
    for k in sorted(set(r)|set(d)):
      if r.get(k)!=d.get(k):falhas.append(f'desenho mudou: {k}')
  # 2) Biblioteca: as 6 partes abrem
  for t in ['salvas','fichas','mapas','mockups','estampas','cores']:
    await pg.evaluate(f"ir('{t}')");await pg.wait_for_timeout(400)
    if not await pg.evaluate(f"!!document.querySelector('#t-{t}.on')"):falhas.append(f'Biblioteca não abriu: {t}')
  await pg.evaluate("ir('peca')");await pg.wait_for_timeout(300)
  # 3) "Ajustar onde ficam as estampas": abrir e cancelar em cada mockup não muda nada
  arts=await pg.evaluate("(({ART,IMG})=>Object.keys(ART).filter(k=>IMG[k+'-frente-peca']||IMG[k+'-costas-peca']))(__t())")
  for k in arts:
    antes=await pg.evaluate("JSON.stringify(__t().ARTX)+JSON.stringify(__t().ART)")
    await pg.evaluate(f"abrirLoc('{k}')");await pg.wait_for_timeout(250)
    if not await pg.evaluate("document.getElementById('dlg-loc').open"):falhas.append(f'Ajustar não abriu: {k}');continue
    await pg.evaluate("document.getElementById('dlg-loc').close('cancel')");await pg.wait_for_timeout(100)
    if antes!=await pg.evaluate("JSON.stringify(__t().ARTX)+JSON.stringify(__t().ART)"):falhas.append(f'Ajustar mudou o mockup só de abrir e cancelar: {k}')
  # 4) Nova peça: Cancelar não perde a peça; OK salva e começa outra
  r=await pg.evaluate("""()=>{const c0=window.confirm,id=__t().P.id,n=__t().pecas.filter(q=>!q.rascunho).length;
    window.confirm=()=>false;document.getElementById('b-nova').click();const ficou=__t().P.id===id;
    window.confirm=()=>true;document.getElementById('b-nova').click();const salvou=__t().pecas.filter(q=>!q.rascunho).length===n+1&&__t().P.id!==id;
    window.confirm=c0;return [ficou,salvou]}""")
  if not r[0]:falhas.append('Nova peça: Cancelar perdeu a peça aberta')
  if not r[1]:falhas.append('Nova peça: OK não salvou a anterior')

async def escala_ao_abrir(pg,falhas):
  # mockup criado no site, com as linhas conferidas (sem as marcas antigas): reabrir o site não pode mudar a escala
  await pg.evaluate("""async()=>{const {ART,ARTX,IMG,IDB}=__t();const im=IMG['camiseta-unissex-frente-peca'],c=document.createElement('canvas');
    c.width=im.naturalWidth||im.width;c.height=im.naturalHeight||im.height;c.getContext('2d').drawImage(im,0,0);
    await IDB.salvarImg({id:'artteste-frente-peca',src:c.toDataURL('image/png')});
    ARTX.artteste={nome:'TESTE ESCALA',idb:{frente:1},img:{},esc:7.77,geoFr:JSON.parse(JSON.stringify(ART['camiseta-unissex'].fr)),geoV2:1,geoV3:1,peito:50,mod:Date.now()};
    salvarArtx()}""")
  await pg.wait_for_timeout(2500);await pg.reload();await pg.wait_for_timeout(4500)
  e=await pg.evaluate("(__t().ARTX.artteste||{}).esc")
  if e!=7.77:falhas.append(f'mockup criado no site mudou de escala ao reabrir: 7.77 -> {e}')
  await pg.evaluate("delete __t().ARTX.artteste;salvarArtx()");await pg.wait_for_timeout(1500)
async def troca(pg,id,v):
  await pg.evaluate(f"(()=>{{const s=document.getElementById('{id}');s.value='{v}';s.dispatchEvent(new Event('change',{{bubbles:true}}))}})()")
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None,args=['--no-sandbox'])
    erros=[];n404=[];falhas=[]
    ctx,pg=await abrir(b,1440,900,erros,n404)
    await mais(pg,falhas)
    await escala_ao_abrir(pg,falhas)
    arts=await pg.evaluate("[...document.querySelectorAll('#f-artigo option')].map(o=>o.value)")
    for a in arts:
      for pos in ['frontal','mini','mini-d']:
        await troca(pg,'f-artigo',a);await pg.wait_for_timeout(120);await troca(pg,'f-fr-pos',pos);await pg.wait_for_timeout(120)
        for co in ['nuca','costas']:
          await troca(pg,'f-co-pos',co);await pg.wait_for_timeout(80)
          await pg.click('nav button[data-t=ficha]');await pg.wait_for_timeout(220)
          t=await pg.inner_text('#ficha')
          if 'Não consegui montar' in t or len(t)<80:falhas.append(f'ficha {a} {pos} {co}')
          await pg.click('nav button[data-t=peca]');await pg.wait_for_timeout(80)
    await ctx.close()
    for w,h in [(390,844),(820,1180),(1440,900)]:
      ctx,pg=await abrir(b,w,h,erros,n404)
      for t in await pg.evaluate("[...document.querySelectorAll('nav button[data-t]')].map(b=>b.dataset.t)"):
        await pg.click(f'nav button[data-t="{t}"]');await pg.wait_for_timeout(700)
        if await pg.evaluate("document.documentElement.scrollWidth>innerWidth+1"):falhas.append(f'rolagem para o lado: {t} {w}px')
        if FOTOS:os.makedirs(FOTOS,exist_ok=True);await pg.screenshot(path=f'{FOTOS}/{t}-{w}.png')
        if t=='ficha' and w<900:  # Ampliar: abre em tela cheia e fecha
          await pg.click('#t-ficha .amplia');await pg.wait_for_timeout(300)
          if not await pg.evaluate("!!document.querySelector('#t-ficha .folha-wrap.cheia')"):falhas.append(f'Ampliar ficha não abriu {w}px')
          if FOTOS:await pg.screenshot(path=f'{FOTOS}/ficha-ampliada-{w}.png')
          await pg.click('#t-ficha .amplia');await pg.wait_for_timeout(200)
      await ctx.close()
    await b.close()
    n404=sorted(set(n404))
    print('artigos testados:',len(arts));print('FALHAS:',falhas[:10]);print('ERROS:',erros[:10]);print('404:',n404[:10])
    print('CHECK-UP OK' if not(falhas or erros or n404) else 'CHECK-UP FALHOU')
    sys.exit(1 if falhas or erros or n404 else 0)
asyncio.run(m())
