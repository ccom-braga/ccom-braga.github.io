"""Adicionar contactos a partir de um email: identificação (3 formatos de resposta), comparação com a lista e envio ao servidor.
Os textos são inventados (nomes e números fictícios), com a mesma estrutura das respostas reais. Uso: python3 testes/contactos_email.py [pasta]"""
import json,sys,time,threading,functools,http.server,os,shutil,re
from playwright.sync_api import sync_playwright
RAIZ=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=RAIZ));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://localhost:{srv.server_port}/';CORS={'access-control-allow-origin':'*'}
ORIG="Exmos(as). Senhores(as),\nApós validação superior, encarrega-me o Exmo. Sr. Vice-Presidente de comunicar a reorganização dos grupos.\nc) Entidade/serviço, responsável operacional e suplente."
JUNTA=f"""Boa tarde,
Na sequência do email infra, relativamente ao ponto c), somos a remeter informação solicitada:
* Entidade/serviço: Junta de Freguesia de Vale Azul
* Representante (responsável operacional):
   * Ana Beatriz Costa Lima
   * Função: Presidente da Junta de Freguesia
   * Contacto: 912 000 001
* Suplente:
   * Rui Miguel Sousa Neves
   * Função: Tesoureiro
   * Contacto: 912 000 002
Mais informamos que o Coordenador da Unidade Local da Proteção Civil de Vale Azul mantém-se o mesmo:
* Coordenador: Joaquim Pires
* Contacto: 912 000 003
Com os melhores cumprimentos,
Serviços Administrativos
Telefones: 253 000 111 | 253 000 222
----- Mensagem encaminhada de Vitor Azevedo -----
De: Vitor Azevedo <vitor@exemplo.pt>
{ORIG}"""
PRES=f"""Boa tarde.
Como representante dos Presidentes de Junta, eleito na Assembleia Municipal para a Comissão Municipal de Proteção Civil, seguem os meus dados.
Manuel Antunes Teles - Presidente da Junta de Freguesia de Monte Verde - Contacto: 913 000 001
Como suplente foi eleito Sr. Pedro Ramos - Presidente da Junta de Freguesia de Rio Claro, Vila Nova e Ponte - Contacto:913000002
Para o CCOM, indico como Coordenador da ULPC de Monte Verde
Sónia Matos - Contacto: 913 000 003
Cumprimentos
Manuel Teles
Vitor Azevedo <vitor@exemplo.pt> escreveu (sexta, 27/11/2026):
{ORIG}"""
POL=f"""Correção contato Dr. Hugo Faria: 914000009

De: Direcao DIC <direcao@exemplo.pt>
Para: vitor@exemplo.pt
Assunto: indicação de representantes

Exm.º Senhor Coordenador,
Indica-se deste Departamento:
Representante: Diretor, Dr. Luís Carvalho – contato 914000001;
Suplente: Coordenador de Investigação Criminal Dr. Hugo Faria – 914000008.
Com os melhores cumprimentos,
Secretaria
*253000333 *dic@exemplo.pt

De: Vitor Azevedo
{ORIG}"""
PM="""Exmo. Sr. Coordenador Municipal,

Conforme solicitado, seguem em baixo os contactos.

Comissão Municipal de Proteção Civil

• Representante (nome, cargo, telemóvel, email): Marta Lopes, Comandante, 910000001, marta.lopes@exemplo.pt
• Suplente (nome, cargo, telemóvel, email): Rui Dias, Graduado Coordenador, 910000002, rui.dias@exemplo.pt

Comissão Municipal de Gestão Integrada de Fogos Rurais (CMGIFR)

• Representante (nome, cargo, telemóvel, email): Marta Lopes, Comandante, 910000001, marta.lopes@exemplo.pt
• Suplente (nome, cargo, telemóvel, email): Sara Pinto, Graduada Coordenadora, 910000003, sara.pinto@exemplo.pt

Centro de Coordenação Operacional Municipal (CCOM)

• Representante (nome, cargo, telemóvel, email): Marta Lopes, Comandante, 910000001, marta.lopes@exemplo.pt
• Suplente (nome, cargo, telemóvel, email): Rui Dias, Graduado Coordenador, 910000002, rui.dias@exemplo.pt
"""
SUB="""Comissão Municipal de Proteção Civil
• Representante (nome, cargo, telemóvel, email): Ana Nova, Chefe, 915000001, ana.nova@exemplo.pt
• Suplente (nome, cargo, telemóvel, email): Bruno Novo, Adjunto, 915000002, bruno.novo@exemplo.pt
"""
G={'Comissão Municipal de Proteção Civil':[('Entidade Teste','Representante','Antigo Um','915 100 001'),('Entidade Teste','Substituto','Antigo Dois','915 100 002'),('Entidade Teste','Substituto','Bruno Novo','915 000 002'),('Entidade Teste','Substituto','Antigo Quatro','915 100 004'),('Representante das juntas de freguesia a designar pela assembleia municipal','Representante','Pr. Junta Antiga','900 000 001'),('Representante das juntas de freguesia a designar pela assembleia municipal','Substituto','Pr. Junta Outra','900 000 002')],
   'Unidades Locais de Proteção Civil (ULPC)':[('ULPC Monte Verde','Representante','Sónia Matos','913 000 003','Coordenador da ULPC')]}
CG=[{'nome':n,'contactos':[{'ent':c[0],'tipo':c[1],'nome':c[2],'tel':c[3],'tel2':'','email':'','fun':c[4] if len(c)>4 else '','notas':''} for c in cs]} for n,cs in G.items()]
SES={'ok':True,'t':'tok','exp':int(time.time()*1000)+9e7,'id':'CORMPC','utilizador':'V','nome':'V','ver':['mapa'],'editar':['mapa'],'admin':True,'rel':True}
ENV=[];F=[]
def rota(r):
    u=r.request.url;ok=lambda j:r.fulfill(json=j,headers=CORS)
    if u.startswith(URL) or 'cdnjs' in u or 'unpkg' in u:return r.continue_()
    if 'script.google' in u:
        d=r.request.post_data or ''
        if '"ct_adiciona"' in d:ENV.append(json.loads(d));return ok({'ok':True,'adicionadas':3,'atualizadas':2})
        if '"ct_lista"' in d:return ok({'ok':True,'grupos':CG,'lido':'2026-12-21T10:00:00','url':''})
        if r.request.method=='POST':return ok(SES if '"sessao"' in d else {'ok':True})
        return ok({'ocorrencias':[],'hist':[],'total':0,'api':1})
    return r.abort()
def v(nome,cond,extra=''):
    F.append(cond);print(('ok    ' if cond else 'FALHA ')+nome+(' '+str(extra) if not cond else ''))
with sync_playwright() as p:
    ch=shutil.which('google-chrome');b=p.chromium.launch(**({'executable_path':ch} if ch else {}),args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1300,'height':900},service_workers='block',locale='pt-PT',timezone_id='Europe/Lisbon');g=c.new_page();g.route('**/*',rota)
    g.add_init_script(f"localStorage.setItem('smpc_sessao',JSON.stringify({json.dumps(SES)}))");g.goto(URL,wait_until='domcontentloaded');g.wait_for_timeout(4000)
    P=lambda t:g.evaluate("t=>caParse(t).map(r=>[r.grupo,r.ent,r.tipo,r.nome,r.tel,r.fun])",t)
    j=P(JUNTA);v('junta: representante, suplente e coordenador da ULPC',len(j)==3 and j[0][3]=='Ana Beatriz Costa Lima' and j[0][4]=='912 000 001' and j[0][0]=='ccom' and j[1][2]=='Substituto' and j[1][3]=='Rui Miguel Sousa Neves' and j[2][0]=='ulpc' and j[2][1]=='ULPC Vale Azul' and j[2][3]=='Joaquim Pires',j)
    v('junta: ignora os telefones da assinatura e o email original',not any('253' in r[4] for r in j),j)
    q=P(PRES);v('presidente de junta: Comissão, suplente e ULPC',len(q)==3 and q[0][0]=='com' and q[0][1].startswith('Representante das juntas') and q[1][2]=='Substituto' and q[1][4]=='913 000 002' and q[2][0]=='ulpc' and q[2][3]=='Sónia Matos',q)
    o=P(POL);v('PJ: a correção do telefone na mensagem mais recente prevalece',len(o)==2 and o[0][3]=='Dr. Hugo Faria' and o[0][4]=='914 000 009' and o[0][2]=='Substituto' and o[1][3]=='Dr. Luís Carvalho',o)
    v('PJ: só há telefones das pessoas (não da assinatura)',all(r[4].replace(' ','').startswith('9140') for r in o),o)
    m=P(PM);v('mesma pessoa em três grupos: seis linhas, cada uma no seu grupo',len(m)==6 and [r[0] for r in m]==['com','com','fogos','fogos','ccom','ccom'] and [r[2] for r in m]==['Representante','Substituto']*3 and m[4][3]=='Marta Lopes' and m[5][3]=='Rui Dias' and m[3][3]=='Sara Pinto',m)
    # interface
    g.evaluate("conAbre()");g.wait_for_timeout(1200)
    v('botão "Adicionar de email" visível para o administrador',g.is_visible('#conAdd'))
    g.click('#conAdd');g.fill('#caTxt',PRES);g.click('#caIdent');g.wait_for_timeout(300)
    est=g.eval_on_selector_all('#caTab tbody tr','e=>e.map(x=>x.querySelector(".est").textContent)')
    v('compara com a lista: substitui, substitui e já existe',len(est)==3 and est[0].startswith('Substitui Pr. Junta Antiga') and est[1].startswith('Substitui Pr. Junta Outra') and est[2]=='Já existe',est)
    v('linhas "já existe" ficam desmarcadas',g.eval_on_selector_all('#caTab .cs','e=>e.map(x=>x.checked)')==[True,True,False])
    g.click('#caAdd');g.wait_for_timeout(500)
    L=ENV[-1]['linhas'] if ENV else []
    v('envia ao servidor só as linhas escolhidas, com o registo a substituir',len(L)==2 and L[0]['substitui'] and L[0]['substitui']['nome']=='Pr. Junta Antiga' and L[0]['nome']=='Manuel Antunes Teles' and ENV[-1]['t']=='tok',L)
    g.fill('#caTxt',POL);g.click('#caIdent');g.wait_for_timeout(300)
    g.click('#caAdd');g.wait_for_timeout(300)
    v('sem grupo escolhido não grava',len(ENV)==1 and 'grupo' in g.inner_text('#caMsg2'),g.inner_text('#caMsg2'))
    g.select_option('#caTab tbody tr:first-child select.g','com+ccom');g.fill('#caTab tbody tr:first-child input.e','Representante da PJ');g.select_option('#caTab tbody tr:nth-child(2) select.g','com+ccom');g.fill('#caTab tbody tr:nth-child(2) input.e','Representante da PJ');g.click('#caAdd');g.wait_for_timeout(500)
    v('"Comissão e CCOM" gera duas linhas por pessoa',len(ENV)==2 and len(ENV[-1]['linhas'])==4,len(ENV[-1]['linhas']) if len(ENV)>1 else ENV)
    # substituição por entidade: os antigos que o email não indica saem
    g.fill('#caTxt',SUB);g.click('#caIdent');g.wait_for_timeout(300)
    for k in (1,2):
        g.fill(f'#caTab tbody tr:nth-child({k}) input.e','Entidade Teste');g.dispatch_event(f'#caTab tbody tr:nth-child({k}) input.e','change');g.wait_for_timeout(300)
    rem=g.eval_on_selector_all('#caRem label','e=>e.map(x=>x.textContent.trim())')
    v('lista de eliminação: só os antigos que o email não indica',len(rem)==2 and any('Antigo Dois' in x for x in rem) and any('Antigo Quatro' in x for x in rem) and not any('Bruno' in x or 'Antigo Um' in x for x in rem),rem)
    g.uncheck('#caRem .cr >> nth=1');g.click('#caAdd');g.wait_for_timeout(500)
    E=ENV[-1];v('envia a lista de eliminação sem o que o utilizador desmarcou',len(E.get('remover',[]))==1 and E['remover'][0]['nome']=='Antigo Dois' and E['remover'][0]['entidade']=='Entidade Teste',E.get('remover'))
    # perfil sem permissão
    g.evaluate("AUTH.s.admin=false;AUTH.s.id='CCOM';conDesenha()");v('botão escondido para outros perfis',not g.is_visible('#conAdd'))
    b.close()
print(f'{F.count(False)} falha(s)');sys.exit(1 if False in F else 0)
