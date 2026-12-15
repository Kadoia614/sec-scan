"""
Management command to ingest OWASP Top 10 data for Web, API, and Mobile frameworks.

Usage:
    python manage.py ingest_owasp
    python manage.py ingest_owasp --framework web
    python manage.py ingest_owasp --framework api
    python manage.py ingest_owasp --framework mobile
    python manage.py ingest_owasp --clear
"""
import logging

from django.core.management.base import BaseCommand
from django.db import transaction

from secmatrix.models import Activity, Framework, OwaspItem

logger = logging.getLogger(__name__)


# When an edition renumbers its items (e.g. Web 2021 -> 2025), this maps each
# new owasp_id to the old owasp_id(s) it supersedes. The ingest reuses the
# first superseded row's primary key (so its finding links and test guides are
# preserved in place) and merges any others into it, re-linking their findings.
OWASP_ID_SUPERSEDES = {
    'A01:2025': ['A01:2021', 'A10:2021'],  # BAC absorbs SSRF
    'A02:2025': ['A05:2021'],
    'A03:2025': ['A06:2021'],              # Supply Chain expands Vuln. Components
    'A04:2025': ['A02:2021'],
    'A05:2025': ['A03:2021'],
    'A06:2025': ['A04:2021'],
    'A07:2025': ['A07:2021'],
    'A08:2025': ['A08:2021'],
    'A09:2025': ['A09:2021'],
    # A10:2025 (Mishandling of Exceptional Conditions) is new; no predecessor.
}


# ── OWASP Web Top 10 (2021) ───────────────────────────────────────

OWASP_WEB_FRAMEWORK = {
    'name': 'OWASP Top 10',
    'slug': 'owasp_web',
    'framework_type': 'owasp_web',
    'version': '2025',
    'description': (
        'O OWASP Top 10 e um documento de conscientizacao padrao para '
        'desenvolvedores e seguranca de aplicacoes web. Representa um amplo '
        'consenso sobre os riscos de seguranca mais criticos para aplicacoes web.'
    ),
    'url': 'https://top10.owasp.org/2025/',
}

# OWASP Top 10 for Web 2025 (eighth edition). Order follows the official
# 2025 matrix; SSRF (A10:2021) was folded into Broken Access Control and
# the former Vulnerable & Outdated Components (A06:2021) expanded into
# Software Supply Chain Failures. Two categories are new for 2025:
# Software Supply Chain Failures and Mishandling of Exceptional Conditions.
_WEB_BASE_2025 = 'https://top10.owasp.org/2025/'

OWASP_WEB_ITEMS = [
    {
        'owasp_id': 'A01:2025',
        'order': 1,
        'name': 'Broken Access Control',
        'name_pt': 'Controle de Acesso Quebrado',
        'url': _WEB_BASE_2025 + 'A01_2025-Broken_Access_Control/',
        'description': (
            'Access control enforces policy such that users cannot act outside of their '
            'intended permissions. Failures typically lead to unauthorized information disclosure, '
            'modification, or destruction of all data or performing a business function outside '
            'the user\'s limits. In the 2025 edition, Server-Side Request Forgery (SSRF) was '
            'rolled into this category, since coercing the server into issuing crafted requests '
            'is itself a failure to enforce access boundaries.'
        ),
        'description_pt': (
            'O controle de acesso aplica politicas para que os usuarios nao possam agir fora de '
            'suas permissoes pretendidas. Falhas normalmente levam a divulgacao nao autorizada de '
            'informacoes, modificacao ou destruicao de todos os dados, ou execucao de funcoes de '
            'negocio fora dos limites do usuario. Inclui violacoes do principio de menor privilegio, '
            'contorno de verificacoes de controle de acesso modificando a URL, estado interno da '
            'aplicacao ou pagina HTML, ou usando uma ferramenta de ataque para modificar requisicoes '
            'de API. Tambem inclui permitir a visualizacao ou edicao da conta de outra pessoa '
            'fornecendo seu identificador unico, acessar APIs sem controles de acesso para POST, '
            'PUT e DELETE, elevacao de privilegios e manipulacao de metadados como tokens JWT, '
            'cookies ou campos ocultos. Na edicao de 2025, a Falsificacao de Requisicao do Lado do '
            'Servidor (SSRF) foi incorporada a esta categoria, pois forcar o servidor a emitir '
            'requisicoes manipuladas e em si uma falha em aplicar limites de acesso.'
        ),
    },
    {
        'owasp_id': 'A02:2025',
        'order': 2,
        'name': 'Security Misconfiguration',
        'name_pt': 'Configuracao Incorreta de Seguranca',
        'url': _WEB_BASE_2025 + 'A02_2025-Security_Misconfiguration/',
        'description': (
            'The application might be vulnerable if it is missing appropriate security hardening, '
            'has improperly configured permissions, has unnecessary features enabled, uses default '
            'accounts, or has overly informative error handling. In 2025 this category climbed '
            'from fifth to second place as applications grow more configurable across cloud and '
            'on-premises stacks.'
        ),
        'description_pt': (
            'A aplicacao pode ser vulneravel se estiver sem o endurecimento de seguranca apropriado '
            'em qualquer parte da pilha de aplicacao, se tiver permissoes configuradas incorretamente '
            'em servicos de nuvem, se tiver recursos desnecessarios habilitados ou instalados, se '
            'contas padrao e suas senhas ainda estiverem habilitadas e inalteradas, se o tratamento '
            'de erros revelar rastreamentos de pilha ou outras mensagens de erro excessivamente '
            'informativas, ou se as configuracoes de seguranca nos servidores de aplicacao, '
            'frameworks e bibliotecas nao estiverem definidas para valores seguros. Em 2025 esta '
            'categoria subiu da quinta para a segunda posicao, a medida que as aplicacoes se tornam '
            'mais configuraveis em ambientes de nuvem e on-premises.'
        ),
    },
    {
        'owasp_id': 'A03:2025',
        'order': 3,
        'name': 'Software Supply Chain Failures',
        'name_pt': 'Falhas na Cadeia de Suprimentos de Software',
        'url': _WEB_BASE_2025 + 'A03_2025-Software_Supply_Chain_Failures/',
        'description': (
            'Software supply chain failures are breakdowns or compromises in the process of '
            'building, distributing, and updating software, often caused by vulnerabilities or '
            'malicious changes in third-party code, tools, or dependencies the system relies on. '
            'This expands the former Vulnerable and Outdated Components category to cover the wider '
            'ecosystem: unmanaged direct and transitive dependencies, unsupported or out-of-date '
            'software, weak change management over the supply chain, and CI/CD pipelines that are '
            'less protected than the systems they deploy. Because components typically run with the '
            'application\'s own privileges, a flaw or malicious change in any one of them can have '
            'serious impact, as seen in the SolarWinds compromise and the npm Shai-Hulud worm.'
        ),
        'description_pt': (
            'Falhas na cadeia de suprimentos de software sao rupturas ou comprometimentos no '
            'processo de construcao, distribuicao e atualizacao de software, frequentemente causadas '
            'por vulnerabilidades ou alteracoes maliciosas em codigo, ferramentas ou dependencias '
            'de terceiros dos quais o sistema depende. Esta categoria expande a antiga Componentes '
            'Vulneraveis e Desatualizados para abranger todo o ecossistema: dependencias diretas e '
            'transitivas sem controle de versao, software sem suporte ou desatualizado, gestao de '
            'mudancas fraca sobre a cadeia de suprimentos e pipelines de CI/CD menos protegidos do '
            'que os sistemas que implantam. Como os componentes normalmente executam com os mesmos '
            'privilegios da aplicacao, uma falha ou alteracao maliciosa em qualquer um deles pode '
            'ter impacto grave, como visto no comprometimento da SolarWinds e no worm Shai-Hulud do npm.'
        ),
    },
    {
        'owasp_id': 'A04:2025',
        'order': 4,
        'name': 'Cryptographic Failures',
        'name_pt': 'Falhas Criptograficas',
        'url': _WEB_BASE_2025 + 'A04_2025-Cryptographic_Failures/',
        'description': (
            'Failures related to cryptography which often lead to sensitive data exposure or '
            'system compromise. This includes use of weak or deprecated cryptographic algorithms, '
            'improper key management, and transmission of data in clear text.'
        ),
        'description_pt': (
            'Falhas relacionadas a criptografia que frequentemente levam a exposicao de dados '
            'sensiveis ou comprometimento do sistema. A primeira coisa e determinar as necessidades '
            'de protecao dos dados em transito e em repouso. Senhas, numeros de cartao de credito, '
            'registros de saude, informacoes pessoais e segredos comerciais requerem protecao extra. '
            'Inclui o uso de algoritmos criptograficos fracos ou obsoletos, gerenciamento inadequado '
            'de chaves, transmissao de dados em texto claro, uso de funcoes de hash obsoletas ou '
            'nao criptograficas, e metodos de preenchimento criptografico deprecados.'
        ),
    },
    {
        'owasp_id': 'A05:2025',
        'order': 5,
        'name': 'Injection',
        'name_pt': 'Injecao',
        'url': _WEB_BASE_2025 + 'A05_2025-Injection/',
        'description': (
            'An application is vulnerable to injection when user-supplied data is not validated, '
            'filtered, or sanitized. This includes SQL, NoSQL, OS command, ORM, LDAP, and '
            'Expression Language injection, as well as Cross-Site Scripting (XSS).'
        ),
        'description_pt': (
            'Uma aplicacao e vulneravel a injecao quando dados fornecidos pelo usuario nao sao '
            'validados, filtrados ou higienizados pela aplicacao. Isto inclui injecao de SQL, '
            'NoSQL, comandos do SO, ORM, LDAP e Expression Language, bem como Cross-Site '
            'Scripting (XSS). A aplicacao e vulneravel quando os dados fornecidos pelo usuario '
            'nao sao validados, filtrados ou sanitizados, quando consultas dinamicas ou chamadas '
            'nao parametrizadas sao usadas diretamente no interpretador, e quando dados hostis '
            'sao usados em parametros de busca de mapeamento objeto-relacional para extrair '
            'registros sensiveis adicionais.'
        ),
    },
    {
        'owasp_id': 'A06:2025',
        'order': 6,
        'name': 'Insecure Design',
        'name_pt': 'Design Inseguro',
        'url': _WEB_BASE_2025 + 'A06_2025-Insecure_Design/',
        'description': (
            'Insecure design is a broad category representing different weaknesses, expressed '
            'as missing or ineffective control design. It is differentiated from implementation '
            'defects and calls for the use of threat modeling, secure design patterns, and '
            'reference architectures.'
        ),
        'description_pt': (
            'Design inseguro e uma categoria ampla que representa diferentes fraquezas, expressas '
            'como design de controle ausente ou ineficaz. Diferencia-se de defeitos de implementacao. '
            'Um design inseguro nao pode ser corrigido por uma implementacao perfeita, pois por '
            'definicao os controles de seguranca necessarios nunca foram criados para se defender '
            'contra ataques especificos. Requer o uso de modelagem de ameacas, padroes de design '
            'seguro e arquiteturas de referencia.'
        ),
    },
    {
        'owasp_id': 'A07:2025',
        'order': 7,
        'name': 'Authentication Failures',
        'name_pt': 'Falhas de Autenticacao',
        'url': _WEB_BASE_2025 + 'A07_2025-Authentication_Failures/',
        'description': (
            'Confirmation of the user\'s identity, authentication, and session management is '
            'critical to protect against authentication-related attacks. Weaknesses include '
            'allowing brute force attacks, weak passwords, and improper session handling. '
            'Formerly named Identification and Authentication Failures.'
        ),
        'description_pt': (
            'A confirmacao da identidade do usuario, autenticacao e gerenciamento de sessao e '
            'critica para proteger contra ataques relacionados a autenticacao. A aplicacao pode '
            'estar vulneravel se permitir ataques automatizados como preenchimento de credenciais '
            'ou forca bruta, se permitir senhas fracas ou bem conhecidas, se usar processos fracos '
            'de recuperacao de credenciais e esqueci minha senha, se usar armazenamento de senhas '
            'em texto claro, criptografadas ou com hash fraco, se nao tiver autenticacao multifator '
            'ou se expor identificadores de sessao na URL. Anteriormente chamada de Falhas de '
            'Identificacao e Autenticacao.'
        ),
    },
    {
        'owasp_id': 'A08:2025',
        'order': 8,
        'name': 'Software or Data Integrity Failures',
        'name_pt': 'Falhas de Integridade de Software ou Dados',
        'url': _WEB_BASE_2025 + 'A08_2025-Software_or_Data_Integrity_Failures/',
        'description': (
            'Software and data integrity failures relate to code and infrastructure that does not '
            'protect against integrity violations. This includes insecure deserialization, use of '
            'software from untrusted sources, and CI/CD pipeline vulnerabilities.'
        ),
        'description_pt': (
            'Falhas de integridade de software e dados referem-se a codigo e infraestrutura que '
            'nao protegem contra violacoes de integridade. Isto inclui quando a aplicacao depende '
            'de plugins, bibliotecas ou modulos de fontes nao confiaveis, repositorios e CDNs. '
            'Um pipeline de CI/CD inseguro pode introduzir potencial de acesso nao autorizado, '
            'codigo malicioso ou comprometimento do sistema. Tambem inclui funcionalidade de '
            'atualizacao automatica onde as atualizacoes sao baixadas sem verificacao de '
            'integridade suficiente, e desserializacao insegura.'
        ),
    },
    {
        'owasp_id': 'A09:2025',
        'order': 9,
        'name': 'Security Logging and Alerting Failures',
        'name_pt': 'Falhas de Registro e Alerta de Seguranca',
        'url': _WEB_BASE_2025 + 'A09_2025-Security_Logging_and_Alerting_Failures/',
        'description': (
            'Without logging and alerting, breaches cannot be detected and responded to. '
            'Insufficient logging, detection, and alerting occurs any time auditable events are '
            'not logged or logs are not monitored for suspicious activity. The 2025 name change '
            'emphasizes alerting: logs are only useful when they trigger a timely response.'
        ),
        'description_pt': (
            'Sem registro e alerta, violacoes nao podem ser detectadas nem respondidas. Registro '
            'insuficiente, deteccao e alerta ocorrem sempre que eventos auditaveis nao sao '
            'registrados, como logins, logins falhos e transacoes de alto valor. Avisos e erros '
            'geram mensagens de log inexistentes, inadequadas ou pouco claras. Logs de aplicacoes '
            'e APIs nao sao monitorados quanto a atividades suspeitas e os logs sao armazenados '
            'apenas localmente. Limiares de alerta e processos de escalonamento de resposta nao '
            'estao em vigor ou nao sao eficazes. A mudanca de nome em 2025 enfatiza o alerta: os '
            'logs so sao uteis quando disparam uma resposta oportuna.'
        ),
    },
    {
        'owasp_id': 'A10:2025',
        'order': 10,
        'name': 'Mishandling of Exceptional Conditions',
        'name_pt': 'Tratamento Inadequado de Condicoes Excepcionais',
        'url': _WEB_BASE_2025 + 'A10_2025-Mishandling_of_Exceptional_Conditions/',
        'description': (
            'This new 2025 category covers failures to prevent, detect, and respond to unusual or '
            'unpredictable situations, which can lead to crashes, unexpected behavior, and '
            'sometimes exploitable vulnerabilities. Common causes include missing or incomplete '
            'input validation, handling errors too late at a high level instead of at the point of '
            'failure, unexpected environmental states such as memory, privilege, or network issues, '
            'and unhandled exceptions that leave the system in an unknown state. Typical impacts '
            'include logic errors, overflows, race conditions, fraudulent transactions, and failing '
            'open on security checks, affecting confidentiality, availability, and integrity.'
        ),
        'description_pt': (
            'Esta nova categoria de 2025 abrange falhas em prevenir, detectar e responder a '
            'situacoes incomuns ou imprevisiveis, que podem levar a travamentos, comportamento '
            'inesperado e, as vezes, vulnerabilidades exploraveis. Causas comuns incluem validacao '
            'de entrada ausente ou incompleta, tratamento de erros tardio em alto nivel em vez de '
            'no ponto da falha, estados de ambiente inesperados como problemas de memoria, '
            'privilegio ou rede, e excecoes nao tratadas que deixam o sistema em um estado '
            'desconhecido. Os impactos tipicos incluem erros de logica, estouros (overflows), '
            'condicoes de corrida, transacoes fraudulentas e falhar de forma permissiva em '
            'verificacoes de seguranca, afetando a confidencialidade, a disponibilidade e a '
            'integridade.'
        ),
    },
]


# ── OWASP API Security Top 10 (2023) ──────────────────────────────

OWASP_API_FRAMEWORK = {
    'name': 'OWASP API Security Top 10',
    'slug': 'owasp_api',
    'framework_type': 'owasp_api',
    'version': '2023',
    'description': (
        'O OWASP API Security Top 10 e um documento de conscientizacao padrao para '
        'seguranca de APIs. Representa os riscos de seguranca mais criticos para '
        'interfaces de programacao de aplicacoes (APIs).'
    ),
    'url': 'https://owasp.org/API-Security/',
}

OWASP_API_ITEMS = [
    {
        'owasp_id': 'API1:2023',
        'order': 1,
        'name': 'Broken Object Level Authorization',
        'name_pt': 'Autorizacao Quebrada a Nivel de Objeto',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/',
        'description': (
            'APIs tend to expose endpoints that handle object identifiers, creating a wide '
            'attack surface of Object Level Access Control issues. Object level authorization '
            'checks should be considered in every function that accesses a data source using '
            'an ID from the user.'
        ),
        'description_pt': (
            'APIs tendem a expor endpoints que manipulam identificadores de objetos, criando uma '
            'ampla superficie de ataque para problemas de controle de acesso a nivel de objeto. '
            'Verificacoes de autorizacao a nivel de objeto devem ser consideradas em toda funcao '
            'que acessa uma fonte de dados usando um ID fornecido pelo usuario. Um atacante pode '
            'explorar endpoints de API vulneraveis a autorizacao quebrada a nivel de objeto '
            'manipulando o ID de um objeto enviado na requisicao, levando a acesso nao autorizado '
            'a dados sensiveis.'
        ),
    },
    {
        'owasp_id': 'API2:2023',
        'order': 2,
        'name': 'Broken Authentication',
        'name_pt': 'Autenticacao Quebrada',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa2-broken-authentication/',
        'description': (
            'Authentication mechanisms are often implemented incorrectly, allowing attackers to '
            'compromise authentication tokens or exploit implementation flaws to assume other '
            'users\' identities temporarily or permanently.'
        ),
        'description_pt': (
            'Mecanismos de autenticacao sao frequentemente implementados incorretamente, permitindo '
            'que atacantes comprometam tokens de autenticacao ou explorem falhas de implementacao '
            'para assumir identidades de outros usuarios temporaria ou permanentemente. A '
            'incapacidade de um sistema de identificar o cliente/usuario compromete a seguranca da '
            'API como um todo. Inclui fluxos de autenticacao fracos, ausencia de mecanismos anti '
            'forca bruta, tokens fracos, ausencia de validacao de expiracoes de token e '
            'armazenamento inseguro de senhas.'
        ),
    },
    {
        'owasp_id': 'API3:2023',
        'order': 3,
        'name': 'Broken Object Property Level Authorization',
        'name_pt': 'Autorizacao Quebrada a Nivel de Propriedade do Objeto',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/',
        'description': (
            'This category combines the previous Excessive Data Exposure and Mass Assignment, '
            'focusing on the root cause: the lack of or improper authorization validation at '
            'the object property level.'
        ),
        'description_pt': (
            'Esta categoria combina os antigos Exposicao Excessiva de Dados e Atribuicao em Massa, '
            'focando na causa raiz: a falta ou validacao inadequada de autorizacao a nivel de '
            'propriedade do objeto. O endpoint da API e vulneravel se expoe propriedades de um '
            'objeto que sao consideradas sensiveis e nao devem ser lidas pelo usuario, ou se '
            'permite que um usuario altere, adicione ou exclua o valor de uma propriedade de '
            'objeto sensivel que nao deveria ser acessivel.'
        ),
    },
    {
        'owasp_id': 'API4:2023',
        'order': 4,
        'name': 'Unrestricted Resource Consumption',
        'name_pt': 'Consumo Irrestrito de Recursos',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/',
        'description': (
            'Satisfying API requests requires resources such as network bandwidth, CPU, memory, '
            'and storage. APIs that do not limit the amount or frequency of client requests can '
            'lead to denial of service or increased operational costs.'
        ),
        'description_pt': (
            'Atender requisicoes de API requer recursos como largura de banda de rede, CPU, '
            'memoria e armazenamento. APIs que nao limitam a quantidade ou frequencia de '
            'requisicoes de clientes podem levar a negacao de servico ou aumento de custos '
            'operacionais. A API e vulneravel se nao possui limites ou limites inadequados para '
            'o tamanho de dados de requisicao como comprimento de string, numero de elementos em '
            'arrays e tamanho de arquivo de upload, ou se permite taxas de interacao ou execucoes '
            'excessivas de operacoes custosas.'
        ),
    },
    {
        'owasp_id': 'API5:2023',
        'order': 5,
        'name': 'Broken Function Level Authorization',
        'name_pt': 'Autorizacao Quebrada a Nivel de Funcao',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa5-broken-function-level-authorization/',
        'description': (
            'Complex access control policies with different hierarchies, groups, and roles, and '
            'an unclear separation between administrative and regular functions, tend to lead to '
            'authorization flaws.'
        ),
        'description_pt': (
            'Politicas de controle de acesso complexas com diferentes hierarquias, grupos e papeis, '
            'e uma separacao pouco clara entre funcoes administrativas e regulares, tendem a levar '
            'a falhas de autorizacao. Explorando essas questoes, atacantes conseguem acessar '
            'recursos de outros usuarios e/ou funcoes administrativas. Um atacante pode enviar '
            'chamadas de API legitimas para um endpoint ao qual nao deveria ter acesso, '
            'substituindo metodos HTTP (GET por PUT/DELETE) ou modificando a URL para acessar '
            'endpoints administrativos.'
        ),
    },
    {
        'owasp_id': 'API6:2023',
        'order': 6,
        'name': 'Unrestricted Access to Sensitive Business Flows',
        'name_pt': 'Acesso Irrestrito a Fluxos de Negocio Sensiveis',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa6-unrestricted-access-to-sensitive-business-flows/',
        'description': (
            'APIs vulnerable to this risk expose a business flow without compensating for the '
            'damage it can cause if the flow is used excessively in an automated manner.'
        ),
        'description_pt': (
            'APIs vulneraveis a este risco expoem um fluxo de negocio sem compensar o dano que '
            'pode causar se o fluxo for usado excessivamente de maneira automatizada. Isto nao '
            'vem necessariamente de bugs de implementacao. O fluxo de negocio em si e sensivel '
            'a uso excessivo. Por exemplo, uma API que permite comprar ingressos para um evento '
            'pode ser explorada por cambistas automatizados, ou uma API de comentarios pode ser '
            'usada para spam. A exploracao desses fluxos pode prejudicar o negocio.'
        ),
    },
    {
        'owasp_id': 'API7:2023',
        'order': 7,
        'name': 'Server Side Request Forgery',
        'name_pt': 'Falsificacao de Requisicao do Lado do Servidor',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa7-server-side-request-forgery/',
        'description': (
            'Server-Side Request Forgery (SSRF) flaws can occur when an API fetches a remote '
            'resource without validating the user-supplied URI. This enables an attacker to '
            'coerce the application to send a crafted request to an unexpected destination.'
        ),
        'description_pt': (
            'Falhas de Falsificacao de Requisicao do Lado do Servidor (SSRF) podem ocorrer quando '
            'uma API busca um recurso remoto sem validar o URI fornecido pelo usuario. Isso permite '
            'que um atacante force a aplicacao a enviar uma requisicao manipulada para um destino '
            'inesperado, mesmo quando protegida por um firewall ou VPN. O conceito moderno de '
            'desenvolvimento de aplicacoes incentiva desenvolvedores a acessar URIs fornecidos '
            'pelo cliente, tornando o SSRF cada vez mais comum.'
        ),
    },
    {
        'owasp_id': 'API8:2023',
        'order': 8,
        'name': 'Security Misconfiguration',
        'name_pt': 'Configuracao Incorreta de Seguranca',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa8-security-misconfiguration/',
        'description': (
            'APIs and the systems supporting them typically contain complex configurations. '
            'Misconfigurations can happen at any level of the API stack, from the network level '
            'to the application level.'
        ),
        'description_pt': (
            'APIs e os sistemas que as suportam normalmente contem configuracoes complexas. '
            'Configuracoes incorretas podem acontecer em qualquer nivel da pilha da API, desde '
            'o nivel de rede ate o nivel da aplicacao. A API pode ser vulneravel se estiver sem '
            'endurecimento de seguranca apropriado, com permissoes configuradas incorretamente, '
            'patches de seguranca ausentes, sistemas desatualizados, dados sensiveis transmitidos '
            'em texto claro, cabecalhos de seguranca Cross-Origin Resource Sharing (CORS) ausentes '
            'ou configurados inadequadamente, ou mensagens de erro com rastreamentos de pilha.'
        ),
    },
    {
        'owasp_id': 'API9:2023',
        'order': 9,
        'name': 'Improper Inventory Management',
        'name_pt': 'Gerenciamento Inadequado de Inventario',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xa9-improper-inventory-management/',
        'description': (
            'APIs tend to expose more endpoints than traditional web applications, making proper '
            'and updated documentation highly important. A proper inventory of hosts and deployed '
            'API versions also plays an important role.'
        ),
        'description_pt': (
            'APIs tendem a expor mais endpoints do que aplicacoes web tradicionais, tornando '
            'documentacao adequada e atualizada extremamente importante. Um inventario adequado '
            'de hosts e versoes de API implantadas tambem desempenha um papel importante para '
            'mitigar questoes como versoes de API deprecadas e endpoints de depuracao expostos. '
            'A API pode ser vulneravel se nao houver inventario de todos os hosts da API, se nao '
            'houver documentacao ou se a documentacao nao estiver atualizada, ou se versoes '
            'antigas de API continuarem em execucao sem patches.'
        ),
    },
    {
        'owasp_id': 'API10:2023',
        'order': 10,
        'name': 'Unsafe Consumption of APIs',
        'name_pt': 'Consumo Inseguro de APIs',
        'url': 'https://owasp.org/API-Security/editions/2023/en/0xaa-unsafe-consumption-of-apis/',
        'description': (
            'Developers tend to trust data received from third-party APIs more than user input. '
            'Attackers may target integrated third-party services instead of trying to compromise '
            'the target API directly.'
        ),
        'description_pt': (
            'Desenvolvedores tendem a confiar mais nos dados recebidos de APIs de terceiros do que '
            'na entrada do usuario, adotando padroes de seguranca mais fracos. Para comprometer '
            'APIs, atacantes visam servicos integrados de terceiros ao inves de tentar comprometer '
            'a API alvo diretamente. A API pode ser vulneravel se interagir com outras APIs por '
            'um canal nao criptografado, se nao validar e sanitizar adequadamente os dados '
            'coletados de outras APIs antes de processa-los ou passa-los para componentes '
            'downstream, ou se seguir redirecionamentos cegamente.'
        ),
    },
]


# ── OWASP Mobile Top 10 (2024) ────────────────────────────────────

OWASP_MOBILE_FRAMEWORK = {
    'name': 'OWASP Mobile Top 10',
    'slug': 'owasp_mobile',
    'framework_type': 'owasp_mobile',
    'version': '2024',
    'description': (
        'O OWASP Mobile Top 10 e uma lista dos riscos de seguranca mais criticos '
        'para aplicacoes moveis. Serve como guia de conscientizacao para desenvolvedores '
        'e equipes de seguranca na protecao de aplicacoes moveis.'
    ),
    'url': 'https://owasp.org/www-project-mobile-top-10/',
}

OWASP_MOBILE_ITEMS = [
    {
        'owasp_id': 'M1:2024',
        'order': 1,
        'name': 'Improper Credential Usage',
        'name_pt': 'Uso Inadequado de Credenciais',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m1-improper-credential-usage',
        'description': (
            'This category covers the improper use of credentials in mobile applications, '
            'including hardcoded credentials, insecure credential transmission, and improper '
            'storage of user credentials.'
        ),
        'description_pt': (
            'Esta categoria abrange o uso inadequado de credenciais em aplicacoes moveis. Inclui '
            'credenciais codificadas diretamente no codigo-fonte, transmissao insegura de '
            'credenciais e armazenamento inadequado de credenciais de usuario. Aplicacoes moveis '
            'podem conter credenciais embutidas como chaves de API, senhas ou tokens secretos que '
            'podem ser extraidos por atacantes atraves de engenharia reversa. Credenciais '
            'transmitidas em texto claro podem ser interceptadas em redes nao confiaveis.'
        ),
    },
    {
        'owasp_id': 'M2:2024',
        'order': 2,
        'name': 'Inadequate Supply Chain Security',
        'name_pt': 'Seguranca Inadequada da Cadeia de Suprimentos',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m2-inadequate-supply-chain-security',
        'description': (
            'This risk highlights the challenges of securing the mobile application supply chain, '
            'including third-party libraries, SDKs, and development tools that may introduce '
            'vulnerabilities or malicious code.'
        ),
        'description_pt': (
            'Este risco destaca os desafios de proteger a cadeia de suprimentos de aplicacoes '
            'moveis, incluindo bibliotecas de terceiros, SDKs e ferramentas de desenvolvimento '
            'que podem introduzir vulnerabilidades ou codigo malicioso. Aplicacoes moveis '
            'frequentemente dependem de numerosos componentes de terceiros que podem conter '
            'vulnerabilidades conhecidas, backdoors ou codigo malicioso. A falta de verificacao '
            'de integridade e procedencia desses componentes pode comprometer toda a aplicacao.'
        ),
    },
    {
        'owasp_id': 'M3:2024',
        'order': 3,
        'name': 'Insecure Authentication/Authorization',
        'name_pt': 'Autenticacao/Autorizacao Insegura',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m3-insecure-authentication-authorization',
        'description': (
            'Insecure authentication and authorization in mobile apps allow attackers to bypass '
            'authentication mechanisms, perform unauthorized actions, or escalate privileges.'
        ),
        'description_pt': (
            'Autenticacao e autorizacao inseguras em aplicacoes moveis permitem que atacantes '
            'contornem mecanismos de autenticacao, executem acoes nao autorizadas ou escalem '
            'privilegios. Inclui autenticacao fraca ou ausente no lado do cliente, dependencia '
            'exclusiva de autenticacao local que pode ser contornada, ausencia de autenticacao '
            'multifator, mecanismos de biometria implementados de forma insegura e falhas na '
            'verificacao de autorizacao no backend que permitem que usuarios acessem funcoes '
            'ou dados de outros usuarios.'
        ),
    },
    {
        'owasp_id': 'M4:2024',
        'order': 4,
        'name': 'Insufficient Input/Output Validation',
        'name_pt': 'Validacao Insuficiente de Entrada/Saida',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m4-insufficient-input-output-validation',
        'description': (
            'Insufficient validation of data received from external sources or sent to external '
            'components can lead to various vulnerabilities including SQL injection, XSS, command '
            'injection, and path traversal in mobile applications.'
        ),
        'description_pt': (
            'Validacao insuficiente de dados recebidos de fontes externas ou enviados para '
            'componentes externos pode levar a varias vulnerabilidades, incluindo injecao de SQL, '
            'XSS, injecao de comandos e travessia de caminho em aplicacoes moveis. Aplicacoes '
            'moveis que nao validam adequadamente as entradas do usuario ou as respostas de APIs '
            'e outros componentes backend estao suscetíveis a ataques de injecao e manipulacao '
            'de dados. A falta de sanitizacao de saida tambem pode levar a comprometimentos.'
        ),
    },
    {
        'owasp_id': 'M5:2024',
        'order': 5,
        'name': 'Insecure Communication',
        'name_pt': 'Comunicacao Insegura',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m5-insecure-communication',
        'description': (
            'This covers insecure data transmission between the mobile app and its backend '
            'servers or other external services, including lack of TLS, improper certificate '
            'validation, and cleartext transmission of sensitive data.'
        ),
        'description_pt': (
            'Esta categoria abrange a transmissao insegura de dados entre o aplicativo movel e '
            'seus servidores backend ou outros servicos externos. Inclui a falta de TLS, validacao '
            'inadequada de certificados, transmissao de dados sensiveis em texto claro e versoes '
            'antigas de TLS/SSL. Aplicacoes moveis que nao protegem adequadamente o trafego de '
            'rede estao vulneraveis a ataques de interceptacao (man-in-the-middle), permitindo '
            'que atacantes capturem credenciais, tokens de sessao e outros dados sensiveis.'
        ),
    },
    {
        'owasp_id': 'M6:2024',
        'order': 6,
        'name': 'Inadequate Privacy Controls',
        'name_pt': 'Controles de Privacidade Inadequados',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m6-inadequate-privacy-controls',
        'description': (
            'Inadequate privacy controls in mobile apps lead to unauthorized access to, or '
            'exposure of, users\' personally identifiable information (PII). This includes '
            'improper data collection, storage, and sharing practices.'
        ),
        'description_pt': (
            'Controles de privacidade inadequados em aplicacoes moveis levam ao acesso nao '
            'autorizado ou exposicao de informacoes pessoais identificaveis (PII) dos usuarios. '
            'Inclui coleta excessiva de dados, armazenamento inadequado de informacoes pessoais, '
            'compartilhamento nao autorizado de dados com terceiros, falta de consentimento '
            'adequado do usuario, rastreamento e perfilamento excessivos, e nao conformidade com '
            'regulamentacoes de privacidade como LGPD e GDPR.'
        ),
    },
    {
        'owasp_id': 'M7:2024',
        'order': 7,
        'name': 'Insufficient Binary Protections',
        'name_pt': 'Protecoes Binarias Insuficientes',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m7-insufficient-binary-protection',
        'description': (
            'This category covers the lack of binary protections that allow adversaries to '
            'reverse engineer, tamper with, or repackage the mobile application binary.'
        ),
        'description_pt': (
            'Esta categoria abrange a falta de protecoes binarias que permitem que adversarios '
            'facao engenharia reversa, adulterem ou reempacotem o binario da aplicacao movel. '
            'Sem protecoes adequadas como ofuscacao de codigo, deteccao de adulteracao, '
            'verificacao de integridade e protecoes anti-depuracao, atacantes podem analisar o '
            'codigo da aplicacao para descobrir vulnerabilidades, extrair credenciais, contornar '
            'controles de seguranca ou criar versoes modificadas com codigo malicioso.'
        ),
    },
    {
        'owasp_id': 'M8:2024',
        'order': 8,
        'name': 'Security Misconfiguration',
        'name_pt': 'Configuracao Incorreta de Seguranca',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m8-security-misconfiguration',
        'description': (
            'Security misconfiguration in mobile apps includes improperly configured permissions, '
            'insecure default settings, unnecessary services or features enabled, and lack of '
            'security headers or flags.'
        ),
        'description_pt': (
            'Configuracao incorreta de seguranca em aplicacoes moveis inclui permissoes '
            'configuradas inadequadamente, configuracoes padrao inseguras, servicos ou recursos '
            'desnecessarios habilitados e falta de cabecalhos ou flags de seguranca. Isto inclui '
            'permissoes excessivas solicitadas pelo aplicativo, configuracoes de backup inseguras, '
            'modo de depuracao habilitado em producao, configuracoes de seguranca do WebView '
            'inadequadas e exportacao inadvertida de componentes de aplicacao.'
        ),
    },
    {
        'owasp_id': 'M9:2024',
        'order': 9,
        'name': 'Insecure Data Storage',
        'name_pt': 'Armazenamento Inseguro de Dados',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m9-insecure-data-storage',
        'description': (
            'Insecure data storage vulnerabilities occur when development teams assume that '
            'users or malware will not have access to the mobile device\'s filesystem, '
            'resulting in sensitive data being stored without proper protection.'
        ),
        'description_pt': (
            'Vulnerabilidades de armazenamento inseguro de dados ocorrem quando equipes de '
            'desenvolvimento assumem que usuarios ou malware nao terao acesso ao sistema de '
            'arquivos do dispositivo movel, resultando em dados sensiveis armazenados sem '
            'protecao adequada. Inclui armazenamento de dados sensiveis em texto claro em bancos '
            'de dados SQLite, arquivos de log, arquivos XML, armazenamento de preferencias '
            'compartilhadas, area de transferencia, cache, armazenamento externo e backups que '
            'podem ser acessados por outras aplicacoes ou atacantes com acesso fisico ao '
            'dispositivo.'
        ),
    },
    {
        'owasp_id': 'M10:2024',
        'order': 10,
        'name': 'Insufficient Cryptography',
        'name_pt': 'Criptografia Insuficiente',
        'url': 'https://owasp.org/www-project-mobile-top-10/2024-risks/m10-insufficient-cryptography',
        'description': (
            'This category covers the use of insufficient or broken cryptography in mobile '
            'applications, including weak algorithms, improper key management, and custom '
            'cryptographic implementations.'
        ),
        'description_pt': (
            'Esta categoria abrange o uso de criptografia insuficiente ou quebrada em aplicacoes '
            'moveis, incluindo algoritmos fracos, gerenciamento inadequado de chaves e '
            'implementacoes criptograficas personalizadas. Inclui o uso de algoritmos '
            'criptograficos deprecados ou fracos como MD5, SHA1, RC4 e DES, gerenciamento '
            'inadequado de chaves como chaves codificadas no codigo-fonte, comprimento de chave '
            'insuficiente, e implementacoes criptograficas customizadas ao inves do uso de '
            'bibliotecas criptograficas padrao e bem testadas.'
        ),
    },
]


# ── Map slug → (framework_info, items) ────────────────────────────

OWASP_DATA = {
    'web': (OWASP_WEB_FRAMEWORK, OWASP_WEB_ITEMS),
    'api': (OWASP_API_FRAMEWORK, OWASP_API_ITEMS),
    'mobile': (OWASP_MOBILE_FRAMEWORK, OWASP_MOBILE_ITEMS),
}


class Command(BaseCommand):
    help = (
        'Ingestao de dados OWASP Top 10 (Web, API Security, Mobile). '
        'Cria/atualiza os frameworks e seus itens.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--framework',
            type=str,
            choices=['web', 'api', 'mobile'],
            help='Ingerir apenas um framework especifico (web, api ou mobile). '
                 'Se omitido, todos serao processados.',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Limpar todos os itens OWASP existentes antes da ingestao. '
                 'ATENCAO: remove os itens (e seus test guides) antes de '
                 'reconstruir, o que desvincula os findings existentes. Sem '
                 'esta flag, a ingestao atualiza os itens no lugar e preserva '
                 'os vinculos automaticamente.',
        )

    def handle(self, *args, **options):
        fw_filter = options.get('framework')
        clear = options.get('clear', False)

        if clear:
            self._clear_data(fw_filter)

        frameworks_to_process = (
            {fw_filter: OWASP_DATA[fw_filter]} if fw_filter else OWASP_DATA
        )

        with transaction.atomic():
            for key, (fw_info, items) in frameworks_to_process.items():
                framework = self._ensure_framework(fw_info)
                self._ingest_items(framework, items)

        self._print_stats(frameworks_to_process)

    def _clear_data(self, fw_filter=None):
        self.stdout.write('Limpando dados OWASP existentes...')
        qs = OwaspItem.objects.all()
        if fw_filter:
            fw_info = OWASP_DATA[fw_filter][0]
            qs = qs.filter(framework__slug=fw_info['slug'])
        qs.delete()
        self.stdout.write(self.style.SUCCESS('Dados limpos com sucesso.'))

    def _ensure_framework(self, fw_info):
        """Create or update the Framework entry."""
        framework, created = Framework.objects.update_or_create(
            slug=fw_info['slug'],
            defaults={
                'name': fw_info['name'],
                'framework_type': fw_info['framework_type'],
                'description': fw_info['description'],
                'version': fw_info['version'],
                'url': fw_info['url'],
            },
        )
        action = 'Criado' if created else 'Atualizado'
        self.stdout.write(f'{action} framework: {framework}')
        return framework

    def _ingest_items(self, framework, items):
        """Create or update OWASP items for a given framework.

        Rows are upserted in place (primary keys preserved), so existing
        finding links (Activity.owasp_item) and test guides survive. When an
        edition renumbers its items, OWASP_ID_SUPERSEDES lets a new item reuse
        the row of the item it replaces and merge any others into it,
        re-linking their findings by moving the foreign key."""
        self.stdout.write(f'Ingerindo itens de {framework.name}...')
        existing = {i.owasp_id: i for i in OwaspItem.objects.filter(framework=framework)}
        count = merged = relinked = 0

        for item_data in items:
            new_id = item_data['owasp_id']
            fields = {
                'name': item_data['name'],
                'name_pt': item_data['name_pt'],
                'description': item_data['description'],
                'description_pt': item_data['description_pt'],
                'url': item_data['url'],
                'order': item_data['order'],
            }
            supersedes = OWASP_ID_SUPERSEDES.get(new_id, [])

            # Pick a row to reuse so its PK (and thus finding links and test
            # guides) is preserved: the item's own id first (idempotent
            # re-run), otherwise the first superseded id still present.
            target = existing.get(new_id)
            if target is None:
                for old_id in supersedes:
                    if old_id in existing:
                        target = existing[old_id]
                        break

            if target is not None:
                target.owasp_id = new_id
                for key, value in fields.items():
                    setattr(target, key, value)
                target.save()
            else:
                target = OwaspItem.objects.create(
                    framework=framework, owasp_id=new_id, **fields,
                )

            # Merge any other superseded rows into target: move their test
            # guides over (preserving PKs, honouring the unique test_id per
            # item), re-link their findings, then drop the empty row.
            for old_id in supersedes:
                old = existing.get(old_id)
                if old is None or old.pk == target.pk:
                    continue
                for guide in old.test_guides.all():
                    if target.test_guides.filter(test_id=guide.test_id).exists():
                        guide.delete()
                    else:
                        guide.owasp_item = target
                        guide.save()
                relinked += Activity.objects.filter(owasp_item=old).update(
                    owasp_item=target,
                )
                old.delete()
                merged += 1

            count += 1

        msg = f'  {count} itens processados.'
        if merged or relinked:
            msg += (
                f' Categorias mescladas: {merged}, '
                f'findings re-vinculados: {relinked}.'
            )
        self.stdout.write(self.style.SUCCESS(msg))

    def _print_stats(self, processed):
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write(self.style.SUCCESS('OWASP - Ingestao concluida!'))
        self.stdout.write('=' * 50)

        for key, (fw_info, _) in processed.items():
            count = OwaspItem.objects.filter(
                framework__slug=fw_info['slug'],
            ).count()
            self.stdout.write(f'  {fw_info["name"]:.<35} {count} itens')

        total = OwaspItem.objects.count()
        self.stdout.write(f'  {"Total":.<35} {total} itens')
        self.stdout.write('=' * 50)
