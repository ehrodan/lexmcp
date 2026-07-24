# Arquitetura e UML

Artefatos gerados a partir do código da versão 0.2:

- `mcp-juridico-arquitetura.html`: visão de componentes, fontes oficiais e limites de segurança.
- `mcp-juridico-lexml-uml.html`: sequência UML da pesquisa LexML e do caminho de falha segura.
- Os arquivos `*.json` são as fontes validadas do Archify; os HTMLs são autocontidos, alternam tema e exportam PNG/JPEG/WebP/SVG.

Regeneração:

```powershell
node C:\Users\ELISOR\.agents\skills\archify\bin\archify.mjs render architecture docs\arquitetura\mcp-juridico.architecture.json docs\arquitetura\mcp-juridico-arquitetura.html
node C:\Users\ELISOR\.agents\skills\archify\bin\archify.mjs render sequence docs\arquitetura\mcp-juridico-lexml.sequence.json docs\arquitetura\mcp-juridico-lexml-uml.html
```
