/**
 * Contactos.gs — ações "ct_lista" e "ct_adiciona" do painel (botão Contactos).
 * Lê a folha de contactos (Folha de cálculo Google) e devolve, a cada perfil, só os grupos a que tem acesso.
 * O botão "＋ Adicionar de email" grava aqui através de "ct_adiciona".
 *
 * COMO INSTALAR (uma vez)
 *  1. No projeto Apps Script do painel (conta da Proteção Civil): Ficheiros › + › Script, chamar-lhe Contactos, colar este conteúdo.
 *  2. Definições do projeto › Propriedades do script › acrescentar CONTACTOS_ID = o ID da folha
 *     (o texto entre /d/ e /edit no endereço da folha de contactos).
 *  3. Não é preciso mexer no Auth.gs: o doPost já chama contactosPost_(o) se existir, e é essa a função definida abaixo.
 *  4. Implementar > Gerir implementações > Editar > Nova versão (o painel continua a usar o mesmo endereço).
 *
 * A folha tem os separadores: Contactos (A Grupo, B Entidade, C Função, D Tipo, E Nome, F Telefone, G Tel. alt., H Email,
 * I Notas, J Ordem, K A confirmar — esta não vai para o painel), Acessos (A Grupo, B Perfis, C Ordem) e Alterações (registo).
 * O perfil da sessão é sessao.id (o perfil da conta; a sessão vem de authDeToken_), em maiúsculas: CORMPC, SMPC, CCOM, CMPC, ULPC, EQUIPAS…
 */
/** Chamada pelo doPost do Auth.gs. Devolve null para as ações que não são destes contactos. */
function contactosPost_(o) {
  if (o.acao !== 'ct_lista' && o.acao !== 'ct_adiciona') return null;
  const sessao = authDeToken_(o.t);
  if (!sessao) return authJson_({ ok: false, erro: 'sessao' });
  return authJson_(ctResponde_(o, sessao));
}

function ctResponde_(o, sessao) {
  if (!sessao) return { ok: false, erro: 'sessao' };
  try {
    return o.acao === 'ct_adiciona' ? ctAdiciona_(o, sessao) : ctLista_(sessao);
  } catch (e) {
    return { ok: false, erro: 'contactos: ' + e.message };
  }
}

function ctPerfil_(sessao) { return String((sessao && (sessao.perfil || sessao.id)) || '').toUpperCase(); }
function ctPodeGravar_(sessao) { const p = ctPerfil_(sessao); return !!(sessao && (sessao.admin || p === 'CORMPC' || p === 'SMPC')); }

function ctLista_(sessao) {
  const ss = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('CONTACTOS_ID'));
  const perfil = ctPerfil_(sessao);
  const ac = ss.getSheetByName('Acessos').getDataRange().getValues().slice(1)
    .filter(r => r[0])
    .map(r => ({ nome: String(r[0]).trim(), perfis: String(r[1]).split(',').map(x => x.trim().toUpperCase()), ordem: Number(r[2]) || 999 }))
    .filter(g => sessao.admin || g.perfis.indexOf(perfil) >= 0)
    .sort((a, b) => a.ordem - b.ordem);
  const v = ss.getSheetByName('Contactos').getDataRange().getValues().slice(1);
  const grupos = ac.map(g => {
    const c = v.filter(r => String(r[0]).trim() === g.nome && (String(r[5]).trim() || String(r[7]).trim()))
      .map((r, i) => ({ r, i }))
      .sort((a, b) => (Number(a.r[9]) || 999) - (Number(b.r[9]) || 999) || a.i - b.i)
      .map(x => ({ ent: String(x.r[1]), fun: String(x.r[2]), tipo: String(x.r[3]), nome: String(x.r[4]), tel: String(x.r[5]), tel2: String(x.r[6]), email: String(x.r[7]), notas: String(x.r[8]) }));
    return { nome: g.nome, contactos: c };
  }).filter(g => g.contactos.length);
  return { ok: true, grupos: grupos, lido: new Date().toISOString(), url: ctPodeGravar_(sessao) ? ss.getUrl() : '' };
}

/**
 * ct_adiciona — linhas: { grupo, entidade, funcao, tipo, nome, tel, tel2, email, substitui:{ent,tipo,nome,tel}|null, fonte }
 * Acrescenta ou atualiza a linha no separador Contactos e regista a alteração no separador Alterações.
 */
function ctAdiciona_(o, sessao) {
  if (!ctPodeGravar_(sessao)) return { ok: false, erro: 'sem_permissao' };
  const linhas = (o && o.linhas) || [];
  if (!linhas.length || linhas.length > 50) return { ok: false, erro: 'pedido' };
  const n = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const dig = s => String(s || '').replace(/\D/g, '');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const ss = SpreadsheetApp.openById(PropertiesService.getScriptProperties().getProperty('CONTACTOS_ID'));
    const sh = ss.getSheetByName('Contactos');
    let log = ss.getSheetByName('Alterações');
    if (!log) { log = ss.insertSheet('Alterações'); log.appendRow(['Data', 'Entidade', 'Grupo', 'Campo', 'Valor anterior', 'Valor novo', 'Fonte']); }
    const hoje = Utilities.formatDate(new Date(), 'Europe/Lisbon', 'yyyy-MM-dd');
    let add = 0, upd = 0;
    linhas.forEach(L => {
      const grupo = String(L.grupo || '').trim(), ent = String(L.entidade || '').trim(), tel = String(L.tel || '').trim();
      if (!grupo || !ent || !tel) return;
      const v = sh.getRange(1, 1, sh.getLastRow(), 11).getValues();
      const nova = [grupo, ent, L.funcao || '', L.tipo || 'Representante', L.nome || '', tel, L.tel2 || '', L.email || '', '', '', ''];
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
      log.appendRow([hoje, ent, grupo, (alvo >= 0 ? 'Atualizado' : 'Nova linha') + ' · ' + (L.tipo || ''), antes, (nova[4] + ' ' + nova[5]).trim(), L.fonte || 'painel']);
    });
    SpreadsheetApp.flush();
    return { ok: true, adicionadas: add, atualizadas: upd };
  } finally { lock.releaseLock(); }
}
