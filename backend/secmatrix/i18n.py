"""Tradução de textos voltados ao usuário (API e e-mails).

Portado da estrutura de idioma do base-project. Regras:

* **EN é o idioma de FALLBACK do catálogo**: uma chave sem tradução no idioma
  ativo cai para EN — nunca para outro idioma nem para a chave crua (se a chave
  também não existir em EN, devolve o ``default`` recebido, e só então a chave).
  Toda chave adicionada em pt-br precisa existir em EN.
* Não confunda o FALLBACK do catálogo (``DEFAULT_LANGUAGE`` = 'en', constante de
  código) com o PADRÃO DO SISTEMA (``settings.DEFAULT_LANGUAGE``, configurável
  por deploy, hoje 'pt-br'): o padrão do sistema é o último degrau da detecção
  da tela de login (ver ``language_for_request``), servido pelo
  ``AuthConfigView``; o fallback do catálogo é o que garante que toda chave
  sempre resolve.
* O idioma efetivo de um usuário vem da preferência dele -> idioma da Company
  (``report_language``) -> padrão do sistema (ver ``User.effective_language``).

Catálogos são dicionários planos com chaves em ``dominio.item``.
"""

#: Fallback do CATÁLOGO: idioma em que toda chave existe. NÃO é o padrão do
#: sistema (esse é ``settings.DEFAULT_LANGUAGE``, configurável por deploy).
DEFAULT_LANGUAGE = 'en'
SUPPORTED_LANGUAGES = ('en', 'pt-br')

CATALOGS = {
    'en': {
        # Erros genéricos de autorização / autenticação
        'error.notAuthenticated': 'Not authenticated.',
        'error.accessDenied': 'Access denied.',
        'error.invalidCredentials': 'Invalid credentials.',
        'error.notFound': 'Not found.',
        'error.generic': 'Something went wrong. Please try again.',

        # Fluxo de login (3 etapas: e-mail -> MFA -> senha)
        'auth.invalidSession': 'Invalid session.',
        'auth.mfaNotCompleted': 'MFA step not completed.',
        'auth.accountLocked': 'Account temporarily locked. Please try again later.',
        'auth.wrongPassword': 'Incorrect password.',
        'auth.invalidMfaCode': 'Invalid verification code.',
        'auth.emailRequired': 'E-mail is required.',

        # Troca de senha
        'password.changeFailed': 'Could not change the password.',
        'password.mismatch': 'The passwords do not match.',

        # Preferência do próprio usuário (/api/auth/me/)
        'me.languageRequired': 'Language is required.',
        'me.languageInvalid': 'Unsupported language.',

        # Tokens de acesso pessoal (PAT) / integração
        'integration.tokenRequired': 'Missing access token.',
        'integration.tokenInvalid': 'Invalid or disabled access token.',
        'integration.notAllowed': 'This token is not allowed to use this endpoint.',

        # E-mails
        'email.greeting': 'Hello, {name},',
        'email.footer.copyright': '© {year} {brand}. All rights reserved.',
        'email.footer.automatic': 'This is an automatic message — please do not reply.',
    },
    'pt-br': {
        'error.notAuthenticated': 'Não autenticado.',
        'error.accessDenied': 'Acesso negado.',
        'error.invalidCredentials': 'Credenciais inválidas.',
        'error.notFound': 'Não encontrado.',
        'error.generic': 'Algo deu errado. Tente novamente.',

        'auth.invalidSession': 'Sessão inválida.',
        'auth.mfaNotCompleted': 'Etapa de MFA não concluída.',
        'auth.accountLocked': 'Conta temporariamente bloqueada. Tente novamente mais tarde.',
        'auth.wrongPassword': 'Senha incorreta.',
        'auth.invalidMfaCode': 'Código de verificação inválido.',
        'auth.emailRequired': 'E-mail é obrigatório.',

        'password.changeFailed': 'Não foi possível alterar a senha.',
        'password.mismatch': 'As senhas não conferem.',

        'me.languageRequired': 'Idioma é obrigatório.',
        'me.languageInvalid': 'Idioma não suportado.',

        'integration.tokenRequired': 'Token de acesso ausente.',
        'integration.tokenInvalid': 'Token de acesso inválido ou desabilitado.',
        'integration.notAllowed': 'Este token não tem permissão para usar este endpoint.',

        'email.greeting': 'Olá, {name},',
        'email.footer.copyright': '© {year} {brand}. Todos os direitos reservados.',
        'email.footer.automatic': 'Esta é uma mensagem automática — não responda.',
    },
}


def normalize_language(value):
    """Normaliza um código de idioma para um dos suportados; senão, EN."""
    lang = (value or '').strip().lower().replace('_', '-')
    if lang in SUPPORTED_LANGUAGES:
        return lang
    # 'pt', 'pt-PT', 'pt-br-x' -> pt-br; 'en-US' -> en; qualquer outro -> EN
    base = lang.split('-')[0]
    if base == 'pt':
        return 'pt-br'
    if base == 'en':
        return 'en'
    return DEFAULT_LANGUAGE


def translate(key, language=None, default=None, **params):
    """Traduz ``key`` no idioma dado, com fallback obrigatório para EN."""
    lang = normalize_language(language)
    text = CATALOGS.get(lang, {}).get(key)
    if text is None:
        text = CATALOGS[DEFAULT_LANGUAGE].get(key)
    if text is None:
        text = default if default is not None else key
    if params:
        try:
            return text.format(**params)
        except (KeyError, IndexError):
            return text
    return text


# Alias curto, no mesmo espírito do t() do frontend.
t = translate


def language_for(user):
    """Idioma efetivo de um usuário (preferência -> Company -> padrão)."""
    if user is None or not getattr(user, 'is_authenticated', False):
        return system_default_language()
    return normalize_language(getattr(user, 'effective_language', None))


def system_default_language():
    """Padrão do sistema (configurável por deploy, ``settings.DEFAULT_LANGUAGE``).

    É o último degrau da detecção da tela de login. Diferente do fallback do
    catálogo (``DEFAULT_LANGUAGE`` = 'en'), que apenas garante que toda chave
    resolve.
    """
    from django.conf import settings

    return normalize_language(
        getattr(settings, 'DEFAULT_LANGUAGE', '') or DEFAULT_LANGUAGE)


#: Cookie de longa duração com o último idioma usado.
#:
#: É o que faz a escolha sobreviver ao logout: sem ele, quem trocou para
#: português volta a ver a tela de login no padrão do sistema na visita
#: seguinte.
#:
#: **Ao forkar:** renomeie aqui E em `frontend/src/lib/language.js`. O nome
#: está repetido de propósito — o frontend precisa dele antes de qualquer
#: chamada à API, para escolher o idioma da tela de login sem esperar a rede.
LANGUAGE_COOKIE_NAME = 'secmatrix_ln'
#: Um ano. É preferência, não sessão.
LANGUAGE_COOKIE_MAX_AGE = 365 * 24 * 60 * 60


def _country_language(country):
    """Idioma sugerido pelo país de origem (Cloudflare `Cf-Ipcountry`). Só BR
    hoje -> pt-br; os demais não forçam idioma (caem no navegador). Espelha
    `COUNTRY_LANGUAGE` no front (frontend/src/lib/language.js)."""
    return 'pt-br' if str(country or '').strip().upper() == 'BR' else None


def _country_from_request(request):
    """Lê o país de origem do header configurável (settings.GEO_COUNTRY_HEADER,
    ex.: `Cf-Ipcountry`). O nome muda conforme a borda/CDN na frente, então não
    é fixo; o mesmo campo é usado pelo nginx para injetar o data-cf-country."""
    from django.conf import settings

    header = (getattr(settings, 'GEO_COUNTRY_HEADER', 'Cf-Ipcountry')
              or 'Cf-Ipcountry').strip()
    meta_key = 'HTTP_' + header.upper().replace('-', '_')
    return request.META.get(meta_key)


def language_for_request(request):
    """Idioma da requisição, quando ainda não há conta:

        conta -> cookie -> país de origem (Cloudflare `Cf-Ipcountry`)
        -> Accept-Language -> padrão do sistema

    O cookie vem antes de tudo porque é uma escolha EXPLÍCITA de quem usa o
    sistema. Sem cookie, o país de origem decide (quem acessa do Brasil lê em
    português mesmo com o aparelho em inglês); só então vale o navegador
    (configuração do aparelho) e, por fim, o padrão do sistema. Espelha a
    resolução do front (lib/language.js).
    """
    user = getattr(request, 'user', None)
    if user is not None and getattr(user, 'is_authenticated', False):
        return language_for(user)

    cookie = (request.COOKIES.get(LANGUAGE_COOKIE_NAME) or '').strip()
    if cookie:
        # Só aceita o cookie quando ele de fato nomeia um idioma suportado: um
        # valor editado à mão não pode travar a detecção no primeiro degrau.
        if cookie.lower().replace('_', '-') in SUPPORTED_LANGUAGES:
            return normalize_language(cookie)

    from_country = _country_language(_country_from_request(request))
    if from_country:
        return from_country

    header = request.META.get('HTTP_ACCEPT_LANGUAGE')
    if header:
        return normalize_language(header.split(',')[0])

    return system_default_language()


def set_language_cookie(response, language):
    """Carimba o idioma na resposta. Chame no login e ao trocar a preferência.

    `httponly=False` de propósito: o frontend LÊ este cookie para escolher o
    idioma da tela de login antes de falar com a API. O valor não é segredo —
    é o nome de um idioma.
    """
    from django.conf import settings

    response.set_cookie(
        LANGUAGE_COOKIE_NAME,
        normalize_language(language),
        max_age=LANGUAGE_COOKIE_MAX_AGE,
        path='/',
        secure=bool(getattr(settings, 'SESSION_COOKIE_SECURE', False)),
        httponly=False,
        samesite='Lax',
    )
    return response


def tr(request, key, default=None, **params):
    """Traduz no idioma da requisição — atalho para uso dentro das views."""
    return translate(key, language_for_request(request), default=default, **params)
