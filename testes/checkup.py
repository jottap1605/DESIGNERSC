"""Check-up do Jotta's Aline — rodar SEMPRE antes de publicar.
Uso (na pasta do site):  python3 testes/checkup.py
Abre o site com um login de mentira (testes/login-falso.js), em celular, tablet e computador:
- passa por todos os artigos x frontal/mini/mini-d x nuca/costas e abre a Ficha técnica em cada caso;
- abre todas as abas;
- falha com qualquer erro na página, arquivo que não carrega (404) ou rolagem para o lado.
Se passar uma pasta como segundo argumento, guarda uma imagem de cada aba nela."""
import asyncio,sys,os,threading,http.server,functools
from playwright.async_api import async_playwright
AQUI=os.path.dirname(os.path.abspath(__file__));RAIZ=os.path.dirname(AQUI)
FOTOS=sys.argv[1] if len(sys.argv)>1 else None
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
async def troca(pg,id,v):
  await pg.evaluate(f"(()=>{{const s=document.getElementById('{id}');s.value='{v}';s.dispatchEvent(new Event('change',{{bubbles:true}}))}})()")
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None,args=['--no-sandbox'])
    erros=[];n404=[];falhas=[]
    ctx,pg=await abrir(b,1440,900,erros,n404)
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
      await ctx.close()
    await b.close()
    n404=sorted(set(n404))
    print('artigos testados:',len(arts));print('FALHAS:',falhas[:10]);print('ERROS:',erros[:10]);print('404:',n404[:10])
    print('CHECK-UP OK' if not(falhas or erros or n404) else 'CHECK-UP FALHOU')
    sys.exit(1 if falhas or erros or n404 else 0)
asyncio.run(m())
