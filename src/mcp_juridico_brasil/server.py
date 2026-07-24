"""Servidor MCP Jurídico Brasil.

Registra tools e resources no FastMCP e expõe o servidor via stdio (padrão)
ou HTTP streamable (Smithery/Docker).

Tools expostas (Fase 5):
- buscar_processo_por_numero  : consulta completa por número CNJ
- listar_movimentacoes        : histórico de andamentos
- resumir_andamento           : dados + instrução de resumo para o LLM
- monitorar_processo          : verifica atualização desde data (polling)
- calcular_proximo_prazo      : cálculo em dias úteis com calendário forense
- listar_processos_monitorados: lista processos com snapshot em memória
- listar_tribunais            : lista de siglas suportadas
- listar_intimacoes           : comunicações do DJe (somente leitura)
- confirmar_leitura_intimacao : marca leitura no DJe (EFEITO JURÍDICO - gate duplo)
- pesquisar_lexml             : pesquisa legislação/jurisprudência via SRU/CQL
- resolver_urn_lexml          : valida URN LEX e monta resolvedor oficial
- executar_monitoramento_em_lote: ciclo RPA concorrente, finito e somente leitura
- listar_fontes_corpus_juridico: catálogo oficial de leis principais
- sincronizar_corpus_juridico: RPA de artigos + embeddings locais em SQLite
- consultar_corpus_juridico: busca híbrida com texto, hash e fonte oficial
- estatisticas_corpus_juridico: cobertura e atualização do corpus local
- preparar_minuta_juridica: estrutura profissional ancorada no corpus
- listar_tipos_minuta_juridica: contratos, CT, termos, petições e pareceres
- construir_argumento_juridico: cadeia fato, prova, norma, subsunção, consequência e pedido
- auditar_citacoes_juridicas: valida fonte primária e vínculo com corpus/inteiro teor
- gerar_documento_visual_law: HTML acessível, imprimível e com livro de fontes
- redigir_argumento_juridico: harness de regra, prova, aplicação e contraditório
- gerar_documento_word_juridico: DOCX formal com fontes clicáveis e gates
- diagnosticar_neurodiversidade_juridica: consenso e divergência entre quatro perspectivas
- listar_normas_regulamentadoras: catálogo oficial do MTE, inclusive revogadas
- sincronizar_normas_regulamentadoras: RAG dos PDFs vigentes de todas as NRs

Resources expostos (Fase 2):
- processo://{numero_processo}/snapshot  : último snapshot do processo
"""

from __future__ import annotations

import json

import fastmcp

from mcp_juridico_brasil._core import configure_logging, settings
from mcp_juridico_brasil.automacao.tools import executar_monitoramento_em_lote
from mcp_juridico_brasil.corpus.tools import (
    auditar_citacoes_juridicas,
    construir_argumento_juridico,
    consultar_corpus_juridico,
    diagnosticar_neurodiversidade_juridica,
    estatisticas_corpus_juridico,
    gerar_documento_visual_law,
    gerar_documento_word_juridico,
    listar_fontes_corpus_juridico,
    listar_normas_regulamentadoras,
    listar_tipos_minuta_juridica,
    preparar_minuta_juridica,
    redigir_argumento_juridico,
    sincronizar_corpus_juridico,
    sincronizar_normas_regulamentadoras,
)
from mcp_juridico_brasil.datajud.tribunais import listar_tribunais as _listar_tribunais
from mcp_juridico_brasil.dje.tools import confirmar_leitura_intimacao, listar_intimacoes
from mcp_juridico_brasil.lexml.tools import pesquisar_lexml, resolver_urn_lexml
from mcp_juridico_brasil.monitoramento.store import (
    listar_processos_monitorados as _listar_monitorados,
)
from mcp_juridico_brasil.monitoramento.store import (
    obter_snapshot,
)
from mcp_juridico_brasil.monitoramento.tools import monitorar_processo
from mcp_juridico_brasil.movimentacoes.tools import listar_movimentacoes
from mcp_juridico_brasil.prazo.tools import calcular_proximo_prazo
from mcp_juridico_brasil.processo.tools import buscar_processo_por_numero
from mcp_juridico_brasil.resumo.tools import resumir_andamento

app = fastmcp.FastMCP(
    name="MCP Juridico Brasil",
    version="0.5.0",
    instructions=(
        "MCP jurídico brasileiro para pesquisa, RAG e escrita assistida. Cite sempre a fonte "
        "oficial original e separe texto legal, fatos, inferências e doutrina metodológica. "
        "LexML descobre documentos, mas vigência exige conferência na publicação oficial. "
        "Nunca trate rascunho como peça pronta para protocolo. A confirmação de leitura no "
        "DJe tem efeito jurídico real, pode iniciar prazo e permanece em dry-run salvo gate "
        "duplo explícito; não a execute por inferência. Revisão final: advogado habilitado. "
        "Ferramentas de acompanhamento de processos judiciais brasileiros via DataJud CNJ. "
        "Cobertura de 91 tribunais. Dados com possível defasagem de T+1 a T+7 dias. "
        "Fase 2: cálculo de prazos em dias úteis (art. 219/220/224 CPC) com calendário "
        "forense nacional e estadual. "
        "Fase 4: acesso ao Domicílio Judicial Eletrônico (DJe) via API Comunica. "
        "Fase 5: pesquisa no LexML Brasil via SRU/CQL e automação de monitoramento em lote. "
        "Fase 6: corpus jurídico local em SQLite, embeddings determinísticos, sincronização "
        "de artigos oficiais e preparação de minutas com fontes recuperadas. "
        "Fase 7: escrita jurídica estruturada, auditoria obrigatória de fonte original e "
        "documentos Visual Law acessíveis com livro de fontes. "
        "Fase 8: camada neurodiversa explicável com quatro neurônios lineares, consenso, "
        "divergência e seleção antirredundância; não é uma rede neural treinada. "
        "LexML serve para descoberta e URN persistente; vigência deve ser confirmada na "
        "publicação oficial competente. "
        "AVISO CRÍTICO DJe: confirmar_leitura_intimacao tem EFEITO JURÍDICO REAL e inicia "
        "prazo processual. Opera em dry-run por padrão - requer gate duplo explícito. "
        "AVISO GERAL: Estas ferramentas são destinadas a advogados e profissionais do direito. "
        "Não constituem consultoria jurídica. A análise final é responsabilidade do "
        "advogado habilitado (OAB Recomendação 001/2024 | Resolução CNJ 455/2022)."
    ),
)

# ---------------------------------------------------------------------------
# Tools registradas
# ---------------------------------------------------------------------------

app.tool()(buscar_processo_por_numero)
app.tool()(listar_movimentacoes)
app.tool()(resumir_andamento)
app.tool()(monitorar_processo)
app.tool()(calcular_proximo_prazo)
app.tool()(listar_intimacoes)
app.tool(
    annotations={
        "title": "Confirmar leitura de intimação no DJe",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": True,
    }
)(confirmar_leitura_intimacao)
app.tool()(pesquisar_lexml)
app.tool()(resolver_urn_lexml)
app.tool()(executar_monitoramento_em_lote)
app.tool()(listar_fontes_corpus_juridico)
app.tool()(sincronizar_corpus_juridico)
app.tool()(consultar_corpus_juridico)
app.tool()(estatisticas_corpus_juridico)
app.tool()(preparar_minuta_juridica)
app.tool()(listar_tipos_minuta_juridica)
app.tool()(construir_argumento_juridico)
app.tool()(auditar_citacoes_juridicas)
app.tool()(gerar_documento_visual_law)
app.tool()(redigir_argumento_juridico)
app.tool()(gerar_documento_word_juridico)
app.tool()(diagnosticar_neurodiversidade_juridica)
app.tool()(listar_normas_regulamentadoras)
app.tool()(sincronizar_normas_regulamentadoras)


@app.tool()
async def listar_tribunais() -> dict[str, object]:
    """Lista todos os tribunais suportados pelo MCP (91 ao total).

    Retorna siglas que podem ser usadas no parâmetro 'tribunal' das demais tools.
    """
    tribunais = _listar_tribunais()
    return {
        "total": len(tribunais),
        "tribunais": tribunais,
        "nota": (
            "Siglas baseadas no cadastro DataJud CNJ (Portaria 160/2020). "
            "Use exatamente estas siglas no parâmetro 'tribunal' das demais tools."
        ),
    }


@app.tool()
async def listar_processos_monitorados() -> dict[str, object]:
    """Lista processos com snapshot em memória na sessão atual.

    Retorna os números de processos que tiveram snapshot salvo nesta sessão.
    Use o resource processo://{numero}/snapshot para ler os dados completos.

    Returns:
        Dicionário com lista de números e total.
    """
    numeros = _listar_monitorados()
    return {
        "total": len(numeros),
        "processos": numeros,
        "nota": (
            "Snapshots em memória da sessão MCP atual. "
            "O estado é perdido ao reiniciar o servidor. "
            "Configure JURIDICO_SNAPSHOT_DIR para persistência em arquivo."
        ),
    }


# ---------------------------------------------------------------------------
# Resources MCP (Fase 2)
# ---------------------------------------------------------------------------


@app.resource("processo://{numero_processo}/snapshot")
async def resource_snapshot_processo(numero_processo: str) -> str:
    """Snapshot mais recente de um processo monitorado.

    Retorna os dados capturados na última chamada a monitorar_processo
    ou buscar_processo_por_numero para este número de processo.

    Args:
        numero_processo: Número CNJ do processo (normalizado, sem formatação).

    Returns:
        JSON com dados do snapshot ou mensagem de ausência.
    """
    snapshot = obter_snapshot(numero_processo)
    if snapshot is None:
        return json.dumps(
            {
                "encontrado": False,
                "numero_processo": numero_processo,
                "mensagem": (
                    "Nenhum snapshot disponível para este processo. "
                    "Chame buscar_processo_por_numero ou monitorar_processo primeiro."
                ),
            },
            ensure_ascii=False,
        )
    return json.dumps(
        {"encontrado": True, **snapshot},
        ensure_ascii=False,
        default=str,
        indent=2,
    )


def main() -> None:
    configure_logging(settings.juridico_log_level)
    app.run()


if __name__ == "__main__":
    main()
