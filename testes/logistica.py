"""Teste da logística: Necessidades TO (COS) e Pedidos SMPC, com servidor simulado. Uso: python3 testes/logistica.py [pasta do painel]"""
import json,sys,time,threading,functools,http.server,os,shutil,datetime as D
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)));SAI=os.environ.get('IMAGENS','/tmp/lg')
os.makedirs(SAI,exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{srv.server_port}/';CORS={'access-control-allow-origin':'*'}
ag=D.datetime.now().strftime('%Y-%m-%dT%H:%M')
DB={'v':1,'operacoes':[{'id':'op1','nome':'Incêndio urbano Maximinos','estado':'Ativa','inicio':ag,'fase':'Fase II','lat':41.55,'lon':-8.43}],
    'meios':[{'id':'m1','op':'op1','meio':'VUCI 01','entidade':'Batalhão de Sapadores Bombeiros de Braga','elementos':5,'chegada':ag[:11]+'00:00'},{'id':'m2','op':'op1','meio':'VLCI 02','entidade':'Bombeiros Voluntários de Braga','elementos':4,'chegada':ag[:11]+'00:00'}],
    'pedidos':[],'fornecedores':[{'id':'f1','nome':'Restaurante Teste','categoria':'Alimentação','preco':'8 €'}],'areas':[],'refeicoes':[],'combustivel':[],'outros':[],'diario':[],'recursos':[]}
CFG={'tipos':['Alimentação','Água','Combustível','Máquinas','Outros'],'estPed':['Pedido','Aceite','Em preparação','A caminho','Entregue','Recusado','Cancelado'],'origens':['COS','Célula de logística'],'prior':['Normal','Urgente']}
M=['mapa','logistica']
def ses(id,nome):
    x={'t':'t_'+id,'exp':int(time.time()*1000)+9e7,'id':id,'utilizador':nome,'nome':nome,'ver':M,'editar':M,'admin':False,'rel':False};SESS[x['t']]=x;return x
SESS={}
PAPEL={'t_COS':('pedir','COS Teste'),'t_SMPC':('gerir','SMPC Teste')}
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(URL) or 'cdnjs' in u or 'unpkg' in u:return r.continue_()
    if 'script.google' in u and r.request.method=='POST':
        o=json.loads(r.request.post_data or '{}');a=o.get('acao')
        pap,quem=PAPEL.get(o.get('t'),('ver','?'))
        if '"sessao"' in (r.request.post_data or ''):return ok(dict(ok=True,**SESS[o.get('t')]))
        if a=='log_lista':
            if o.get('v')==str(DB['v']):return ok({'ok':True,'igual':True})
            d={k:v for k,v in DB.items() if k!='v'};return ok(dict(ok=True,v=str(DB['v']),papel=pap,quem=quem,cfg=CFG,**d))
        if a=='log_gravar':
            t={'Pedidos':'pedidos'}.get(o['tabela'],o['tabela'].lower());x=o['r']
            if not x.get('id'):x['id']='p%d'%(len(DB[t])+1);x['criado_em']=D.datetime.now().isoformat();x['criado_por']=quem;DB[t].append(x)
            else:
                for i,y in enumerate(DB[t]):
                    if y['id']==x['id']:DB[t][i]=dict(y,**x)
            DB['v']+=1;return ok({'ok':True,'id':x['id']})
        if a=='log_meios_importar':
            n=0
            for l in o.get('linhas',[]):
                DB['meios'].append(dict(l,id='m%d'%(len(DB['meios'])+1),op=o['op'],chegada=o['chegada'],obs=o.get('obs',''),desmob=''));n+=1
            DB['v']+=1;return ok({'ok':True,'novos':n,'alterados':0,'desmob':0,'v':str(DB['v'])})
        if a=='log_tarifas_meios':
            CFG['tarifasMeios']=o['tarifas'];CFG['precoComb']=o.get('preco_comb');DB['v']+=1;return ok({'ok':True,'v':str(DB['v'])})
        if a=='log_tarifas':
            CFG['tarifas']=o['tarifas'];DB['v']+=1;return ok({'ok':True,'v':str(DB['v'])})
        return ok({'ok':True})
    if 'script.google' in u:return ok({'ocorrencias':[],'total':0})
    return r.abort()
erros=[]
def conf(c,t):
    print(('ok    ' if c else 'FALHA ')+t)
    if not c:erros.append(t)
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    def abre(s,w=1300,h=900):
        c=b.new_context(viewport={'width':w,'height':h},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page()
        g.on('pageerror',lambda e:(print('erro na página:',e),erros.append(str(e))));g.route('**/*',rota)
        g.add_init_script(f"localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(s)}))");g.goto(URL,wait_until='domcontentloaded');g.wait_for_timeout(6000)
        try:g.evaluate("$('alertaOk').click()")
        except Exception:pass
        return g
    cos=abre(ses('COS','COS Teste'),420,860);smpc=abre(ses('SMPC','SMPC Teste'))
    cos.evaluate("lgAbrir('nec','op1')");cos.wait_for_timeout(800)
    tabs=cos.inner_text('#lgsTabs');conf('Necessidades TO' in tabs and 'Pedidos SMPC' not in tabs,'COS vê Necessidades TO e não vê Pedidos SMPC ('+tabs.replace(chr(10),' | ')+')')
    cos.select_option('#lgf_tipo','Alimentação');cos.wait_for_timeout(300);cos.click('#lgPdTodos');cos.fill('#lgf_local_entrega','ZCR')
    conf(cos.input_value('#lgf_quantidade')=='9 refeições','refeições calculadas pelos meios ('+cos.input_value('#lgf_quantidade')+')')
    conf(not cos.query_selector('#lgf_fornecedor') and not cos.query_selector('#lgf_valor'),'COS não tem fornecedor nem valor no formulário')
    cos.click('#lgNcGrava');cos.wait_for_timeout(1500)
    conf(cos.is_visible('#lgNcOk') and 'n.º 1' in cos.inner_text('#lgNcOk'),'janela de confirmação com o número ('+cos.inner_text('#lgNcOk').replace(chr(10),' | ')+')')
    cos.screenshot(path=SAI+'/1_confirmacao.png');cos.click('#lgNcOkBt')
    conf('Recebido pelo SMPC' in cos.inner_text('#lgsCorpo'),'COS: estado "Recebido pelo SMPC, a aguardar resposta"')
    # SMPC recebe
    smpc.evaluate("lgCarregar(true)");smpc.wait_for_timeout(1500)
    conf('Novo pedido de logística' in smpc.inner_text('#alertaOv') and 'n.º 1' in smpc.inner_text('#alertaOv'),'SMPC recebe alerta do pedido n.º 1')
    smpc.evaluate("$('alertaOk').click();lgAbrir('ped','op1')");smpc.wait_for_timeout(800)
    tabs=smpc.inner_text('#lgsTabs');conf('Necessidades TO' in tabs and 'Pedidos SMPC' in tabs,'SMPC vê os dois separadores')
    conf(not smpc.query_selector('#lgf_tipo') and 'Escolha um pedido' in smpc.inner_text('#lgsCorpo'),'Pedidos SMPC sem formulário de novo pedido')
    smpc.screenshot(path=SAI+'/2_smpc_lista.png')
    smpc.click('.lgPd');smpc.wait_for_timeout(600)
    conf(smpc.query_selector('#lgf_fornecedor') is not None,'SMPC abre o pedido com fornecedor')
    smpc.fill('#lgf_fornecedor','Restaurante Teste');smpc.fill('#lgf_valor','72');smpc.select_option('#lgf_estado','Aceite');smpc.fill('#lgf_entrega_por','SMPC (Lino)')
    smpc.click('#lgPdGrava');smpc.wait_for_timeout(1500);smpc.screenshot(path=SAI+'/3_smpc_tratado.png')
    # COS vê atualização
    cos.evaluate("lgCarregar(true)");cos.wait_for_timeout(1500)
    al=cos.inner_text('#alertaOv') if cos.is_visible('#alertaOv') else ''
    conf('Pedido atualizado pelo SMPC' in al and 'Aceite' in al,'COS recebe aviso da mudança de estado')
    cos.evaluate("$('alertaOk').click()");cos.evaluate("lgDesenha()");cos.wait_for_timeout(300)
    corpo=cos.inner_text('#lgsCorpo');conf('Aceite' in corpo and 'SMPC (Lino)' in corpo,'COS vê estado Aceite e quem leva')
    conf('Restaurante' not in corpo and '72' not in corpo,'COS não vê fornecedor nem valor')
    cos.screenshot(path=SAI+'/4_cos_atualizado.png',full_page=True)
    # COS já não pode alterar
    cos.click('.lgPd');cos.wait_for_timeout(400);conf(not cos.query_selector('#lgNcGrava'),'pedido aceite já não é editável pelo COS')
    # SMPC regista pedido por telefone em Necessidades
    smpc.evaluate("LG.tab='nec';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400);smpc.select_option('#lgf_tipo','Combustível');smpc.fill('#lgf_quantidade','200 L');smpc.click('#lgNcGrava');smpc.wait_for_timeout(1500)
    conf('n.º 2' in smpc.inner_text('#lgNcOk'),'SMPC regista pedido n.º 2 em nome do COS');smpc.click('#lgNcOkBt')
    # ---- Monitorização e Controlo, ponto de situação, resolvido e custos ----
    ag2=ag[:11]+'00:00';h0=D.datetime.now()-D.timedelta(hours=4);f=lambda d:d.strftime('%Y-%m-%dT%H:%M')
    DB['outros'].append({'id':'o1','op':'op1','hora':f(h0),'categoria':'Máquinas com manobrador','material':'Retroescavadora','entidade':'Obras SA','valor_hora':'60'});DB['outros'].append({'id':'o2','op':'op1','hora':f(h0),'desmob':f(h0+D.timedelta(hours=2)),'categoria':'Máquinas com manobrador','material':'Giratória','entidade':'Obras SA','valor_hora':'40'})
    DB['combustivel'].append({'id':'c1','op':'op1','hora':f(h0),'gasoleo':100,'valor':'150'})
    DB['refeicoes'].append({'id':'r1','op':'op1','hora':f(h0),'tipo':'Almoço','n':9,'valor':'90'});DB['refeicoes'].append({'id':'r2','op':'op1','hora':f(h0),'tipo':'Reforço 2','n':4,'valor':'12'})
    DB['pedidos'][0]['estado']='Entregue';DB['pedidos'].append({'id':'p9','op':'op1','tipo':'Máquinas','estado':'Pedido','hora':f(h0),'pedido_por':'COS Teste','criado_por':'COS Teste'});DB['v']+=1
    smpc.evaluate("lgCarregar(true)");smpc.wait_for_timeout(1500);smpc.evaluate("$('alertaOk')&&$('alertaOk').click();lgAbrir('ped','op1')");smpc.wait_for_timeout(600)
    sit=smpc.inner_text('#lgsSit').lower();conf('pedidos' in sit and 'alimentações servidas' in sit and 'reforço 2' in sit and 'meios diferenciados' in sit,'cabeçalho com ponto de situação ('+sit.replace(chr(10),' ')[:140]+')')
    conf('RESOLVIDO' in smpc.inner_text('#lgsCorpo'),'pedido entregue continua em Pedidos SMPC com "resolvido"')
    smpc.screenshot(path=SAI+'/5_pedidos_resolvido.png')
    tabs=smpc.inner_text('#lgsTabs');conf('Monitorização e Controlo' in tabs and 'Diário' not in tabs,'separador renomeado para Monitorização e Controlo')
    smpc.evaluate("LG.tab='dia';LG.ed={};lgDesenha()");smpc.wait_for_timeout(500)
    cu=smpc.inner_text('#lgsCorpo');conf('Custos reais' in cu,'custos reais na Monitorização e Controlo')
    # 4 h x 60 + 2 h x 40 = 320; combustível 150; alimentação 102 -> 572
    tot=lambda x:[float(v.replace('.','').replace(',','.')) for v in __import__('re').findall(r'(\d[\d.]*,\d\d) €',x.replace('\xa0',' '))]
    conf(any(572<=v<=580 for v in tot(smpc.inner_text('#lgsSit')+cu)),'custo total ≈ 572 € (máquinas por horas de mobilização + combustível + alimentação; tolera a passagem de minuto)')
    smpc.click('#lgsCorpo .lgPd');smpc.wait_for_timeout(500)
    conf('só consulta' in smpc.inner_text('#lgsCorpo') and smpc.query_selector('#lgPdGrava') is None and smpc.is_disabled('#lgf_tipo'),'pedido aberto só para consulta, sem edição')
    smpc.screenshot(path=SAI+'/6_monitorizacao.png',full_page=True)
    smpc.evaluate("LG.tab='out';LG.ed={};lgDesenha()");smpc.wait_for_timeout(500)
    conf('horas' in smpc.inner_text('#lgsCorpo').lower() and any(320<=v<=324 for v in tot(smpc.inner_text('#lgsCorpo'))),'Outros meios com horas e custo das máquinas')
    smpc.evaluate("LG.tab='meios';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400)
    conf('tarifas por tipo de meio' in smpc.inner_text('#lgsCorpo').lower(),'Quadro de meios com tarifas por tipo de meio')
    smpc.evaluate("LG.tab='out';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400);smpc.evaluate("document.querySelector('.lgVrBox').open=true");smpc.wait_for_timeout(200);conf(len(smpc.query_selector_all('#lgTarL_M .lgTfR'))==12 and smpc.input_value('#lgTarL_M .lgTfV')=='45','12 tarifas base já criadas (retroescavadora c/ balde 45 €/h)');smpc.screenshot(path=SAI+'/8_tarifas.png');
    CFG['tarifas']=[];DB['v']+=1;smpc.evaluate("LG.v='';lgCarregar(true)");smpc.wait_for_timeout(1500);smpc.evaluate("LG.tab='out';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400);smpc.evaluate("document.querySelector('.lgVrBox').open=true");smpc.fill('.lgTfT','Retroescavadora');smpc.fill('.lgTfV','55');smpc.click('#lgTarMais_M')
    smpc.fill('.lgTfR:nth-child(2) .lgTfT','Giratória');smpc.fill('.lgTfR:nth-child(2) .lgTfV','72,5'.replace(',','.'));smpc.click('#lgTarGrava_M');smpc.wait_for_timeout(1200)
    conf([t['tipo'] for t in CFG.get('tarifas',[])]==['Retroescavadora','Giratória'],'tarifas por tipo de máquina guardadas')
    smpc.evaluate("LG.tab='out';LG.ed.out='novo';lgDesenha()");smpc.wait_for_timeout(400);smpc.select_option('#lgf__tarifa','Giratória')
    conf(smpc.input_value('#lgf_valor_hora')=='72.5','escolher o tipo preenche o valor/hora (editável)')
    smpc.evaluate("LG.ed={};lgDesenha()");smpc.wait_for_timeout(300)
    smpc.evaluate("LG.tab='meios';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400);smpc.evaluate("document.querySelector('.lgVrBox').open=true")
    smpc.fill('#lgTarL_S .lgTfT','VFCI (Bombeiros)');smpc.fill('#lgTarL_S .lgTfV[data-k=veic]','30');smpc.fill('#lgTarL_S .lgTfV[data-k=elem]','12');smpc.fill('#lgTarL_S .lgTfV[data-k=cons]','11');smpc.fill('#lgTarL_S .lgTfV[data-k=consk]','32');smpc.fill('#lgPrecoComb','1.905');smpc.click('#lgTarGrava_S');smpc.wait_for_timeout(1200)
    conf(CFG.get('tarifasMeios')==[{'tipo':'VFCI (Bombeiros)','veic':'30','elem':'12','cons':'11','consk':'32'}] and CFG.get('precoComb')=='1.905','tarifas por tipo de meio (com consumos) e preço do combustível guardados')
    smpc.evaluate("LG.ed.meios='novo';lgDesenha()");smpc.wait_for_timeout(400);smpc.select_option('#lgf__tarifa','VFCI (Bombeiros)')
    conf(smpc.input_value('#lgf_valor_hora')=='30' and smpc.input_value('#lgf_valor_hora_elem')=='12' and smpc.input_value('#lgf_consumo')=='11','tipo de meio preenche valor/hora do veículo, por elemento e consumo')
    smpc.evaluate("LG.ed={};LG.ed.meios='novo';lgDesenha()");smpc.wait_for_timeout(300);smpc.type('#lgf_meio','VFCI 04');smpc.wait_for_timeout(200)
    conf(smpc.input_value('#lgf_valor_hora')=='30' and smpc.input_value('#lgf_valor_hora_elem')=='12' and smpc.input_value('#lgf__tarifa')=='VFCI (Bombeiros)','escrever o veículo (VFCI 04) sugere a tarifa e preenche os valores')
    DB['baseMeios']=[{'id':'BM1','codigo':'0311','entidade':'Bombeiros Voluntários de Amares','meio':'VFCI01','tipo':'VFCI','ativo':'sim'},{'id':'BM2','codigo':'0311','entidade':'Bombeiros Voluntários de Amares','meio':'ABSC02','tipo':'ABSC','ativo':'sim'},{'id':'BM3','codigo':'0302','entidade':'Bombeiros Voluntários de Braga','meio':'VUCI03','tipo':'VUCI','ativo':'sim'}];DB['v']+=1
    smpc.evaluate("LG.v='';lgCarregar(true)");smpc.wait_for_timeout(1500);smpc.evaluate("LG.tab='meios';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400);smpc.click('#lgCatBtn');smpc.wait_for_timeout(300)
    conf(len(smpc.query_selector_all('#lgCatL input'))==3,'lista de meios das corporações oferecida no Quadro de meios')
    smpc.select_option('#lgCatEnt','Bombeiros Voluntários de Amares');smpc.wait_for_timeout(200);conf(len(smpc.query_selector_all('#lgCatL input'))==2,'filtra por entidade')
    smpc.fill('#lgCatF','vfci');smpc.wait_for_timeout(200);conf(len(smpc.query_selector_all('#lgCatL input'))==1,'filtra por tipo de meio')
    smpc.fill('#lgCatF','');smpc.wait_for_timeout(200);smpc.screenshot(path=SAI+'/11_lista_meios.png')
    for c in smpc.query_selector_all('#lgCatL input'):c.check()
    smpc.click('#lgCatOk');smpc.wait_for_timeout(1500)
    nv=[m for m in DB['meios'] if m.get('obs')=='Lista de meios das corporações'];vf=[m for m in nv if m['meio']=='VFCI01']
    conf(len(nv)==2 and vf and str(vf[0].get('valor_hora'))=='30' and str(vf[0].get('consumo'))=='11' and not [m for m in nv if m['meio']=='ABSC02' and m.get('valor_hora')],'meios acrescentados com tarifa e consumo do tipo (só quando existe tarifa)')
    smpc.evaluate("LG.tab='meios';LG.ed={};lgDesenha()");smpc.wait_for_timeout(300);smpc.click('#lgCatBtn');smpc.wait_for_timeout(300);smpc.select_option('#lgCatEnt','Bombeiros Voluntários de Amares')
    conf(len(smpc.query_selector_all('#lgCatL input:disabled'))==2,'meios já no TO ficam marcados e não se repetem');smpc.evaluate("LG.cat=null;lgDesenha()")
    smpc.screenshot(path=SAI+'/9_tarifas_meios.png')
    smpc.evaluate("LG.ed={};LG.tab='meios';lgDesenha();document.querySelector('.lgVrBox').open=true");smpc.wait_for_timeout(400);smpc.eval_on_selector('.lgVrBox','e=>e.scrollIntoView()');smpc.screenshot(path=SAI+'/10_tarifas_meios_editor.png')
    m0=DB['meios'][0];m0.update(valor_hora='30',valor_hora_elem='12',consumo='11',elementos='5',chegada=f(h0),desmob='');DB['v']+=1
    smpc.evaluate("LG.v='';lgCarregar(true)");smpc.wait_for_timeout(2800);smpc.evaluate("LG.tab='dia';LG.ed={};lgDesenha()");smpc.wait_for_timeout(400)
    cu2=smpc.inner_text('#lgsCorpo').replace('\xa0',' ')
    conf(any(360<=v<=365 for v in tot(cu2)) and any(932<=v<=945 for v in tot(cu2)),'custo do meio de socorro = (30 + 12×5) × 4 h = 360 € e total da operação 932 €')
    import re as _re;me=_re.search(r'estimado pelos consumos.*?(\d+) L ≈ ([\d.,\s]+)€ a 1,905',cu2,_re.S)
    conf(bool(me) and 43<=int(me.group(1))<=46 and 'não entra no total' in cu2,'combustível estimado pelo consumo (≈44 L) mostrado à parte e fora do total')
    smpc.evaluate("LG.ed={};lgDesenha()")
    smpc.evaluate("lgOk('Pedido: Entregue.')");smpc.wait_for_timeout(500);bx=smpc.eval_on_selector('#lgOkW','e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,innerWidth,innerHeight]}')
    conf(abs(bx[0]-bx[2]/2)<6 and abs(bx[1]-bx[3]/2)<6,'janela de confirmação ao centro do ecrã');smpc.screenshot(path=SAI+'/7_confirmacao_centro.png')
    # a atualização automática não apaga o que está escrito num pedido por gravar
    cos.evaluate("$('alertaOk')&&$('alertaOk').click();lgAbrir('nec','op1');LG.ed.nec=null;lgDesenha()");cos.wait_for_timeout(500)
    cos.fill('#lgf_quantidade','60 jantares (teste)');cos.click('#lgsSub');cos.wait_for_timeout(200)
    conf(not cos.evaluate("document.activeElement&&document.activeElement.id==='lgf_quantidade'"),'(teste) o campo perdeu o foco')
    cos.evaluate("lgCarregar(true)");cos.wait_for_timeout(1500)
    conf(cos.input_value('#lgf_quantidade')=='60 jantares (teste)','atualização automática não apaga o pedido que está a ser escrito')
    cos.evaluate("LG.ed.nec=null;lgDesenha()");cos.wait_for_timeout(300)
    # custo = espelho de tudo o que se gasta: alimentação sem valor entra pela referência; operação encerrada pára na hora de fim
    c0=smpc.evaluate("lgCustos('op1').total")
    smpc.evaluate("LG.d.refeicoes.push({id:'rx',op:'op1',tipo:'Jantar',n:'12',valor:'',preco_ref:'',hora:lgAg()})")
    c1=smpc.evaluate("lgCustos('op1').total");conf(abs((c1-c0)-12*11.6)<0.01,f'alimentação sem valor registado entra pela referência (12 × 11,60 = 139,20; deu {round(c1-c0,2)})')
    smpc.evaluate("LG.d.refeicoes.pop()")
    h0=smpc.evaluate("lgHorasMeio(lgDaOp('meios','op1')[0])")
    smpc.evaluate("(()=>{const o=lgOp('op1');o.estado='Encerrada';const m=lgDaOp('meios','op1')[0];const f=new Date(String(m.chegada).slice(0,16)).getTime()+90*6e4;const d=new Date(f);const p=n=>String(n).padStart(2,'0');o.fim=d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate())+'T'+p(d.getHours())+':'+p(d.getMinutes())})()")
    h1=smpc.evaluate("lgHorasMeio(lgDaOp('meios','op1')[0])");conf(abs(h1-1.5)<0.02 and h1<h0,f'operação encerrada: as horas dos meios param na hora de fim (1,5 h; deu {round(h1,2)} h em vez de {round(h0,2)} h)')
    smpc.evaluate("(()=>{const o=lgOp('op1');o.estado='Ativa';o.fim=''})()")
    r2=smpc.evaluate("(()=>{try{const d=lgPdf(lgOp('op1'),'anepc',false);return d.getNumberOfPages()}catch(e){return 'ERRO '+e.message}})()");conf(isinstance(r2,int) and r2>=1,'processo de despesa ANEPC gera-se sem erro ('+str(r2)+' pág.)')
    r=smpc.evaluate("(()=>{try{const d=lgPdf(lgOp('op1'),'completo',false);return d.getNumberOfPages()}catch(e){return 'ERRO '+e.message}})()");conf(isinstance(r,int) and r>=1,'relatório logístico completo gera-se sem erro ('+str(r)+' pág.)')
    cos.evaluate("lgCarregar(true)");cos.wait_for_timeout(1200);cos.evaluate("$('alertaOk')&&$('alertaOk').click();lgAbrir('op','op1')");cos.wait_for_timeout(500)
    conf('custo' not in cos.inner_text('#lgsSit').lower() and 'alimentações servidas' in cos.inner_text('#lgsSit').lower(),'COS vê o ponto de situação sem custos')
    b.close()
print(f'{len(erros)} falha(s)');sys.exit(bool(erros))
