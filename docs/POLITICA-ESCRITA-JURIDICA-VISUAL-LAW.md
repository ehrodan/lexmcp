# Política de escrita jurídica, fontes e Visual Law

Esta política transforma o prompt operacional fornecido pelo usuário em garantias verificáveis do
MCP. O arquivo bruto permanece apenas como material de auditoria; instruções de produto/modelo que
não pertencem ao projeto não são executadas.

## Regra de escrita

A unidade mínima de argumentação é:

`FATO → PROVA → NORMA → SUBSUNÇÃO → CONSEQUÊNCIA → PEDIDO`

- **Fato:** afirmação material delimitada, sem completar lacunas por suposição.
- **Prova:** documento, evento, data, autoria e referência que permitam conferência.
- **Norma:** dispositivo, diploma e ano, com hyperlink para fonte primária oficial.
- **Subsunção:** ligação explícita entre elementos da norma e a prova, incluindo exceções.
- **Consequência:** efeito juridicamente possível, condicionado à vigência e incidência.
- **Pedido:** providência principal, subsidiária ou probatória coerente com a cadeia.

O tom pode ser incisivo na tese, mas deve ser conservador na prova. Citação ornamental, precedente
inventado e conclusão sem lastro são bloqueios, não detalhes de estilo.

## Hierarquia das fontes

| Uso | Fonte aceita | Condição |
|---|---|---|
| Legislação federal | Planalto ou publicação oficial | HTTPS, dispositivo e diploma identificados |
| Jurisprudência | Portal oficial do tribunal | Tribunal, identificador, data e inteiro teor oficial |
| Atos do CNJ | `atos.cnj.jus.br` | Ato identificado e link direto |
| Descoberta | LexML | Deve conduzir à publicação ou inteiro teor oficial |
| Agregador, blog ou ementa copiada | Não aceito como autoridade | Pode ser pista, nunca prova final |

O corpus guarda URL, data da consulta, SHA-256 do arquivo recebido e SHA-256 do conteúdo indexado.
Isso prova qual versão local foi usada; não prova, isoladamente, vigência, incidência, recepção
constitucional ou ausência de decisão superveniente.

## Revisão adversarial obrigatória

Antes de considerar um documento utilizável, revisar:

- melhor tese contrária e prova que a sustenta;
- fatos sem documento, data, autoria ou cadeia de custódia;
- prescrição, decadência, competência, legitimidade e interesse;
- vigência, incidência e possíveis exceções;
- coerência entre pedidos principal, subsidiário e probatório;
- inteiro teor, atualidade e distinção de cada precedente.

## Visual Law

Visual Law é tratado como instrumento de clareza, não como decoração. A saída HTML usa hierarquia,
sequência argumentativa, estado das evidências, livro de fontes, contraste, navegação por teclado,
layout responsivo e CSS de impressão. O conceito oficial adotado é o da Resolução CNJ nº 347/2020,
que descreve Visual Law como subárea do Legal Design voltada a tornar o Direito mais claro e
compreensível por meio de elementos visuais.

Referências oficiais:

- [Resolução CNJ nº 347/2020](https://atos.cnj.jus.br/atos/detalhar/3518)
- [Código de Processo Civil — Lei nº 13.105/2015](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2015/lei/l13105.htm)
- [Pesquisa oficial de jurisprudência do STJ](https://www.stj.jus.br/sites/portalp/paginas/Sob-medida/Advogado/Jurisprudencia/Pesquisa-de-Jurisprudencia.aspx)

## Proveniência editorial

O roteador `forge-livros` indicou duas referências adequadas ao estágio de design, mas elas não
estavam instaladas neste ambiente:

`LIVRO INDISPONÍVEL: livro-gestalt`

`LIVRO INDISPONÍVEL: livro-o-design-como-storytelling`

Nenhum framework nominal desses livros foi aplicado ou atribuído. Foram usados apenas conceitos
independentes e verificáveis: hierarquia visual, proximidade entre fato e prova, sequência narrativa,
contraste de estado e ligação direta entre alegação e fonte. A revisão final removeu excesso de
ornamento, preservou a identidade azul/verde do projeto e manteve a saída imprimível e auditável.

## Limite operacional

Nenhuma saída é marcada como pronta para protocolo ou assinatura. A ferramenta prepara, recupera,
estrutura, audita e comunica pendências; a decisão jurídica final é humana e individualizada.
