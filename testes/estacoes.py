"""Chuva medida (estações do IPMA) e lista de prevenção, com dados simulados. Uso: python3 testes/estacoes.py [pasta]"""
import json,os,re,sys,time,shutil,threading,functools,http.server,datetime as D
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SAI=os.environ.get('IMAGENS')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE=f'http://localhost:{srv.server_port}/';CORS={'access-control-allow-origin':'*'}
h0=D.datetime.now(D.timezone.utc).replace(tzinfo=None,minute=0,second=0,microsecond=0);iso=lambda d:d.strftime('%Y-%m-%dT%H:%M')
def obs(lomar,merelim,atraso=0):  # listas de 24 valores horários, do mais antigo para o mais recente
    o=lambda v:None if v is None else {'intensidadeVentoKM':12.0,'temperatura':11.0,'precAcumulada':v,'humidade':95.0,'pressao':1015.0}
    return {iso(h0-D.timedelta(hours=23-i+atraso)):{'6212124':o(lomar[i]),'1210622':o(merelim[i])} for i in range(24)}
def modelo(ens):  # 6 mm em cada bloco de 6 h = 24 mm em 24 h
    d=h0.replace(hour=0);T=[iso(d+D.timedelta(hours=i)) for i in range(0 if ens else -360,96)];n=len(T);h={'time':T,'precipitation':[1.0]*n,'wind_gusts_10m':[30]*n,'temperature_2m':[11]*n}
    if ens:h['cape']=[0]*n
    else:h.update({'relative_humidity_2m':[85]*n,'wind_speed_10m':[14]*n,'wind_direction_10m':[220]*n,'pressure_msl':[1012]*n,'weather_code':[61]*n})
    return {'hourly':h,'current':{k:v[0] for k,v in h.items()}}
E={'j':None}
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(BASE) or 'cdnjs' in u or 'fonts.g' in u:return r.continue_()
    if 'stations/observations' in u:return ok(E['j']) if E['j'] else r.abort()
    if 'script.google' in u and 'acao=om' in u:return ok({'erro':'sem_cache'})
    if 'ensemble-api' in u:return ok(modelo(True))
    if 'api.open-meteo' in u and 'relative_humidity' in u:return ok(modelo(False))
    if 'warnings_www' in u:return ok([])
    if 'script.google' in u:return ok({'ocorrencias':[],'total':0,'atualizado':int(time.time()*1000)}) if r.request.method=='GET' else ok(dict(ok=True,**SES) if '"sessao"' in (r.request.post_data or '') else {'ok':True})
    return r.abort()
PREV={'niveis':{'atencao':15,'alerta':30,'critico':50},'locais':[{'lat':41.55,'lon':-8.42,'freguesia':'A','morada':'Local com limiar 28','dias':5,'limiar':28},{'lat':41.55,'lon':-8.42,'freguesia':'B','morada':'Local com limiar 32','dias':5,'limiar':32},{'lat':41.55,'lon':-8.42,'freguesia':'C','morada':'Local sem limiar','dias':2}]}
erros=[]
def conf(c,t):
    print(('ok    ' if c else 'FALHA ')+t)
    if not c:erros.append(t)
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    for pag in ('index.html','novo.html'):
        M=sorted(set(re.findall(r'data-mod="(\w+)"',open(f'{RAIZ}/{pag}',encoding='utf-8').read()))|{'equipas','ifprotec','mapa'})
        SES={'t':'teste','exp':int(time.time()*1000)+9e7,'id':'CORMPC','utilizador':'TESTE','nome':'Teste','ver':M,'editar':M,'admin':True,'rel':True}
        E['j']=obs([.5]*24,[.2]*24)
        for w,h in ((1440,900),(390,844)):
            c=b.new_context(viewport={'width':w,'height':h},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.on('pageerror',lambda e:(print('erro na página:',e),erros.append(str(e))));g.route('**/*',rota)
            g.add_init_script(f"localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(SES)}));localStorage.setItem('smpc_prev',JSON.stringify({json.dumps(PREV)}))");g.goto(BASE+pag,wait_until='domcontentloaded');g.wait_for_timeout(7000)
            tab=lambda:g.evaluate("$('estTab').textContent");res=lambda:g.evaluate("$('estRes').textContent");al=lambda:g.evaluate("ALERTA.itens.length");T=pag+(' telemóvel' if w<500 else '')
            def poe(j):E['j']=j;g.evaluate("(async()=>{$('alertaOk').click();EST.lido=0;await carregarEst()})()")
            if w>500:
                conf('3,0' in tab() and '12,0' in tab(),T+': somas de 6 e 24 h em Lomar (3,0 e 12,0)');conf('6,0' in tab() and '24,0' in tab(),T+': modelo e previsão ao lado');conf('abaixo' in res(),T+': sem limiar atingido')
                conf('medido em Lomar' in g.evaluate("$('kpis').textContent"),T+': chuva medida no resumo')
                x=g.evaluate("$('prevLista').textContent");conf('22,4 mm previstos' in x and 'Local com limiar 28' in x and 'limiar 32' not in x and 'Local sem limiar' in x,T+': 24 mm previstos ativam limiares medidos de 28 e 30, não de 32');conf('≥ 12, Alerta ≥ 24, Prontidão ≥ 40' in x,T+': níveis da prevenção a 80 %')
                n0=g.evaluate("JSON.stringify([propChuva(0).n,propChuva(1).n])")
                poe(obs([0]*18+[4]*6,[0]*24));conf('Alerta' in res() and al()==1,T+': 24 mm em 6 h dão Alerta e um aviso');conf(g.evaluate("JSON.stringify([propChuva(0).n,propChuva(1).n])")==n0,T+': a proposta de nível não muda')
                poe(obs([0]*18+[4]*6,[0]*24));conf(al()==0,T+': o mesmo nível não repete o aviso')
                poe(obs([0]*18+[6]*6,[0]*24));conf(al()==1 and 'Prontidão' in res(),T+': subida para Prontidão avisa de novo')
                poe(obs([0]*24,[0]*18+[2.7]*6));conf('Merelim' in res() and 'Alerta' in res(),T+': Merelim com limiares a 78 %')
                poe(obs([None]*24,[.1]*24));conf('sem leituras' in tab() and 'medido em Merelim' in g.evaluate("$('kpis').textContent"),T+': sem Lomar, usa Merelim')
                poe(obs([1]*20+[-99.0]*2+[1]*2,[.1]*24));conf('faltam 2 h' in tab(),T+': horas em falta indicadas, -99 não conta')
                poe(obs([9]*24,[9]*24,5));conf('LEITURA ANTIGA' in tab() and al()==0 and 'Sem leituras recentes' in res(),T+': leituras antigas não avisam')
                poe(None);conf('falhou' in res(),T+': falha de ligação indicada');poe(obs([.5]*24,[.2]*24))
            g.evaluate("$('alertaOk').click();temaAbre('cheias')");g.wait_for_timeout(700)
            conf(g.is_visible('#cardEst'),T+': quadro visível no tema da chuva')
            if w<500:conf(g.evaluate("(()=>{const c=$('cardEst'),t=$('estTab'),r=c.getBoundingClientRect();return r.right<=innerWidth&&t.scrollWidth<=t.parentElement.clientWidth})()"),T+': o quadro cabe no ecrã')
            if SAI:g.locator('#cardEst').screenshot(path=f'{SAI}/est_{pag[:-5]}_{w}.png');g.screenshot(path=f'{SAI}/pag_{pag[:-5]}_{w}.png');g.locator('#temaPainel .tpC[data-tema=cheias]').screenshot(path=f'{SAI}/tema_{pag[:-5]}_{w}.png')
            c.close()
    b.close()
print(f'{len(erros)} falha(s)');sys.exit(bool(erros))
