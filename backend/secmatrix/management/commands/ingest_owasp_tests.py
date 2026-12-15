"""
Management command to ingest OWASP Testing Guide items.

Usage:
    python manage.py ingest_owasp_tests
    python manage.py ingest_owasp_tests --framework web
    python manage.py ingest_owasp_tests --framework api
    python manage.py ingest_owasp_tests --framework mobile
    python manage.py ingest_owasp_tests --clear
"""
import logging

from django.core.management.base import BaseCommand
from django.db import transaction

from secmatrix.models import OwaspItem, OwaspTestGuide

logger = logging.getLogger(__name__)


# ── WSTG URL helpers ─────────────────────────────────────────────

WSTG_CATEGORIES = {
    'WSTG-ATHZ': '4-Web_Application_Security_Testing/05-Authorization_Testing',
    'WSTG-CRYP': '4-Web_Application_Security_Testing/09-Testing_for_Weak_Cryptography',
    'WSTG-INPV': '4-Web_Application_Security_Testing/07-Input_Validation_Testing',
    'WSTG-BUSL': '4-Web_Application_Security_Testing/10-Business_Logic_Testing',
    'WSTG-CONF': '4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management_Testing',
    'WSTG-INFO': '4-Web_Application_Security_Testing/01-Information_Gathering',
    'WSTG-ATHN': '4-Web_Application_Security_Testing/04-Authentication_Testing',
    'WSTG-SESS': '4-Web_Application_Security_Testing/06-Session_Management_Testing',
    'WSTG-ERRH': '4-Web_Application_Security_Testing/08-Testing_for_Error_Handling',
}


def wstg_url(test_id):
    """Build a WSTG URL from a test_id like WSTG-ATHZ-01."""
    prefix = test_id.rsplit('-', 1)[0]  # e.g. WSTG-ATHZ
    category = WSTG_CATEGORIES.get(prefix, '')
    if not category:
        return ''
    return (
        f'https://owasp.org/www-project-web-security-testing-guide/latest/'
        f'{category}/{test_id}'
    )


# ── OWASP Web Top 10 2025 → WSTG mappings ───────────────────────
# Each 2021 category's tests follow it to its 2025 successor. Two moves
# reflect the 2025 restructuring: SSRF tests go to A01 (SSRF folded into
# Broken Access Control) and error-handling tests go to A10 (the new
# Mishandling of Exceptional Conditions category).

OWASP_WEB_TESTS = {
    'A01:2025': [
        {'test_id': 'WSTG-ATHZ-01', 'order': 1,
         'name': 'Testing Directory Traversal',
         'name_pt': 'Travessia de Diretorios'},
        {'test_id': 'WSTG-ATHZ-02', 'order': 2,
         'name': 'Testing for Bypassing Authorization Schema',
         'name_pt': 'Bypass de Esquema de Autorizacao'},
        {'test_id': 'WSTG-ATHZ-03', 'order': 3,
         'name': 'Testing for Privilege Escalation',
         'name_pt': 'Escalacao de Privilegios'},
        {'test_id': 'WSTG-ATHZ-04', 'order': 4,
         'name': 'Testing for Insecure Direct Object References',
         'name_pt': 'Referencia Direta Insegura a Objetos (IDOR)'},
        {'test_id': 'WSTG-INPV-18', 'order': 5,
         'name': 'Testing for Server-Side Request Forgery',
         'name_pt': 'Server-Side Request Forgery (SSRF)'},
        {'test_id': 'WSTG-INPV-19', 'order': 6,
         'name': 'Testing for Server-Side Request Forgery',
         'name_pt': 'Server-Side Request Forgery (SSRF)'},
    ],
    'A02:2025': [
        {'test_id': 'WSTG-CONF-01', 'order': 1,
         'name': 'Testing for Network Infrastructure Configuration',
         'name_pt': 'Configuracao de Infraestrutura de Rede'},
        {'test_id': 'WSTG-CONF-02', 'order': 2,
         'name': 'Testing for Application Platform Configuration',
         'name_pt': 'Configuracao da Plataforma da Aplicacao'},
        {'test_id': 'WSTG-CONF-03', 'order': 3,
         'name': 'Testing for File Extensions Handling',
         'name_pt': 'Tratamento de Extensoes de Arquivo'},
        {'test_id': 'WSTG-CONF-04', 'order': 4,
         'name': 'Testing for Review Old Backup and Unreferenced Files',
         'name_pt': 'Revisao de Backups e Arquivos Nao Referenciados'},
        {'test_id': 'WSTG-CONF-05', 'order': 5,
         'name': 'Testing for Enumerate Infrastructure and Application Admin Interfaces',
         'name_pt': 'Enumeracao de Interfaces Administrativas'},
        {'test_id': 'WSTG-CONF-06', 'order': 6,
         'name': 'Testing for HTTP Methods',
         'name_pt': 'Metodos HTTP'},
        {'test_id': 'WSTG-CONF-08', 'order': 7,
         'name': 'Testing for RIA Cross Domain Policy',
         'name_pt': 'Politica de Dominio Cruzado em RIA'},
        {'test_id': 'WSTG-CONF-09', 'order': 8,
         'name': 'Testing for File Permission',
         'name_pt': 'Permissoes de Arquivo'},
        {'test_id': 'WSTG-CONF-11', 'order': 9,
         'name': 'Testing for Cloud Storage',
         'name_pt': 'Armazenamento em Nuvem'},
    ],
    'A03:2025': [
        {'test_id': 'WSTG-INFO-08', 'order': 1,
         'name': 'Testing for Fingerprint Web Application Framework',
         'name_pt': 'Fingerprint do Framework da Aplicacao Web'},
        {'test_id': 'WSTG-INFO-09', 'order': 2,
         'name': 'Testing for Fingerprint Web Application',
         'name_pt': 'Fingerprint da Aplicacao Web'},
    ],
    'A04:2025': [
        {'test_id': 'WSTG-CRYP-01', 'order': 1,
         'name': 'Testing for Weak Transport Layer Security',
         'name_pt': 'Seguranca Fraca na Camada de Transporte'},
        {'test_id': 'WSTG-CRYP-02', 'order': 2,
         'name': 'Testing for Padding Oracle',
         'name_pt': 'Oraculo de Preenchimento'},
        {'test_id': 'WSTG-CRYP-03', 'order': 3,
         'name': 'Testing for Sensitive Information Sent via Unencrypted Channels',
         'name_pt': 'Informacoes Sensiveis em Canais Nao Criptografados'},
        {'test_id': 'WSTG-CRYP-04', 'order': 4,
         'name': 'Testing for Weak Encryption',
         'name_pt': 'Criptografia Fraca'},
    ],
    'A05:2025': [
        {'test_id': 'WSTG-INPV-05', 'order': 1,
         'name': 'Testing for SQL Injection',
         'name_pt': 'Injecao de SQL'},
        {'test_id': 'WSTG-INPV-06', 'order': 2,
         'name': 'Testing for LDAP Injection',
         'name_pt': 'Injecao de LDAP'},
        {'test_id': 'WSTG-INPV-07', 'order': 3,
         'name': 'Testing for XML Injection',
         'name_pt': 'Injecao de XML'},
        {'test_id': 'WSTG-INPV-12', 'order': 4,
         'name': 'Testing for Command Injection',
         'name_pt': 'Injecao de Comando'},
        {'test_id': 'WSTG-INPV-17', 'order': 5,
         'name': 'Testing for Server-Side Template Injection',
         'name_pt': 'Injecao de Template Server-Side (SSTI)'},
    ],
    'A06:2025': [
        {'test_id': 'WSTG-BUSL-01', 'order': 1,
         'name': 'Testing for Business Logic Data Validation',
         'name_pt': 'Validacao de Dados na Logica de Negocio'},
        {'test_id': 'WSTG-BUSL-02', 'order': 2,
         'name': 'Testing for Ability to Forge Requests',
         'name_pt': 'Capacidade de Forjar Requisicoes'},
        {'test_id': 'WSTG-BUSL-05', 'order': 3,
         'name': 'Testing for Number of Times a Function Can Be Used',
         'name_pt': 'Limites de Uso de Funcoes'},
        {'test_id': 'WSTG-BUSL-07', 'order': 4,
         'name': 'Testing for Defenses Against Application Misuse',
         'name_pt': 'Defesas Contra Uso Indevido da Aplicacao'},
    ],
    'A07:2025': [
        {'test_id': 'WSTG-ATHN-01', 'order': 1,
         'name': 'Testing for Credentials Transported over an Encrypted Channel',
         'name_pt': 'Credenciais Transportadas por Canal Criptografado'},
        {'test_id': 'WSTG-ATHN-02', 'order': 2,
         'name': 'Testing for Default Credentials',
         'name_pt': 'Credenciais Padrao'},
        {'test_id': 'WSTG-ATHN-03', 'order': 3,
         'name': 'Testing for Weak Lock Out Mechanism',
         'name_pt': 'Mecanismo Fraco de Bloqueio de Conta'},
        {'test_id': 'WSTG-ATHN-04', 'order': 4,
         'name': 'Testing for Bypassing Authentication Schema',
         'name_pt': 'Bypass de Esquema de Autenticacao'},
        {'test_id': 'WSTG-ATHN-06', 'order': 5,
         'name': 'Testing for Browser Cache Weaknesses',
         'name_pt': 'Fraquezas de Cache do Navegador'},
        {'test_id': 'WSTG-ATHN-07', 'order': 6,
         'name': 'Testing for Weak Password Policy',
         'name_pt': 'Politica Fraca de Senhas'},
        {'test_id': 'WSTG-ATHN-08', 'order': 7,
         'name': 'Testing for Weak Security Question Answer',
         'name_pt': 'Pergunta de Seguranca Fraca'},
        {'test_id': 'WSTG-ATHN-09', 'order': 8,
         'name': 'Testing for Weak Password Change or Reset Functionalities',
         'name_pt': 'Funcionalidades Fracas de Alteracao/Redefinicao de Senha'},
        {'test_id': 'WSTG-ATHN-10', 'order': 9,
         'name': 'Testing for Weaker Authentication in Alternative Channel',
         'name_pt': 'Autenticacao Mais Fraca em Canal Alternativo'},
        {'test_id': 'WSTG-SESS-01', 'order': 10,
         'name': 'Testing for Session Management Schema',
         'name_pt': 'Esquema de Gerenciamento de Sessao'},
        {'test_id': 'WSTG-SESS-02', 'order': 11,
         'name': 'Testing for Cookies Attributes',
         'name_pt': 'Atributos de Cookies'},
        {'test_id': 'WSTG-SESS-03', 'order': 12,
         'name': 'Testing for Session Fixation',
         'name_pt': 'Fixacao de Sessao'},
        {'test_id': 'WSTG-SESS-05', 'order': 13,
         'name': 'Testing for Cross Site Request Forgery',
         'name_pt': 'Cross-Site Request Forgery (CSRF)'},
    ],
    'A08:2025': [
        {'test_id': 'WSTG-INPV-10', 'order': 1,
         'name': 'Testing for HTTP Incoming Requests',
         'name_pt': 'Requisicoes HTTP de Entrada'},
        {'test_id': 'WSTG-INPV-16', 'order': 2,
         'name': 'Testing for HTTP Splitting Smuggling',
         'name_pt': 'HTTP Splitting/Smuggling'},
    ],
    # A09:2025 (Security Logging and Alerting Failures) has no dedicated
    # WSTG tests in this dataset; the error-handling tests moved to A10.
    'A10:2025': [
        {'test_id': 'WSTG-ERRH-01', 'order': 1,
         'name': 'Testing for Improper Error Handling',
         'name_pt': 'Tratamento Inadequado de Erros'},
        {'test_id': 'WSTG-ERRH-02', 'order': 2,
         'name': 'Testing for Stack Traces',
         'name_pt': 'Rastreamento de Pilha (Stack Traces)'},
    ],
}


# ── OWASP API Security Top 10 2023 → test mappings ──────────────

OWASP_API_TESTS = {
    'API1:2023': [
        {'test_id': 'API-TEST-1-01', 'order': 1,
         'name': 'Testing Object ID Manipulation',
         'name_pt': 'Manipulacao de ID de Objeto'},
        {'test_id': 'API-TEST-1-02', 'order': 2,
         'name': 'Testing for IDOR in API Endpoints',
         'name_pt': 'IDOR em Endpoints de API'},
        {'test_id': 'API-TEST-1-03', 'order': 3,
         'name': 'Testing for Horizontal Privilege Escalation',
         'name_pt': 'Escalacao Horizontal de Privilegios'},
    ],
    'API2:2023': [
        {'test_id': 'API-TEST-2-01', 'order': 1,
         'name': 'Testing for Weak API Keys',
         'name_pt': 'Chaves de API Fracas'},
        {'test_id': 'API-TEST-2-02', 'order': 2,
         'name': 'Testing for JWT Vulnerabilities',
         'name_pt': 'Vulnerabilidades em JWT'},
        {'test_id': 'API-TEST-2-03', 'order': 3,
         'name': 'Testing for Token Expiration',
         'name_pt': 'Expiracao de Tokens'},
    ],
    'API3:2023': [
        {'test_id': 'API-TEST-3-01', 'order': 1,
         'name': 'Testing for Mass Assignment',
         'name_pt': 'Atribuicao em Massa (Mass Assignment)'},
        {'test_id': 'API-TEST-3-02', 'order': 2,
         'name': 'Testing for Excessive Data Exposure',
         'name_pt': 'Exposicao Excessiva de Dados'},
    ],
    'API4:2023': [
        {'test_id': 'API-TEST-4-01', 'order': 1,
         'name': 'Testing for Rate Limiting',
         'name_pt': 'Limitacao de Taxa (Rate Limiting)'},
        {'test_id': 'API-TEST-4-02', 'order': 2,
         'name': 'Testing for Resource Exhaustion',
         'name_pt': 'Esgotamento de Recursos'},
    ],
    'API5:2023': [
        {'test_id': 'API-TEST-5-01', 'order': 1,
         'name': 'Testing for Admin Endpoint Access',
         'name_pt': 'Acesso a Endpoints Administrativos'},
        {'test_id': 'API-TEST-5-02', 'order': 2,
         'name': 'Testing for Function Level Access Control',
         'name_pt': 'Controle de Acesso em Nivel de Funcao'},
    ],
    'API6:2023': [
        {'test_id': 'API-TEST-6-01', 'order': 1,
         'name': 'Testing for Business Flow Abuse',
         'name_pt': 'Abuso de Fluxos de Negocio'},
        {'test_id': 'API-TEST-6-02', 'order': 2,
         'name': 'Testing for Automation Threats',
         'name_pt': 'Ameacas de Automacao'},
    ],
    'API7:2023': [
        {'test_id': 'API-TEST-7-01', 'order': 1,
         'name': 'Testing for SSRF in API Parameters',
         'name_pt': 'SSRF em Parametros de API'},
        {'test_id': 'API-TEST-7-02', 'order': 2,
         'name': 'Testing for URL Redirect via API',
         'name_pt': 'Redirecionamento de URL via API'},
    ],
    'API8:2023': [
        {'test_id': 'API-TEST-8-01', 'order': 1,
         'name': 'Testing for CORS Misconfiguration',
         'name_pt': 'Configuracao Incorreta de CORS'},
        {'test_id': 'API-TEST-8-02', 'order': 2,
         'name': 'Testing for Verbose Error Messages',
         'name_pt': 'Mensagens de Erro Verbosas'},
        {'test_id': 'API-TEST-8-03', 'order': 3,
         'name': 'Testing for Missing Security Headers',
         'name_pt': 'Headers de Seguranca Ausentes'},
    ],
    'API9:2023': [
        {'test_id': 'API-TEST-9-01', 'order': 1,
         'name': 'Testing for Deprecated API Versions',
         'name_pt': 'Versoes Descontinuadas de API'},
        {'test_id': 'API-TEST-9-02', 'order': 2,
         'name': 'Testing for Undocumented Endpoints',
         'name_pt': 'Endpoints Nao Documentados'},
    ],
    'API10:2023': [
        {'test_id': 'API-TEST-10-01', 'order': 1,
         'name': 'Testing for Third-Party API Security',
         'name_pt': 'Seguranca de APIs de Terceiros'},
        {'test_id': 'API-TEST-10-02', 'order': 2,
         'name': 'Testing for Data Validation of External APIs',
         'name_pt': 'Validacao de Dados de APIs Externas'},
    ],
}


# ── OWASP Mobile Top 10 2024 → test mappings ────────────────────

OWASP_MOBILE_TESTS = {
    'M1:2024': [
        {'test_id': 'MOB-TEST-1-01', 'order': 1,
         'name': 'Testing for Hardcoded Credentials',
         'name_pt': 'Credenciais Hardcoded'},
        {'test_id': 'MOB-TEST-1-02', 'order': 2,
         'name': 'Testing for Insecure Credential Storage',
         'name_pt': 'Armazenamento Inseguro de Credenciais'},
    ],
    'M2:2024': [
        {'test_id': 'MOB-TEST-2-01', 'order': 1,
         'name': 'Testing for Third-Party Library Vulnerabilities',
         'name_pt': 'Vulnerabilidades em Bibliotecas de Terceiros'},
        {'test_id': 'MOB-TEST-2-02', 'order': 2,
         'name': 'Testing for Malicious SDK Detection',
         'name_pt': 'Deteccao de SDKs Maliciosos'},
    ],
    'M3:2024': [
        {'test_id': 'MOB-TEST-3-01', 'order': 1,
         'name': 'Testing for Biometric Bypass',
         'name_pt': 'Bypass de Biometria'},
        {'test_id': 'MOB-TEST-3-02', 'order': 2,
         'name': 'Testing for Local Authentication Bypass',
         'name_pt': 'Bypass de Autenticacao Local'},
        {'test_id': 'MOB-TEST-3-03', 'order': 3,
         'name': 'Testing for Client-Side Authorization',
         'name_pt': 'Autorizacao do Lado do Cliente'},
    ],
    'M4:2024': [
        {'test_id': 'MOB-TEST-4-01', 'order': 1,
         'name': 'Testing for SQL Injection in Mobile',
         'name_pt': 'Injecao de SQL em Mobile'},
        {'test_id': 'MOB-TEST-4-02', 'order': 2,
         'name': 'Testing for XSS in WebViews',
         'name_pt': 'XSS em WebViews'},
    ],
    'M5:2024': [
        {'test_id': 'MOB-TEST-5-01', 'order': 1,
         'name': 'Testing for Cleartext Traffic',
         'name_pt': 'Trafego em Texto Claro'},
        {'test_id': 'MOB-TEST-5-02', 'order': 2,
         'name': 'Testing for Certificate Pinning',
         'name_pt': 'Certificate Pinning'},
        {'test_id': 'MOB-TEST-5-03', 'order': 3,
         'name': 'Testing for SSL/TLS Configuration',
         'name_pt': 'Configuracao SSL/TLS'},
    ],
    'M6:2024': [
        {'test_id': 'MOB-TEST-6-01', 'order': 1,
         'name': 'Testing for PII Data Leakage',
         'name_pt': 'Vazamento de Dados PII'},
        {'test_id': 'MOB-TEST-6-02', 'order': 2,
         'name': 'Testing for Tracking and Analytics',
         'name_pt': 'Rastreamento e Analytics'},
    ],
    'M7:2024': [
        {'test_id': 'MOB-TEST-7-01', 'order': 1,
         'name': 'Testing for Code Obfuscation',
         'name_pt': 'Ofuscacao de Codigo'},
        {'test_id': 'MOB-TEST-7-02', 'order': 2,
         'name': 'Testing for Anti-Tampering Mechanisms',
         'name_pt': 'Mecanismos Anti-Adulteracao'},
    ],
    'M8:2024': [
        {'test_id': 'MOB-TEST-8-01', 'order': 1,
         'name': 'Testing for Debug Mode in Production',
         'name_pt': 'Modo Debug em Producao'},
        {'test_id': 'MOB-TEST-8-02', 'order': 2,
         'name': 'Testing for Backup Configuration',
         'name_pt': 'Configuracao de Backup'},
    ],
    'M9:2024': [
        {'test_id': 'MOB-TEST-9-01', 'order': 1,
         'name': 'Testing for Sensitive Data in Local Storage',
         'name_pt': 'Dados Sensiveis em Armazenamento Local'},
        {'test_id': 'MOB-TEST-9-02', 'order': 2,
         'name': 'Testing for Sensitive Data in Logs',
         'name_pt': 'Dados Sensiveis em Logs'},
        {'test_id': 'MOB-TEST-9-03', 'order': 3,
         'name': 'Testing for Clipboard Data Leakage',
         'name_pt': 'Vazamento de Dados na Area de Transferencia'},
    ],
    'M10:2024': [
        {'test_id': 'MOB-TEST-10-01', 'order': 1,
         'name': 'Testing for Weak Encryption Algorithms',
         'name_pt': 'Algoritmos de Criptografia Fracos'},
        {'test_id': 'MOB-TEST-10-02', 'order': 2,
         'name': 'Testing for Insecure Key Management',
         'name_pt': 'Gerenciamento Inseguro de Chaves'},
    ],
}


# ── Map slug → (framework_slug, test_data, has_urls) ─────────────

FRAMEWORK_SLUG_MAP = {
    'web': 'owasp_web',
    'api': 'owasp_api',
    'mobile': 'owasp_mobile',
}

TESTS_DATA = {
    'web': OWASP_WEB_TESTS,
    'api': OWASP_API_TESTS,
    'mobile': OWASP_MOBILE_TESTS,
}


class Command(BaseCommand):
    help = (
        'Ingestao de itens do OWASP Testing Guide vinculados ao OWASP Top 10 '
        '(Web/WSTG, API Security, Mobile). Cria/atualiza os testes de cada item.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--framework',
            type=str,
            choices=['web', 'api', 'mobile'],
            help='Ingerir apenas testes de um framework especifico (web, api ou mobile). '
                 'Se omitido, todos serao processados.',
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Limpar todos os testes OWASP existentes antes da ingestao',
        )

    def handle(self, *args, **options):
        fw_filter = options.get('framework')
        clear = options.get('clear', False)

        if clear:
            self._clear_data(fw_filter)

        frameworks_to_process = (
            [fw_filter] if fw_filter else ['web', 'api', 'mobile']
        )

        stats = {}
        with transaction.atomic():
            for key in frameworks_to_process:
                count = self._ingest_tests(key)
                stats[key] = count

        self._print_stats(stats)

    def _clear_data(self, fw_filter=None):
        self.stdout.write('Limpando testes OWASP existentes...')
        qs = OwaspTestGuide.objects.all()
        if fw_filter:
            fw_slug = FRAMEWORK_SLUG_MAP[fw_filter]
            qs = qs.filter(owasp_item__framework__slug=fw_slug)
        deleted, _ = qs.delete()
        self.stdout.write(self.style.SUCCESS(
            f'Dados limpos com sucesso ({deleted} registros removidos).'
        ))

    def _ingest_tests(self, key):
        """Ingest test guide items for a given framework key."""
        fw_slug = FRAMEWORK_SLUG_MAP[key]
        tests_map = TESTS_DATA[key]
        use_urls = (key == 'web')

        self.stdout.write(f'Ingerindo testes para framework: {fw_slug}...')
        count = 0

        for owasp_id, tests in tests_map.items():
            try:
                item = OwaspItem.objects.get(
                    owasp_id=owasp_id,
                    framework__slug=fw_slug,
                )
            except OwaspItem.DoesNotExist:
                self.stdout.write(self.style.WARNING(
                    f'  OwaspItem nao encontrado: {owasp_id} (framework={fw_slug}) - pulando'
                ))
                continue

            for test_data in tests:
                test_id = test_data['test_id']
                url = wstg_url(test_id) if use_urls else ''

                OwaspTestGuide.objects.update_or_create(
                    owasp_item=item,
                    test_id=test_id,
                    defaults={
                        'name': test_data['name'],
                        'name_pt': test_data['name_pt'],
                        'url': url,
                        'order': test_data['order'],
                    },
                )
                count += 1

        self.stdout.write(self.style.SUCCESS(f'  {count} testes processados.'))
        return count

    def _print_stats(self, stats):
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write(self.style.SUCCESS('OWASP Testing Guide - Ingestao concluida!'))
        self.stdout.write('=' * 50)

        for key, count in stats.items():
            fw_slug = FRAMEWORK_SLUG_MAP[key]
            db_count = OwaspTestGuide.objects.filter(
                owasp_item__framework__slug=fw_slug,
            ).count()
            self.stdout.write(f'  {fw_slug:.<35} {db_count} testes')

        total = OwaspTestGuide.objects.count()
        self.stdout.write(f'  {"Total":.<35} {total} testes')
        self.stdout.write('=' * 50)
