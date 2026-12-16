// Catálogo: Apontamentos/cenários (ActivityForm, ActivityList,
// UnlinkedActivities) e o modal de mover cenário (MoveActivityModal).
// EN é o fallback: toda chave existe em EN. Chaves planas, namespace por ponto.
const activity = {
  en: {
    // Generic field labels
    "activity.description": "Description",
    "activity.risk": "Risk",
    "activity.recommendation": "Recommendation",
    "activity.technique": "Technique",
    "activity.errorLabel": "Error",
    "activity.startDatetime": "Start date/time",
    "activity.endDatetime": "Completion date/time",
    "activity.caveatDescription": "Caveat description",
    "activity.tacticalPosition": "Tactical position",
    "activity.notSelected": "Not selected",
    "activity.origin": "Origin",
    "activity.destination": "Destination",
    "activity.dependencies": "Dependencies",
    "activity.start": "Start",
    "activity.end": "Completion",
    "activity.evidences": "Evidence",
    "activity.subtechnique": "Subtechnique",
    "activity.noSubtechnique": "No subtechnique",
    "activity.user": "User",
    "activity.observations": "Notes",
    "activity.tools": "Tools",

    // Status options (form)
    "activity.statusOpt.running": "Running",
    "activity.statusOpt.success": "Executed successfully",
    "activity.statusOpt.failure": "Executed unsuccessfully",
    "activity.statusOpt.caveat": "Executed with caveats",

    // Risk options (form)
    "activity.riskOpt.none": "None",
    "activity.riskOpt.critical": "Critical",
    "activity.riskOpt.high": "High",
    "activity.riskOpt.medium": "Medium",
    "activity.riskOpt.low": "Low",
    "activity.riskOpt.info": "Informational",

    // Evidence types
    "activity.evType.image": "Image",
    "activity.evType.source_code": "Source code",
    "activity.evType.text": "Text file",
    "activity.evType.note": "Note",
    "activity.evType.body_text": "Body text",
    "activity.evType.other": "Other",

    // ActivityList — short status / risk
    "activity.statusShort.running": "Running",
    "activity.statusShort.success": "Success",
    "activity.statusShort.failure": "Unsuccessful",
    "activity.statusShort.caveat": "With caveats",
    "activity.riskShort.critical": "Critical",
    "activity.riskShort.high": "High",
    "activity.riskShort.medium": "Medium",
    "activity.riskShort.low": "Low",
    "activity.riskShort.info": "Info",

    // ActivityList — page
    "activity.listTitle": "Findings",
    "activity.totalScenarios": "{n} scenarios in total",
    "activity.withEvidences": "{n} with evidence",
    "activity.emptyList": "No scenarios found in this test.",
    "activity.noFramework": "No linked framework",
    "activity.evidenceCountOne": "{n} evidence",
    "activity.evidenceCountMany": "{n} evidences",
    "activity.dateBoth": "Start and end dates set",
    "activity.dateMissingStart": "Missing start date",
    "activity.dateMissingEnd": "Missing end date",
    "activity.dateNone": "No date set",
    "activity.noEvidences": "No evidence",
    "activity.hasRecommendation": "Recommendation set",
    "activity.noRecommendation": "No recommendation",
    "activity.noRecommendationRegistered": "No recommendation registered.",
    "activity.noDetection": "No detection record",
    "activity.noResponse": "No incident response",
    "activity.testNotFound": "Test not found.",
    "activity.dragToReorder": "Drag to reorder",
    "activity.open": "Open",
    "activity.openNewTab": "Open in new tab",

    // ActivityList — detection labels
    "activity.detList.blocked": "Blocked",
    "activity.detList.partial_block": "Partially blocked",
    "activity.detList.detected": "Detected",
    "activity.detList.partial_detect": "Partially detected",
    "activity.detList.not_detected": "Not detected",
    "activity.detList.not_applicable": "Not applicable",
    "activity.detList.not_integrated": "Not integrated",

    // ActivityList — response labels
    "activity.resp.no_incident": "No incident",
    "activity.resp.responding": "Responding",
    "activity.resp.contained": "Contained",
    "activity.resp.eradicated": "Eradicated",
    "activity.resp.recovered": "Recovered",
    "activity.resp.closed": "Closed",

    // UnlinkedActivities
    "activity.unlinkedTitle": "Unlinked activities",
    "activity.unlinkedSubtitle":
      "Activities not linked to any item of the test's current framework(s)",
    "activity.linkAll": "Link all ({n})",
    "activity.allLinked": "All activities are linked.",
    "activity.currentLinkMitre": "Current link (MITRE): ",
    "activity.selectFrameworkItem": "Select framework item...",
    "activity.editActivity": "Edit activity",

    // ActivityForm — header / tabs
    "activity.scenario": "Scenario",
    "activity.newScenario": "New scenario",
    "activity.clone": "Clone",
    "activity.cloning": "Cloning…",
    "activity.cloneError": "Failed to clone scenario.",
    "activity.clonedSuccess": "Scenario cloned successfully!",
    "activity.itemLabel": "Item:",
    "activity.techniqueLabel": "Technique:",
    "activity.moveToOtherItem": "Move to another item",
    "activity.tabInfo": "Info",
    "activity.tabEvidences": "Evidence",
    "activity.tabSharing": "Sharing",
    "activity.tabRefuted": "Refuted detection",

    // ActivityForm — errors / toasts
    "activity.loadScenarioError": "Failed to load scenario.",
    "activity.saveScenarioError": "Failed to save scenario.",
    "activity.uploadEvidenceError": "Failed to upload evidence.",
    "activity.loadContentError": "Failed to load content.",
    "activity.saveBeforeEvidence": "Save the scenario before adding evidence.",
    "activity.saveContentError": "Failed to save content.",
    "activity.shareErrorMsg": "Failed to share.",

    // ActivityForm — form fields
    "activity.namePlaceholder": "E.g.: SQLi exploitation on /api/login endpoint",
    "activity.noSubtechniqueOption": "None (use main technique)",
    "activity.testingGuide": "Testing Guide",
    "activity.descriptionPlaceholder":
      "Describe the scenario... (supports Markdown: lists, `code`, ```blocks```, [links](url))",
    "activity.caveatPlaceholder": "Describe the caveats found...",
    "activity.selectEllipsis": "Select...",
    "activity.searchOrCreate": "Search or create...",
    "activity.clearSelection": "Clear selection",
    "activity.creating": "Creating…",
    "activity.createNamed": "Create \"{name}\"",
    "activity.noPositions": "No positions registered.",
    "activity.originPlaceholder": "Type and press Enter (e.g.: 192.168.1.100)",
    "activity.destinationPlaceholder": "Type and press Enter (e.g.: 10.0.0.50:8080)",
    "activity.noneFem": "None",
    "activity.noScenariosAvailable": "No scenario available",
    "activity.recommendationPlaceholder":
      "Describe the recommendations... (supports Markdown: lists, `code`, ```blocks```, [links](url))",
    "activity.searchTestGuide": "Search testing guide item...",

    // ActivityForm — evidence section
    "activity.openDocEditor": "Open document editor",
    "activity.uploadingFile": "Uploading file…",
    "activity.dragDropHint": "Drag and drop, paste an image (Ctrl+V) or",
    "activity.clickToSelect": "click to select",
    "activity.typeLabel": "Type:",
    "activity.orWriteDirectly": "or write directly:",
    "activity.newNote": "New note",
    "activity.newBodyText": "New body text",
    "activity.editNote": "Edit note",
    "activity.editBodyText": "Edit body text",
    "activity.noEvidencesAdded": "No evidence added.",
    "activity.clickToView": "Click to view",
    "activity.clickToViewNote": "Click to view note",
    "activity.clickToEdit": "Click to edit",
    "activity.clickToDownload": "Click to download",
    "activity.clickToRename": "{name} (click to rename)",
    "activity.changeType": "Change type",

    // ActivityForm — delete evidence modal
    "activity.deleteEvidenceTitle": "Remove evidence?",
    "activity.confirmRemove": "Are you sure you want to remove",

    // ActivityForm — Blue Team
    "activity.noBlueDetection":
      "No detection recorded by the Blue Team for this scenario.",
    "activity.detectionStatus": "Detection status",
    "activity.detectedColon": "Detected:",
    "activity.containedColon": "Contained:",
    "activity.toolsUsed": "Tools used",
    "activity.incidentResponse": "Incident response",
    "activity.containment": "Containment",
    "activity.eradication": "Eradication",
    "activity.recovery": "Recovery",
    "activity.blueTeamEvidences": "Blue Team evidence ({n})",
    "activity.refuteDetection": "Refute detection",
    "activity.refuteHelp":
      "If you disagree with the detection recorded by the Blue Team, provide the reason below. Refuted detections are kept in history but excluded from metrics.",
    "activity.refuteReasonPlaceholder": "Refutation reason...",
    "activity.refute": "Refute",
    "activity.refuting": "Refuting…",

    // ActivityForm — refuted archive
    "activity.refutationN": "Refutation #{n}",
    "activity.refutedBy": "Refuted by",
    "activity.onDate": "on",
    "activity.detArchive.blocked": "Blocked",
    "activity.detArchive.partial_block": "Partially blocked",
    "activity.detArchive.detected": "Detected",
    "activity.detArchive.partial_detect": "Partially detected",
    "activity.detArchive.not_detected": "Not detected",
    "activity.detArchive.not_applicable": "Not applicable",
    "activity.detArchive.not_integrated": "Not integrated",
    "activity.detectedByLabel": "Detected by",
    "activity.detectionDate": "Detection date",
    "activity.statusTools": "Tools status",
    "activity.statusSiem": "SIEM status",
    "activity.detectionByTool": "Detection by tool",
    "activity.detectionBySiem": "Detection by SIEM",
    "activity.detectionData": "Detection data",
    "activity.detectionEvidences": "Detection evidence ({n})",
    "activity.respondedBy": "Responded by",
    "activity.responseStart": "Response start",

    // ActivityForm — sharing
    "activity.share": "Share",
    "activity.shareSubtitle": "Share this scenario with a specific user.",
    "activity.searchUserPlaceholder": "Search by name or e-mail...",
    "activity.noUsersFound": "No user found.",
    "activity.usersWithAccess": "Users with access",
    "activity.usersWithAccessSubtitle":
      "Users who were granted access to this scenario.",
    "activity.noSharesAdded": "No sharing added.",
    "activity.sharedAt": "Shared at",
    "activity.aboutSharing": "About sharing",
    "activity.aboutSharingText":
      "Members of the groups (Red Team, Blue Team and Purple Team) already have access to this item, so a specific share is not needed. This feature is for sharing an individual scenario with a user or analyst responsible for fixing and understanding the item.",

    // ActivityForm — text editor
    "activity.noteNamePlaceholder": "E.g.: Observation",
    "activity.bodyTextNamePlaceholder": "E.g.: Context",
    "activity.contentMarkdown": "Content (Markdown)",
    "activity.preview": "Preview",
    "activity.writeContentHere": "Write the content here...",

    // ActivityForm — delete scenario modal
    "activity.deleteScenarioTitle": "Delete scenario?",
    "activity.deleteScenarioConfirmPre": "Are you sure you want to delete",
    "activity.deleteScenarioConfirmPost":
      "? All evidence will also be removed. This action cannot be undone.",
    "activity.deleting": "Deleting…",

    // ActivityForm — remove share modal
    "activity.removeShareTitle": "Remove sharing?",
    "activity.removeShareConfirmPre":
      "Are you sure you want to remove access from",

    // MoveActivityModal
    "moveActivity.title": "Move scenario",
    "moveActivity.prompt": "Select the target item to move this scenario:",
    "moveActivity.selectTarget": "Select target...",
    "moveActivity.mitreGroup": "MITRE: {name}",
    "moveActivity.move": "Move",
  },
  "pt-br": {
    // Generic field labels
    "activity.description": "Descrição",
    "activity.risk": "Risco",
    "activity.recommendation": "Recomendação",
    "activity.technique": "Técnica",
    "activity.errorLabel": "Erro",
    "activity.startDatetime": "Data/Hora Inicio",
    "activity.endDatetime": "Data/Hora Conclusão",
    "activity.caveatDescription": "Descricao das Ressalvas",
    "activity.tacticalPosition": "Posição tática",
    "activity.notSelected": "Não selecionado",
    "activity.origin": "Origem",
    "activity.destination": "Destino",
    "activity.dependencies": "Dependências",
    "activity.start": "Início",
    "activity.end": "Conclusão",
    "activity.evidences": "Evidências",
    "activity.subtechnique": "Subtecnica",
    "activity.noSubtechnique": "Sem subtecnica",
    "activity.user": "Usuário",
    "activity.observations": "Observações",
    "activity.tools": "Ferramentas",

    // Status options (form)
    "activity.statusOpt.running": "Em execução",
    "activity.statusOpt.success": "Executado com sucesso",
    "activity.statusOpt.failure": "Executado sem sucesso",
    "activity.statusOpt.caveat": "Executado com ressalvas",

    // Risk options (form)
    "activity.riskOpt.none": "Nenhum",
    "activity.riskOpt.critical": "Critico",
    "activity.riskOpt.high": "Alto",
    "activity.riskOpt.medium": "Medio",
    "activity.riskOpt.low": "Baixo",
    "activity.riskOpt.info": "Informacional",

    // Evidence types
    "activity.evType.image": "Imagem",
    "activity.evType.source_code": "Código fonte",
    "activity.evType.text": "Arquivo texto",
    "activity.evType.note": "Nota",
    "activity.evType.body_text": "Body text",
    "activity.evType.other": "Outro",

    // ActivityList — short status / risk
    "activity.statusShort.running": "Em execução",
    "activity.statusShort.success": "Sucesso",
    "activity.statusShort.failure": "Sem sucesso",
    "activity.statusShort.caveat": "Com ressalvas",
    "activity.riskShort.critical": "Crítico",
    "activity.riskShort.high": "Alto",
    "activity.riskShort.medium": "Médio",
    "activity.riskShort.low": "Baixo",
    "activity.riskShort.info": "Info",

    // ActivityList — page
    "activity.listTitle": "Apontamentos",
    "activity.totalScenarios": "{n} cenários no total",
    "activity.withEvidences": "{n} com evidências",
    "activity.emptyList": "Nenhum cenário encontrado neste teste.",
    "activity.noFramework": "Sem framework vinculado",
    "activity.evidenceCountOne": "{n} evidência",
    "activity.evidenceCountMany": "{n} evidências",
    "activity.dateBoth": "Datas de início e fim cadastradas",
    "activity.dateMissingStart": "Falta data de início",
    "activity.dateMissingEnd": "Falta data de fim",
    "activity.dateNone": "Nenhuma data cadastrada",
    "activity.noEvidences": "Sem evidências",
    "activity.hasRecommendation": "Recomendação cadastrada",
    "activity.noRecommendation": "Sem recomendação",
    "activity.noRecommendationRegistered": "Nenhuma recomendação cadastrada.",
    "activity.noDetection": "Sem apontamento de detecção",
    "activity.noResponse": "Sem resposta a incidente",
    "activity.testNotFound": "Teste não encontrado.",
    "activity.dragToReorder": "Arrastar para reordenar",
    "activity.open": "Abrir",
    "activity.openNewTab": "Abrir em nova aba",

    // ActivityList — detection labels
    "activity.detList.blocked": "Bloqueado",
    "activity.detList.partial_block": "Bloqueado parcial",
    "activity.detList.detected": "Detectado",
    "activity.detList.partial_detect": "Detectado parcial",
    "activity.detList.not_detected": "Não detectado",
    "activity.detList.not_applicable": "Não aplicável",
    "activity.detList.not_integrated": "Não integrado",

    // ActivityList — response labels
    "activity.resp.no_incident": "Sem incidente",
    "activity.resp.responding": "Respondendo",
    "activity.resp.contained": "Contido",
    "activity.resp.eradicated": "Erradicado",
    "activity.resp.recovered": "Recuperado",
    "activity.resp.closed": "Encerrado",

    // UnlinkedActivities
    "activity.unlinkedTitle": "Atividades sem vinculo",
    "activity.unlinkedSubtitle":
      "Atividades que nao estao vinculadas a nenhum item do(s) framework(s) atual(is) do teste",
    "activity.linkAll": "Vincular todos ({n})",
    "activity.allLinked": "Todas as atividades estao vinculadas.",
    "activity.currentLinkMitre": "Vinculo atual (MITRE): ",
    "activity.selectFrameworkItem": "Selecionar item do framework...",
    "activity.editActivity": "Editar atividade",

    // ActivityForm — header / tabs
    "activity.scenario": "Cenário",
    "activity.newScenario": "Novo Cenário",
    "activity.clone": "Clonar",
    "activity.cloning": "Clonando...",
    "activity.cloneError": "Erro ao clonar cenário.",
    "activity.clonedSuccess": "Cenário clonado com sucesso!",
    "activity.itemLabel": "Item:",
    "activity.techniqueLabel": "Técnica:",
    "activity.moveToOtherItem": "Mover para outro item",
    "activity.tabInfo": "Info",
    "activity.tabEvidences": "Evidências",
    "activity.tabSharing": "Compartilhamento",
    "activity.tabRefuted": "Identificação refutada",

    // ActivityForm — errors / toasts
    "activity.loadScenarioError": "Erro ao carregar cenário.",
    "activity.saveScenarioError": "Erro ao salvar cenário.",
    "activity.uploadEvidenceError": "Erro ao enviar evidencia.",
    "activity.loadContentError": "Erro ao carregar o conteúdo.",
    "activity.saveBeforeEvidence": "Salve o cenário antes de adicionar evidências.",
    "activity.saveContentError": "Erro ao salvar o conteúdo.",
    "activity.shareErrorMsg": "Erro ao compartilhar.",

    // ActivityForm — form fields
    "activity.namePlaceholder": "Ex: Exploracao de SQLi no endpoint /api/login",
    "activity.noSubtechniqueOption": "Nenhuma (usar técnica principal)",
    "activity.testingGuide": "Testing Guide",
    "activity.descriptionPlaceholder":
      "Descreva o cenário... (suporta Markdown: listas, `código`, ```blocos```, [links](url))",
    "activity.caveatPlaceholder": "Descreva as ressalvas encontradas...",
    "activity.selectEllipsis": "Selecione...",
    "activity.searchOrCreate": "Buscar ou criar...",
    "activity.clearSelection": "Limpar seleção",
    "activity.creating": "Criando...",
    "activity.createNamed": "Criar \"{name}\"",
    "activity.noPositions": "Nenhuma posição cadastrada.",
    "activity.originPlaceholder": "Digite e pressione Enter (ex: 192.168.1.100)",
    "activity.destinationPlaceholder": "Digite e pressione Enter (ex: 10.0.0.50:8080)",
    "activity.noneFem": "Nenhuma",
    "activity.noScenariosAvailable": "Nenhum cenário disponível",
    "activity.recommendationPlaceholder":
      "Descreva as recomendações... (suporta Markdown: listas, `código`, ```blocos```, [links](url))",
    "activity.searchTestGuide": "Buscar item do testing guide...",

    // ActivityForm — evidence section
    "activity.openDocEditor": "Abrir editor de documento",
    "activity.uploadingFile": "Enviando arquivo...",
    "activity.dragDropHint": "Arraste e solte, cole uma imagem (Ctrl+V) ou",
    "activity.clickToSelect": "clique para selecionar",
    "activity.typeLabel": "Tipo:",
    "activity.orWriteDirectly": "ou escreva direto:",
    "activity.newNote": "Nova nota",
    "activity.newBodyText": "Novo body text",
    "activity.editNote": "Editar nota",
    "activity.editBodyText": "Editar body text",
    "activity.noEvidencesAdded": "Nenhuma evidencia adicionada.",
    "activity.clickToView": "Clique para visualizar",
    "activity.clickToViewNote": "Clique para visualizar nota",
    "activity.clickToEdit": "Clique para editar",
    "activity.clickToDownload": "Clique para baixar",
    "activity.clickToRename": "{name} (clique para renomear)",
    "activity.changeType": "Alterar tipo",

    // ActivityForm — delete evidence modal
    "activity.deleteEvidenceTitle": "Remover evidência?",
    "activity.confirmRemove": "Tem certeza que deseja remover",

    // ActivityForm — Blue Team
    "activity.noBlueDetection":
      "Nenhuma detecção registrada pelo Blue Team para este cenário.",
    "activity.detectionStatus": "Status da detecção",
    "activity.detectedColon": "Detectado:",
    "activity.containedColon": "Contido:",
    "activity.toolsUsed": "Ferramentas utilizadas",
    "activity.incidentResponse": "Resposta a incidente",
    "activity.containment": "Contenção",
    "activity.eradication": "Erradicação",
    "activity.recovery": "Recuperação",
    "activity.blueTeamEvidences": "Evidências do Blue Team ({n})",
    "activity.refuteDetection": "Refutar detecção",
    "activity.refuteHelp":
      "Se você discorda da detecção registrada pelo Blue Team, informe o motivo abaixo. Detecções refutadas são mantidas no histórico mas excluídas das métricas.",
    "activity.refuteReasonPlaceholder": "Motivo da refutacao...",
    "activity.refute": "Refutar",
    "activity.refuting": "Refutando...",

    // ActivityForm — refuted archive
    "activity.refutationN": "Refutação #{n}",
    "activity.refutedBy": "Refutado por",
    "activity.onDate": "em",
    "activity.detArchive.blocked": "Bloqueado",
    "activity.detArchive.partial_block": "Bloqueado parcialmente",
    "activity.detArchive.detected": "Detectado",
    "activity.detArchive.partial_detect": "Detectado parcialmente",
    "activity.detArchive.not_detected": "Não detectado",
    "activity.detArchive.not_applicable": "Não aplicável",
    "activity.detArchive.not_integrated": "Não integrado",
    "activity.detectedByLabel": "Detectado por",
    "activity.detectionDate": "Data da detecção",
    "activity.statusTools": "Status Ferramentas",
    "activity.statusSiem": "Status SIEM",
    "activity.detectionByTool": "Detecção por ferramenta",
    "activity.detectionBySiem": "Detecção pelo SIEM",
    "activity.detectionData": "Dados da detecção",
    "activity.detectionEvidences": "Evidências da detecção ({n})",
    "activity.respondedBy": "Respondido por",
    "activity.responseStart": "Início da resposta",

    // ActivityForm — sharing
    "activity.share": "Compartilhar",
    "activity.shareSubtitle": "Compartilhe este cenário com um usuário específico.",
    "activity.searchUserPlaceholder": "Buscar por nome ou e-mail...",
    "activity.noUsersFound": "Nenhum usuário encontrado.",
    "activity.usersWithAccess": "Usuários com acesso",
    "activity.usersWithAccessSubtitle":
      "Usuários que receberam acesso a este cenário.",
    "activity.noSharesAdded": "Nenhum compartilhamento adicionado.",
    "activity.sharedAt": "Compartilhado em",
    "activity.aboutSharing": "Sobre compartilhamento",
    "activity.aboutSharingText":
      "Os membros dos grupos (Red Team, Blue Team e Purple Team) ja possuem acesso a este item, não necessitando de um compartilhamento específico. Esta funcionalidade serve para compartilhar um cenário individual com um usuário ou analista responsável pela correção e entendimento do item.",

    // ActivityForm — text editor
    "activity.noteNamePlaceholder": "Ex: Observação",
    "activity.bodyTextNamePlaceholder": "Ex: Contexto",
    "activity.contentMarkdown": "Conteúdo (Markdown)",
    "activity.preview": "Pré-visualizar",
    "activity.writeContentHere": "Escreva o conteúdo aqui...",

    // ActivityForm — delete scenario modal
    "activity.deleteScenarioTitle": "Excluir cenário?",
    "activity.deleteScenarioConfirmPre": "Tem certeza que deseja excluir",
    "activity.deleteScenarioConfirmPost":
      "? Todas as evidências também serão removidas. Esta ação não pode ser desfeita.",
    "activity.deleting": "Excluindo...",

    // ActivityForm — remove share modal
    "activity.removeShareTitle": "Remover compartilhamento?",
    "activity.removeShareConfirmPre":
      "Tem certeza que deseja remover o acesso de",

    // MoveActivityModal
    "moveActivity.title": "Mover cenario",
    "moveActivity.prompt": "Selecione o item de destino para mover este cenario:",
    "moveActivity.selectTarget": "Selecionar destino...",
    "moveActivity.mitreGroup": "MITRE: {name}",
    "moveActivity.move": "Mover",
  },
};

export default activity;
