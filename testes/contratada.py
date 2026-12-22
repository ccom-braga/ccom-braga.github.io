"""Previsão contratada: envio dos valores por hora para o arquivo. Uso: python3 testes/contratada.py [pasta]"""
import json,os,re,sys,time,shutil,threading,functools,http.server
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SAI=os.environ.get('IMAGENS')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE=f'http://localhost:{srv.server_port}/';C={'access-control-allow-origin':'*'};R={'r':None};env=[];erros=[]
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=C)
    if u.startswith(BASE):return r.continue_()
    if 'script.google' in u:
        d=json.loads(r.request.post_data or '{}') if r.request.method=='POST' else {}
        if d.get('acao')=='arq_ct':
            env.append(d);return r.abort() if R['r'] is None else ok(R['r'])
        return ok({'ocorrencias':[],'total':0}) if r.request.method=='GET' else ok(dict(ok=True,**SES))
    return r.continue_() if 'cdnjs' in u else r.abort()
def conf(c,t):
    print(('ok    ' if c else 'FALHA ')+t)
    if not c:erros.append(t)
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    for pag in ('index.html','novo.html'):
        M=sorted(set(re.findall(r'data-mod="(\w+)"',open(f'{RAIZ}/{pag}',encoding='utf-8').read())));SES={'t':'teste','exp':int(time.time()*1000)+9e7,'id':'CORMPC','utilizador':'T','nome':'T','ver':M,'editar':M,'admin':True,'rel':True}
        c=b.new_context(viewport={'width':1440,'height':900},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.on('pageerror',lambda e:erros.append(str(e)));g.route('**/*',rota)
        g.add_init_script(f"localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(SES)}))");g.goto(BASE+pag,wait_until='domcontentloaded');g.wait_for_timeout(4000)
        msg=lambda:g.evaluate("$('ctMsg').textContent")
        def aplica(r,bt='ctAplica'):
            R['r']=r;env.clear();g.evaluate(f"$('{bt}').click()");g.wait_for_timeout(500)
        g.evaluate("ctAbrir();$('ctNome').value='Fornecedor';$('ctEmit').value='22/12/2026 08:00';$('ctPeso').value='75';$('ctTxt').value='SEGREDO amanhã 24 mm rajada 60 km/h';ctExtrair()")
        aplica({'ok':True,'horas':24});d=env[0] if env else {}
        conf(len(env)==1 and set(d)=={'acao','t','nome','emitida','peso','usar','H'},pag+': um envio, só com os campos previstos');conf('SEGREDO' not in json.dumps(d) and len(d.get('H',{}))==24 and abs(sum(x[0] for x in d['H'].values())-24)<.01,pag+': 24 horas, 24 mm e nenhum texto do email')
        conf('Previsões atualizadas' in msg() and '24 horas guardadas' in msg(),pag+': confirmação')
        if SAI:g.screenshot(path=f'{SAI}/ct_{pag[:-5]}.png')
        dias=g.evaluate("(()=>{const h=localNaive(new Date()).slice(0,10),D=n=>addH(h+'T00:00',24*n).slice(0,10),q=t=>{const H=ctParse(t).H,o={};Object.keys(H).forEach(k=>{const d=k.slice(0,10);o[d]=(o[d]||0)+(H[k][0]||0)});return [0,1,2].map(n=>Math.round(o[D(n)]||0))};return [q('Hoje 5 mm.\\nAmanhã 24 mm.\\nDepois de amanhã 12 mm.'),q('Hoje prevê-se até 5 mm, amanhã 24 mm e depois de amanhã 12 mm.')]})()")
        conf(dias[0]==[5,24,12],pag+f': hoje, amanhã e depois de amanhã em linhas separadas {dias[0]}');conf(dias[1]==[5,24,12],pag+f': os mesmos dias numa só frase {dias[1]}')
        pl=g.evaluate('''()=>{const cab=['tarde','noite','manhã','tarde','noite','manhã','tarde','noite'],X=i=>200+30*i,L=[];const pal=(s,x,y)=>L.push({s,x,y});
          ['31/dez','1/jan','2/jan'].forEach((d,i)=>pal(d,[215,290,380][i],600));cab.forEach((c,i)=>pal(c,X(i),590));
          pal('Rajadas',40,520);pal('km/h',150,520);[30,40,50,60,70,80,90,20].forEach((v,i)=>pal(''+v,X(i),520));pal('Intensidade',40,480);pal('Precipitação',90,480);pal('mm/h',150,480);pal('1,5',X(1),480);pal('0,3',X(5),480);
          pal('Precipitação',40,466);pal('Acumulada',90,466);pal('mm/8h',150,466);pal('8,0',X(1)+1,466);pal('1,6',X(5)-1,466);
          const T='Previsão Meteorológica Dedicada 8h 13:00 16:00 19:00 31/12/2026',r=ctPlano(L,T),q=(d,a,b)=>{let s=0;for(let h=a;h<b;h++)s+=(r.H[addH(d+'T00:00',h)]||[0])[0];return +s.toFixed(2)};
          const falha=M=>{try{ctPlano(M,T);return ''}catch(e){return e.message}};
          const N=59,ch=Array(N).fill(0);ch[9]=1;ch[10]=3;ch[41]=.8;const al=20,bar=ch.flatMap((v,i)=>{const x=161.65+3.7*i-.7,y=215+al*v;return v?[[x,y],[x+1.4,y],[x+1.4,215],[x,215],[x,y]]:[]});
          const rv=[30,40,50,60,70,80,90,20],raj=Array.from({length:N},(_,i)=>[158+3.7*i,100+rv[Math.min(7,Math.floor(i/8))]-(i%8===2?0:7)]),z=ctPlano(L,T,[bar,raj],1031.76),hz=k=>z.H[k],mau=ctPlano(L,T,[bar.map(p=>[p[0]+37,p[1]]),raj.map((p,i)=>[p[0],100+(i*37)%50])],1031.76);
          return{graf:z.graf,h22:hz('2026-12-31T22:00'),h23:hz('2026-12-31T23:00'),h0:hz('2027-01-01T00:00'),raj15:hz('2026-12-31T15:00')[1],raj16:hz('2026-12-31T16:00')[1],mau:mau.graf,mauH:mau.H['2026-12-31T22:00'][0],n:Object.keys(r.H).length,noite:q('2026-12-31',21,29),dia1:q('2027-01-01',0,24),manha2:q('2027-01-02',5,13),raj:r.H['2027-01-01T05:00'][1],emit:r.emit,
            fora:falha(L.concat([{s:'9,9',x:X(2)+15,y:466}])),semDia:falha(L.filter(t=>t.s!=='1/jan')),semMm:falha(L.filter(t=>t.s!=='mm/8h'))}}''')
        conf(pl['n']==64 and pl['noite']==8 and pl['dia1']==5 and pl['manha2']==1.6 and pl['raj']==50 and pl['emit']=='31/12/2026 13:00',pag+f': tabela de 8 h, com células vazias e passagem de ano')
        conf(pl['graf']=={'chuva':True,'raj':True} and pl['h22'][0]==2 and pl['h23'][0]==6 and pl['h0'][0]==0 and pl['raj15']==30 and pl['raj16']==23,pag+': gráfico reparte a chuva pelas horas e dá a rajada de cada hora')
        conf(pl['mau']=={'chuva':False,'raj':False} and pl['mauH']==1,pag+': gráfico que não bate com a tabela é ignorado')
        conf(all(pl[k] for k in('fora','semDia','semMm')),pag+': tabela com formato diferente é recusada')
        x=g.evaluate("(()=>{const a=Object.keys(CT.draft).length;$('ctTxt').value='Previsão Meteorológica Dedicada 8h tarde noite';ctExtrair();return [a,Object.keys(CT.draft).length,$('ctMsg').textContent]})()");conf(x[0]==x[1]>0 and 'Anexar PDF' in x[2],pag+': texto da tabela colado pede o PDF e não apaga o quadro')
        aplica({'ok':False,'erro':'Ação desconhecida.'});conf('Previsões atualizadas' in msg() and 'Não ficou guardada' in msg(),pag+': servidor sem o Arquivo.gs não afeta o painel')
        aplica(None);conf('sem ligação ao servidor' in msg() and g.evaluate('!!S.contr'),pag+': falha de ligação indicada')
        g.evaluate('CT.draft={}');aplica({'ok':True,'horas':0});conf('Sem efeito' in msg() and 'Previsões atualizadas' not in msg() and '✓' not in g.evaluate("$('btnCt').textContent"),pag+': quadro vazio não é dado como aplicado')
        aplica({'ok':True,'horas':0},'ctRemove');conf(env and env[0]['H']=={} and 'deixa de contar' in msg() and not g.evaluate('!!S.contr'),pag+': remover avisa o arquivo');c.close()
    b.close()
print(f'{len(erros)} falha(s)',erros[:3]);sys.exit(bool(erros))
