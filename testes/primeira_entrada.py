"""Primeira entrada com palavra-passe provisória: a conta não pode cair antes de escolher a sua. Uso: python3 testes/primeira_entrada.py [pasta]"""
import json,sys,time,threading,functools,http.server,os,shutil
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{srv.server_port}/';CORS={'access-control-allow-origin':'*'}
html=open(RAIZ+'/index.html',encoding='utf-8').read();import re;M=sorted(set(re.findall(r'data-mod="(\w+)"',html))|{'equipas','ifprotec','mapa','logistica','prontidao'})
SES={'ok':True,'t':'tok','exp':int(time.time()*1000)+9e7,'id':'ULPC','utilizador':'JOAO.VV','nome':'João VV','ver':M,'editar':[],'admin':False,'rel':False,'mudar':True}
REC=[]
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(URL) or 'cdnjs' in u or 'unpkg' in u:return r.continue_()
    if 'script.google' in u:
        pd=r.request.post_data or ''
        if r.request.method=='POST':
            o=json.loads(pd or '{}');a=o.get('acao');REC.append(a)
            if a=='login':return ok(SES)
            if a=='pwpropria':return ok(dict(SES,mudar=False,t='tok2'))
            if o.get('t')=='tok' and a not in('pwpropria',):return ok({'ok':False,'erro':'sessao'})
            return ok({'ok':True})
        REC.append('GET '+(re.search(r'acao=(\w+)',u).group(1) if 'acao=' in u else 'ifp'))
        if 't=tok&' in u or u.endswith('t=tok'):return ok({'erro':'sessao'})
        return ok({'ocorrencias':[],'total':0})
    if 'open-meteo' in u or 'ipma' in u:return r.abort()
    return r.abort()
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1300,'height':900},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.route('**/*',rota)
    g.on('pageerror',lambda e:print('erro:',e))
    g.goto(URL,wait_until='domcontentloaded');g.wait_for_timeout(3000)
    g.fill('#lgU','JOAO.VV');g.fill('#lgP','provisoria123');g.click('#lgOk');g.wait_for_timeout(8000)
    e1=(not g.is_visible('#loginOv')) and g.evaluate("$('usrOv').classList.contains('on')") and g.evaluate("!!AUTH.s")
    print(('ok    ' if e1 else 'FALHA ')+'primeira entrada: fica na janela de escolher a palavra-passe');ERR=[] if e1 else ['1']
    g.fill('#usrMinha','NovaPalavra2026!');g.fill('#usrMinha2','NovaPalavra2026!');g.click('#usrPwP');g.wait_for_timeout(6000)
    e2=(not g.is_visible('#loginOv')) and g.evaluate("AUTH.s&&AUTH.s.t")=='tok2' and not g.evaluate("AUTH.s.mudar") and 'log_lista' in REC
    print(('ok    ' if e2 else 'FALHA ')+'depois de escolher: entra e carrega os módulos')
    if not e2:ERR.append('2')
    b.close()
print(f'{len(ERR)} falha(s)');sys.exit(bool(ERR))
