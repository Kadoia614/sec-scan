# Dashboard

[🏠 Início](Home) · [🇺🇸 English](Dashboard-EN)

Ponto de entrada do SecMatrix: autenticação e a tela inicial com o menu de
navegação para todas as áreas da plataforma.

## Login

O acesso usa um fluxo de **três etapas**: e-mail → **MFA (TOTP)** → senha. Cada
usuário possui um segundo fator obrigatório (código do app autenticador),
reforçando a segurança da plataforma.

![Login](images/01-login.png)

## Tela inicial

![Home](images/02-dashboard.png)

Pelo menu lateral chega-se a cada área:

- **Testes** — os testes de invasão cadastrados (ver [Testes de Invasão](Pentests-PT)).
- **Usuários** — contas e permissões.
- **Admin** — empresas, tipos de teste, temas de relatório, configurações e backup.
- **API Docs** / **MCP Docs** — documentação das integrações.

## Como usar

1. Acesse `https://localhost:10443` e faça login (e-mail, código MFA, senha).
2. Use o menu lateral para navegar. O conteúdo principal ocupa toda a largura
   da tela.
3. Alterne entre tema claro e escuro pelo ícone no topo.
