"""Aviso de versão nova e atualização da página guardada pelo navegador. Uso: python3 testes/versao.py [pasta]"""
import os,re,sys,shutil,threading,http.server
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SAI=os.environ.get('IMAGENS')
le=lambda f:open(f'{RAIZ}/{f}',encoding='utf-8').read()
N=int(re.search(r"ccom-v(\d+)",le('sw.js')).group(1));erros=[]
def conf(c,t):
    print(('ok    ' if c else 'FALHA ')+t)
    if not c:erros.append(t)
for f in ('index.html','novo.html'):conf(int(re.search(r'const VERSAO=(\d+)',le(f)).group(1))==N,f'{f}: mesma versão do sw.js (v{N})')
E={'v':N}
class H(http.server.SimpleHTTPRequestHandler): # como o GitHub Pages: a página pode ser reutilizada durante 10 minutos
    def __init__(s,*a,**k):super().__init__(*a,directory=RAIZ,**k)
    def log_message(s,*a):pass
    def do_GET(s):
        f=s.path.split('?')[0].lstrip('/') or 'index.html'
        if f not in('sw.js','index.html','novo.html'):return super().do_GET()
        t=le(f).replace(f'ccom-v{N}',f"ccom-v{E['v']}").replace(f'const VERSAO={N};',f"const VERSAO={E['v']};").replace("location.protocol==='https:'",'true').encode()
        s.send_response(200);s.send_header('content-type','text/javascript' if f=='sw.js' else 'text/html; charset=utf-8');s.send_header('cache-control','max-age=600');s.send_header('content-length',str(len(t)));s.end_headers();s.wfile.write(t)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();B=f'http://localhost:{srv.server_port}/'
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    for f in ('index.html','novo.html'):
        for w,h in ((1440,900),(390,844)):
            E['v']=N;T=f+(' telemóvel' if w<500 else '');c=b.new_context(viewport={'width':w,'height':h},locale='pt-PT');g=c.new_page();g.goto(B+f,wait_until='load');g.wait_for_timeout(7000)
            v=lambda x=g:x.evaluate('VERSAO');av=lambda:g.locator('#novaVersao').count();conf(v()==N and av()==0,T+': sem versão nova, sem aviso')
            conf(g.evaluate("document.getElementById('versaoTxt').textContent")==f'v{N}',T+': número da versão no painel')
            E['v']=N+1;g.evaluate("(()=>{const d=Date.now;Date.now=()=>d()+61e3;document.dispatchEvent(new Event('visibilitychange'))})()");g.wait_for_timeout(1200);conf(av()==1 and v()==N,T+': versão nova avisa e não recarrega sozinha')
            r=g.locator('#novaVersao').bounding_box();conf(r and r['x']>=0 and r['x']+r['width']<=w and r['y']+r['height']<=h,T+': aviso cabe no ecrã')
            if SAI:g.screenshot(path=f'{SAI}/versao_{f[:-5]}_{w}.png')
            g.locator('#novaVersao button').first.click();g.wait_for_timeout(3000);conf(v()==N+1 and av()==0,T+': Atualizar abre a versão nova')
            E['v']=N+2;q=c.new_page();q.goto(B+f,wait_until='load');conf(v(q)==N+2,T+': ao abrir de novo vem logo a versão mais recente');c.close()
    b.close()
print(f'{len(erros)} falha(s)');sys.exit(bool(erros))
