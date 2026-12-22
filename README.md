# SMPC Braga · Painel de situação meteorológica e risco de cheias

**Endereço: https://ccom-braga.github.io** (até 17-12-2026 estava em `protecaocivilbraga.github.io/smpc-dashboard/`, onde ficou uma página de encaminhamento).

Painel de apoio à consciência situacional (ficheiro único `index.html`, sem servidor). Não substitui os avisos oficiais nem o sistema de despacho.

**Conteúdo:** previsão multimodelo (6 ensembles), avisos IPMA, satélite EUMETSAT, ocorrências em curso (Ifprotec e equipas do SMPC), incêndios rurais, barragens do Cávado, gelo nas vias e risco relativo de cheias por freguesia.

**Fontes abertas:** Open-Meteo (ensembles e caudais GloFAS), IPMA, EUMETSAT View, OpenStreetMap, geoapi.pt.

**Nota:** o risco por freguesia é um indicador relativo; não substitui a cartografia oficial de zonas inundáveis. Os níveis Monitorização, Vigilância, Alerta e Prontidão são propostas a validar pelo CorMPC.

## Quando faltam dados

Sem dados, o painel nunca mostra verde.

- Se os modelos falharem, ficam os últimos dados até 6 horas, com a indicação de que a atualização falhou. Depois disso, a faixa do Município fica a cinzento com o último nível recomendado, e o tema e o quadro dizem "Sem dados". O painel volta a tentar de 5 em 5 minutos.
- O indicador **DADOS** vigia o Ifprotec, os avisos do IPMA, a previsão e os dados de incêndios. Fica vermelho e diz qual falta; ao passar o rato, mostra a hora de cada fonte.

## Chuva medida (estações)

O quadro **Chuva medida em Braga** lê de 10 em 10 minutos o ficheiro aberto do IPMA (`observations.json`, últimas 24 h, valores horários em UTC) para as estações `6212124` (Lomar, "Braga (CIM)") e `1210622` (Merelim). Mostra 1, 6 e 24 h, o que o modelo dava para as mesmas horas e a previsão seguinte.

- Limiares em chuva medida em Lomar: 10/20/30 mm em 6 h e 30/50/70 mm em 24 h. Em Merelim contam 78 % (`CFG.EST`).
- Abre um aviso quando a chuva medida atinge um nível (uma vez por nível e estação em 12 h). **Não altera a proposta de nível.**
- Leituras com mais de 3 horas ficam esbatidas e não geram avisos; horas em falta são indicadas.

Na **Prevenção de inundações**, os limiares do ficheiro privado estão em chuva medida e a previsão é comparada com 80 % deles (`CFG.LIM.fatorHist`), como no risco por freguesia.

Teste: `python3 testes/estacoes.py`.

## Previsão contratada e arquivo

Ao aplicar a previsão contratada, o painel envia ao Apps Script (ação `arq_ct`, `Arquivo.gs`, fora deste repositório) os valores por hora de chuva e rajada, o fornecedor, a emissão e o peso. O texto e o PDF ficam no navegador. Sem o `Arquivo.gs`, o painel funciona na mesma e indica que não ficou guardada. Teste: `python3 testes/contratada.py`.

O PDF "Previsão Meteorológica Dedicada 8h" (Planoclima) é lido pela posição dos valores na página (`ctPlano`): manhã 5-13h, tarde 13-21h, noite 21-5h. Os totais de chuva são os da tabela; as barras do gráfico dizem como se repartem pelas horas, e a linha das rajadas dá o valor de cada hora (`ctGraf`). Se o gráfico não bater certo com a tabela, a chuva é repartida por igual e a rajada é a máxima do período. Se a tabela mudar de formato, o painel recusa o ficheiro e não altera o quadro.

## Versões

Ao publicar, subir o número em `sw.js` (`ccom-vN`) e em `VERSAO` no `index.html` e no `novo.html` (`testes/versao.py` falha se forem diferentes). O painel aberto verifica de 10 em 10 minutos e ao voltar ao separador; se houver versão nova, mostra um aviso com o botão "Atualizar". Nunca se recarrega sozinho.

## Cabeçalho

À vista ficam Relatório, Mensagens, POSIT, Equipas e Contactos. Os restantes estão no menu **Gestão**, que ganha um contorno amarelo quando há situações em acompanhamento com alertas.

## Testes

`python3 testes/falhas.py` (precisa de Playwright e do Chrome) abre o painel com dados simulados e provoca falhas. Corre também no GitHub em cada pedido de alteração.

## Previsão da Open-Meteo com cache partilhada

A versão gratuita da Open-Meteo limita os pedidos por endereço de internet e a rede da Câmara sai toda pelo mesmo endereço: em 18/12/2026 a quota diária esgotou-se a meio da tarde. Os endereços da Google (Apps Script) também não servem como alternativa: são partilhados por milhares de scripts e estavam igualmente bloqueados.

Por isso o painel procura primeiro a resposta na cache do Apps Script (`OpenMeteo.gs`, ação `om` com `so=cache`). Se não houver, pede diretamente à Open-Meteo e deixa a resposta na cache (ação `om_put`) para os outros painéis, durante 30 minutos para os ensembles e 10 para a previsão normal. Só se o pedido direto falhar é que o Apps Script tenta pedir ele próprio. Sem o `OpenMeteo.gs` no servidor, o painel pede diretamente, como antes.

## Documentos da ANEPC (botão Gestão › ANEPC) e aviso Planoclima

O botão **ANEPC** recebe o **briefing técnico-operacional** e os **comunicados técnico-operacionais (CTO)** do CSREPC Cávado, um ou os dois. Anexa-se o PDF e o painel reconhece o tipo. A leitura é feita **no navegador** (pdf.js, carregado do cdnjs). **Os documentos são RESERVADOS: nunca são incluídos neste repositório.**

- **Briefing:** número, data e estado de cada dispositivo (DIOPS, DECIR, DIONRBQ, DIRACAERO, DCDFCI-PNPG), lidos pela cor das células, e as determinações operacionais.
- **CTO:** número, data, assunto, Estado de Prontidão Especial (EPE) e período do Anexo I, e as determinações para os SMPC.
- **Estado em vigor:** o do briefing e, por cima, o do CTO durante o período do EPE. Antes do início, a faixa mostra o EPE que aí vem; depois do fim, volta aos estados do briefing.
- Confirmar sempre no documento original antes de guardar.
- O `Estados.gs` partilha com todos os perfis os estados, números, datas, assunto e determinações. O texto completo e o PDF ficam só no navegador de quem os carregou.
- Entra no relatório PDF, no email, no briefing semanal e na mensagem **Entidades · grupos CCOM e Agentes de PC**. Nunca nas mensagens à população (WhatsApp e SMS).

O aviso da Planoclima nunca altera o nível sozinho. Se tiver menos de 48 h, ultrapassar os limiares do painel e coincidir com um nível já proposto ou com um aviso do IPMA, aparece uma sugestão de subir um nível nos diálogos "Relatório" e "Mensagens", com o botão "Aplicar sugestão".

## Botão "Braga Resiliente" (só administrador)

Publica avisos municipais na aplicação pública Braga Resiliente (repositório `protecaocivilbraga/protecaocivilbraga.github.io`, ficheiro `avisos.json`). Mostra-se apenas à conta administrador. A publicação usa a API do GitHub com uma chave pessoal (fine-grained, criada na conta `protecaocivilbraga`, só para o repositório da app, Contents: Read and write) que fica **apenas no `localStorage` do navegador do administrador**; nunca é enviada para este repositório. Os avisos ficam **públicos**.

## Relatórios semanal e de período (CorMPC e SMPC)

Botão **Período** no menu Gestão (o relatório semanal autónomo foi retirado; existe o **Relatório VP**), visíveis só aos perfis CorMPC e SMPC (`CFG.RP_PERFIS`). Nada é enviado automaticamente: o relatório é gerado ao carregar no botão, cada secção é editável antes de enviar e o envio faz-se como no relatório de apoio à decisão (PDF, rascunho .eml, Outlook, impressão com número). O cabeçalho é o mesmo (funções `pdfCabecalho` e `pdfRodape`, partilhadas pelos três relatórios).

- **Semanal:** histórico da semana anterior (por defeito de segunda a segunda, 00h), total de ocorrências e tipologias, ocorrências significativas, freguesias afetadas, estados de prontidão do briefing CCOS Cávado guardado neste navegador e previsão diária até à segunda-feira seguinte (ensembles Open-Meteo, mesmo método do painel; o nível só existe nas primeiras 72 h).
- **Período (1 página):** últimas 6, 12 ou 24 h e previsão para as horas seguintes, ocorrências significativas, por freguesia e por tipologia.
- **Ocorrência significativa:** mais de 2 meios (veículos, campo `Materials` do Ifprotec; `CFG.SIG`). A API não indica as entidades que intervieram (só a que regista a ocorrência), por isso o critério "mais de 1 entidade" não é aplicado: quem gera o relatório retira à mão as que não se justifiquem.
- **Numeração:** atribuída só ao imprimir. Por defeito usa a mesma série do relatório de apoio à decisão (`CFG.SERIE`); para uma série própria basta mudar o texto (p. ex. `'CCOM-S'`).
- **Histórico:** vem do Apps Script (ficheiro `Historico.gs`, ação `hist`), que grava as ocorrências numa folha de cálculo Google da conta da Proteção Civil a cada 5 minutos. Só há histórico completo a partir do dia em que for ligado; antes disso o painel avisa e usa as últimas 24 h que já recebe. A folha não guarda moradas, nomes, contactos, vítimas nem texto livre; as naturezas de saúde ficam sem localização e só contam nos totais.
- **Documentos da ANEPC:** os estados em vigor vêm do botão ANEPC (partilhados pelo `Estados.gs`); sem briefing nem CTO, o campo dos estados de prontidão preenche-se à mão.


## Equipas SMPC no terreno (perfil EQUIPAS)

As equipas do SMPC entram no painel com contas do perfil **EQUIPAS**, normalmente no telemóvel (pode instalar-se como aplicação). Essas contas veem só o ecrã das equipas: **Nova ocorrência** com localização (GPS, com acerto por toque no mapa), equipa, viatura, descrição curta e hora de início; e **Concluir**, com hora de conclusão, km de fecho da viatura e observações. Sem rede, o registo fica no telemóvel e é enviado quando houver ligação, sem duplicar.

- Os registos ficam numa folha **RESERVADA** na conta da Proteção Civil (ficheiro `Equipas.gs` do Apps Script, que não está neste repositório). Nada fica no GitHub.
- CorMPC e SMPC veem os registos no mapa (camada "Equipas SMPC no terreno": laranja em curso, cinzento concluída) e no botão **Equipas**. O CorMPC também pode registar e concluir; o SMPC só vê. As outras entidades não recebem estes dados (o servidor recusa).
- A conta das equipas só vê o que está em curso e o que foi concluído nas últimas 24 h. Correções faz-se diretamente na folha.
- Permissões: módulo `equipas` no `AUTH_PERFIS` do `Auth.gs` (editar = regista e conclui; ver = só consulta). Quem edita `equipas` e não vê `mapa` entra no modo terreno, que não carrega modelos, satélite nem avisos.


## Adicionar contactos a partir do email de resposta (CorMPC e SMPC)

Em **Contactos › ＋ Adicionar de email** cola-se o texto da resposta de uma entidade (ou carrega-se um `.eml`; os `.msg` não se leem no navegador). O painel identifica, **no navegador**, os nomes, funções e telefones, e propõe uma linha por pessoa: grupo, entidade, função, tipo (Representante ou Substituto), nome, telefone e email.

- **Quem usa:** administrador, CorMPC e SMPC (`caPode()`; o servidor volta a verificar).
- **Identificação automática:** é heurística, por isso há sempre uma tabela para conferir e corrigir antes de gravar. Reconhece "Representante/Suplente", "Função:", "Contacto:", linhas do género `Nome - Função - Contacto: 9xx…`, o grupo pelas palavras (CCOM, Comissão Municipal, CMGIFR, ULPC, "ponto a/b/c") e correções de telefone na mensagem mais recente. Ignora a parte do email que enviámos e os telefones das assinaturas. Quando o grupo não se percebe, a linha fica a amarelo até se escolher (há a opção "Comissão e CCOM", que cria as duas linhas).
- **Comparação com a lista:** *Já existe* (mesmo telefone, fica desmarcada), *Substitui …* (mesma entidade e tipo no grupo) ou *Novo*.
- **Gravar:** ação `ct_adiciona` do Apps Script (`apps-script/Contactos.gs`, que também serve a lista (`ct_lista`); não corre neste repositório: cola-se no projeto Apps Script e liga-se ao `doPost`, ver instruções no ficheiro). Atualiza ou acrescenta a linha na folha, retira a marca "a confirmar" e regista no separador "Alterações". Enquanto o servidor não tiver a ação, o botão **Copiar para colar no Excel** copia as linhas escolhidas na ordem das colunas A a K.
- **Teste:** `python3 testes/contactos_email.py` (textos e números inventados, com a estrutura das respostas reais).

Quando uma entidade recebe pessoas novas, os contactos antigos dessa entidade e grupo (que o email não indica) são listados por baixo da tabela e **eliminados** ao gravar. Cada um tem uma caixa para o manter. Nas ULPC só se consideram os coordenadores. O `Contactos.gs` regista cada eliminação no separador "Registo do painel".
