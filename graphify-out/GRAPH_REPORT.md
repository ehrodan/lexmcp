# Graph Report - C:\Users\ELISOR\Documents\Codex\2026-07-20\pro\work\mcp-juridico-brasil-upstream  (2026-07-20)

## Corpus Check
- 82 files · ~51,493 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1120 nodes · 2077 edges · 68 communities (60 shown, 8 thin omitted)
- Extraction: 73% EXTRACTED · 27% INFERRED · 0% AMBIGUOUS · INFERRED: 570 edges (avg confidence: 0.7)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Webhook Comercial Seguro
- Providers Processuais Comerciais
- Cliente DataJud Testado
- Integração LexML SRU
- Servidor CLI e Snapshots
- Cliente OAuth DJe
- Testes de Prazos
- Cliente HTTP Resiliente
- Testes Cliente DJe
- Provider Escavador
- Seleção de Providers
- Metadados MCP Registry
- Provider TrackJud
- Validação Providers Comerciais
- Fallback Comercial Testado
- Schemas de Intimações
- Calendário Forense
- Persistência de Snapshots
- Smoke Test MCP
- Confirmação Segura DJe
- Provider Judit
- Confirmação Leitura DJe
- Credenciais OAuth DJe
- Testes Tools Processuais
- Erros Jurídicos
- Validação Número CNJ
- Abstração DataJud
- Arquitetura de Fluxos
- Fundamentos Jurídicos Técnicos
- Plano Estratégico E2E
- RPA Monitoramento em Lote
- Release LexML 0.2
- Diagramas Arquitetura UML
- Base Providers Comerciais
- Busca Processual MCP
- Identidade Visual Banner
- Fallback de Providers
- Token OAuth DJe
- Resultados de Prazos
- Tool de Prazos
- Resumo Processual
- Listagem Intimações Testada
- Qualidade e CI
- Segurança de API Keys
- Gate de Confirmação DJe
- Monitoramento Processual
- Inicialização Segura DJe
- Fixtures Processuais
- Mercado de Dados Jurídicos
- Movimentações Comerciais Testadas
- Publicação MCP e PyPI
- Tools DJe
- Tool de Movimentações
- Configuração Runtime
- Identidade Visual Logo
- Guardrails Jurídicos e LGPD
- Registro de Providers
- Automação Dependabot
- Governança de Contribuição
- Metadados de Release
- Limites OAB para IA
- Pacote Comercial
- Pacote DJe
- Pacote MCP Jurídico
- Stack FastMCP Python
- Pacote PyPI
- Segurança e Vulnerabilidades

## God Nodes (most connected - your core abstractions)
1. `JuridicoAPIError` - 92 edges
2. `JuridicoSigiloError` - 47 edges
3. `JuridicoValidationError` - 46 edges
4. `JuditProvider` - 40 edges
5. `EscavadorProvider` - 40 edges
6. `TrackJudProvider` - 40 edges
7. `JuridicoNotFoundError` - 34 edges
8. `DJeOAuthClient` - 32 edges
9. `FallbackProvider` - 29 edges
10. `DataJudProvider` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Fail-Closed HTML Challenge Detection` --semantically_similar_to--> `Senate Security Challenge Guard`  [INFERRED] [semantically similar]
  docs/arquitetura/mcp-juridico-lexml-uml.html → CHANGELOG.md
- `Public DataJud CNJ API` --semantically_similar_to--> `DataJud CNJ`  [INFERRED] [semantically similar]
  docs/PESQUISA.md → README.md
- `Phase 2 Monitoring and Deadlines` --semantically_similar_to--> `Process Monitoring`  [INFERRED] [semantically similar]
  docs/PLANO-E2E.md → README.md
- `Atomic JSON Snapshots` --semantically_similar_to--> `Persistent Process Snapshots`  [INFERRED] [semantically similar]
  docs/arquitetura/mcp-juridico-arquitetura.html → README.md
- `Pre-Commit Quality Gate` --semantically_similar_to--> `Ruff Lint and Format Gate`  [INFERRED] [semantically similar]
  .pre-commit-config.yaml → .github/workflows/ci.yml

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **CI Quality Pipeline** — _github_workflows_ci_lint_and_format_gate, _github_workflows_ci_static_type_gate, _github_workflows_ci_python_test_matrix, _github_workflows_ci_release_metadata_gate [EXTRACTED 1.00]
- **Provider Strategy Implementations** — docs_plano_e2e_processo_provider, docs_plano_e2e_datajud_provider, docs_plano_e2e_comercial_provider, docs_plano_e2e_dje_provider [EXTRACTED 1.00]
- **Safe LexML Retrieval Flow** — docs_arquitetura_mcp_juridico_lexml_uml_lexml_tool, docs_arquitetura_mcp_juridico_lexml_uml_cql_guard, docs_arquitetura_mcp_juridico_lexml_uml_ttl_cache, docs_arquitetura_mcp_juridico_lexml_uml_lexml_sru, docs_arquitetura_mcp_juridico_lexml_uml_xml_parser, docs_arquitetura_mcp_juridico_lexml_uml_fail_closed_html_detection [EXTRACTED 1.00]
- **Tecnologias e Cobertura Declaradas** — assets_banner_mcp_juridico_brasil, assets_banner_mcp, assets_banner_python_3_10, assets_banner_datajud, assets_banner_91_tribunais [INFERRED 0.85]
- **Identidade Visual de Justiça e IA** — assets_banner_mcp_juridico_brasil_banner, assets_banner_balanca_da_justica, assets_banner_nos_de_ia [INFERRED 0.85]
- **Identidade Jurídica Tecnológica** — assets_logo_identidade_juridica_com_ia, assets_logo_balanca_da_justica, assets_logo_conectividade_de_ia, assets_logo_paleta_azul_verde_judicial [EXTRACTED 1.00]

## Communities (68 total, 8 thin omitted)

### Community 0 - "Webhook Comercial Seguro"
Cohesion: 0.07
Nodes (45): MovimentacaoWebhook, processar_webhook(), Any, BaseModel, Exception, Handler de webhook push de providers comerciais.  ESCOPO DE DEPLOY:     Esta, Assinatura HMAC do webhook nao confere com o payload recebido., Valida assinatura HMAC-SHA256 do payload recebido.      A maioria dos provider (+37 more)

### Community 1 - "Providers Processuais Comerciais"
Cohesion: 0.08
Nodes (29): _iso_ou_none(), Any, Consulta processo na API Judit pelo numero CNJ.          O numero e enviado co, Lista movimentacoes de um processo via Judit., Converte resposta Judit para o schema Processo interno.          INTEGRACAO: O, Converte item de movimentacao Judit para schema interno., Busca processo por numero CNJ na API Escavador., Lista movimentacoes via Escavador. (+21 more)

### Community 2 - "Cliente DataJud Testado"
Cohesion: 0.07
Nodes (46): DataJudClient, Acesso à API pública DataJud com verificação de sigilo integrada., Any, Testes de integracao do DataJudClient com mock HTTP via respx.  Cobre os cenar, Payload DataJud simulando processo com nivelSigilo > 0., Payload DataJud sem resultados (processo nao encontrado)., Processo publico deve retornar com todos os campos populados., Data de ajuizamento deve ser convertida corretamente para datetime. (+38 more)

### Community 3 - "Integração LexML SRU"
Cohesion: 0.08
Nodes (36): Element, construir_consulta_cql(), _escape_cql(), _first_text(), _is_retryable(), LexMLClient, _local_name(), _parse_response() (+28 more)

### Community 4 - "Servidor CLI e Snapshots"
Cohesion: 0.06
Nodes (37): main(), CLI do MCP Juridico Brasil., Inicia o servidor MCP em modo stdio., Exibe a versao instalada., Lista os tribunais suportados., serve(), tribunais(), version() (+29 more)

### Community 5 - "Cliente OAuth DJe"
Cohesion: 0.09
Nodes (24): AsyncClient, JuridicoAPIError, Falha na comunicação com API externa (DataJud, provider comercial, DJe)., DJeOAuthClient, Any, Cliente HTTP autenticado para a API Comunica do Domicílio Judicial Eletrônico., Lanca JuridicoAPIError se as credenciais minimas nao estiverem configuradas., Cria AsyncClient com transporte opcional para testes. (+16 more)

### Community 6 - "Testes de Prazos"
Cohesion: 0.09
Nodes (38): calcular_prazo(), Calcula o prazo processual em dias úteis a partir da data de intimação.      R, date, Testes deterministicos do calendario forense brasileiro.  Datas fixas para gar, Se o dia seguinte a intimacao for sabado, termo inicial eh a proxima segunda., Se o dia seguinte a intimacao for domingo, termo inicial eh segunda., Prazo que comeca antes do recesso deve ser suspenso de 20/dez a 20/jan., Prazo com intimacao na vespera do recesso tem termo inicial em 21/jan. (+30 more)

### Community 7 - "Cliente HTTP Resiliente"
Cohesion: 0.07
Nodes (26): BoundLogger, HTTPClient, _is_retryable(), Any, BaseException, Cliente HTTP async com retry, rate limiting e cache curto., Cliente JSON async para serviços externos do MCP Jurídico Brasil., GET com cache TTL e retry automático. (+18 more)

### Community 8 - "Testes Cliente DJe"
Cohesion: 0.10
Nodes (19): Response, _make_response(), _make_token_valido(), Testes do módulo DJe - Domicílio Judicial Eletrônico (Fase 4).  Todos os teste, Resposta JSON como lista direta é aceita., Resposta JSON com chave 'content' é desembrulhada., 401 invalida o cache do token e lança JuridicoAPIError., Timeout de rede lança JuridicoAPIError. (+11 more)

### Community 9 - "Provider Escavador"
Cohesion: 0.09
Nodes (19): EscavadorProvider, Provider baseado na API escavador.com/business/api.      INTEGRACAO PENDENTE D, Testes de buscar_processo para o EscavadorProvider., Happy path com wrapper em 'items'., HTTP 401 deve lancar JuridicoAPIError., Timeout deve lancar JuridicoAPIError., HTTP 404 deve lancar JuridicoNotFoundError., nivel_sigilo > 0 deve lancar JuridicoSigiloError. (+11 more)

### Community 10 - "Seleção de Providers"
Cohesion: 0.13
Nodes (18): Retorna o provider ativo com base na configuracao de ambiente.      Leitura de, selecionar_provider(), DataJudProvider, Provider concreto baseado na API publica DataJud (CNJ).      Cobertura: 91 tri, MonkeyPatch, JURIDICO_PROVIDER=judit com chave deve retornar FallbackProvider., JURIDICO_PROVIDER=escavador com chave deve retornar FallbackProvider., JURIDICO_PROVIDER=trackjud com chave deve retornar FallbackProvider. (+10 more)

### Community 11 - "Metadados MCP Registry"
Cohesion: 0.07
Nodes (27): advocacia, automacao, brasil, brazil, cnj, datajud, intimacao, judicial (+19 more)

### Community 12 - "Provider TrackJud"
Cohesion: 0.10
Nodes (18): Provider baseado na API trackjud.com.br.      INTEGRACAO PENDENTE DE VALIDACAO, TrackJudProvider, Testes de buscar_processo para o TrackJudProvider., Happy path: TrackJud usa POST com corpo JSON., HTTP 401 deve lancar JuridicoAPIError., Timeout deve lancar JuridicoAPIError., HTTP 404 deve lancar JuridicoNotFoundError., nivel_sigilo > 0 deve lancar JuridicoSigiloError. (+10 more)

### Community 13 - "Validação Providers Comerciais"
Cohesion: 0.11
Nodes (19): JuridicoValidationError, Dados de entrada inválidos (número CNJ malformado, tribunal desconhecido, etc.)., _payload_processo(), Testes dos providers comerciais (Judit, Escavador, TrackJud) com mocks HTTP., Testes de verificar_atualizacao para o JuditProvider., Retorna True quando data_ultima_atualizacao e posterior a desde_iso., Retorna False quando data_ultima_atualizacao e anterior a desde_iso., Regressao HIGH-3: desde_iso malformado deve lancar JuridicoValidationError (+11 more)

### Community 14 - "Fallback Comercial Testado"
Cohesion: 0.12
Nodes (18): _mock_provider(), _movimentacao_fake(), _processo_fake(), Exception, Testes do seletor de provider por configuracao de ambiente e do FallbackProvider, Testes do mecanismo de fallback automatico., Quando primario responde, secundario nao e chamado., Quando primario lanca JuridicoAPIError, secundario responde. (+10 more)

### Community 15 - "Schemas de Intimações"
Cohesion: 0.10
Nodes (19): Enum, Any, Lista comunicações processuais do Domicílio Judicial Eletrônico.          Oper, Converte item raw da API Comunica para schema Intimacao.          INTEGRACAO:, Intimacao, ListaIntimacoes, BaseModel, Schemas Pydantic para o módulo DJe - Domicílio Judicial Eletrônico.  Modela as (+11 more)

### Community 16 - "Calendário Forense"
Cohesion: 0.14
Nodes (17): _CalendarioCache, _eh_dia_util_forense(), _em_recesso(), _nome_feriado(), date, Calendário forense brasileiro para cálculo de prazos processuais.  Implementa, Cache de feriados por UF e ano, thread-safe via Lock.      Uso interno: asynci, Calcula a Sexta-feira Santa (2 dias antes da Páscoa). (+9 more)

### Community 17 - "Persistência de Snapshots"
Cohesion: 0.12
Nodes (25): Any, Path, Testes do store de snapshots de monitoramento.  Cobre: salvar, obter, listar,, Obter snapshot deve tentar carregar do disco se nao estiver em memoria., total_snapshots deve refletir quantidade em memoria., Mesmo chamada interna hostil deve permanecer no diretorio configurado., Reimporta o modulo store para limpar o estado global _snapshots., Snapshot salvo deve ser recuperado corretamente. (+17 more)

### Community 18 - "Smoke Test MCP"
Cohesion: 0.10
Nodes (25): _processo_com_atualizacao(), _processo_sem_atualizacao(), Testes de smoke para cli.py, server.py e cobertura de provider.py.  Garante qu, CLI deve ter os comandos serve, version e tribunais., buscar_processo sem tribunal deve delegar para buscar_por_numero_multiplos_tribu, buscar_processo com tribunal deve delegar para buscar_por_numero., verificar_atualizacao deve retornar True quando data_ultima > desde., verificar_atualizacao deve retornar False quando data_ultima <= desde. (+17 more)

### Community 19 - "Confirmação Segura DJe"
Cohesion: 0.11
Nodes (14): DJeProvider, Provedor de intimações do Domicílio Judicial Eletrônico.      Responsável por:, Any, Status 'aguardando' (fora do enum) gera warning visivel, nao silencioso., confirmar=False (padrão) -> dry-run, API nunca é chamada., confirmar=True mas DJE_PERMITIR_CONFIRMACAO_LEITURA ausente -> dry-run., DJE_PERMITIR_CONFIRMACAO_LEITURA=false -> dry-run mesmo com confirmar=True., confirmar=True + DJE_PERMITIR_CONFIRMACAO_LEITURA=true -> executa real. (+6 more)

### Community 20 - "Provider Judit"
Cohesion: 0.12
Nodes (14): JuditProvider, Provider baseado na API judit.io.      INTEGRACAO PENDENTE DE VALIDACAO COM CR, Testes de buscar_processo para o JuditProvider., Happy path: retorna Processo com dados corretos., HTTP 401 deve lancar JuridicoAPIError com status_code 401., Timeout deve lancar JuridicoAPIError., HTTP 404 deve lancar JuridicoNotFoundError., Payload com nivel_sigilo > 0 deve lancar JuridicoSigiloError. (+6 more)

### Community 21 - "Confirmação Leitura DJe"
Cohesion: 0.13
Nodes (15): Resultado da operação de confirmação de leitura de intimação.      Esta operaç, ResultadoConfirmacaoLeitura, confirmar_leitura_intimacao(), Confirma a leitura de uma intimação no Domicílio Judicial Eletrônico.      ╔══, Chamada sem confirmar=True retorna dry-run na tool., Com confirmar=True e env habilitado, tool reflete executado=True., Tool sempre inclui aviso de efeito jurídico, independente do modo., Regressao: numero_processo e id_intimacao devem ser validados antes de ir ao pat (+7 more)

### Community 22 - "Credenciais OAuth DJe"
Cohesion: 0.13
Nodes (10): _CredenciaisDJe, AsyncBaseTransport, Carrega credenciais das variaveis de ambiente.          Variaveis esperadas:, Retorna True se as credenciais minimas estao presentes., Credenciais OAuth2 do DJe carregadas exclusivamente de variaveis de ambiente., Regressao: _CredenciaisDJe deve ser imutavel (frozen=True)., Atribuicao em _CredenciaisDJe deve lancar FrozenInstanceError., Qualquer atribuicao deve falhar - frozen dataclass. (+2 more)

### Community 23 - "Testes Tools Processuais"
Cohesion: 0.11
Nodes (18): _movimentacoes_mock(), Testes das tools MCP com mock do DataJudProvider.  Garante que as tools: - Va, Tool deve retornar lista de movimentacoes com metadata de contexto., Limite acima de 50 deve ser truncado para 50; abaixo de 1, para 1., Numero CNJ invalido deve lancar JuridicoValidationError., listar_tribunais deve retornar pelo menos 91 entradas (cobertura DataJud)., TJSP deve estar na lista de tribunais., Tribunais superiores devem estar presentes. (+10 more)

### Community 24 - "Erros Jurídicos"
Cohesion: 0.17
Nodes (10): JuridicoError, JuridicoNotFoundError, JuridicoSigiloError, Any, Exception, Hierarquia de erros do mcp-juridico-brasil., Processo ou recurso não encontrado na fonte de dados., Processo em segredo de justiça - acesso bloqueado por política de privacidade. (+2 more)

### Community 25 - "Validação Número CNJ"
Cohesion: 0.17
Nodes (14): extrair_tribunal_cnj(), normalizar_numero_cnj(), Validadores para numero CNJ e dados processuais., Valida se o numero esta no formato CNJ (com ou sem formatacao)., Retorna o numero sem formatacao (20 digitos) para uso na API DataJud., Extrai a sigla do tribunal a partir do numero CNJ.      O segmento J.TT do num, validar_numero_cnj(), Testes unitarios para validadores de numero CNJ. (+6 more)

### Community 26 - "Abstração DataJud"
Cohesion: 0.14
Nodes (8): ABC, Provider DataJud CNJ - implementacao concreta da interface ProcessoProvider., ProcessoProvider, Interface abstrata ProcessoProvider e implementacao DataJudProvider.  O design, Interface que toda fonte de dados processual deve implementar., Retorna os dados completos de um processo., Retorna as movimentacoes mais recentes., Retorna True se o processo teve atualizacao apos a data informada.          Im

### Community 27 - "Arquitetura de Fluxos"
Cohesion: 0.15
Nodes (14): API Comunica, DataJud CNJ, FastMCP Server, Forensic Calendar, Legal Policies, LexML Adapter, LexML Brasil, MCP Client (+6 more)

### Community 28 - "Fundamentos Jurídicos Técnicos"
Cohesion: 0.17
Nodes (13): DataJud CNJ Primary Data Source, Modular Domain Architecture, Client Schemas Tools Module Convention, Public DataJud CNJ API, DataJud as Primary MVP Source, LGPD for Procedural Data, No Scraping Policy, Secret Justice Restrictions (+5 more)

### Community 29 - "Plano Estratégico E2E"
Cohesion: 0.17
Nodes (13): CNJ Resolution 647/2025, ComercialProvider, DataJudProvider, DJeProvider, Open Core with Optional Paid Layer, Phase 1 DataJud MVP, Phase 3 Commercial Webhooks, Phase 4 DJe Intimations (+5 more)

### Community 30 - "RPA Monitoramento em Lote"
Cohesion: 0.22
Nodes (10): Automacao juridica segura, observavel e sem efeitos processuais de escrita., executar_monitoramento_em_lote(), _normalizar_alvo(), Any, Ciclo RPA de monitoramento em lote.  O MCP executa um ciclo finito para continua, Executa um ciclo RPA finito e tolerante a falhas para ate 50 processos.      Cad, Testes do ciclo RPA finito de monitoramento., test_lote_deduplica_e_isola_falha_de_fonte() (+2 more)

### Community 31 - "Release LexML 0.2"
Cohesion: 0.23
Nodes (12): Atomic Search and Monitoring Snapshots, Finite Batch Process Monitoring, LexML SRU/CQL Integration, Release History, Senate Security Challenge Guard, Domicilio Judicial Eletronico, LexML Brasil, MCP Juridico Brasil (+4 more)

### Community 32 - "Diagramas Arquitetura UML"
Cohesion: 0.17
Nodes (12): MCP Juridico Brasil Architecture v0.2, MCP Juridico Brasil Trusted Domain, Agent, CQL Guard, Fail-Closed HTML Challenge Detection, FastMCP Dispatcher, LexML SRU Endpoint, LexML Tool (+4 more)

### Community 33 - "Base Providers Comerciais"
Cohesion: 0.17
Nodes (8): _exigir_api_key(), datetime, Providers comerciais mock-ready para o MCP Juridico Brasil.  Cada provider imp, # TODO: substituir por client compartilhado por instancia (httpx.AsyncClient, # TODO: quando Movimentacao.data_hora aceitar Optional[datetime], retornar None., # TODO: quando Movimentacao.data_hora aceitar Optional[datetime], retornar None., Retorna JURIDICO_PROVIDER_API_KEY ou lanca erro informativo.      SEGURANCA: C, # TODO: quando Movimentacao.data_hora aceitar Optional[datetime], retornar None.

### Community 34 - "Busca Processual MCP"
Cohesion: 0.18
Nodes (10): Tool: buscar_processo_por_numero., buscar_processo_por_numero(), Tool MCP: buscar_processo_por_numero.  DISCLAIMER OBRIGATÓRIO (OAB Rec. 001/20, Busca os dados de um processo judicial pelo número CNJ.      Consulta a API pú, JuridicoNotFoundError do provider deve ser propagada pela tool., JuridicoSigiloError do provider deve ser propagada pela tool., Numero CNJ invalido deve lancar JuridicoValidationError sem chamar o provider., test_buscar_processo_numero_invalido_lanca_validation_error() (+2 more)

### Community 35 - "Identidade Visual Banner"
Cohesion: 0.24
Nodes (11): 91 Tribunais, Balança da Justiça, Conexão entre IAs e o Sistema Judiciário Brasileiro, DataJud, MCP, MCP Jurídico Brasil, Banner do MCP Jurídico Brasil, Nós de IA (+3 more)

### Community 36 - "Fallback de Providers"
Cohesion: 0.20
Nodes (6): FallbackProvider, Envolve um provider primario e degrada para o secundario em caso de falha., Busca com fallback automatico., Lista movimentacoes com fallback automatico., Verifica atualizacao com fallback automatico., JuridicoSigiloError em verificar_atualizacao nao tem fallback.

### Community 37 - "Token OAuth DJe"
Cohesion: 0.24
Nodes (5): Cliente OAuth2 para o Domicílio Judicial Eletrônico (DJe) - API Comunica PDPJ/CN, Token de acesso OAuth2 com controle de expiração., Retorna True se o token ainda e valido (com margem de seguranca)., _TokenOAuth2, TestTokenOAuth2

### Community 38 - "Resultados de Prazos"
Cohesion: 0.20
Nodes (10): Resultado estruturado do cálculo de prazo processual., ResultadoCalculo, _datas_no_periodo(), Prazo com UF=SP deve pulsar 09/jul (Revolucao Constitucionalista)., Datas puladas (feriados/recesso) do resultado., Prazo com 20/nov/2024 no periodo deve pular o feriado - regressao BUG CRITICAL., Prazo com Sexta Santa (18/abr) e Tiradentes (21/abr) deve pula-los.      Pasco, test_prazo_com_feriado_estadual_sp() (+2 more)

### Community 39 - "Tool de Prazos"
Cohesion: 0.22
Nodes (8): Tool: calcular_proximo_prazo (stub Fase 2)., calcular_proximo_prazo(), Tool MCP: calcular_proximo_prazo.  Fase 2: cálculo de prazos processuais em di, Calcula o próximo prazo processual em dias úteis com calendário forense., Tool deve retornar estimativa de prazo com campos da Fase 2 e aviso proeminente., Processo sem movimentacoes deve retornar prazo_estimado None com motivo., test_calcular_prazo_retorna_estimativa_e_aviso(), test_calcular_prazo_sem_movimentacoes()

### Community 40 - "Resumo Processual"
Cohesion: 0.22
Nodes (8): Tool: resumir_andamento., Tool MCP: resumir_andamento.  Gera um resumo em linguagem natural do andamento, Retorna dados estruturados de um processo para geração de resumo pelo LLM., resumir_andamento(), Tool deve retornar dados_processo, instrucao_resumo e aviso legal., resumir_andamento deve retornar instrucao para o modelo, nao chamar LLM., test_resumir_andamento_nao_chama_llm_externo(), test_resumir_andamento_retorna_dados_e_instrucao()

### Community 41 - "Listagem Intimações Testada"
Cohesion: 0.29
Nodes (4): Cria DJeProvider com cliente mockado retornando raw_list., Conteúdo de intimação sigilosa NUNCA deve aparecer no retorno., Parâmetro numero_processo deve ser repassado ao client.listar_comunicacoes., TestDJeProviderListarIntimacoes

### Community 42 - "Qualidade e CI"
Cohesion: 0.25
Nodes (9): Pull Request Quality Gate, Continuous Integration, Ruff Lint and Format Gate, Python 3.10-3.13 Test Matrix, Release Metadata Gate, Mypy Static Type Gate, Pre-Commit Quality Gate, Conventional Commits (+1 more)

### Community 43 - "Segurança de API Keys"
Cohesion: 0.28
Nodes (6): MonkeyPatch, Testes de comportamento quando JURIDICO_PROVIDER_API_KEY nao e configurada., Instanciar JuditProvider sem chave deve lancar JuridicoAPIError., Instanciar EscavadorProvider sem chave deve lancar JuridicoAPIError., Instanciar TrackJudProvider sem chave deve lancar JuridicoAPIError., TestChaveAusente

### Community 44 - "Gate de Confirmação DJe"
Cohesion: 0.32
Nodes (6): _iso_ou_none(), _modo_real_habilitado(), datetime, Provider DJe - camada de domínio entre o cliente HTTP e as tools MCP.  Convert, Confirma leitura de uma intimação no DJe.          GATE DE SEGURANÇA - TRÊS CA, Retorna True apenas se DJE_PERMITIR_CONFIRMACAO_LEITURA=true no ambiente.

### Community 45 - "Monitoramento Processual"
Cohesion: 0.29
Nodes (6): Tool: monitorar_processo., monitorar_processo(), Tool MCP: monitorar_processo.  Fase 2: verifica se houve atualizacao desde uma, Verifica se um processo teve atualização após a data informada.      Implement, Quando houve atualizacao, houve_atualizacao deve ser True., test_monitorar_processo_detecta_atualizacao()

### Community 46 - "Inicialização Segura DJe"
Cohesion: 0.25
Nodes (5): Regressao: _provider em tools.py nao deve ser instanciado no import do modulo., Apos import, _provider deve ser None ate a primeira chamada real., _get_provider() deve criar DJeProvider apenas quando chamado., Duas chamadas a _get_provider() devem retornar o mesmo objeto., TestSegurancaProviderLazyInit

### Community 47 - "Fixtures Processuais"
Cohesion: 0.25
Nodes (8): _processo_mock(), Quando nao houve atualizacao, houve_atualizacao deve ser False., Embargos de Declaracao deve usar 5 dias uteis (art. 1.023 CPC)., Cria instancia de Processo para uso nos mocks., Tool deve retornar dados do processo e campo 'aviso' obrigatorio., test_buscar_processo_retorna_dados_e_aviso(), test_calcular_prazo_tipo_ato_personalizado(), test_monitorar_processo_sem_atualizacao()

### Community 48 - "Mercado de Dados Jurídicos"
Cohesion: 0.29
Nodes (7): Codilo, Commercial Provider Strategy, Digesto, Escavador, Judit.io, Jusbrasil Solucoes, TrackJud

### Community 49 - "Movimentações Comerciais Testadas"
Cohesion: 0.29
Nodes (5): _payload_movimentacoes(), Any, Happy path: retorna lista de Movimentacao., Happy path: retorna movimentacoes via POST., Payload de lista de movimentacoes.

### Community 50 - "Publicação MCP e PyPI"
Cohesion: 0.33
Nodes (6): GitHub OIDC Registry Authentication, Official MCP Registry Publication, PyPI Availability Gate, Package Build and Twine Validation, PyPI Publication, PyPI Trusted Publishing

### Community 51 - "Tools DJe"
Cohesion: 0.40
Nodes (5): _get_provider(), listar_intimacoes(), Tools MCP do módulo DJe - Domicílio Judicial Eletrônico (Fase 4).  DISCLAIMER, Retorna (ou cria) o provider singleton do DJe., Lista comunicações processuais do Domicílio Judicial Eletrônico (DJe).      Op

### Community 52 - "Tool de Movimentações"
Cohesion: 0.40
Nodes (4): Tool: listar_movimentacoes., listar_movimentacoes(), Tool MCP: listar_movimentacoes., Lista as movimentações mais recentes de um processo judicial.      Retorna o h

### Community 53 - "Configuração Runtime"
Cohesion: 0.40
Nodes (4): BaseSettings, Configuração de runtime do mcp-juridico-brasil., Configurações carregadas de variáveis de ambiente ou arquivo .env., Settings

### Community 54 - "Identidade Visual Logo"
Cohesion: 0.67
Nodes (4): Balança da Justiça, Conectividade de IA, Identidade Jurídica com IA, Paleta Azul e Verde Judicial

### Community 55 - "Guardrails Jurídicos e LGPD"
Cohesion: 0.50
Nodes (4): API Comunica DJe, Human Confirmation for Legal Effects, Privacy and LGPD Boundaries, Safe Composable Agent-Ready Legal Tools

### Community 56 - "Registro de Providers"
Cohesion: 0.50
Nodes (3): _instanciar_comercial(), Seletor de provider por configuracao de ambiente.  Variaveis relevantes: - JU, Tenta instanciar o provider comercial.      Retorna None se a chave estiver au

### Community 57 - "Automação Dependabot"
Cohesion: 0.67
Nodes (3): Dependency Update Policy, Dependabot Auto-Merge Policy, Major Update Human Review

### Community 58 - "Governança de Contribuição"
Cohesion: 0.67
Nodes (3): Bug Report Workflow, Feature Request Workflow, First Interaction Guidance

## Knowledge Gaps
- **56 isolated node(s):** `mcp-juridico-brasil`, `$schema`, `name`, `title`, `description` (+51 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `JuridicoAPIError` connect `Cliente OAuth DJe` to `Providers Processuais Comerciais`, `Cliente DataJud Testado`, `Integração LexML SRU`, `Cliente HTTP Resiliente`, `Testes Cliente DJe`, `Provider Escavador`, `Seleção de Providers`, `Provider TrackJud`, `Validação Providers Comerciais`, `Fallback Comercial Testado`, `Schemas de Intimações`, `Confirmação Segura DJe`, `Provider Judit`, `Confirmação Leitura DJe`, `Credenciais OAuth DJe`, `Erros Jurídicos`, `Base Providers Comerciais`, `Fallback de Providers`, `Token OAuth DJe`, `Listagem Intimações Testada`, `Segurança de API Keys`, `Inicialização Segura DJe`?**
  _High betweenness centrality (0.263) - this node is a cross-community bridge._
- **Why does `JuridicoValidationError` connect `Validação Providers Comerciais` to `Busca Processual MCP`, `Integração LexML SRU`, `Tool de Prazos`, `Resumo Processual`, `Provider Escavador`, `Seleção de Providers`, `Segurança de API Keys`, `Provider TrackJud`, `Monitoramento Processual`, `Smoke Test MCP`, `Tools DJe`, `Tool de Movimentações`, `Confirmação Leitura DJe`, `Provider Judit`, `Testes Tools Processuais`, `Erros Jurídicos`, `Abstração DataJud`, `RPA Monitoramento em Lote`?**
  _High betweenness centrality (0.239) - this node is a cross-community bridge._
- **Why does `JuridicoSigiloError` connect `Erros Jurídicos` to `Webhook Comercial Seguro`, `Providers Processuais Comerciais`, `Cliente DataJud Testado`, `Busca Processual MCP`, `Fallback de Providers`, `Provider Escavador`, `Seleção de Providers`, `Segurança de API Keys`, `Provider TrackJud`, `Validação Providers Comerciais`, `Fallback Comercial Testado`, `Provider Judit`?**
  _High betweenness centrality (0.103) - this node is a cross-community bridge._
- **Are the 87 inferred relationships involving `JuridicoAPIError` (e.g. with `EscavadorProvider` and `.buscar_processo()`) actually correct?**
  _`JuridicoAPIError` has 87 INFERRED edges - model-reasoned connections that need verification._
- **Are the 42 inferred relationships involving `JuridicoSigiloError` (e.g. with `EscavadorProvider` and `._parse_processo()`) actually correct?**
  _`JuridicoSigiloError` has 42 INFERRED edges - model-reasoned connections that need verification._
- **Are the 41 inferred relationships involving `JuridicoValidationError` (e.g. with `executar_monitoramento_em_lote()` and `_normalizar_alvo()`) actually correct?**
  _`JuridicoValidationError` has 41 INFERRED edges - model-reasoned connections that need verification._
- **Are the 32 inferred relationships involving `JuditProvider` (e.g. with `JuridicoAPIError` and `JuridicoNotFoundError`) actually correct?**
  _`JuditProvider` has 32 INFERRED edges - model-reasoned connections that need verification._