"""Teste do painel com dados simulados: arranque normal, falha dos modelos, falha do IPMA e falha de tudo.
Uso: python3 testes/falhas.py [pasta do painel]. Precisa de playwright e do Chrome. Nunca contacta o servidor real."""
import json,random,re,sys,time,threading,functools,http.server,datetime as D,os,shutil
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SAI=os.environ.get('IMAGENS')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{srv.server_port}/';random.seed(1);CORS={'access-control-allow-origin':'*'}
h0=D.datetime.now(D.timezone.utc).replace(tzinfo=None,hour=0,minute=0,second=0,microsecond=0);iso=lambda d:d.strftime('%Y-%m-%dT%H:%M')
def horas(a,b):return [iso(h0+D.timedelta(hours=i)) for i in range(a,b)]
def ens():
    o={'time':horas(0,96)}
    for m in range(6):
        x='' if m==0 else f'_member{m:02d}';o['precipitation'+x]=[round(max(0,random.gauss(1.1,.8)),1) for _ in range(96)];o['wind_gusts_10m'+x]=[45+random.random()*25 for _ in range(96)];o['temperature_2m'+x]=[9+random.random()*3 for _ in range(96)];o['cape'+x]=[50]*96
    return {'hourly':o}
def det():
    T=horas(-360,96);n=len(T);h={'time':T,'temperature_2m':[11]*n,'relative_humidity_2m':[85]*n,'wind_speed_10m':[14]*n,'wind_direction_10m':[220]*n,'wind_gusts_10m':[38]*n,'pressure_msl':[1012]*n,'precipitation':[.4]*n,'weather_code':[61]*n}
    return {'hourly':h,'current':{k:v[0] for k,v in h.items()}}
agora=D.datetime.now();AV=[{'idAreaAviso':'BRG','awarenessTypeName':'Precipitação','awarenessLevelID':'yellow','startTime':iso(agora+D.timedelta(hours=3))+':00','endTime':iso(agora+D.timedelta(hours=12))+':00','text':'Aviso simulado'}]
html=open(RAIZ+'/index.html',encoding='utf-8').read();M=sorted(set(re.findall(r'data-mod="(\w+)"',html))|{'equipas','ifprotec','mapa'})
SES={'t':'teste','exp':int(time.time()*1000)+9e7,'id':'CORMPC','utilizador':'TESTE','nome':'Teste','ver':M,'editar':M,'admin':True,'rel':True}
F={'mod':False,'ipma':False,'ifp':False,'ir':False};PX=[0];DIR=[0];OMC={}
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(URL) or 'cdnjs' in u or 'fonts.g' in u:return r.continue_()
    if 'script.google' in u and 'acao=om' in u:  # cache partilhada simulada do OpenMeteo.gs
        from urllib.parse import urlparse,parse_qs;q=parse_qs(urlparse(u).query);v=q['u'][0]
        if q.get('so')==['cache']:
            caiu=(F['mod'] and 'ensemble-api' in v) or (F['ir'] and 'api.open-meteo' in v)  # cache expirada
            if v in OMC and not caiu:PX[0]+=1;return ok(OMC[v])
            return ok({'erro':'sem_cache'})
        return ok({'erro':'open_meteo','motivo':'Daily API request limit exceeded'})
    if 'ensemble-api' in u:
        DIR[0]+=1;return r.abort() if F['mod'] else ok(ens())
    if 'api.open-meteo' in u:return ok(det()) if 'relative_humidity' in u and not F['ir'] else r.abort()
    if 'warnings_www' in u:return r.abort() if F['ipma'] else ok(AV)
    if 'rcm-d' in u:return r.abort() if F['ipma'] else ok({'dataPrev':iso(agora)[:10],'fileDate':iso(agora),'local':{'0303':{'data':{'rcm':1}}}})
    if 'script.google' in u:
        if r.request.method=='GET':return r.abort() if F['ifp'] else ok({'ocorrencias':[{'id':1,'natureza':'Inundação de via','entidadeNome':'SMPC','estado':'Em curso','lat':41.556,'lon':-8.42,'data':iso(agora),'meios':2}],'total':1,'atualizado':int(time.time()*1000)})
        pd=r.request.post_data or ''
        if '"om_put"' in pd:j=json.loads(pd);OMC[j['u']]=json.loads(j['txt']);return ok({'ok':True})
        return ok(dict(ok=True,**SES) if '"sessao"' in pd else {'ok':True})
    return r.abort()
EST="""()=>({pil:document.querySelector('#pilDados .dot').className,txt:$('pilDadosV').textContent,mun:$('faixaMun').innerText,cheias:document.querySelector('#temas [data-tema=cheias]').dataset.n,inc:document.querySelector('#temas [data-tema=incendios]').dataset.n,kpi:$('kpis').innerText})"""
erros=[]
def conf(c,t):
    print(('ok    ' if c else 'FALHA ')+t)
    if not c:erros.append(t)
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    def abre(w=1440,h=900):
        c=b.new_context(viewport={'width':w,'height':h},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.on('pageerror',lambda e:(print('erro na página:',e),erros.append(str(e))));g.route('**/*',rota)
        g.add_init_script(f"if(!localStorage.getItem('smpc_sessao'))localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(SES)}))");g.goto(URL,wait_until='domcontentloaded');g.wait_for_timeout(9000);g.evaluate("$('alertaOk').click()");return g
    foto=lambda g,n:SAI and g.screenshot(path=f'{SAI}/{n}.png')
    g=abre();e=g.evaluate(EST);conf('ok' in e['pil'].split(),'normal: DADOS verde ('+e['txt']+')');conf('recomendado pelo painel' in e['mun'],'normal: faixa do Município com nível');conf(e['cheias'] in '123','normal: tema da chuva com nível');conf(e['inc']=='0','normal: incêndios em Monitorização');foto(g,'normal')
    n0=DIR[0];conf(n0>0 and len(OMC)>0,f'1.º painel: pede diretamente ({n0}) e deixa {len(OMC)} respostas na cache do servidor')
    g2=abre();conf(DIR[0]==n0 and PX[0]>0,f'2.º painel: usa a cache ({PX[0]}) sem pedidos diretos ({DIR[0]-n0})');e2=g2.evaluate(EST);conf('recomendado pelo painel' in e2['mun'],'2.º painel: faixa do Município com nível');g2.context.close()
    g.click('#btnGest');conf(g.is_visible('#btnAn') and g.is_visible('#btnBR'),'menu Gestão abre');foto(g,'gestao');g.keyboard.press('Escape');conf(not g.is_visible('#gestMenu'),'menu Gestão fecha com Esc')
    g.click('#temas [data-tema=cheias]');g.wait_for_timeout(600);foto(g,'cheias');g.evaluate('temaFecha()')
    F['mod']=True;g.evaluate('carregarModelos()');g.wait_for_timeout(8000);e=g.evaluate(EST);conf('err' in e['pil'],'modelos falham com dados recentes: DADOS vermelho ('+e['txt']+')');conf('a atualização falhou' in e['mun'],'mantém o nível e diz que a atualização falhou');foto(g,'falha_recente')
    g.evaluate('S.modOk-=7*36e5;carregarModelos()');g.wait_for_timeout(8000);e=g.evaluate(EST);conf('Sem dados' in e['mun'] and 'último nível' in e['mun'],'mais de 6 h sem modelos: faixa cinzenta com o último nível');conf(e['cheias']=='x','mais de 6 h sem modelos: tema da chuva sem verde');conf('Sem dados' in e['kpi'],'quadro resumo diz Sem dados');foto(g,'falha_longa')
    F['mod']=False;g.evaluate('carregarModelos()');g.wait_for_timeout(5000);e=g.evaluate(EST);conf(e['cheias']!='x' and 'err' not in e['pil'],'recupera quando os modelos voltam');g.context.close()
    F.update(mod=True,ipma=True,ifp=True,ir=True);g=abre();e=g.evaluate(EST);conf('err' in e['pil'],'tudo em baixo: DADOS vermelho ('+e['txt']+')');conf(e['cheias']=='x' and e['inc']=='x','tudo em baixo: nenhum tema verde');conf('Sem dados' in e['mun'],'tudo em baixo: faixa diz Sem dados');conf('Monitorização' not in e['kpi'],'tudo em baixo: sem Monitorização no resumo');foto(g,'tudo');g.context.close()
    F.update(mod=False,ipma=False,ifp=False,ir=False);g=abre(390,844);conf(g.evaluate('document.documentElement.scrollWidth')<=390,'telemóvel: sem deslize horizontal');foto(g,'tel');g.click('#btnGest');foto(g,'tel_gestao')
    bx=g.locator('#gestMenu').bounding_box();conf(bx['x']>=0 and bx['x']+bx['width']<=390,'telemóvel: menu dentro do ecrã');b.close()
print(f'{len(erros)} falha(s)');sys.exit(bool(erros))
