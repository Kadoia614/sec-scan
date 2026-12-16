# Blue / Purple Team

[🏠 Início](Home) · [🇺🇸 English](Blue-Purple-Team-EN)

Em testes com **Blue Team** habilitado (Red/Blue ou Purple Team), o SecMatrix
registra o lado defensivo do exercício: **detecções** e **respostas** para cada
cenário executado pelo Red Team.

O **dashboard do teste** consolida tudo em uma visão **Ferramentas vs SIEM**:
taxa de detecção por canal, comparativo de status, **MTTD/MTTC**, verdadeiros/
falsos positivos e a **eficácia por ferramenta de detecção**.

![Dashboard Purple Team — Detecção consolidada (Ferramentas vs SIEM)](images/16-purple-dashboard.png)

A lista de **detecções** detalha, por cenário, o status da ferramenta e do SIEM:

![Blue Team — detecções](images/09-detections.png)

## O que mostra

- **Cartões de status**: Bloqueado, Bloqueado parcialmente, Não detectado,
  Detectado, Detectado parcialmente, Não aplicável, Não integrado.
- Barra de cobertura (quantos cenários já têm apontamento do Blue Team).
- Navegação lateral pelas **táticas do ATT&CK**, com a contagem por tática.
- Lista de cenários com **severidade**, status da **ferramenta** e do **SIEM**,
  e a contagem de evidências de detecção.

## Detecção e resposta

Para cada cenário o Blue Team registra:

- **Detecção** — método (SIEM, EDR, IDS/IPS, WAF…), fonte, nível de confiança,
  ferramentas envolvidas e horários (detecção/contenção).
- **Resposta** — ações de **contenção → erradicação → recuperação** e o status
  (respondendo, contido, erradicado, recuperado, encerrado).
- **Evidências de detecção** (ex.: alerta do SIEM) e **posições táticas**
  configuráveis por teste (SOC, NOC, Data Center…).

## Como usar

1. No cadastro do tipo de teste, habilite **Blue Team**; adicione membros do time.
2. Abra **Detecções** no teste e registre, por cenário, a detecção e a resposta.
3. Use os cartões de status para avaliar a cobertura defensiva do exercício.
