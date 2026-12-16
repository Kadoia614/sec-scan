// Catálogo: Blue/Purple Team — Detecções (DetectionList/DetectionForm) e
// Retestes (RetestList/RetestDetail/RetestActivityPage).
// EN é o fallback: toda chave existe em EN. Chaves planas, namespace por ponto.
const detection = {
  en: {
    // ── Detection status (per-tool / per-SIEM) ──
    "detection.status.blocked": "Blocked",
    "detection.status.partialBlock": "Partially blocked",
    "detection.status.notDetected": "Not detected",
    "detection.status.detected": "Detected",
    "detection.status.partialDetect": "Partially detected",
    "detection.status.notApplicable": "Not applicable",
    "detection.status.notIntegrated": "Not integrated",

    // ── Risk labels ──
    "detection.risk.critical": "Critical",
    "detection.risk.high": "High",
    "detection.risk.medium": "Medium",
    "detection.risk.low": "Low",
    "detection.risk.info": "Info",

    // ── Evidence types ──
    "detection.evType.image": "Image",
    "detection.evType.sourceCode": "Source code",
    "detection.evType.textFile": "Text file",
    "detection.evType.note": "Note",
    "detection.evType.bodyText": "Body text",
    "detection.evType.other": "Other",

    // ── DetectionList ──
    "detection.pentestNotFound": "Test not found.",
    "detection.listTitle": "Blue Team — Detections",
    "detection.scenariosTotal": "{n} scenarios in total",
    "detection.withLogging": "{n} with detection",
    "detection.noScenarios": "No scenarios found in this test.",
    "detection.tool": "Tool",
    "detection.noLogging": "No detection",
    "detection.refuted": "Refuted",
    "detection.evidenceOne": "{n} evidence",
    "detection.evidenceMany": "{n} evidences",
    "detection.deleteLoggingTitle": "Delete detection?",
    "detection.deleteLoggingPrefix":
      "Are you sure you want to delete the detection for ",
    "detection.deleteLoggingSuffix":
      "? All detection evidence will also be removed.",

    // ── DetectionForm — generic ──
    "detection.noEvidence": "No evidence added.",
    "detection.clickToView": "Click to view",
    "detection.clickToEdit": "Click to edit",
    "detection.clickToDownload": "Click to download",
    "detection.clickToRename": "{name} (click to rename)",
    "detection.uploadingFiles": "Uploading files...",
    "detection.dragPaste": "Drag, paste (Ctrl+V) or",
    "detection.clickToSelect": "click to select",
    "detection.loadContentError": "Failed to load the content.",
    "detection.saveContentError": "Failed to save the content.",
    "detection.scenarioNotFound": "Scenario not found.",

    // ── DetectionForm — tabs ──
    "detection.tabTestEvidence": "Test evidence ({n})",
    "detection.tabStatusTool": "Status by Tool",
    "detection.tabStatusSiem": "Status by SIEM",
    "detection.tabDetectionEvidence": "Detection evidence ({n})",
    "detection.tabResponse": "Incident response",
    "detection.tabRefuted": "Refuted identification ({n})",

    // ── DetectionForm — activity card / refutation ──
    "detection.hide": "Hide",
    "detection.description": "Description",
    "detection.refutedTitle": "Detection refuted",
    "detection.refutedByPrefix": "Refuted by ",
    "detection.onDate": "on",

    // ── DetectionForm — status tabs ──
    "detection.toolsUsed": "Tool(s) used",
    "detection.otherToolPlaceholder": "Other tool not listed...",
    "detection.detectionDatetime": "Detection date/time",
    "detection.containmentDatetime": "Containment date/time",
    "detection.observations": "Observations",
    "detection.observationsToolPlaceholder":
      "Describe the detection details, alerts received, actions taken...",
    "detection.observationsSiemPlaceholder":
      "Describe the details of the SIEM detection...",
    "detection.register": "Register",

    // ── DetectionForm — detection evidence tab ──
    "detection.orWriteDirectly": "or write directly:",
    "detection.newNote": "New note",
    "detection.newBodyText": "New body text",
    "detection.editNote": "Edit note",
    "detection.editBodyText": "Edit body text",
    "detection.saveStatusFirstEvidence":
      "Save the status first to be able to add detection evidence.",

    // ── DetectionForm — incident response ──
    "detection.responseHowTitle": "How incident response works",
    "detection.responseHowIntro":
      "The response record documents the Blue Team's actions when handling a detected incident. The full cycle is:",
    "detection.responseStep1": "executes an activity (attack scenario)",
    "detection.responseStep2": "detects the activity (detection record)",
    "detection.responseStep3":
      "responds to the incident: contains, eradicates and recovers",
    "detection.mttrDef": "(Mean time to respond) = average of",
    "detection.mttrFormula": "Completion date − Detection date",
    "detection.efficiency": "Efficiency",
    "detection.efficiencyDef":
      "= % of completed activities that had detection + completed response",
    "detection.saveStatusFirstResponse":
      "Save the detection status first to be able to record the response.",
    "detection.responseStatus": "Response status",
    "detection.respStatus.noIncident": "Did not generate an incident",
    "detection.respStatus.responding": "Responding",
    "detection.respStatus.contained": "Contained",
    "detection.respStatus.eradicated": "Eradicated",
    "detection.respStatus.recovered": "Recovered",
    "detection.respStatus.closed": "Closed",
    "detection.responseStart": "Response start",
    "detection.responseCompletion": "Response completion",
    "detection.containmentActions": "Containment actions",
    "detection.containmentPlaceholder":
      "E.g.: we isolated the host from the network, blocked the source IP...",
    "detection.eradicationActions": "Eradication actions",
    "detection.eradicationPlaceholder":
      "E.g.: we removed the malware, reset compromised credentials...",
    "detection.recoveryActions": "Recovery actions",
    "detection.recoveryPlaceholder":
      "E.g.: we restored the service from backup, validated integrity...",
    "detection.responseObsPlaceholder":
      "Additional observations about the incident response...",
    "detection.saveResponse": "Save response",
    "detection.registerResponse": "Register response",

    // ── DetectionForm — refuted snapshot ──
    "detection.refutationN": "Refutation #{n}",
    "detection.detectedBy": "Detected by",
    "detection.detectionDate": "Detection date",
    "detection.statusTools": "Tools status",
    "detection.statusSiem": "SIEM status",
    "detection.tools": "Tools",
    "detection.detectionByTool": "Detection by tool",
    "detection.detectionBySiem": "Detection by SIEM",
    "detection.detectionData": "Detection data",
    "detection.detectionEvidencesN": "Detection evidence ({n})",
    "detection.respondedBy": "Responded by",
    "detection.conclusion": "Completion",
    "detection.containment": "Containment",
    "detection.eradication": "Eradication",
    "detection.recovery": "Recovery",

    // ── DetectionForm — modals ──
    "detection.removeEvidenceTitle": "Remove evidence?",
    "detection.removeEvidencePrefix": "Are you sure you want to remove ",
    "detection.notePlaceholder": "E.g.: Observation",
    "detection.bodyTextPlaceholder": "E.g.: Context",
    "detection.contentMarkdown": "Content (Markdown)",
    "detection.preview": "Preview",
    "detection.contentPlaceholder": "Write the content here...",

    // ── Retest status ──
    "retest.status.pending": "Pending",
    "retest.status.mitigated": "Mitigated",
    "retest.status.notReproducible": "Not reproducible",
    "retest.status.notFixed": "Not fixed",
    "retest.statusLong.notReproducible": "Could not be reproduced",

    // ── Retest risk labels ──
    "retest.risk.critical": "Critical",
    "retest.risk.high": "High",
    "retest.risk.medium": "Medium",
    "retest.risk.low": "Low",
    "retest.risk.info": "Informational",

    // ── Retest evidence types ──
    "retest.evType.image": "Image",
    "retest.evType.sourceCode": "Source code",
    "retest.evType.textFile": "Text file",
    "retest.evType.note": "Note",
    "retest.evType.bodyText": "Body text",
    "retest.evType.other": "Other",

    // ── RetestList ──
    "retest.deleteTitle": "Delete retest?",
    "retest.deletePrefix": "Are you sure you want to delete ",
    "retest.deleting": "Deleting...",
    "retest.nameRequired": "Name is required.",
    "retest.createError": "Failed to create retest.",
    "retest.newRetest": "New Retest",
    "retest.namePlaceholder": "E.g.: Retest - Sprint 2",
    "retest.startDate": "Start date",
    "retest.endDate": "End date",
    "retest.creating": "Creating...",
    "retest.createRetest": "Create Retest",
    "retest.pentestNotFound": "Test not found.",
    "retest.title": "Retests",
    "retest.empty": "No retests created for this test.",
    "retest.analyst": "Analyst",
    "retest.dateTo": "to",
    "retest.mitigatedN": "{n} mitigated",
    "retest.notFixedN": "{n} not fixed",
    "retest.notReproducibleN": "{n} not reproducible",
    "retest.pendingN": "{n} pending",
    "retest.activitiesN": "({n} findings)",

    // ── RetestDetail ──
    "retest.notFound": "Retest not found.",
    "retest.total": "Total",
    "retest.mitigatedPlural": "Mitigated",
    "retest.notFixedPlural": "Not fixed",
    "retest.notReproduciblePlural": "Not reproducible",
    "retest.pendingPlural": "Pending",
    "retest.noActivities": "No findings linked to this retest.",
    "retest.originalStatus": "Original status",

    // ── RetestActivityPage ──
    "retest.activityNotFound": "Finding not found.",
    "retest.viewOriginal": "View original finding",
    "retest.tabInfo": "Info",
    "retest.tabRetest": "Retest",
    "retest.tabEvidences": "Evidence",
    "retest.description": "Description",
    "retest.riskLabel": "Risk",
    "retest.startDatetime": "Start date/time",
    "retest.endDatetime": "Completion date/time",
    "retest.caveatDescription": "Caveat description",
    "retest.origin": "Origin",
    "retest.destination": "Destination",
    "retest.originalTestEvidences": "Original test evidence",
    "retest.evidencesCountParen": "{n} evidence(s)",
    "retest.recommendation": "Recommendation",
    "retest.noRecommendation": "No recommendation registered.",
    "retest.retestStatus": "Retest status",
    "retest.retestObservations": "Retest observations",
    "retest.observationsPlaceholder":
      "Describe the retest observations for this finding...",
    "retest.uploading": "Uploading…",
    "retest.dragDropOr": "Drag a file, paste from the clipboard or",
    "retest.clickToSelect": "click to select",
    "retest.noEvidence": "No evidence added to the retest.",
    "retest.clickToView": "Click to view",
    "retest.clickToViewNote": "Click to view note",
    "retest.clickToDownload": "Click to download",
    "retest.clickToRename": "{name} (click to rename)",
    "retest.changeType": "Change type",
    "retest.deleteEvidenceTitle": "Delete evidence?",
    "retest.deleteEvidencePrefix": "Are you sure you want to delete ",
  },
  "pt-br": {
    // ── Detection status (per-tool / per-SIEM) ──
    "detection.status.blocked": "Bloqueado",
    "detection.status.partialBlock": "Bloqueado parcialmente",
    "detection.status.notDetected": "Não detectado",
    "detection.status.detected": "Detectado",
    "detection.status.partialDetect": "Detectado parcialmente",
    "detection.status.notApplicable": "Não aplicável",
    "detection.status.notIntegrated": "Não integrado",

    // ── Risk labels ──
    "detection.risk.critical": "Crítico",
    "detection.risk.high": "Alto",
    "detection.risk.medium": "Médio",
    "detection.risk.low": "Baixo",
    "detection.risk.info": "Info",

    // ── Evidence types ──
    "detection.evType.image": "Imagem",
    "detection.evType.sourceCode": "Código fonte",
    "detection.evType.textFile": "Arquivo texto",
    "detection.evType.note": "Nota",
    "detection.evType.bodyText": "Body text",
    "detection.evType.other": "Outro",

    // ── DetectionList ──
    "detection.pentestNotFound": "Teste não encontrado.",
    "detection.listTitle": "Blue Team — Detecções",
    "detection.scenariosTotal": "{n} cenários no total",
    "detection.withLogging": "{n} com apontamento",
    "detection.noScenarios": "Nenhum cenário encontrado neste teste.",
    "detection.tool": "Ferramenta",
    "detection.noLogging": "Sem apontamento",
    "detection.refuted": "Refutado",
    "detection.evidenceOne": "{n} evidência",
    "detection.evidenceMany": "{n} evidências",
    "detection.deleteLoggingTitle": "Excluir apontamento?",
    "detection.deleteLoggingPrefix":
      "Tem certeza que deseja excluir o apontamento de ",
    "detection.deleteLoggingSuffix":
      "? Todas as evidências de detecção também serão removidas.",

    // ── DetectionForm — generic ──
    "detection.noEvidence": "Nenhuma evidência adicionada.",
    "detection.clickToView": "Clique para visualizar",
    "detection.clickToEdit": "Clique para editar",
    "detection.clickToDownload": "Clique para baixar",
    "detection.clickToRename": "{name} (clique para renomear)",
    "detection.uploadingFiles": "Enviando arquivos...",
    "detection.dragPaste": "Arraste, cole (Ctrl+V) ou",
    "detection.clickToSelect": "clique para selecionar",
    "detection.loadContentError": "Erro ao carregar o conteúdo.",
    "detection.saveContentError": "Erro ao salvar o conteúdo.",
    "detection.scenarioNotFound": "Cenário não encontrado.",

    // ── DetectionForm — tabs ──
    "detection.tabTestEvidence": "Evidências do teste ({n})",
    "detection.tabStatusTool": "Status por Ferramenta",
    "detection.tabStatusSiem": "Status pelo SIEM",
    "detection.tabDetectionEvidence": "Evidências de detecção ({n})",
    "detection.tabResponse": "Resposta a incidente",
    "detection.tabRefuted": "Identificação refutada ({n})",

    // ── DetectionForm — activity card / refutation ──
    "detection.hide": "Ocultar",
    "detection.description": "Descrição",
    "detection.refutedTitle": "Detecção refutada",
    "detection.refutedByPrefix": "Refutado por ",
    "detection.onDate": "em",

    // ── DetectionForm — status tabs ──
    "detection.toolsUsed": "Ferramenta(s) utilizada(s)",
    "detection.otherToolPlaceholder": "Outra ferramenta não listada...",
    "detection.detectionDatetime": "Data/hora da detecção",
    "detection.containmentDatetime": "Data/hora da contenção",
    "detection.observations": "Observações",
    "detection.observationsToolPlaceholder":
      "Descreva os detalhes da detecção, alertas recebidos, ações tomadas...",
    "detection.observationsSiemPlaceholder":
      "Descreva os detalhes da detecção pelo SIEM...",
    "detection.register": "Registrar",

    // ── DetectionForm — detection evidence tab ──
    "detection.orWriteDirectly": "ou escreva direto:",
    "detection.newNote": "Nova nota",
    "detection.newBodyText": "Novo body text",
    "detection.editNote": "Editar nota",
    "detection.editBodyText": "Editar body text",
    "detection.saveStatusFirstEvidence":
      "Salve o status primeiro para poder adicionar evidências de detecção.",

    // ── DetectionForm — incident response ──
    "detection.responseHowTitle": "Como funciona a resposta a incidente",
    "detection.responseHowIntro":
      "O registro de resposta documenta as ações do Blue Team ao tratar um incidente detectado. O ciclo completo é:",
    "detection.responseStep1": "executa uma atividade (cenário de ataque)",
    "detection.responseStep2": "detecta a atividade (registro de detecção)",
    "detection.responseStep3":
      "responde ao incidente: contem, erradica e recupera",
    "detection.mttrDef": "(Tempo médio de resposta) = média de",
    "detection.mttrFormula": "Data de conclusão − Data de detecção",
    "detection.efficiency": "Eficiência",
    "detection.efficiencyDef":
      "= % de atividades finalizadas que tiveram detecção + resposta concluída",
    "detection.saveStatusFirstResponse":
      "Salve o status de detecção primeiro para poder registrar a resposta.",
    "detection.responseStatus": "Status da resposta",
    "detection.respStatus.noIncident": "Não gerou incidente",
    "detection.respStatus.responding": "Respondendo",
    "detection.respStatus.contained": "Contido",
    "detection.respStatus.eradicated": "Erradicado",
    "detection.respStatus.recovered": "Recuperado",
    "detection.respStatus.closed": "Encerrado",
    "detection.responseStart": "Início da resposta",
    "detection.responseCompletion": "Conclusão da resposta",
    "detection.containmentActions": "Ações de contenção",
    "detection.containmentPlaceholder":
      "Ex: isolamos o host da rede, bloqueamos o IP de origem...",
    "detection.eradicationActions": "Ações de erradicação",
    "detection.eradicationPlaceholder":
      "Ex: removemos o malware, resetamos credenciais comprometidas...",
    "detection.recoveryActions": "Ações de recuperação",
    "detection.recoveryPlaceholder":
      "Ex: restauramos o servico a partir de backup, validamos integridade...",
    "detection.responseObsPlaceholder":
      "Observações adicionais sobre a resposta ao incidente...",
    "detection.saveResponse": "Salvar resposta",
    "detection.registerResponse": "Registrar resposta",

    // ── DetectionForm — refuted snapshot ──
    "detection.refutationN": "Refutação #{n}",
    "detection.detectedBy": "Detectado por",
    "detection.detectionDate": "Data da detecção",
    "detection.statusTools": "Status Ferramentas",
    "detection.statusSiem": "Status SIEM",
    "detection.tools": "Ferramentas",
    "detection.detectionByTool": "Detecção por ferramenta",
    "detection.detectionBySiem": "Detecção pelo SIEM",
    "detection.detectionData": "Dados da detecção",
    "detection.detectionEvidencesN": "Evidências da detecção ({n})",
    "detection.respondedBy": "Respondido por",
    "detection.conclusion": "Conclusão",
    "detection.containment": "Contenção",
    "detection.eradication": "Erradicação",
    "detection.recovery": "Recuperação",

    // ── DetectionForm — modals ──
    "detection.removeEvidenceTitle": "Remover evidência?",
    "detection.removeEvidencePrefix": "Tem certeza que deseja remover ",
    "detection.notePlaceholder": "Ex: Observação",
    "detection.bodyTextPlaceholder": "Ex: Contexto",
    "detection.contentMarkdown": "Conteúdo (Markdown)",
    "detection.preview": "Pré-visualizar",
    "detection.contentPlaceholder": "Escreva o conteúdo aqui...",

    // ── Retest status ──
    "retest.status.pending": "Pendente",
    "retest.status.mitigated": "Mitigado",
    "retest.status.notReproducible": "Não reproduzível",
    "retest.status.notFixed": "Não corrigido",
    "retest.statusLong.notReproducible": "Não foi possível reproduzir",

    // ── Retest risk labels ──
    "retest.risk.critical": "Crítico",
    "retest.risk.high": "Alto",
    "retest.risk.medium": "Médio",
    "retest.risk.low": "Baixo",
    "retest.risk.info": "Informacional",

    // ── Retest evidence types ──
    "retest.evType.image": "Imagem",
    "retest.evType.sourceCode": "Código fonte",
    "retest.evType.textFile": "Arquivo texto",
    "retest.evType.note": "Nota",
    "retest.evType.bodyText": "Body text",
    "retest.evType.other": "Outro",

    // ── RetestList ──
    "retest.deleteTitle": "Excluir reteste?",
    "retest.deletePrefix": "Tem certeza que deseja excluir ",
    "retest.deleting": "Excluindo...",
    "retest.nameRequired": "Nome é obrigatório.",
    "retest.createError": "Erro ao criar reteste.",
    "retest.newRetest": "Novo Reteste",
    "retest.namePlaceholder": "Ex: Reteste - Sprint 2",
    "retest.startDate": "Data início",
    "retest.endDate": "Data fim",
    "retest.creating": "Criando...",
    "retest.createRetest": "Criar Reteste",
    "retest.pentestNotFound": "Teste não encontrado.",
    "retest.title": "Retestes",
    "retest.empty": "Nenhum reteste criado para este teste.",
    "retest.analyst": "Analista",
    "retest.dateTo": "a",
    "retest.mitigatedN": "{n} mitigados",
    "retest.notFixedN": "{n} não corrigidos",
    "retest.notReproducibleN": "{n} não reproduzíveis",
    "retest.pendingN": "{n} pendentes",
    "retest.activitiesN": "({n} apontamentos)",

    // ── RetestDetail ──
    "retest.notFound": "Reteste não encontrado.",
    "retest.total": "Total",
    "retest.mitigatedPlural": "Mitigados",
    "retest.notFixedPlural": "Não corrigidos",
    "retest.notReproduciblePlural": "Não reproduzíveis",
    "retest.pendingPlural": "Pendentes",
    "retest.noActivities": "Nenhum apontamento vinculado a este reteste.",
    "retest.originalStatus": "Status original",

    // ── RetestActivityPage ──
    "retest.activityNotFound": "Apontamento não encontrado.",
    "retest.viewOriginal": "Ver apontamento original",
    "retest.tabInfo": "Info",
    "retest.tabRetest": "Reteste",
    "retest.tabEvidences": "Evidências",
    "retest.description": "Descrição",
    "retest.riskLabel": "Risco",
    "retest.startDatetime": "Data/Hora Início",
    "retest.endDatetime": "Data/Hora Conclusão",
    "retest.caveatDescription": "Descrição das Ressalvas",
    "retest.origin": "Origem",
    "retest.destination": "Destino",
    "retest.originalTestEvidences": "Evidências do teste original",
    "retest.evidencesCountParen": "{n} evidência(s)",
    "retest.recommendation": "Recomendação",
    "retest.noRecommendation": "Nenhuma recomendação cadastrada.",
    "retest.retestStatus": "Status do reteste",
    "retest.retestObservations": "Observações do reteste",
    "retest.observationsPlaceholder":
      "Descreva as observações do reteste para este apontamento...",
    "retest.uploading": "Enviando…",
    "retest.dragDropOr": "Arraste um arquivo, cole da área de transferência ou",
    "retest.clickToSelect": "clique para selecionar",
    "retest.noEvidence": "Nenhuma evidência adicionada ao reteste.",
    "retest.clickToView": "Clique para visualizar",
    "retest.clickToViewNote": "Clique para visualizar nota",
    "retest.clickToDownload": "Clique para baixar",
    "retest.clickToRename": "{name} (clique para renomear)",
    "retest.changeType": "Alterar tipo",
    "retest.deleteEvidenceTitle": "Excluir evidência?",
    "retest.deleteEvidencePrefix": "Tem certeza que deseja excluir ",
  },
};

export default detection;
