// Catálogo: Templates PPTX (upload, layouts e mapeamento de placeholders).
// EN é o fallback: toda chave existe em EN. Chaves planas, namespace por ponto.
const pptx = {
  en: {
    // PptxTemplates — header
    "pptx.title": "PPTX templates",
    "pptx.subtitle":
      "Manage the PPTX template used to generate presentation reports.",
    "pptx.uploadNew": "Upload New Template",

    // PptxTemplates — upload form
    "pptx.uploadHeading": "Upload PPTX Template",
    "pptx.uploadHelp":
      "The previous template is automatically disabled when you upload a new one.",
    "pptx.namePlaceholder": "Template name",
    "pptx.descriptionOptional": "Description (optional)",
    "pptx.descriptionPlaceholder": "Template description",
    "pptx.fileLabel": "PPTX file",
    "pptx.upload": "Upload",
    "pptx.uploading": "Uploading…",

    // PptxTemplates — status
    "pptx.processed": "Processed",
    "pptx.processingError": "Processing error",
    "pptx.processInterrupted": "Process interrupted",
    "pptx.extractingLayouts": "Extracting layouts… {current}/{total}",
    "pptx.generatingThumbnails": "Generating thumbnails… {current}/{total}",
    "pptx.processing": "Processing…",

    // PptxTemplates — details
    "pptx.uploadedBy": "Uploaded by: ",
    "pptx.date": "Date: ",
    "pptx.dimensions": "Dimensions: ",
    "pptx.processingErrorLabel": "Processing error:",
    "pptx.configureLayouts": "Configure Layouts",
    "pptx.updateFile": "Update File",
    "pptx.download": "Download PPTX",
    "pptx.downloadError": "Failed to download the template file.",
    "pptx.reparse": "Reprocess",
    "pptx.noActive": "No active PPTX template. Upload a template to get started.",

    // PptxTemplates — disabled templates
    "pptx.disabledHeading": "Disabled templates",
    "pptx.disabledSubtitle":
      "Previously uploaded templates that are not currently active.",
    "pptx.inactiveBadge": "Inactive",
    "pptx.reactivate": "Reactivate",

    // PptxTemplates — reactivate modal
    "pptx.reactivateConfirmTitle": "Reactivate template",
    "pptx.reactivateConfirmText":
      "Only one template can be active at a time. Reactivating this template will automatically deactivate the currently active one.",
    "pptx.reactivated": "Template reactivated.",
    "pptx.reactivateError": "Failed to reactivate template.",

    // PptxTemplates — delete modal
    "pptx.confirmDeleteTitle": "Confirm deletion",
    "pptx.confirmDeleteText":
      "Are you sure you want to delete this template? This action cannot be undone.",

    // PptxTemplates — toasts/errors
    "pptx.loadTemplatesError": "Failed to load templates.",
    "pptx.nameFileRequired": "Name and file are required.",
    "pptx.uploadSuccess":
      "Template uploaded successfully! The layouts are being extracted…",
    "pptx.uploadError": "Failed to upload template.",
    "pptx.reparseStarted": "Reprocessing started…",
    "pptx.reparseError": "Failed to reprocess template.",
    "pptx.fileUpdated": "File updated! Reprocessing layouts…",
    "pptx.updateFileError": "Failed to update the template file.",
    "pptx.deleted": "Template deleted.",
    "pptx.deleteError": "Failed to delete template.",

    // PptxTemplateDetail — header
    "pptx.detailSubtitle": "Select a component and assign the desired layout.",
    "pptx.reprocess": "Reprocess",
    "pptx.notFound": "Template not found.",
    "pptx.noLayouts": "No layouts found. Try reprocessing the template.",

    // PptxTemplateDetail — sidebar / components
    "pptx.reportComponents": "Report Components",
    "pptx.configuredCount": "{done} of {total} configured",
    "pptx.slidesConfigured": "{n} slide(s) configured",
    "pptx.layoutAssigned": "Assigned layout: {name}",
    "pptx.noLayoutAssigned": "No layout assigned",
    "pptx.placeholders": "Placeholders",
    "pptx.removeAll": "Remove All",
    "pptx.layoutFallback": "Layout",
    "pptx.placeholderCount": "{n} placeholders",
    "pptx.masterPlaceholders": "{master} — {n} placeholders",
    "pptx.addSlide": "Add slide",
    "pptx.changeLayout": "Change to another layout",
    "pptx.selectLayout": "Select layout",
    "pptx.masterPh": "{master} — {n} ph",
    "pptx.selected": "Selected",
    "pptx.alsoIn": "Also in: {list}",

    // Placeholder mapping (modal + PptxLayoutMapping)
    "pptx.placeholderMapping": "Placeholder Mapping",
    "pptx.noPlaceholders": "No placeholders found.",
    "pptx.placeholderN": "Placeholder {n}",
    "pptx.notMapped": "(Not mapped)",
    "pptx.layoutPreview": "Layout Preview",
    "pptx.noPreview": "No preview available",
    "pptx.placeholdersCount": "Placeholders ({n})",

    // PptxTemplateDetail / PptxLayoutMapping — errors
    "pptx.loadTemplateError": "Failed to load template.",
    "pptx.assignLayoutError": "Failed to assign layout.",
    "pptx.removeAssignError": "Failed to remove assignment.",
    "pptx.reorderError": "Failed to reorder.",
    "pptx.reprocessError": "Failed to reprocess template.",
    "pptx.mappingsSaved": "Mappings saved successfully.",
    "pptx.mappingsSaveError": "Failed to save mappings.",
    "pptx.loadMappingError": "Failed to load mapping data.",
  },
  "pt-br": {
    // PptxTemplates — header
    "pptx.title": "Templates PPTX",
    "pptx.subtitle":
      "Gerencie o template PPTX para geração de relatórios em apresentação.",
    "pptx.uploadNew": "Enviar Novo Template",

    // PptxTemplates — upload form
    "pptx.uploadHeading": "Enviar Template PPTX",
    "pptx.uploadHelp":
      "O template anterior será desativado automaticamente ao enviar um novo.",
    "pptx.namePlaceholder": "Nome do template",
    "pptx.descriptionOptional": "Descrição (opcional)",
    "pptx.descriptionPlaceholder": "Descrição do template",
    "pptx.fileLabel": "Arquivo PPTX",
    "pptx.upload": "Enviar",
    "pptx.uploading": "Enviando…",

    // PptxTemplates — status
    "pptx.processed": "Processado",
    "pptx.processingError": "Erro no processamento",
    "pptx.processInterrupted": "Processo interrompido",
    "pptx.extractingLayouts": "Extraindo layouts… {current}/{total}",
    "pptx.generatingThumbnails": "Gerando thumbnails… {current}/{total}",
    "pptx.processing": "Processando…",

    // PptxTemplates — details
    "pptx.uploadedBy": "Enviado por: ",
    "pptx.date": "Data: ",
    "pptx.dimensions": "Dimensões: ",
    "pptx.processingErrorLabel": "Erro no processamento:",
    "pptx.configureLayouts": "Configurar Layouts",
    "pptx.updateFile": "Atualizar Arquivo",
    "pptx.download": "Baixar PPTX",
    "pptx.downloadError": "Erro ao baixar arquivo do template.",
    "pptx.reparse": "Reprocessar",
    "pptx.noActive":
      "Nenhum template PPTX ativo. Envie um template para começar.",

    // PptxTemplates — templates desativados
    "pptx.disabledHeading": "Templates desativados",
    "pptx.disabledSubtitle":
      "Templates enviados anteriormente que não estão ativos no momento.",
    "pptx.inactiveBadge": "Inativo",
    "pptx.reactivate": "Reativar",

    // PptxTemplates — modal de reativação
    "pptx.reactivateConfirmTitle": "Reativar template",
    "pptx.reactivateConfirmText":
      "Somente um template pode estar ativo por vez. Ao reativar este template, o que está ativo no momento será desativado automaticamente.",
    "pptx.reactivated": "Template reativado.",
    "pptx.reactivateError": "Erro ao reativar template.",

    // PptxTemplates — delete modal
    "pptx.confirmDeleteTitle": "Confirmar exclusão",
    "pptx.confirmDeleteText":
      "Tem certeza que deseja excluir este template? Esta ação não pode ser desfeita.",

    // PptxTemplates — toasts/errors
    "pptx.loadTemplatesError": "Erro ao carregar templates.",
    "pptx.nameFileRequired": "Nome e arquivo são obrigatórios.",
    "pptx.uploadSuccess":
      "Template enviado com sucesso! Os layouts estão sendo extraídos…",
    "pptx.uploadError": "Erro ao enviar template.",
    "pptx.reparseStarted": "Reprocessamento iniciado…",
    "pptx.reparseError": "Erro ao reprocessar template.",
    "pptx.fileUpdated": "Arquivo atualizado! Reprocessando layouts…",
    "pptx.updateFileError": "Erro ao atualizar arquivo do template.",
    "pptx.deleted": "Template excluído.",
    "pptx.deleteError": "Erro ao excluir template.",

    // PptxTemplateDetail — header
    "pptx.detailSubtitle": "Selecione um componente e atribua o layout desejado.",
    "pptx.reprocess": "Re-processar",
    "pptx.notFound": "Template não encontrado.",
    "pptx.noLayouts": "Nenhum layout encontrado. Tente re-processar o template.",

    // PptxTemplateDetail — sidebar / components
    "pptx.reportComponents": "Componentes do Relatório",
    "pptx.configuredCount": "{done} de {total} configurados",
    "pptx.slidesConfigured": "{n} slide(s) configurado(s)",
    "pptx.layoutAssigned": "Layout atribuído: {name}",
    "pptx.noLayoutAssigned": "Nenhum layout atribuído",
    "pptx.placeholders": "Placeholders",
    "pptx.removeAll": "Remover Todos",
    "pptx.layoutFallback": "Layout",
    "pptx.placeholderCount": "{n} placeholders",
    "pptx.masterPlaceholders": "{master} — {n} placeholders",
    "pptx.addSlide": "Adicionar slide",
    "pptx.changeLayout": "Alterar para outro layout",
    "pptx.selectLayout": "Selecionar layout",
    "pptx.masterPh": "{master} — {n} ph",
    "pptx.selected": "Selecionado",
    "pptx.alsoIn": "Também em: {list}",

    // Placeholder mapping (modal + PptxLayoutMapping)
    "pptx.placeholderMapping": "Mapeamento de Placeholders",
    "pptx.noPlaceholders": "Nenhum placeholder encontrado.",
    "pptx.placeholderN": "Placeholder {n}",
    "pptx.notMapped": "(Não mapeado)",
    "pptx.layoutPreview": "Prévia do Layout",
    "pptx.noPreview": "Sem prévia disponível",
    "pptx.placeholdersCount": "Placeholders ({n})",

    // PptxTemplateDetail / PptxLayoutMapping — errors
    "pptx.loadTemplateError": "Erro ao carregar template.",
    "pptx.assignLayoutError": "Erro ao atribuir layout.",
    "pptx.removeAssignError": "Erro ao remover atribuição.",
    "pptx.reorderError": "Erro ao reordenar.",
    "pptx.reprocessError": "Erro ao re-processar template.",
    "pptx.mappingsSaved": "Mapeamentos salvos com sucesso.",
    "pptx.mappingsSaveError": "Erro ao salvar mapeamentos.",
    "pptx.loadMappingError": "Erro ao carregar dados do mapeamento.",
  },
};

export default pptx;
