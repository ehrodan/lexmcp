"""Catálogo curado de textos consolidados em fontes oficiais brasileiras."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FonteLei:
    """Fonte oficial permitida para o RPA do corpus."""

    codigo: str
    titulo: str
    identificador: str
    url: str
    tipo_fonte: str = "legislacao"
    jurisdicao: str = "BR"
    vigencia_inicio: str | None = None
    vigencia_fim: str | None = None
    status_vigencia: str = "vigente"
    pagina_catalogo_url: str | None = None


FONTES_PRINCIPAIS: tuple[FonteLei, ...] = (
    FonteLei(
        "constituicao",
        "Constituição da República Federativa do Brasil",
        "Constituição Federal de 1988",
        "https://www.planalto.gov.br/ccivil_03/constituicao/constituicaocompilado.htm",
    ),
    FonteLei(
        "codigo_civil",
        "Código Civil",
        "Lei nº 10.406/2002",
        "https://www.planalto.gov.br/ccivil_03/leis/2002/l10406compilada.htm",
    ),
    FonteLei(
        "cpc",
        "Código de Processo Civil",
        "Lei nº 13.105/2015",
        "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13105.htm",
    ),
    FonteLei(
        "codigo_penal",
        "Código Penal",
        "Decreto-Lei nº 2.848/1940",
        "https://www.planalto.gov.br/ccivil_03/decreto-lei/del2848compilado.htm",
    ),
    FonteLei(
        "cpp",
        "Código de Processo Penal",
        "Decreto-Lei nº 3.689/1941",
        "https://www.planalto.gov.br/ccivil_03/decreto-lei/del3689compilado.htm",
    ),
    FonteLei(
        "ctn",
        "Código Tributário Nacional",
        "Lei nº 5.172/1966",
        "https://www.planalto.gov.br/ccivil_03/leis/l5172compilado.htm",
    ),
    FonteLei(
        "clt",
        "Consolidação das Leis do Trabalho",
        "Decreto-Lei nº 5.452/1943",
        "https://www.planalto.gov.br/ccivil_03/decreto-lei/del5452compilado.htm",
    ),
    FonteLei(
        "cdc",
        "Código de Defesa do Consumidor",
        "Lei nº 8.078/1990",
        "https://www.planalto.gov.br/ccivil_03/leis/l8078compilado.htm",
    ),
    FonteLei(
        "lgpd",
        "Lei Geral de Proteção de Dados Pessoais",
        "Lei nº 13.709/2018",
        "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm",
    ),
    FonteLei(
        "licitacoes",
        "Lei de Licitações e Contratos Administrativos",
        "Lei nº 14.133/2021",
        "https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14133.htm",
    ),
    FonteLei(
        "marco_civil",
        "Marco Civil da Internet",
        "Lei nº 12.965/2014",
        "https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2014/lei/l12965.htm",
    ),
    FonteLei(
        "lai",
        "Lei de Acesso à Informação",
        "Lei nº 12.527/2011",
        "https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2011/lei/l12527.htm",
    ),
    FonteLei(
        "eca",
        "Estatuto da Criança e do Adolescente",
        "Lei nº 8.069/1990",
        "https://www.planalto.gov.br/ccivil_03/leis/l8069.htm",
    ),
)

FONTES_POR_CODIGO = {fonte.codigo: fonte for fonte in FONTES_PRINCIPAIS}
HOSTS_OFICIAIS = frozenset(
    {"planalto.gov.br", "www.planalto.gov.br", "gov.br", "www.gov.br"}
)

__all__ = ["FONTES_POR_CODIGO", "FONTES_PRINCIPAIS", "HOSTS_OFICIAIS", "FonteLei"]
