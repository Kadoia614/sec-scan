# Relatórios

[🏠 Início](Home) · [🇺🇸 English](Reports-EN)

O SecMatrix transforma o teste em um **relatório pronto para o cliente**, em
**PDF** (WeasyPrint) ou **PPTX** (python-pptx), a partir de **temas** totalmente
personalizáveis.

![Relatórios](images/08-reports.png)

## O que mostra

- Os relatórios gerados do teste, com **versão**, **classificação** (TLP),
  **formato** (PDF/PPTX) e status (pendente/gerando/concluído).
- Histórico de versões e vínculo opcional a um **reteste**.
- Download do arquivo gerado.

## Temas de relatório

![Temas de relatório](images/13-report-themes.png)

Os **temas** controlam a identidade visual do PDF: arte de capa, cores, logos,
cabeçalho/rodapé e a metodologia padrão por framework. Um tema é marcado como
**padrão** e pode ser atribuído por empresa.

## Como usar

1. No teste, abra **Relatórios** e gere um novo (formato, classificação, versão).
2. Escolha o **tema** (ou o padrão da empresa). Para PPTX, selecione o template.
3. Baixe o arquivo. Para revalidações, gere um relatório vinculado ao **reteste**.

## Relatórios de exemplo

Relatórios completos gerados a partir dos dados fictícios de demonstração. Cada
idioma é gerado a partir de um teste no próprio idioma, portanto os relatórios
são totalmente localizados (conteúdo e rótulos):

- **OWASP Web** — apontamentos, sem reteste:
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-pt.pdf) ·
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-en.pdf)
- **OWASP Web** — com reteste (status + evidências por apontamento):
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-with-retest-pt.pdf) ·
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/owasp-web-report-with-retest-en.pdf)
- **MITRE ATT&CK** — cadeia de ataque completa, evidências, identificações e
  não identificações, tempos e resposta a incidente:
  [🇧🇷 Português](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/mitre-attack-report-pt.pdf) ·
  [🇺🇸 English](https://github.com/helviojunior/secmatrix/blob/main/docs/reports/mitre-attack-report-en.pdf)

> Gerados com dados **fictícios** por `./tests/seed-demo.sh`; nenhum dado real
> de cliente é utilizado.
