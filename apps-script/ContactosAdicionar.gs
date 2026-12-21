/**
 * ContactosAdicionar.gs — ação "ct_adiciona" do painel (botão Contactos › ＋ Adicionar de email).
 * Acrescenta ou atualiza linhas no separador "Contactos" da folha de contactos e regista cada alteração no separador "Alterações".
 *
 * ANTES DE USAR
 *  1. A folha tem de ser uma Folha de cálculo Google (não um .xlsx guardado no Drive): abrir o .xlsx no Drive e usar
 *     "Ficheiro › Guardar como Folha de cálculo Google". Guardar o ID em Propriedades do script: CONTACTOS_ID.
 *     (O Contactos.gs que já existe tem de ler essa mesma folha.)
 *  2. No doPost (Auth.gs/Contactos.gs), junto de 'ct_lista', acrescentar — com o nome que o vosso código usa para validar a sessão:
 *       if (o.acao === 'ct_adiciona') { const s = /* sessão validada pelo token o.t */ validaSessao_(o.t); return json_(ctAdiciona_(o, s)); }
 *  3. Só administrador, CORMPC e SMPC podem gravar (verificado aqui, mesmo que o painel esconda o botão).
 *
 * Cada linha recebida: { grupo, entidade, funcao, tipo, nome, tel, tel2, email, substitui:{ent,tipo,nome,tel}|null, fonte }
 * Colunas da folha: A Grupo, B Entidade, C Função, D Tipo, E Nome, F Telefone, G Tel. alt., H Email, I Notas, J Ordem, K A confirmar.
 */
function ctAdiciona_(o, sessao) {
  const perfil = String((sessao && sessao.id) || '').toUpperCase();
  if (!sessao || !(sessao.admin || perfil === 'CORMPC' || perfil === 'SMPC')) return { ok: false, erro: 'sem_permissao' };
  const linhas = (o && o.linhas) || [];
  if (!linhas.length || linhas.length > 50) return { ok: false, erro: 'pedido' };
  const n = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const dig = s => String(s || '').replace(/\D/g, '');
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const id = PropertiesService.getScriptProperties().getProperty('CONTACTOS_ID');
    const ss = SpreadsheetApp.openById(id);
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
