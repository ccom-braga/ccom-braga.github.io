/**
 * Lista de contactos do painel CCOM (Comissão Municipal, CCOM, ULPC, SMPC, ANEPC, entidades e outros grupos).
 *
 * Ficheiro ADICIONAL no projeto "Dashboard SMPC". Os contactos estão num ficheiro RESERVADO no Drive da conta da
 * Proteção Civil. Nunca vão para o repositório público.
 *
 * DUAS FORMAS DE GUARDAR A LISTA
 *  A) Folha de cálculo Google (recomendado; é a que permite "＋ Adicionar de email" gravar sozinho):
 *     acrescentar às Propriedades do script  CONTACTOS_ID = ID da folha (o texto entre /d/ e /edit no endereço).
 *  B) Excel "contactos_reservado.xlsx" no Drive (como até agora): sem CONTACTOS_ID, tudo funciona como antes, mas só
 *     para ler; para gravar a partir do painel é preciso a folha Google (A).
 *
 * Separadores:
 *   - "Contactos": Grupo | Entidade | Função ou cargo | Tipo | Nome | Telefone | Telefone alternativo | Email | Notas | Ordem | A confirmar
 *   - "Acessos":   Grupo | Perfis que veem o grupo (CORMPC, SMPC, CCOM, CMPC, ULPC, EQUIPAS) | Ordem
 *   - "Registo do painel" (criado aqui, se faltar): registo das linhas acrescentadas ou atualizadas pelo painel.
 *     Os outros separadores (Leia-me, A confirmar, Alterações…) não são tocados.
 * Outros separadores e colunas a mais são ignorados.
 *
 * Edições na folha aparecem no painel logo que este é aberto ou atualizado (a cache segue a data de alteração da folha).
 * Depois de colar este ficheiro: Implementar > Gerir implementações > Editar > Nova versão.
 * Ações: ct_lista (todos os perfis, só os grupos que o perfil vê) e ct_adiciona (administrador, CORMPC e SMPC).
 */
const CT_CFG = {
  FICHEIRO: 'contactos_reservado.xlsx',
  PROP_PASTA: 'CAM_PASTA_ID',          // pasta reservada criada pelo Camadas.gs
  PROP_FOLHA: 'CONTACTOS_ID',          // ID da folha Google (opcional)
  PERFIS_DEFEITO: 'CORMPC, SMPC, CCOM, CMPC',
  CACHE_S: 300,
  CACHE_K: 'ct_lista_v2'
};
const CT_PERFIS = ['CORMPC', 'SMPC', 'CCOM', 'CMPC', 'ULPC', 'EQUIPAS'];

/** Encontra o Excel: primeiro na pasta reservada, depois em todo o Drive (o mais recente, fora do lixo). */
function ctFicheiro_() {
  const escolhe = it => { let f = null; while (it.hasNext()) { const x = it.next(); if (x.isTrashed()) continue; if (!f || x.getLastUpdated() > f.getLastUpdated()) f = x; } return f; };
  const id = PropertiesService.getScriptProperties().getProperty(CT_CFG.PROP_PASTA);
  let f = null;
  if (id) { try { f = escolhe(DriveApp.getFolderById(id).getFilesByName(CT_CFG.FICHEIRO)); } catch (e) { f = null; } }
  if (!f) f = escolhe(DriveApp.getFilesByName(CT_CFG.FICHEIRO));
  if (!f) throw new Error('Não encontrei o ficheiro ' + CT_CFG.FICHEIRO + ' no Drive.');
  return f;
}
/** ID da folha Google. Colar aqui o ID (o texto entre /d/ e /edit no endereço da folha), dentro das aspas.
 *  Alternativa: executar uma vez definirContactosId() (abaixo), que o guarda nas propriedades do script. */
const CT_FOLHA_ID = '';
function ctFolhaId_() { return CT_FOLHA_ID || PropertiesService.getScriptProperties().getProperty(CT_CFG.PROP_FOLHA) || ''; }
/** Opcional: escrever o ID na linha de baixo e executar uma vez (o ecrã de propriedades não deixa acrescentar quando há mais de 50). */
function definirContactosId() {
  const id = 'COLAR_AQUI_O_ID';
  if (id === 'COLAR_AQUI_O_ID') throw new Error('Substitua COLAR_AQUI_O_ID pelo ID da folha.');
  PropertiesService.getScriptProperties().setProperty(CT_CFG.PROP_FOLHA, id);
  Logger.log('CONTACTOS_ID guardado.');
}

/* ---------- Leitura de um .xlsx sem serviços avançados (o .xlsx é um zip de XML) ---------- */
const ctEnt_ = s => String(s).replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n)).replace(/&#x([0-9a-f]+);/gi, (m, n) => String.fromCharCode(parseInt(n, 16)))
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&');
const ctTextos_ = xml => { const out = []; xml.replace(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>|<t(?:\s[^>]*)?\/>/g, (m, t) => { out.push(t ? ctEnt_(t) : ''); return m; }); return out.join(''); };
const ctCol_ = ref => { const l = String(ref).replace(/\d+/g, ''); let n = 0; for (let i = 0; i < l.length; i++) n = n * 26 + (l.charCodeAt(i) - 64); return n - 1; };

/** Devolve { nomeDoSeparador: [[célula, …], …] } para os separadores pedidos. */
function ctLerXlsx_(blob, pedidos) {
  const z = {};
  Utilities.unzip(blob.setContentType('application/zip')).forEach(b => { z[b.getName().replace(/^\/+/, '')] = b; });
  const txt = n => z[n] ? z[n].getDataAsString('UTF-8') : '';
  const partilhadas = [];
  txt('xl/sharedStrings.xml').replace(/<si>([\s\S]*?)<\/si>/g, (m, si) => { partilhadas.push(ctTextos_(si)); return m; });
  const rels = {};
  txt('xl/_rels/workbook.xml.rels').replace(/<Relationship\b[^>]*>/g, m => {
    const id = (m.match(/\bId="([^"]+)"/) || [])[1], alvo = (m.match(/\bTarget="([^"]+)"/) || [])[1];
    if (id && alvo) rels[id] = alvo.replace(/^\/?xl\//, '').replace(/^\//, '');
    return m;
  });
  const folhas = {};
  txt('xl/workbook.xml').replace(/<sheet\b[^>]*>/g, m => {
    const nome = ctEnt_((m.match(/\bname="([^"]*)"/) || [])[1] || ''), rid = (m.match(/\br:id="([^"]+)"/) || [])[1];
    if (pedidos.indexOf(nome) >= 0 && rels[rid]) folhas[nome] = 'xl/' + rels[rid];
    return m;
  });
  const out = {};
  Object.keys(folhas).forEach(nome => {
    const linhas = [];
    txt(folhas[nome]).replace(/<row\b[^>]*>([\s\S]*?)<\/row>/g, (m, row) => {
      const l = [];
      row.replace(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g, (mc, at, corpo) => {
        const ref = (at.match(/\br="([A-Z]+\d+)"/) || [])[1], t = (at.match(/\bt="([^"]+)"/) || [])[1] || 'n';
        corpo = corpo || '';
        const v = (corpo.match(/<v>([\s\S]*?)<\/v>/) || [])[1];
        let val = '';
        if (t === 's') val = partilhadas[+v] || '';
        else if (t === 'inlineStr') val = ctTextos_(corpo);
        else if (v != null) val = ctEnt_(v);
        if (ref) l[ctCol_(ref)] = val; else l.push(val);
        return mc;
      });
      linhas.push(Array.from(l, x => x == null ? '' : x));
      return m;
    });
    out[nome] = linhas;
  });
  return out;
}

const ctTxt_ = (v, max) => String(v == null ? '' : v).replace(/[\u0000-\u001F]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
const ctTel_ = v => {
  let s = ctTxt_(v, 30);
  if (/^\d+(\.0+)?$/.test(s)) s = s.replace(/\.0+$/, '');            // número guardado como número no Excel
  s = s.replace(/[^\d+ ]/g, '').replace(/\s+/g, ' ').trim();
  return s.replace(/[^\d]/g, '').length >= 3 ? s : '';
};

/** Os dados em bruto, da folha Google (se CONTACTOS_ID existir) ou do Excel: { Contactos, Acessos, url, alterado }. */
function ctDados_() {
  const id = ctFolhaId_();
  if (id) {
    const ss = SpreadsheetApp.openById(id);
    const le = n => { const s = ss.getSheetByName(n); return s ? s.getDataRange().getDisplayValues() : null; };
    return { Contactos: le('Contactos'), Acessos: le('Acessos'), url: ss.getUrl(), alterado: DriveApp.getFileById(id).getLastUpdated() };
  }
  const f = ctFicheiro_(), X = ctLerXlsx_(f.getBlob(), ['Contactos', 'Acessos']);
  return { Contactos: X.Contactos, Acessos: X.Acessos, url: f.getUrl(), alterado: f.getLastUpdated() };
}

/** Lê a lista e devolve { grupos: [{ nome, perfis:[], contactos:[] }], url, lido } (com cache de 5 minutos). */
/** Marca da última alteração do ficheiro: a cache só vale enquanto a lista não for editada (à mão ou pelo painel). */
function ctMarca_() {
  const id = ctFolhaId_();
  return String((id ? DriveApp.getFileById(id) : ctFicheiro_()).getLastUpdated().getTime());
}
function ctLer_() {
  const c = CacheService.getScriptCache(), chave = CT_CFG.CACHE_K + '_' + ctMarca_(), v = c.get(chave);
  if (v) return JSON.parse(v);
  const D = ctDados_();
  if (!D.Contactos) throw new Error('A lista não tem o separador "Contactos".');
  const acc = {}, ord = {};
  (D.Acessos || []).slice(1).forEach(r => {
    const g = ctTxt_(r[0], 120); if (!g) return;
    acc[g] = String(r[1] || '').toUpperCase().split(/[\s,;]+/).filter(p => CT_PERFIS.indexOf(p) >= 0);
    ord[g] = Number(r[2]) || 99;
  });
  const grupos = {}, ordemG = [];
  D.Contactos.slice(1).forEach((r, i) => {
    const g = ctTxt_(r[0], 120), nome = ctTxt_(r[4], 120), ent = ctTxt_(r[1], 160), tel = ctTel_(r[5]), tel2 = ctTel_(r[6]), email = ctTxt_(r[7], 160);
    if (!g || (!nome && !ent) || (!tel && !tel2 && !email)) return;
    if (!grupos[g]) { grupos[g] = []; ordemG.push(g); }
    grupos[g].push({ ent: ent, fun: ctTxt_(r[2], 160), tipo: ctTxt_(r[3], 40), nome: nome, tel: tel, tel2: tel2, email: email, notas: ctTxt_(r[8], 300), ord: Number(r[9]) || (100000 + i) });
  });
  const lista = ordemG.map((g, i) => ({
    nome: g, perfis: acc[g] || CT_CFG.PERFIS_DEFEITO.split(/[\s,]+/), ord: ord[g] != null ? ord[g] : 1000 + i,
    contactos: grupos[g].sort((a, b) => a.ord - b.ord)
  })).sort((a, b) => a.ord - b.ord);
  const out = { grupos: lista, url: D.url, lido: new Date().toISOString(), alterado: D.alterado.toISOString() };
  try { c.put(chave, JSON.stringify(out), CT_CFG.CACHE_S); } catch (e) { /* lista grande: sem cache */ }
  return out;
}

/** Ações ct_lista e ct_adiciona. Chamado pelo doPost do Auth.gs. */
function contactosPost_(o) {
  if (!/^ct_/.test(String(o.acao || ''))) return null;
  const a = authDeToken_(o.t);
  if (!a) return authJson_({ ok: false, erro: 'sessao' });
  if (o.acao === 'ct_adiciona') {
    try { return authJson_(ctAdiciona_(o, a)); } catch (e) { return authJson_({ ok: false, erro: String(e.message || e) }); }
  }
  if (o.acao !== 'ct_lista') return authJson_({ ok: false, erro: 'Ação desconhecida.' });
  let L;
  try { L = ctLer_(); } catch (e) { return authJson_({ ok: false, erro: String(e.message || e) }); }
  const grupos = L.grupos.filter(g => g.perfis.indexOf(a.id) >= 0)
    .map(g => ({ nome: g.nome, contactos: g.contactos.map(c => { const x = Object.assign({}, c); delete x.ord; return x; }) }));
  const r = { ok: true, grupos: grupos, lido: L.lido, alterado: L.alterado };
  if (a.admin) r.url = L.url;
  return authJson_(r);
}

/**
 * ct_adiciona — o botão "＋ Adicionar de email" do painel. Só administrador, CORMPC e SMPC, e só com a folha Google (CONTACTOS_ID).
 * linhas: { grupo, entidade, funcao, tipo, nome, tel, tel2, email, substitui:{ent,tipo,nome,tel}|null, fonte }
 * Elimina os contactos antigos indicados em `remover` (entidades que receberam pessoas novas), acrescenta ou atualiza a linha no separador "Contactos", tira a marca "a confirmar" e regista em "Registo do painel".
 */
function ctAdiciona_(o, a) {
  if (!(a.admin || a.id === 'CORMPC' || a.id === 'SMPC')) return { ok: false, erro: 'sem_permissao' };
  const id = ctFolhaId_();
  if (!id) return { ok: false, erro: 'A lista ainda está num ficheiro Excel: para gravar a partir do painel, converta-a em Folha de cálculo Google e defina CONTACTOS_ID.' };
  const linhas = (o && o.linhas) || [];
  if (!linhas.length || linhas.length > 50) return { ok: false, erro: 'pedido' };
  const n = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const dig = s => String(s || '').replace(/\D/g, '');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const ss = SpreadsheetApp.openById(id), sh = ss.getSheetByName('Contactos');
    if (!sh) return { ok: false, erro: 'A folha não tem o separador "Contactos".' };
    let log = ss.getSheetByName('Registo do painel');
    if (!log) { log = ss.insertSheet('Registo do painel'); log.appendRow(['Data', 'Entidade', 'Grupo', 'Campo', 'Valor anterior', 'Valor novo', 'Fonte']); }
    const hoje = Utilities.formatDate(new Date(), 'Europe/Lisbon', 'yyyy-MM-dd');
    let add = 0, upd = 0, del = 0;
    // 1) elimina os contactos antigos das entidades que receberam pessoas novas (o painel mostra a lista antes de gravar)
    (o.remover || []).slice(0, 50).forEach(R => {
      const v = sh.getRange(1, 1, sh.getLastRow(), 11).getDisplayValues();
      const i = v.findIndex((r, k) => k > 0 && r[0] === ctTxt_(R.grupo, 120) && n(r[1]) === n(R.entidade) && n(r[4]) === n(R.nome) && dig(r[5]) === dig(R.tel) && (!R.tipo || r[3] === R.tipo));
      if (i < 0) return;
      sh.deleteRow(i + 1); del++;
      log.appendRow([hoje, v[i][1], v[i][0], 'Eliminado · ' + v[i][3], (v[i][4] + ' ' + v[i][5]).trim(), '', 'substituído por indicação da entidade']);
    });
    // 2) acrescenta ou atualiza as linhas novas
    linhas.forEach(L => {
      const grupo = ctTxt_(L.grupo, 120), ent = ctTxt_(L.entidade, 160), tel = ctTxt_(L.tel, 30);
      if (!grupo || !ent || !tel) return;
      const v = sh.getRange(1, 1, sh.getLastRow(), 11).getDisplayValues();
      const nova = [grupo, ent, ctTxt_(L.funcao, 160), ctTxt_(L.tipo, 40) || 'Representante', ctTxt_(L.nome, 120), tel, ctTxt_(L.tel2, 30), ctTxt_(L.email, 160), '', '', ''];
      let alvo = -1;
      if (L.substitui) {
        const s = L.substitui;
        alvo = v.findIndex((r, i) => i > 0 && r[0] === grupo && n(r[1]) === n(s.ent || ent) && r[3] === (s.tipo || r[3]) && n(r[4]) === n(s.nome) && dig(r[5]) === dig(s.tel));
      }
      const antes = alvo >= 0 ? (v[alvo][4] + ' ' + v[alvo][5]).trim() : '';
      if (alvo >= 0) {
        nova[8] = v[alvo][8]; nova[9] = v[alvo][9]; nova[10] = ''; // mantém as notas e a ordem; tira "a confirmar"
        sh.getRange(alvo + 1, 1, 1, 11).setValues([nova]);
        upd++;
      } else {
        let ultimo = -1, ordem = 0;
        v.forEach((r, i) => { if (i > 0 && r[0] === grupo) { ultimo = i; ordem = Math.max(ordem, Number(r[9]) || 0); } });
        nova[9] = ordem + 1;
        if (ultimo >= 0) { sh.insertRowAfter(ultimo + 1); sh.getRange(ultimo + 2, 1, 1, 11).setValues([nova]); }
        else { sh.appendRow(nova); } // grupo novo: tem de existir também no separador "Acessos" para aparecer no painel
        add++;
      }
      log.appendRow([hoje, ent, grupo, (alvo >= 0 ? 'Atualizado' : 'Nova linha') + ' · ' + nova[3], antes, (nova[4] + ' ' + nova[5]).trim(), ctTxt_(L.fonte, 80) || 'painel']);
    });
    SpreadsheetApp.flush();
    limparCacheContactos();
    return { ok: true, adicionadas: add, atualizadas: upd, eliminadas: del };
  } finally { lock.releaseLock(); }
}

/** Executar depois de alterar a lista à mão, para o painel mostrar já a lista nova. */
function limparCacheContactos() { CacheService.getScriptCache().remove(CT_CFG.CACHE_K + '_' + ctMarca_()); }

/** Executar no editor para confirmar que a lista é lida: escreve no registo os grupos e o número de contactos. */
function verificarContactos() {
  limparCacheContactos();
  const L = ctLer_();
  Logger.log('Fonte: ' + (ctFolhaId_() ? 'folha Google' : 'Excel') + ' · ' + L.url);
  L.grupos.forEach(g => Logger.log(g.nome + ': ' + g.contactos.length + ' contactos · perfis ' + g.perfis.join(', ')));
}
