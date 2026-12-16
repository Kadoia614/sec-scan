# Apontamentos

[🏠 Início](Home) · [🇺🇸 English](Activities-EN)

Os **apontamentos** (cenários/achados) são o registro de cada teste executado:
o que foi feito, o resultado, a severidade e as **evidências**.

![Apontamentos](images/05-activities.png)

## O que mostra

- Lista dos cenários do teste, organizados pela navegação do framework
  (itens do OWASP Top 10 ou táticas/técnicas do MITRE ATT&CK).
- Para cada cenário: **nome**, **severidade** (Crítico/Alto/Médio/Baixo/Info),
  **status** (sucesso / ressalvas / sem sucesso) e a contagem de **evidências**.

## Evidências

Cada apontamento aceita vários tipos de evidência:

- **Nota** e **texto** (ex.: request/response HTTP, trechos de log).
- **Código-fonte**.
- **Imagem** (screenshots da PoC) com miniatura.
- **PDF** (visualizador embutido no relatório).

As evidências do **Red Team** e do **Blue/Purple Team** são separadas por time.

## Como usar

1. No teste, escolha um item do framework e clique para adicionar um cenário.
2. Preencha nome, descrição, severidade, status e **recomendação**.
3. Anexe evidências (texto, imagem, PDF) e reordene conforme necessário.
4. Defina **dependências** entre cenários quando um exigir outro como pré-requisito.
