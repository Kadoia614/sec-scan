// Catálogo: telas de administração (Configurações, ChatGPT, API Docs, MCP
// Docs). EN é o fallback: toda chave existe em EN. Chaves planas, namespace
// por ponto. Prefixos: settings. chatgpt. apiDocs. mcpDocs.
const admin = {
  en: {
    // ----- Settings (Configurações Gerais) -----
    "settings.title": "General settings",
    "settings.subtitle": "Configure the system's general parameters",
    "settings.loading": "Loading...",
    "settings.saveButton": "Save settings",
    "settings.saving": "Saving...",
    "settings.saveSuccess": "Settings saved successfully.",
    "settings.saveError": "Error saving settings.",
    "settings.uploadSuccess": "{name} uploaded successfully.",
    "settings.uploadError": "Error uploading file.",

    "settings.appearance": "Appearance",
    "settings.appearanceDesc":
      "Customize the logo, favicon, logo alignment and the color of the selected item in the sidebar",
    "settings.logoLabel": "System logo",
    "settings.logoPreviewAlt": "Logo preview",
    "settings.noLogo": "No logo",
    "settings.uploadFile": "Upload file",
    "settings.logoFormats": "SVG, PNG, JPG, GIF or WEBP. Stored on the server.",
    "settings.logoAlignment": "Logo alignment",
    "settings.alignLeft": "Left",
    "settings.alignCenter": "Centered",
    "settings.alignRight": "Right",
    "settings.activeColor": "Selected item color (sidebar)",
    "settings.activeColorHint": "Applies only to the selected sidebar item.",
    "settings.faviconLabel": "Favicon (tab icon)",
    "settings.faviconPreviewAlt": "Favicon preview",
    "settings.faviconNone": "None",
    "settings.faviconFormats": "ICO, PNG, SVG or GIF. Stored on the server.",
    "settings.infoFilesPrefix": "• Uploaded files are stored at",
    "settings.infoFilesSuffix": "on the server.",
    "settings.infoUrl":
      "• You can provide an external URL or upload a file — the upload takes precedence.",
    "settings.infoApplyPrefix":
      "• URL/color/alignment changes are applied when you click",
    "settings.infoApplySuffix": "; uploads are applied immediately.",

    "settings.passwordPolicy": "Password Policy",
    "settings.passwordPolicyDesc":
      "Configure the minimum password requirements for all system users",
    "settings.minLength": "Minimum Length",
    "settings.minLengthHint": "Minimum number of characters (8-40).",
    "settings.requireUppercase": "Require uppercase letter",
    "settings.requireUppercaseHint":
      "The password must contain at least one uppercase letter (A-Z).",
    "settings.requireLowercase": "Require lowercase letter",
    "settings.requireLowercaseHint":
      "The password must contain at least one lowercase letter (a-z).",
    "settings.requireSpecial": "Require special character",
    "settings.requireSpecialHint":
      "The password must contain at least one special character (!@#$%...).",
    "settings.blacklistWords": "Blocked Words",
    "settings.blacklistHint":
      "Words that cannot be contained in the password (case-insensitive check).",
    "settings.blacklistPlaceholder": "e.g. admin",
    "settings.noBlockedWords": "No blocked words.",
    "settings.aboutPolicy": "About the Password Policy",
    "settings.aboutPolicy1":
      "- This is the system's default policy, applied to all users.",
    "settings.aboutPolicy2":
      "- Companies can configure their own policies that take precedence over this one.",
    "settings.aboutPolicy3":
      "- The blacklist check is case-insensitive (admin = Admin = ADMIN).",
    "settings.aboutPolicy4":
      "- Changes apply only to new passwords; existing passwords are not affected.",

    // ----- ChatGPT settings -----
    "chatgpt.subtitle":
      "Configure the integration with the ChatGPT API for text generation",
    "chatgpt.loading": "Loading...",
    "chatgpt.saveButton": "Save settings",
    "chatgpt.saving": "Saving...",
    "chatgpt.saveSuccess": "Settings saved successfully.",
    "chatgpt.saveError": "Error saving settings.",
    "chatgpt.apiConfig": "API Configuration",
    "chatgpt.apiConfigDesc": "OpenAI API connection details",
    "chatgpt.apiKeyLabel": "API Key",
    "chatgpt.apiKeyHint":
      "Your OpenAI API key. Get it at platform.openai.com",
    "chatgpt.model": "Model",
    "chatgpt.modelHint": "ChatGPT model to be used.",
    "chatgpt.temperature": "Temperature",
    "chatgpt.temperatureHint":
      "Response creativity (0 = precise, 2 = creative).",
    "chatgpt.maxTokens": "Maximum Tokens",
    "chatgpt.maxTokensHint": "Token limit in the response (256-16384).",
    "chatgpt.promptDesc":
      "Instruction sent to the AI for generating the report texts",
    "chatgpt.promptLabel": "System Prompt",
    "chatgpt.promptPlaceholder": "Instruction for the AI...",
    "chatgpt.promptHint":
      "This prompt is sent as a system instruction. The test data (activities, evidence, current texts) is sent automatically as user content.",
    "chatgpt.howItWorks": "How it works",
    "chatgpt.how1Prefix": "- The",
    "chatgpt.how1Btn": "\"Generate texts with AI\"",
    "chatgpt.how1Suffix":
      "button on the test edit screen sends the test data to the ChatGPT API.",
    "chatgpt.how2":
      "- The AI analyzes the existing activities, findings and texts and generates/improves the texts of the report sections.",
    "chatgpt.how3":
      "- The generated texts are saved automatically in the Overview, Context and Scope, Methodology, Improvement Observations and Final Considerations fields.",
    "chatgpt.how4":
      "- After generation, you can review and adjust the texts before generating the final report.",
    "chatgpt.how5":
      "- The API Key is stored securely and used only to communicate with OpenAI.",

    // ----- API Docs -----
    "apiDocs.swaggerError": "Error loading the Swagger interface.",
    "apiDocs.loadError": "Error loading the API documentation.",

    // ----- MCP Docs -----
    "mcpDocs.copied": "Copied",
    "mcpDocs.subtitle":
      "Connect AI agents (Claude, ChatGPT and others) to SecMatrix via MCP (Model Context Protocol). Access is 100% authenticated and respects exactly your user's permissions.",
    "mcpDocs.credentials": "Your credentials",
    "mcpDocs.credDesc1": "Authentication uses the ",
    "mcpDocs.credApiCreds": "same API credentials",
    "mcpDocs.credDesc2": ": the",
    "mcpDocs.credDesc3": "is your user ID and the",
    "mcpDocs.credDesc4":
      "is a Personal Access Token (PAT). Create a token on the page",
    "mcpDocs.credProfileLink": "Profile → Access tokens",
    "mcpDocs.credDesc5": "— use a ",
    "mcpDocs.credWrite": "write",
    "mcpDocs.credDesc6": " token to allow changes, or",
    "mcpDocs.credReadOnly": " read-only",
    "mcpDocs.credDesc7": " to only query.",
    "mcpDocs.endpointMcp": "MCP Endpoint",
    "mcpDocs.tokenEndpoint": "Token endpoint (OAuth)",
    "mcpDocs.clientIdLabel": "client_id (your user id)",
    "mcpDocs.clientSecretValue": "<your Personal Access Token>",

    "mcpDocs.howAuth": "How authentication works",
    "mcpDocs.authDiscoveryLabel": "Automatic discovery:",
    "mcpDocs.authDiscovery1":
      "an unauthenticated call to the MCP endpoint responds",
    "mcpDocs.authDiscovery2": "with a",
    "mcpDocs.authDiscovery3": "header pointing to the OAuth metadata (",
    "mcpDocs.authDiscovery4": " and ",
    "mcpDocs.authDiscovery5":
      "). Compatible clients discover everything on their own.",
    "mcpDocs.authExchangeLabel": "Credential exchange:",
    "mcpDocs.authExchange1": "the client sends",
    "mcpDocs.authExchange3":
      ") to the token endpoint and receives a",
    "mcpDocs.authExchange4":
      "Bearer. No client pre-registration required.",
    "mcpDocs.authShortcutLabel": "Shortcut (fixed header):",
    "mcpDocs.authShortcut1":
      "clients that accept a fixed header can send their own PAT as",
    "mcpDocs.authShortcut2": "directly, without the exchange step.",

    "mcpDocs.claudeCodeDesc": "Simplest way — PAT as a Bearer header:",
    "mcpDocs.desktopDesc1": "In",
    "mcpDocs.desktopDesc2":
      ", provide the MCP server URL. When it asks for OAuth authentication, use your",
    "mcpDocs.desktopDesc3": "and the PAT as",
    "mcpDocs.mcpServerUrl": "MCP server URL",
    "mcpDocs.desktopManual": "Alternatively, for manual configuration via",
    "mcpDocs.chatgptDesc1": "In",
    "mcpDocs.chatgptDesc2":
      "(developer mode / custom connectors), provide the MCP URL and select OAuth authentication. Use the",
    "mcpDocs.chatgptDesc3": "and the PAT as",
    "mcpDocs.otherClients": "Other clients / manual token",
    "mcpDocs.otherDesc":
      "To obtain an access token manually (client_credentials grant):",
    "mcpDocs.respDesc1": "The response returns",
    "mcpDocs.respDesc2": "(Bearer) and",
    "mcpDocs.respDesc3": ". Use it in the",
    "mcpDocs.respDesc4": "header of the calls to the MCP endpoint.",

    "mcpDocs.exposed": "What the agent can access",
    "mcpDocs.exposedDesc":
      "The MCP exposes the same API actions, limited to the resources below and always with your user's permissions:",
    "mcpDocs.exposedCompanies": "✅ Companies",
    "mcpDocs.exposedTests": "✅ Tests",
    "mcpDocs.exposedActivities": "✅ Activities (and evidence)",
    "mcpDocs.exposedTestTypes": "✅ Test types",
    "mcpDocs.exposedReports": "✅ Reports (PDF / PPTX)",
    "mcpDocs.exposedFrameworks": "✅ Frameworks",
    "mcpDocs.exposedThemes": "✅ Report themes",
    "mcpDocs.readOnly": "(read-only)",

    "mcpDocs.security": "Security",
    "mcpDocs.sec1a": "Tokens ",
    "mcpDocs.sec1Strong": "read-only",
    "mcpDocs.sec1b":
      " only see read tools; write actions require a write token.",
    "mcpDocs.sec2a": "The agent inherits ",
    "mcpDocs.sec2Strong": "exactly",
    "mcpDocs.sec2b":
      " your user's permissions — it sees nothing beyond what you already see in the application.",
    "mcpDocs.sec3Strong": "It is not possible",
    "mcpDocs.sec3b":
      " to access user management, ChatGPT settings or the Backup system via MCP.",
    "mcpDocs.sec4":
      "Revoke a token at any time under Profile → Access tokens.",
  },
  "pt-br": {
    // ----- Settings (Configurações Gerais) -----
    "settings.title": "Configurações Gerais",
    "settings.subtitle": "Configure os parâmetros gerais do sistema",
    "settings.loading": "Carregando...",
    "settings.saveButton": "Salvar Configurações",
    "settings.saving": "Salvando...",
    "settings.saveSuccess": "Configurações salvas com sucesso.",
    "settings.saveError": "Erro ao salvar configurações.",
    "settings.uploadSuccess": "{name} enviado com sucesso.",
    "settings.uploadError": "Erro ao enviar arquivo.",

    "settings.appearance": "Aparência",
    "settings.appearanceDesc":
      "Personalize a logo, o favicon, o alinhamento da logo e a cor do item selecionado no menu lateral",
    "settings.logoLabel": "Logo do sistema",
    "settings.logoPreviewAlt": "Prévia da logo",
    "settings.noLogo": "Sem logo",
    "settings.uploadFile": "Enviar arquivo",
    "settings.logoFormats": "SVG, PNG, JPG, GIF ou WEBP. Salvo no servidor.",
    "settings.logoAlignment": "Alinhamento da logo",
    "settings.alignLeft": "Esquerda",
    "settings.alignCenter": "Centralizada",
    "settings.alignRight": "Direita",
    "settings.activeColor": "Cor do item selecionado (menu lateral)",
    "settings.activeColorHint":
      "Aplica-se somente ao item selecionado da barra lateral.",
    "settings.faviconLabel": "Favicon (ícone da aba)",
    "settings.faviconPreviewAlt": "Prévia do favicon",
    "settings.faviconNone": "Sem",
    "settings.faviconFormats": "ICO, PNG, SVG ou GIF. Salvo no servidor.",
    "settings.infoFilesPrefix": "• Arquivos enviados ficam em",
    "settings.infoFilesSuffix": "no servidor.",
    "settings.infoUrl":
      "• Você pode informar uma URL externa ou enviar um arquivo — o upload tem precedência.",
    "settings.infoApplyPrefix":
      "• As alterações de URL/cor/alinhamento são aplicadas ao clicar em",
    "settings.infoApplySuffix": "; uploads são aplicados na hora.",

    "settings.passwordPolicy": "Política de Senha",
    "settings.passwordPolicyDesc":
      "Configure os requisitos mínimos de senha para todos os usuários do sistema",
    "settings.minLength": "Comprimento Mínimo",
    "settings.minLengthHint": "Número mínimo de caracteres (8-40).",
    "settings.requireUppercase": "Exigir letra maiúscula",
    "settings.requireUppercaseHint":
      "A senha deve conter ao menos uma letra maiúscula (A-Z).",
    "settings.requireLowercase": "Exigir letra minúscula",
    "settings.requireLowercaseHint":
      "A senha deve conter ao menos uma letra minúscula (a-z).",
    "settings.requireSpecial": "Exigir caractere especial",
    "settings.requireSpecialHint":
      "A senha deve conter ao menos um caractere especial (!@#$%...).",
    "settings.blacklistWords": "Palavras Bloqueadas",
    "settings.blacklistHint":
      "Palavras que não podem estar contidas na senha (verificação case-insensitive).",
    "settings.blacklistPlaceholder": "Ex: admin",
    "settings.noBlockedWords": "Nenhuma palavra bloqueada.",
    "settings.aboutPolicy": "Sobre a Política de Senha",
    "settings.aboutPolicy1":
      "- Esta é a política padrão do sistema, aplicada a todos os usuários.",
    "settings.aboutPolicy2":
      "- Empresas podem configurar políticas próprias que têm precedência sobre esta.",
    "settings.aboutPolicy3":
      "- A verificação de blacklist é case-insensitive (admin = Admin = ADMIN).",
    "settings.aboutPolicy4":
      "- Alterações se aplicam apenas a novas senhas; senhas existentes não são afetadas.",

    // ----- ChatGPT settings -----
    "chatgpt.subtitle":
      "Configure a integração com a API do ChatGPT para geração de textos",
    "chatgpt.loading": "Carregando...",
    "chatgpt.saveButton": "Salvar Configurações",
    "chatgpt.saving": "Salvando...",
    "chatgpt.saveSuccess": "Configurações salvas com sucesso.",
    "chatgpt.saveError": "Erro ao salvar configurações.",
    "chatgpt.apiConfig": "Configuração da API",
    "chatgpt.apiConfigDesc": "Dados de conexão com a API do OpenAI",
    "chatgpt.apiKeyLabel": "Chave da API (API Key)",
    "chatgpt.apiKeyHint":
      "Sua chave de API do OpenAI. Obtenha em platform.openai.com",
    "chatgpt.model": "Modelo",
    "chatgpt.modelHint": "Modelo do ChatGPT a ser utilizado.",
    "chatgpt.temperature": "Temperatura",
    "chatgpt.temperatureHint":
      "Criatividade da resposta (0 = preciso, 2 = criativo).",
    "chatgpt.maxTokens": "Máximo de Tokens",
    "chatgpt.maxTokensHint": "Limite de tokens na resposta (256-16384).",
    "chatgpt.promptDesc":
      "Instrução enviada à IA para geração dos textos do relatório",
    "chatgpt.promptLabel": "Prompt do Sistema",
    "chatgpt.promptPlaceholder": "Instrução para a IA...",
    "chatgpt.promptHint":
      "Este prompt é enviado como instrução de sistema. Os dados do teste (atividades, evidências, textos atuais) são enviados automaticamente como conteúdo do usuário.",
    "chatgpt.howItWorks": "Como funciona",
    "chatgpt.how1Prefix": "- O botão",
    "chatgpt.how1Btn": "\"Gerar textos por IA\"",
    "chatgpt.how1Suffix":
      "na tela de edição do teste envia os dados do teste para a API do ChatGPT.",
    "chatgpt.how2":
      "- A IA analisa as atividades, apontamentos e textos existentes e gera/melhora os textos das seções do relatório.",
    "chatgpt.how3":
      "- Os textos gerados são salvos automaticamente nos campos Overview, Contexto e Escopo, Metodologia, Observações de Melhoria e Considerações Finais.",
    "chatgpt.how4":
      "- Após a geração, você pode revisar e ajustar os textos antes de gerar o relatório final.",
    "chatgpt.how5":
      "- A API Key é armazenada de forma segura e utilizada apenas para comunicação com a OpenAI.",

    // ----- API Docs -----
    "apiDocs.swaggerError": "Erro ao carregar a interface Swagger.",
    "apiDocs.loadError": "Erro ao carregar a documentação da API.",

    // ----- MCP Docs -----
    "mcpDocs.copied": "Copiado",
    "mcpDocs.subtitle":
      "Conecte agentes de IA (Claude, ChatGPT e outros) ao SecMatrix via MCP (Model Context Protocol). O acesso é 100% autenticado e respeita exatamente as permissões do seu usuário.",
    "mcpDocs.credentials": "Suas credenciais",
    "mcpDocs.credDesc1": "A autenticação usa as ",
    "mcpDocs.credApiCreds": "mesmas credenciais da API",
    "mcpDocs.credDesc2": ": o",
    "mcpDocs.credDesc3": "é o seu ID de usuário e o",
    "mcpDocs.credDesc4":
      "é um Personal Access Token (PAT). Crie um token na página",
    "mcpDocs.credProfileLink": "Perfil → Tokens de acesso",
    "mcpDocs.credDesc5": "— use um token ",
    "mcpDocs.credWrite": "de escrita",
    "mcpDocs.credDesc6": " para permitir alterações, ou",
    "mcpDocs.credReadOnly": " somente leitura",
    "mcpDocs.credDesc7": " para apenas consultar.",
    "mcpDocs.endpointMcp": "Endpoint MCP",
    "mcpDocs.tokenEndpoint": "Token endpoint (OAuth)",
    "mcpDocs.clientIdLabel": "client_id (seu user id)",
    "mcpDocs.clientSecretValue": "<seu Personal Access Token>",

    "mcpDocs.howAuth": "Como a autenticação funciona",
    "mcpDocs.authDiscoveryLabel": "Descoberta automática:",
    "mcpDocs.authDiscovery1":
      "uma chamada não autenticada ao endpoint MCP responde",
    "mcpDocs.authDiscovery2": "com um cabeçalho",
    "mcpDocs.authDiscovery3": "apontando para os metadados OAuth (",
    "mcpDocs.authDiscovery4": " e ",
    "mcpDocs.authDiscovery5":
      "). Clientes compatíveis descobrem tudo sozinhos.",
    "mcpDocs.authExchangeLabel": "Troca de credenciais:",
    "mcpDocs.authExchange1": "o cliente envia",
    "mcpDocs.authExchange3": ") ao token endpoint e recebe um",
    "mcpDocs.authExchange4":
      "Bearer. Sem necessidade de pré-registro do cliente.",
    "mcpDocs.authShortcutLabel": "Atalho (header fixo):",
    "mcpDocs.authShortcut1":
      "clientes que aceitam um header fixo podem enviar o próprio PAT como",
    "mcpDocs.authShortcut2": "diretamente, sem o passo de troca.",

    "mcpDocs.claudeCodeDesc": "Forma mais simples — PAT como header Bearer:",
    "mcpDocs.desktopDesc1": "Em",
    "mcpDocs.desktopDesc2":
      ", informe a URL do servidor MCP. Quando pedir autenticação OAuth, use o seu",
    "mcpDocs.desktopDesc3": "e o PAT como",
    "mcpDocs.mcpServerUrl": "URL do servidor MCP",
    "mcpDocs.desktopManual": "Alternativamente, para configuração manual via",
    "mcpDocs.chatgptDesc1": "Em",
    "mcpDocs.chatgptDesc2":
      "(modo desenvolvedor / conectores personalizados), informe a URL do MCP e selecione autenticação OAuth. Use o",
    "mcpDocs.chatgptDesc3": "e o PAT como",
    "mcpDocs.otherClients": "Outros clientes / token manual",
    "mcpDocs.otherDesc":
      "Para obter um access token manualmente (grant client_credentials):",
    "mcpDocs.respDesc1": "A resposta traz",
    "mcpDocs.respDesc2": "(Bearer) e",
    "mcpDocs.respDesc3": ". Use-o no header",
    "mcpDocs.respDesc4": "das chamadas ao endpoint MCP.",

    "mcpDocs.exposed": "O que o agente pode acessar",
    "mcpDocs.exposedDesc":
      "O MCP expõe as mesmas ações da API, limitado aos recursos abaixo e sempre com as permissões do seu usuário:",
    "mcpDocs.exposedCompanies": "✅ Empresas",
    "mcpDocs.exposedTests": "✅ Testes",
    "mcpDocs.exposedActivities": "✅ Apontamentos (e evidências)",
    "mcpDocs.exposedTestTypes": "✅ Tipos de teste",
    "mcpDocs.exposedReports": "✅ Relatórios (PDF / PPTX)",
    "mcpDocs.exposedFrameworks": "✅ Frameworks",
    "mcpDocs.exposedThemes": "✅ Temas de relatório",
    "mcpDocs.readOnly": "(somente leitura)",

    "mcpDocs.security": "Segurança",
    "mcpDocs.sec1a": "Tokens ",
    "mcpDocs.sec1Strong": "somente leitura",
    "mcpDocs.sec1b":
      " só enxergam ferramentas de leitura; ações de escrita exigem um token de escrita.",
    "mcpDocs.sec2a": "O agente herda ",
    "mcpDocs.sec2Strong": "exatamente",
    "mcpDocs.sec2b":
      " as permissões do seu usuário — não vê nada além do que você já vê na aplicação.",
    "mcpDocs.sec3Strong": "Não",
    "mcpDocs.sec3b":
      " é possível acessar gerenciamento de usuários, configurações do ChatGPT ou o sistema de Backup via MCP.",
    "mcpDocs.sec4":
      "Revogue um token a qualquer momento em Perfil → Tokens de acesso.",
  },
};

export default admin;
