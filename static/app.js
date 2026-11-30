const el = id => document.getElementById(id);
const moeda = centavos => (centavos / 100).toLocaleString('pt-BR', {style:'currency', currency:'BRL'});
let pendente = null;
function mensagem(texto, erro=false) {
    el('mensagem').textContent = texto;
    el('mensagem').className = erro ? 'erro' : '';
}
async function api(url, opcoes={}) {
    const resposta = await fetch(url, {...opcoes, headers: {'Content-Type':'application/json','X-Chave':el('chave').value}});
    const dados = await resposta.json();
    if (!resposta.ok) throw new Error(typeof dados.detail === 'string' ? dados.detail : 'Dados inválidos.');
    return dados;
}
async function consultar(historico=false) {
    const cliente = el('cliente').value;
    let url = `/api/clientes/${cliente}/saldo`;
    if (historico) {
        if (!el('data').value) throw new Error('Selecione uma data.');
        url += '?ate=' + encodeURIComponent(new Date(el('data').value).toISOString());
    }
    const dados = await api(url);
    if (el('cliente').value !== cliente) return;
    el('saldo').textContent = moeda(dados.saldo_centavos);
    el('referencia').textContent = 'Posição em ' + new Date(dados.ate).toLocaleString('pt-BR');
    el('contas').replaceChildren();
    for (const conta of dados.contas) {
        const linha = document.createElement('p');
        const nome = document.createElement('span'); nome.textContent = 'Conta ' + conta.id;
        const valor = document.createElement('strong'); valor.textContent = moeda(conta.saldo_centavos);
        linha.append(nome, valor); el('contas').append(linha);
    }
    el('extrato').replaceChildren();
    for (const m of dados.extrato) {
        const linha = el('extrato').insertRow();
        linha.insertCell().textContent = new Date(m.registrado_em).toLocaleString('pt-BR');
        linha.insertCell().textContent = m.conta_id;
        linha.insertCell().textContent = m.tipo === 'credito' ? 'Crédito' : 'Débito';
        const valor = linha.insertCell(); valor.textContent = (m.tipo === 'debito' ? '− ' : '+ ') + moeda(m.centavos); valor.className = m.tipo;
    }
    if (!dados.extrato.length) { const celula = el('extrato').insertRow().insertCell(); celula.colSpan=4; celula.textContent='Nenhuma movimentação.'; }
}
async function mostrar(historico=false) {
    try { await consultar(historico); mensagem('Consulta realizada.'); } catch (erro) { mensagem(erro.message,true); }
}
el('consultar').onclick = () => mostrar();
el('atual').onclick = () => mostrar();
el('historico').onclick = () => mostrar(true);
el('cliente').onchange = () => {
    el('conta').replaceChildren(...(el('cliente').value === '1' ? [101,102] : [201]).map(id => new Option('Conta '+id,id)));
    el('saldo').textContent='—'; el('referencia').textContent='Consulte o cliente selecionado.';
    el('contas').replaceChildren(); el('extrato').replaceChildren();
};
el('movimento').onsubmit = async evento => {
    evento.preventDefault();
    const dados = {conta:Number(el('conta').value),tipo:el('tipo').value,valor:el('valor').value.trim().replace(',','.')};
    const assinatura = JSON.stringify(dados);
    if (pendente && pendente.assinatura !== assinatura) {
        mensagem('Existe uma tentativa anterior sem confirmação. Retorne aos mesmos campos antes de iniciar outra.',true); return;
    }
    if (!pendente) pendente = {assinatura, chave:crypto.randomUUID()};
    el('registrar').disabled = true;
    try {
        const resultado = await api('/api/movimentacoes',{method:'POST',body:JSON.stringify({...dados,chave:pendente.chave})});
        pendente = null; el('valor').value = '';
        mensagem(resultado.repetida ? 'Operação já registrada, sem duplicar o saldo.' : 'Movimentação registrada.');
        try { await consultar(); } catch { mensagem('Movimentação confirmada. Consulte o saldo novamente.',true); }
    } catch (erro) {
        // Erros de negócio são definitivos; falhas de rede/servidor mantêm a chave.
        if (['Saldo insuficiente.','Conta não encontrada.','Limite de saldo da demonstração atingido.','Dados inválidos.'].includes(erro.message) || erro.message.startsWith('Informe um valor')) pendente=null;
        mensagem(erro.message,true);
    } finally { el('registrar').disabled = false; }
};
