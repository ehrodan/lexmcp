# Changelog

Todas as mudanças notáveis neste projeto serão documentadas aqui.

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
versionamento seguindo [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.4.0] - 2026-07-20

### Adicionado

- Motor de escrita `FATO → PROVA → NORMA → SUBSUNÇÃO → CONSEQUÊNCIA → PEDIDO`.
- Auditoria de citações que exige fonte primária e vínculo com artigo local quando disponível.
- Bloqueio explícito de agregadores, LexML isolado e jurisprudência sem inteiro teor oficial.
- Gerador Visual Law autocontido, acessível, responsivo e imprimível, com sidecar JSON.
- Revisão adversarial obrigatória e livro de fontes com data, URL e SHA-256.

### Alterado

- Minutas passaram a exigir hyperlinks oficiais, cadeia argumentativa e red team jurídico.
- Diagramas HTML foram alinhados à escala visual e perderam marcadores editoriais artificiais.

## [0.3.0] - 2026-07-20

### Adicionado

- Corpus jurídico local em SQLite com artigos, URL oficial, data de consulta e SHA-256.
- Embedding determinístico `juridico-hash-embedding-v1`, sem API externa, e busca híbrida.
- Catálogo curado de Constituição, códigos, CLT, CDC, LGPD, licitações, LAI, ECA e Marco Civil.
- RPA finito e idempotente com allowlist HTTPS, limites, isolamento de falhas e troca transacional.
- Preparação de contratos, CT, termos, petições, contestações, notificações e pareceres ancorados no corpus.

### Segurança

- Texto riscado/revogado no HTML é excluído da indexação.
- Desafios de segurança e respostas não HTML falham fechados, preservando a última versão local.
- Toda minuta permanece não assinável e exige revisão de profissional habilitado.

## [0.2.0] - 2026-07-20

### Adicionado

- Integração LexML Brasil via SRU 1.1/CQL com parsing XML Dublin Core,
  paginação, filtros seguros e resolvedor de URN LEX.
- Detecção explícita da página de verificação de segurança do Senado; HTML
  nunca é tratado como XML ou como resultado vazio.
- `executar_monitoramento_em_lote`: ciclo RPA finito, concorrente, deduplicado,
  tolerante a falhas e estritamente somente leitura.
- Snapshots agora são gravados por busca/monitoramento, com nome de arquivo
  sanitizado e substituição atômica para evitar corrupção.

## [0.1.0] - 2026-06-22

### Adicionado

#### Fase 1 - Consulta processual via DataJud CNJ

- `buscar_processo_por_numero` - consulta completa de um processo pelo número CNJ unificado
  (NNNNNNN-DD.AAAA.J.TT.OOOO), retornando dados cadastrais, classe, assunto, órgão julgador,
  valor da causa e situação atual. Cobertura de 91 tribunais (STF, STJ, TJs, TRFs, TRTs e
  especializados).
- `listar_movimentacoes` - lista as movimentações processuais com data, código CNJ de movimento
  e complementos. Suporta cursor de navegação por offset e filtro por período.
- `resumir_andamento` - retorna dados do processo mais instrução de resumo estruturado para o
  modelo de linguagem: partes, fase atual, últimas movimentações e próximos passos relevantes.
- `monitorar_processo` - verifica atualizações desde uma data de referência (polling com snapshot
  em memória), retornando flag de atualização e diff de movimentações novas.
- `listar_tribunais` - retorna a lista completa dos 91 tribunais cobertos pela API DataJud com
  suas siglas (Portaria CNJ 160/2020). Use as siglas retornadas no parâmetro `tribunal` das
  demais tools.

#### Fase 2 - Cálculo de prazo e resources de monitoramento

- `calcular_proximo_prazo` - calcula o próximo prazo processual a partir de uma data-base,
  considerando dias úteis, feriados nacionais, estaduais e recessos forenses configuráveis por
  tribunal (art. 219, 220 e 224 do CPC). Usa `workalendar` para calendário brasileiro. Retorna
  data de vencimento, dias úteis percorridos e lista de dias não computados com justificativa.
- `listar_processos_monitorados` - lista os números de processos que possuem snapshot salvo na
  sessão MCP atual. Use o resource `processo://{numero}/snapshot` para ler os dados completos.
- Resource `processo://{numero_processo}/snapshot` - retorna o último snapshot capturado por
  `buscar_processo_por_numero` ou `monitorar_processo` para o processo informado. O estado é
  mantido em memória da sessão; configure `JURIDICO_SNAPSHOT_DIR` para persistência em arquivo.

[Unreleased]: https://github.com/DeHor-Labs/mcp-juridico-brasil/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/DeHor-Labs/mcp-juridico-brasil/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/DeHor-Labs/mcp-juridico-brasil/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/DeHor-Labs/mcp-juridico-brasil/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/DeHor-Labs/mcp-juridico-brasil/releases/tag/v0.1.0
