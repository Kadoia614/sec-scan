// Catálogo: Empresas (Companies) e Tipos de Teste (PentestTypes). EN é o
// fallback: toda chave existe em EN. Chaves planas, namespace por ponto.
const company = {
  en: {
    // Companies (list)
    "company.title": "Companies",
    "company.subtitle": "Manage the companies registered in the system.",
    "company.new": "New Company",
    "company.empty": "No companies registered.",
    "company.cnpj": "CNPJ",
    "company.deleteTitle": "Delete company?",
    "company.deleteConfirmPrefix": "Are you sure you want to delete ",

    // Company form (header)
    "company.editTitle": "Edit Company",
    "company.editSubtitle": "Change the company's data and settings.",
    "company.newSubtitle": "Fill in the data to register a new company.",

    // Company form (tabs)
    "company.tabData": "Data",
    "company.tabPentests": "Tests",
    "company.tabWhiteLabel": "White-Label",
    "company.tabPasswordPolicy": "Password Policy",

    // Company form (Data tab)
    "company.namePlaceholder": "Company name",
    "company.reportLanguage": "Report language",
    "company.reportLanguageHelp":
      "Language of the report's fixed texts and of AI text generation.",
    "company.reportTheme": "Report theme (PDF)",
    "company.reportThemeDefault": "System default theme",
    "company.themeDefaultSuffix": " (default)",
    "company.reportThemeHelp":
      "PDF appearance (colors, cover, header). Leave blank to use the system default theme.",
    "company.loadError": "Failed to load company.",
    "company.cnpjInvalid": "Invalid CNPJ.",
    "company.saveError": "Failed to save company.",

    // Company form (Tests tab)
    "company.noPentests": "No penetration tests registered for this company.",
    "company.pentestType": "Type",
    "company.period": "Period",
    "company.members": "Members",
    "company.blueTeam": "Blue Team",
    "company.active": "Active",
    "company.inactive": "Inactive",
    "company.open": "Open",
    "company.merge": "Merge",

    // Merge modal
    "company.mergeTitle": "Merge tests",
    "company.mergeDestination": "Target: ",
    "company.mergeSelectSource":
      "Select the source test. All data will be migrated to this test and the source test will be deleted.",
    "company.mergeSelectPlaceholder": "Select source test...",
    "company.mergeWarningPrefix": "The test ",
    "company.mergeWarningSuffix":
      " will be deleted after the merge. This action cannot be undone.",
    "company.merging": "Merging...",
    "company.mergeConfirm": "Confirm merge",

    // Delete pentest modal
    "company.deletePentestTitle": "Delete test?",
    "company.deletePentestSuffix": "? This action cannot be undone.",
    "company.deleting": "Deleting...",

    // White-Label tab
    "company.whiteLabel": "White-Label",
    "company.whiteLabelSubtitle":
      "Replaces the consultancy's logo and name in the report PDF.",
    "company.reportLogo": "Report logo",
    "company.logoHelp":
      "The image is cropped, resized and converted to PNG with a transparent background at the right size for the cover. Accepted formats: PNG, JPG, GIF, BMP or WEBP, up to 5 MB.",
    "company.noLogo": "No logo uploaded",
    "company.replaceLogo": "Replace",
    "company.uploadLogo": "Upload logo",
    "company.processingImage": "Processing image...",
    "company.reportName": "Name in the report",
    "company.consultancyNamePlaceholder": "Consultancy name",
    "company.reportNameHelp":
      "Appears in the confidentiality footer and in the stakeholders, in place of the system default name.",
    "company.enableWhiteLabel": "Enable white-label",
    "company.enableWhiteLabelDesc":
      "Requires an uploaded logo and a filled-in name.",
    "company.saveWhiteLabel": "Save White-Label",
    "company.aboutWhiteLabel": "About White-Label",
    "company.wlInfo1": "- Applies only to the PDF generated for this company.",
    "company.wlInfo2":
      "- The uploaded logo goes in the cover footer; the default shield and watermark are no longer shown.",
    "company.wlInfo3":
      "- If disabled, the report goes back to using the default branding.",
    "company.wlLoadError": "Failed to load white-label configuration.",
    "company.wlSaveError": "Failed to save white-label configuration.",
    "company.wlSaveSuccess": "White-label configuration saved successfully.",
    "company.logoUploadError": "Failed to upload the logo.",
    "company.logoRemoveError": "Failed to remove the logo.",
    "company.logoUploadSuccess": "Logo uploaded and adjusted successfully.",

    // Password policy tab
    "company.passwordPolicy": "Password Policy",
    "company.passwordPolicySubtitle":
      "Configuration specific to this company. Takes precedence over the system policy.",
    "company.minLength": "Minimum Length",
    "company.minLengthHelp": "Minimum number of characters (8-40).",
    "company.requireUppercase": "Require uppercase letter",
    "company.requireUppercaseDesc":
      "The password must contain at least one uppercase letter (A-Z).",
    "company.requireLowercase": "Require lowercase letter",
    "company.requireLowercaseDesc":
      "The password must contain at least one lowercase letter (a-z).",
    "company.requireSpecial": "Require special character",
    "company.requireSpecialDesc":
      "The password must contain at least one special character (!@#$%...).",
    "company.blacklistWords": "Blocked Words",
    "company.blacklistWordsHelp": "Words that cannot be contained in the password.",
    "company.blacklistPlaceholder": "e.g. admin",
    "company.noBlacklist": "No blocked words.",
    "company.savePolicy": "Save Policy",
    "company.aboutPolicy": "About the Company Policy",
    "company.policyInfo1":
      "- This policy applies only to users linked to this company.",
    "company.policyInfo2": "- Takes precedence over the general system policy.",
    "company.policyInfo3": "- If not configured, the system policy will be used.",
    "company.policySaveSuccess": "Password policy saved successfully.",
    "company.policySaveError": "Failed to save password policy.",

    // Pentest types (list)
    "pentestType.title": "Test Types",
    "pentestType.subtitle":
      "Manage the penetration test types and their frameworks.",
    "pentestType.new": "New Type",
    "pentestType.empty": "No test types registered.",
    "pentestType.deleteTitle": "Delete test type?",
    "pentestType.deletePrefix": "Are you sure you want to delete ",
    "pentestType.noFramework": "No framework",
    "pentestType.blueTeam": "Blue Team",
    "pentestType.active": "Active",
    "pentestType.inactive": "Inactive",
    "pentestType.testsCount": "{count} tests",
    "pentestType.slug": "Slug",
    "pentestType.color": "Color",
    "pentestType.frameworks": "Frameworks",
    "pentestType.tests": "Tests",

    // Pentest type form
    "pentestType.loadError": "Failed to load test type.",
    "pentestType.saveError": "Failed to save test type.",
    "pentestType.editTitle": "Edit Test Type",
    "pentestType.newTitle": "New Test Type",
    "pentestType.editSubtitle": "Change the test type's data.",
    "pentestType.newSubtitle": "Fill in the data to register a new test type.",
    "pentestType.namePlaceholder": "e.g. Web Application",
    "pentestType.slugPlaceholder": "e.g. web",
    "pentestType.description": "Description",
    "pentestType.descriptionPlaceholder": "Optional description",
    "pentestType.frameworksHelp":
      "Select the frameworks supported by this test type.",
    "pentestType.noFrameworkAvailable": "No frameworks available.",
    "pentestType.blueTeamHelp":
      "When enabled, tests of this type allow registering and linking Blue Team members.",
    "pentestType.colorBlue": "Blue",
    "pentestType.colorPurple": "Purple",
    "pentestType.colorOrange": "Orange",
    "pentestType.colorCyan": "Cyan",
    "pentestType.colorRose": "Rose",
  },
  "pt-br": {
    // Companies (list)
    "company.title": "Empresas",
    "company.subtitle": "Gerencie as empresas cadastradas no sistema.",
    "company.new": "Nova Empresa",
    "company.empty": "Nenhuma empresa cadastrada.",
    "company.cnpj": "CNPJ",
    "company.deleteTitle": "Excluir empresa?",
    "company.deleteConfirmPrefix": "Tem certeza que deseja excluir ",

    // Company form (header)
    "company.editTitle": "Editar Empresa",
    "company.editSubtitle": "Altere os dados e configurações da empresa.",
    "company.newSubtitle": "Preencha os dados para cadastrar uma nova empresa.",

    // Company form (tabs)
    "company.tabData": "Dados",
    "company.tabPentests": "Testes",
    "company.tabWhiteLabel": "White-Label",
    "company.tabPasswordPolicy": "Política de Senha",

    // Company form (Data tab)
    "company.namePlaceholder": "Nome da empresa",
    "company.reportLanguage": "Idioma do relatório",
    "company.reportLanguageHelp":
      "Idioma dos textos fixos do relatório e da geração de textos por IA.",
    "company.reportTheme": "Tema do relatório (PDF)",
    "company.reportThemeDefault": "Tema padrão do sistema",
    "company.themeDefaultSuffix": " (padrão)",
    "company.reportThemeHelp":
      "Aparência (cores, capa, cabeçalho) do PDF. Em branco usa o tema padrão do sistema.",
    "company.loadError": "Erro ao carregar empresa.",
    "company.cnpjInvalid": "CNPJ inválido.",
    "company.saveError": "Erro ao salvar empresa.",

    // Company form (Tests tab)
    "company.noPentests": "Nenhum teste de invasão cadastrado para esta empresa.",
    "company.pentestType": "Tipo",
    "company.period": "Período",
    "company.members": "Membros",
    "company.blueTeam": "Blue Team",
    "company.active": "Ativo",
    "company.inactive": "Inativo",
    "company.open": "Abrir",
    "company.merge": "Merge",

    // Merge modal
    "company.mergeTitle": "Merge de testes",
    "company.mergeDestination": "Destino: ",
    "company.mergeSelectSource":
      "Selecione o teste de origem. Todos os dados serão migrados para este teste e o teste de origem será excluído.",
    "company.mergeSelectPlaceholder": "Selecionar teste de origem...",
    "company.mergeWarningPrefix": "O teste ",
    "company.mergeWarningSuffix":
      " será excluído após o merge. Esta ação não pode ser desfeita.",
    "company.merging": "Mesclando...",
    "company.mergeConfirm": "Confirmar merge",

    // Delete pentest modal
    "company.deletePentestTitle": "Excluir teste?",
    "company.deletePentestSuffix": "? Esta ação não pode ser desfeita.",
    "company.deleting": "Excluindo...",

    // White-Label tab
    "company.whiteLabel": "White-Label",
    "company.whiteLabelSubtitle":
      "Substitui a logo e o nome da consultoria no PDF do relatório.",
    "company.reportLogo": "Logo do relatório",
    "company.logoHelp":
      "A imagem é recortada, redimensionada e convertida em PNG com fundo transparente no tamanho adequado para a capa. Formatos aceitos: PNG, JPG, GIF, BMP ou WEBP, até 5 MB.",
    "company.noLogo": "Nenhuma logo enviada",
    "company.replaceLogo": "Substituir",
    "company.uploadLogo": "Enviar logo",
    "company.processingImage": "Processando imagem...",
    "company.reportName": "Nome no relatório",
    "company.consultancyNamePlaceholder": "Nome da consultoria",
    "company.reportNameHelp":
      "Aparece no rodapé de confidencialidade e nas partes interessadas, no lugar do nome padrão do sistema.",
    "company.enableWhiteLabel": "Ativar white-label",
    "company.enableWhiteLabelDesc":
      "Exige uma logo enviada e um nome preenchido.",
    "company.saveWhiteLabel": "Salvar White-Label",
    "company.aboutWhiteLabel": "Sobre o White-Label",
    "company.wlInfo1": "- Aplica-se somente ao PDF gerado para esta empresa.",
    "company.wlInfo2":
      "- A logo enviada entra no rodapé da capa; o escudo e a marca d'água padrão deixam de ser exibidos.",
    "company.wlInfo3":
      "- Se desativado, o relatório volta a usar a marca padrão.",
    "company.wlLoadError": "Erro ao carregar configuração de white-label.",
    "company.wlSaveError": "Erro ao salvar configuração de white-label.",
    "company.wlSaveSuccess": "Configuração de white-label salva com sucesso.",
    "company.logoUploadError": "Erro ao enviar a logo.",
    "company.logoRemoveError": "Erro ao remover a logo.",
    "company.logoUploadSuccess": "Logo enviada e ajustada com sucesso.",

    // Password policy tab
    "company.passwordPolicy": "Política de Senha",
    "company.passwordPolicySubtitle":
      "Configuração específica para esta empresa. Tem precedência sobre a política do sistema.",
    "company.minLength": "Comprimento Mínimo",
    "company.minLengthHelp": "Número mínimo de caracteres (8-40).",
    "company.requireUppercase": "Exigir letra maiúscula",
    "company.requireUppercaseDesc":
      "A senha deve conter ao menos uma letra maiúscula (A-Z).",
    "company.requireLowercase": "Exigir letra minúscula",
    "company.requireLowercaseDesc":
      "A senha deve conter ao menos uma letra minúscula (a-z).",
    "company.requireSpecial": "Exigir caractere especial",
    "company.requireSpecialDesc":
      "A senha deve conter ao menos um caractere especial (!@#$%...).",
    "company.blacklistWords": "Palavras Bloqueadas",
    "company.blacklistWordsHelp": "Palavras que não podem estar contidas na senha.",
    "company.blacklistPlaceholder": "Ex: admin",
    "company.noBlacklist": "Nenhuma palavra bloqueada.",
    "company.savePolicy": "Salvar Política",
    "company.aboutPolicy": "Sobre a Política da Empresa",
    "company.policyInfo1":
      "- Esta política se aplica apenas a usuários vinculados a esta empresa.",
    "company.policyInfo2": "- Tem precedência sobre a política geral do sistema.",
    "company.policyInfo3":
      "- Se não configurada, a política do sistema será utilizada.",
    "company.policySaveSuccess": "Política de senha salva com sucesso.",
    "company.policySaveError": "Erro ao salvar política de senha.",

    // Pentest types (list)
    "pentestType.title": "Tipos de Teste",
    "pentestType.subtitle":
      "Gerencie os tipos de teste de invasão e seus frameworks.",
    "pentestType.new": "Novo Tipo",
    "pentestType.empty": "Nenhum tipo de teste cadastrado.",
    "pentestType.deleteTitle": "Excluir tipo de teste?",
    "pentestType.deletePrefix": "Tem certeza que deseja excluir ",
    "pentestType.noFramework": "Nenhum framework",
    "pentestType.blueTeam": "Blue Team",
    "pentestType.active": "Ativo",
    "pentestType.inactive": "Inativo",
    "pentestType.testsCount": "{count} testes",
    "pentestType.slug": "Slug",
    "pentestType.color": "Cor",
    "pentestType.frameworks": "Frameworks",
    "pentestType.tests": "Testes",

    // Pentest type form
    "pentestType.loadError": "Erro ao carregar tipo de teste.",
    "pentestType.saveError": "Erro ao salvar tipo de teste.",
    "pentestType.editTitle": "Editar Tipo de Teste",
    "pentestType.newTitle": "Novo Tipo de Teste",
    "pentestType.editSubtitle": "Altere os dados do tipo de teste.",
    "pentestType.newSubtitle":
      "Preencha os dados para cadastrar um novo tipo de teste.",
    "pentestType.namePlaceholder": "Ex: Web Application",
    "pentestType.slugPlaceholder": "Ex: web",
    "pentestType.description": "Descrição",
    "pentestType.descriptionPlaceholder": "Descrição opcional",
    "pentestType.frameworksHelp":
      "Selecione os frameworks suportados por este tipo de teste.",
    "pentestType.noFrameworkAvailable": "Nenhum framework disponível.",
    "pentestType.blueTeamHelp":
      "Quando habilitado, testes deste tipo permitem cadastro e vínculo de membros no time Blue Team.",
    "pentestType.colorBlue": "Azul",
    "pentestType.colorPurple": "Roxo",
    "pentestType.colorOrange": "Laranja",
    "pentestType.colorCyan": "Ciano",
    "pentestType.colorRose": "Rosa",
  },
};

export default company;
