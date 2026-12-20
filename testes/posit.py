"""POSIT: tem de contar as ocorrências do histórico do Apps Script, não só as do dia. Uso: python3 testes/posit.py [pasta]"""
import json,sys,time,threading,functools,http.server,os,shutil,re,datetime as D
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{srv.server_port}/';CORS={'access-control-allow-origin':'*'}
html=open(RAIZ+'/index.html',encoding='utf-8').read();M=sorted(set(re.findall(r'data-mod="(\w+)"',html))|{'ifprotec','mapa','posit','historico'})
SES={'ok':True,'t':'tok','exp':int(time.time()*1000)+9e7,'id':'CORMPC','utilizador':'V','nome':'V','ver':M,'editar':M,'admin':True,'rel':True}
ag=D.datetime.now();ont=lambda h:(ag-D.timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M:%S')
NAT=['Incêndio em habitação','Queda de árvore','Inundação de via','Acidente Despiste','Limpeza de via']
HIST=[{'id':str(1000+i),'data':ont(2+i*0.8),'natureza':NAT[i%5],'entidadeNome':'BS Braga','freguesia':'Maximinos','meios':1,'entidades':1} for i in range(25)]
HQ=[]
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(URL) or 'cdnjs' in u or 'unpkg' in u:return r.continue_()
    if 'script.google' in u:
        if r.request.method=='POST':return ok(SES if '"sessao"' in (r.request.post_data or '') else {'ok':True})
        if 'acao=hist' in u:
            HQ.append(u);return ok({'hist':True,'instalado':True,'detalhe':HIST})
        if 'acao=' in u:return ok({'erro':'x'})
        return ok({'ocorrencias':[{'id':'1','data':ont(0.1),'natureza':'Informação e Sensibilização à População','entidadeNome':'SMPC Braga','estado':'Despacho'}],'hist':[],'total':1,'api':1})
    return r.abort()
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1300,'height':900},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.route('**/*',rota)
    g.on('pageerror',lambda e:print('erro:',e))
    g.add_init_script(f"localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(SES)}))");g.goto(URL,wait_until='domcontentloaded');g.wait_for_timeout(6000)
    g.evaluate("try{$('alertaOk').click()}catch(e){}");g.evaluate("$('btnPos').click()");g.wait_for_timeout(300)
    g.evaluate("psIntervalo(24);psGerar()");g.wait_for_timeout(300);print('durante:',g.inner_text('#psAv'))
    g.wait_for_timeout(2500)
    n=g.evaluate("psFonte($('psDe').value,$('psAte').value).filter(o=>String(o.data).slice(0,16)>=$('psDe').value&&String(o.data).slice(0,16)<=$('psAte').value).length")
    ok=len(HQ)>0 and n==26;print(('ok    ' if ok else 'FALHA ')+f'POSIT das últimas 24 h com o histórico: {n} ocorrências (esperadas 26)')
    b.close()
print(f'{0 if ok else 1} falha(s)');sys.exit(0 if ok else 1)
