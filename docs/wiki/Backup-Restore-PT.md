# Backup e Restauração

[🏠 Início](Home) · [🇺🇸 English](Backup-Restore-EN)

O SecMatrix tem um **motor de backup/restauração** que exporta e restaura **todo
o sistema** em um único arquivo `.tar.gz`. Toda informação persistente é coberta:
usuários, configurações, temas, templates PPTX, empresas, testes (com todo o
conteúdo) e os catálogos de referência.

![Backup e Restauração](images/15-backup.png)

> 🔒 **Acesso restrito:** a área de Backup é exclusiva de **super-admins** e
> **somente em sessão de navegador interativa** — nunca pela API ou pelo MCP
> (tokens de PAT são rejeitados).

## Gerar backup

Em **Admin → Backup**, selecione o que incluir e clique em **Gerar backup**. A
geração roda **em segundo plano** e o arquivo aparece na lista **Backups
gerados** para download. Seções disponíveis:

| Seção | Conteúdo |
|-------|----------|
| **Usuários** | Usuários, com hash de senha, segredo MFA e tokens (PAT). |
| **Configurações** | Config. gerais, política de senha, ChatGPT, tipos de teste, ferramentas de detecção. |
| **Temas de Relatório** | Temas de PDF (cores, capa, cabeçalho/rodapé, logos/favicon). |
| **Templates PPTX** | Templates PPTX e seus mapeamentos de layout/placeholder. |
| **Empresas** | Empresas, membros e políticas de senha por empresa. |
| **Frameworks de referência** | Catálogos MITRE ATT&CK e OWASP. |
| **Testes** | Testes e todo o conteúdo: apontamentos, evidências, detecções/respostas, retests, relatórios, escopo, cronograma e requisitos. |
| **Segredos de infraestrutura (.env)** ⚠️ | `.env` do servidor (SMTP, OIDC, URLs). A chave privada JWE **não** é incluída; `SECRET_KEY`, `EMAIL_HOST_PASSWORD` e `OIDC_CLIENT_SECRET` são ofuscados. **Bundle sensível.** |

## Importar / Restaurar

Envie um arquivo de backup e clique em **Analisar**. A análise é **assíncrona**,
com progresso por etapa (envio com % e ETA → extração → análise). Em seguida é
exibida uma **prévia** dos conflitos **antes** de aplicar qualquer alteração:

- Contagem por seção e por modelo (quantos itens novos × atualizados).
- **Bloqueios** quando houver inconsistências — por exemplo, importar um pacote
  de **exportação por teste** sem nenhum framework no backup nem no destino
  (faça a ingestão antes; ver [Instalação](Instalacao-PT)).

Ao confirmar, a **restauração** também roda em segundo plano (extração →
importação → finalização).

## Como os conflitos são resolvidos

- **Mesmo item → atualiza** no destino (não duplica).
- **Dados de referência** (MITRE `mitre_id`, OWASP, `slug` de Framework/Tipo de
  teste) são casados pela **chave natural estável** entre instalações, nunca pelo
  id interno — assim os vínculos sobrevivem a bancos diferentes.
- O **branding** (logo/favicon) e o **tema padrão** único são preservados.

## Exportação por teste

Além do backup completo, cada teste tem uma ação **Exportar** (super-admin) que
gera um pacote apenas daquele pentest, para mover um teste entre instalações. Na
importação, os frameworks são reconciliados pela chave natural — por isso é
necessário ter os frameworks ingeridos no destino.

## Boas práticas

1. Gere backups **regularmente** e guarde-os fora do servidor.
2. Trate o bundle como **sensível** se incluir a seção `.env`.
3. **Sempre** revise a prévia da análise antes de restaurar em produção.
