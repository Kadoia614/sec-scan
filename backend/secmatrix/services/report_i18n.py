"""Translations for the report templates and generated charts.

The company (`Company.report_language`) decides which language every hardcoded
string of the report is rendered in. Two languages are supported: `pt-br` and
`en`.

Two kinds of translations live here:

* `get_labels(lang)` — labels used from Python (chart titles, status maps,
  month names). Consumed by `report_generator` / `report_data_collector`.
* `get_strings(lang, **fmt)` — every hardcoded string of the HTML template,
  exposed to it as the `t` context variable. Prose entries may contain
  `{placeholders}` which are filled with the `fmt` values.
"""

DEFAULT_LANGUAGE = 'pt-br'

LANGUAGE_CHOICES = [
    ('pt-br', 'Português (Brasil)'),
    ('en', 'English'),
]

SUPPORTED_LANGUAGES = [code for code, _ in LANGUAGE_CHOICES]

# html lang attribute per language
HTML_LANG = {
    'pt-br': 'pt-BR',
    'en': 'en',
}

# `lang` attribute stamped on the DrawingML runs of a generated PPTX
PPTX_LANG = {
    'pt-br': 'pt-BR',
    'en': 'en-US',
}


def normalize_language(value):
    """Return a supported language code for any input (falls back to default)."""
    if not value:
        return DEFAULT_LANGUAGE

    value = str(value).strip().lower().replace('_', '-')
    if value in SUPPORTED_LANGUAGES:
        return value

    # Accept variants like 'pt', 'pt-BR', 'en-US'
    prefix = value.split('-')[0]
    if prefix == 'pt':
        return 'pt-br'
    if prefix == 'en':
        return 'en'

    return DEFAULT_LANGUAGE


def get_company_language(company):
    """Report language configured for a company."""
    return normalize_language(getattr(company, 'report_language', None))


def get_pentest_language(pentest):
    """Report language configured for the company owning a pentest."""
    return get_company_language(getattr(pentest, 'company', None))


# ---------------------------------------------------------------------------
# Labels used from Python code (charts, status maps, dates)
# ---------------------------------------------------------------------------

_LABELS = {
    'pt-br': {
        'months': {
            1: 'janeiro', 2: 'fevereiro', 3: 'março', 4: 'abril',
            5: 'maio', 6: 'junho', 7: 'julho', 8: 'agosto',
            9: 'setembro', 10: 'outubro', 11: 'novembro', 12: 'dezembro',
        },
        'status_display': {
            'running': 'Em execução',
            'success': 'Executado com sucesso',
            'failure': 'Executado sem sucesso',
            'caveat': 'Executado com ressalvas',
        },
        'attack_chain_status': {
            'running': 'Em execução',
            'success': 'Sucesso',
            'failure': 'Sem sucesso',
            'caveat': 'Com ressalvas',
        },
        'retest_status_display': {
            'pending': 'Pendente',
            'mitigated': 'Mitigado',
            'not_reproducible': 'Não foi possível reproduzir',
            'not_fixed': 'Não corrigido',
        },
        'detection_status_labels': {
            'blocked': 'Bloqueado',
            'partial_block': 'Bloqueado parcial',
            'not_detected': 'Não detectado',
            'detected': 'Detectado',
            'partial_detect': 'Detectado parcial',
            'not_applicable': 'Não aplicável',
            'not_integrated': 'Não integrado',
        },
        'detection_method_labels': {
            'siem': 'SIEM',
            'edr': 'EDR',
            'ids_ips': 'IDS/IPS',
            'ndr': 'NDR',
            'waf': 'WAF',
            'dlp': 'DLP',
            'av': 'Antivírus',
            'email_gateway': 'Email Gateway',
            'manual': 'Análise manual',
            'threat_hunting': 'Threat Hunting',
            'log_analysis': 'Análise de logs',
            'user_report': 'Reporte de usuário',
            'other': 'Outro',
            'sem_apontamento': 'Sem apontamento',
        },
        'confidence_labels': {
            'critical': 'Crítica',
            'high': 'Alta',
            'medium': 'Média',
            'low': 'Baixa',
            'sem_apontamento': 'Sem apontamento',
        },
        'response_status_labels': {
            'no_incident': 'Não gerou incidente',
            'responding': 'Respondendo',
            'contained': 'Contido',
            'eradicated': 'Erradicado',
            'recovered': 'Recuperado',
            'closed': 'Encerrado',
        },
        'chart_severity_title': 'Severidade',
        'chart_detection_rate': 'Taxa de Detecção',
        'chart_tools_title': 'Ferramentas de Segurança',
        'chart_siem_title': 'SIEM',
        'chart_confidence_title': 'Confiança das Detecções',
        'chart_method_title': 'Detecções por Método',
        'other_section': 'Outros',
        'system_author': 'Sistema',
        'yes': 'Sim',
        'no': 'Não',
    },
    'en': {
        'months': {
            1: 'January', 2: 'February', 3: 'March', 4: 'April',
            5: 'May', 6: 'June', 7: 'July', 8: 'August',
            9: 'September', 10: 'October', 11: 'November', 12: 'December',
        },
        'status_display': {
            'running': 'In progress',
            'success': 'Executed successfully',
            'failure': 'Executed without success',
            'caveat': 'Execution with Remarks',
        },
        'attack_chain_status': {
            'running': 'In progress',
            'success': 'Success',
            'failure': 'No success',
            'caveat': 'With Remarks',
        },
        'retest_status_display': {
            'pending': 'Pending',
            'mitigated': 'Mitigated',
            'not_reproducible': 'Could not be reproduced',
            'not_fixed': 'Not fixed',
        },
        'detection_status_labels': {
            'blocked': 'Blocked',
            'partial_block': 'Partially blocked',
            'not_detected': 'Not detected',
            'detected': 'Detected',
            'partial_detect': 'Partially detected',
            'not_applicable': 'Not applicable',
            'not_integrated': 'Not integrated',
        },
        'detection_method_labels': {
            'siem': 'SIEM',
            'edr': 'EDR',
            'ids_ips': 'IDS/IPS',
            'ndr': 'NDR',
            'waf': 'WAF',
            'dlp': 'DLP',
            'av': 'Antivirus',
            'email_gateway': 'Email Gateway',
            'manual': 'Manual analysis',
            'threat_hunting': 'Threat Hunting',
            'log_analysis': 'Log analysis',
            'user_report': 'User report',
            'other': 'Other',
            'sem_apontamento': 'No finding',
        },
        'confidence_labels': {
            'critical': 'Critical',
            'high': 'High',
            'medium': 'Medium',
            'low': 'Low',
            'sem_apontamento': 'No finding',
        },
        'response_status_labels': {
            'no_incident': 'No incident raised',
            'responding': 'Responding',
            'contained': 'Contained',
            'eradicated': 'Eradicated',
            'recovered': 'Recovered',
            'closed': 'Closed',
        },
        'chart_severity_title': 'Severity',
        'chart_detection_rate': 'Detection Rate',
        'chart_tools_title': 'Security Tools',
        'chart_siem_title': 'SIEM',
        'chart_confidence_title': 'Detection Confidence',
        'chart_method_title': 'Detections by Method',
        'other_section': 'Other',
        'system_author': 'System',
        'yes': 'Yes',
        'no': 'No',
    },
}


def get_labels(lang=None):
    """Return the Python-side label map for a language."""
    return _LABELS[normalize_language(lang)]


# ---------------------------------------------------------------------------
# Date formatting
# ---------------------------------------------------------------------------

def format_full_date(dt, lang=None):
    """`22 de março de 2026` / `March 22, 2026`."""
    lang = normalize_language(lang)
    month = _LABELS[lang]['months'][dt.month]
    if lang == 'en':
        return f'{month} {dt.day}, {dt.year}'
    return f'{dt.day} de {month} de {dt.year}'


def format_month_year(dt, lang=None):
    """`março de 2026` / `March 2026`."""
    lang = normalize_language(lang)
    month = _LABELS[lang]['months'][dt.month]
    if lang == 'en':
        return f'{month} {dt.year}'
    return f'{month} de {dt.year}'


def format_full_datetime(dt, lang=None):
    """Full date plus `HH:MM`."""
    return f'{format_full_date(dt, lang)} {dt.strftime("%H:%M")}'


def short_datetime_format(lang=None):
    """`strftime`/`strptime` pattern used by `format_short_datetime`."""
    if normalize_language(lang) == 'en':
        return '%m/%d/%Y %H:%M'
    return '%d/%m/%Y %H:%M'


def format_short_datetime(dt, lang=None):
    """`22/03/2026 14:30` / `03/22/2026 14:30`."""
    return dt.strftime(short_datetime_format(lang))


def parse_short_datetime(value, lang=None):
    """Parse back a `format_short_datetime` string. `None` when it does not match."""
    if not value:
        return None
    try:
        from datetime import datetime as _dt
        return _dt.strptime(value, short_datetime_format(lang))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Template strings (exposed to the HTML template as `t`)
# ---------------------------------------------------------------------------

_STRINGS = {
    'pt-br': {
        # Page furniture
        'page_header_prefix': 'Relatório técnico –',
        'page_footer_between': 'Documento confidencial entre',
        'page_footer_and': 'e',
        'page_word': 'Página:',
        'page_of': 'de',

        # Cover
        'cover_title_line1': 'Relatório',
        'cover_title_line2': 'Técnico',
        'cover_subtitle': 'Teste de Invasão',
        'cover_client_label': 'Executado para:',

        # 1. Document details
        'document_details': 'Detalhes do Documento',
        'classification': 'Classificação',
        'last_revision': 'Última revisão',
        'author': 'Autor',
        'version': 'Versão',
        'col_identification': 'Identificação',
        'col_date': 'Data',
        'col_author': 'Autor',
        'stakeholders': 'Partes interessadas',
        'col_company': 'Empresa',
        'col_name': 'Nome',
        'col_contact': 'Contato',

        # 2. TOC
        'table_of_contents': 'Sumário',

        # 3. Executive summary
        'executive_summary': 'Sumário Executivo',
        'overview': 'Overview',
        'scope': 'Contexto e escopo',
        'scope_table_title': 'Escopo do teste',
        'schedule': 'Cronograma',
        'schedule_intro': 'O cronograma a seguir apresenta as fases e marcos do teste de invasão.',
        'methodology': 'Metodologia',
        'methodology_applied_title': 'Metodologia Aplicada',
        'methodology_applied_badge': 'Aplicado',
        'methodology_applied_intro': (
            'Para conduzir os testes de intrusão, utilizamos uma dentre três diferentes '
            'abordagens: Black Box, Gray Box ou White Box. Para conduzir este teste, foi '
            'utilizada a abordagem {applied}:'
        ),
        'methodology_rows': [
            {
                'key': 'black_box',
                'label': 'Black Box',
                'description': (
                    'Nesta abordagem, o projeto é conduzido "às cegas", replicando cenários '
                    'onde os atacantes são agentes externos sem quaisquer informações sobre o '
                    'alvo além do que se encontra publicamente disponível. Durante os testes na '
                    'metodologia Black Box, a organização, em geral, não possui conhecimento '
                    'sobre as atividades ofensivas, excetuando-se stakeholders e participantes '
                    'diretos.'
                ),
            },
            {
                'key': 'gray_box',
                'label': 'Gray Box',
                'description': (
                    'Na metodologia Gray Box, o projeto é conduzido de dentro da rede '
                    'corporativa, replicando um agente de ameaça com acesso a informações '
                    'referentes à organização e com algum nível de acesso à infraestrutura; '
                    'também poderão ser executados cenários a partir da Internet. Assim como na '
                    'metodologia Black Box, durante o Gray Box a organização não possui '
                    'conhecimento sobre a realização do projeto, com exceção de stakeholders e '
                    'participantes diretos.'
                ),
            },
            {
                'key': 'white_box',
                'label': 'White Box',
                'description': (
                    'Na abordagem White Box, o projeto é conduzido de dentro da infraestrutura '
                    'da organização com privilégios de um colaborador/funcionário, replicando o '
                    'potencial impacto de um insider (ameaça interna) que possui total acesso às '
                    'informações e aos sistemas da organização.'
                ),
            },
        ],
        'observations': 'Principais Observações de Melhoria dos Controles e Processos',
        'results_summary': 'Sumário dos resultados',
        'severity_classification': 'Tabela de classificação por severidade',
        'attack_chain': 'Cadeia de Ataque',
        'blue_team_kpis': 'Indicadores do Blue Team',
        'detection_consolidated': 'Detecção consolidada — Ferramentas vs SIEM',
        'mttd_mttc': 'MTTD & MTTC — Ferramentas vs SIEM',
        'tool_efficacy': 'Eficácia por ferramenta de detecção',
        'position_coverage': 'Cobertura por posição tática',
        'detection_metrics': 'Métricas de detecção',
        'incident_response': 'Resposta a incidentes',

        'exec_intro_p1': (
            'O documento tem como objetivo destacar as conclusões identificadas durante a '
            '"Avaliação de Segurança" na infraestrutura da "{company_name}", conforme descrito '
            'na seção "3.2 Contexto e Escopo".'
        ),
        'exec_intro_p2': (
            'Os resultados apresentados refletem a metodologia e o processo seguido pelo analista '
            'durante a realização dos testes, evidenciando as etapas e técnicas utilizadas para '
            'identificar e explorar vulnerabilidades no ambiente. A análise inclui uma visão '
            'detalhada dos pontos de entrada, exploração de falhas e os caminhos traçados para '
            'atingir os objetivos dos testes dentro do prazo estabelecido.'
        ),
        'exec_intro_p3': 'Para cada apontamento, as seguintes informações são fornecidas:',
        'finding_info_items': [
            {'label': 'Severidade:', 'text': 'a pontuação do apontamento ("3.5.1 Tabela de classificação por severidade").'},
            {'label': 'Recursos afetados:', 'text': 'quais componentes o apontamento está presente e/ou relacionado.'},
            {'label': 'Status:', 'text': 'status atual do apontamento.'},
            {'label': 'Descrição:', 'text': 'tipo e contexto do apontamento detectado.'},
            {'label': 'Prova de Conceito:', 'text': 'evidências e/ou etapas para reprodução.'},
            {'label': 'Remediação sugerida:', 'text': 'configurações ou ações necessárias para remediar o apontamento.'},
        ],

        # Default texts when the pentest content is empty
        'default_overview': (
            '<p>Entre o período de {start_date} até {end_date} o time realizou o teste de '
            'invasão em metodologia {pentest_type_display}.</p>'
        ),
        'default_scope': (
            '<p>Por se tratar de um teste de segurança em metodologia {pentest_type_display}, os '
            'analistas envolvidos no teste realizaram a avaliação de segurança tendo como escopo '
            'a identificação de vulnerabilidades e obtenção de acesso a dados confidenciais.</p>'
        ),
        'default_methodology': (
            '<p>Os testes foram realizados baseados nos frameworks PTES (Penetration Testing '
            'Execution Standard), OWASP Testing Guide v4.2 e MITRE ATT&amp;CK framework, tendo as '
            'atividades do teste de invasão, seguido as etapas descritas abaixo:</p>'
            '<ul>'
            '<li><strong>Planejamento</strong> – coleta dos objetivos do cliente e definição das regras de abordagem;</li>'
            '<li><strong>Coletas de informações e enumeração</strong> – realização de varredura, coleta de informações '
            'e enumeração de potenciais vulnerabilidades e fraquezas para exploração;</li>'
            '<li><strong>Descoberta, Exploração e Remediações</strong> – Validação das vulnerabilidades encontradas, '
            'através da exploração e realização de novas descobertas a partir de novos acessos obtidos, oferecendo as '
            'remediações e recomendações para aquilo que estiver fora de conformidade;</li>'
            '<li><strong>Report</strong> – Documentação de todas as vulnerabilidades e possíveis explorações '
            'encontradas, falhas e forças do cliente.</li>'
            '</ul>'
        ),
        'default_observations': (
            '<p>Dentre as principais observações de melhorias realizadas, podemos destacar:</p>'
            '<ol>'
            '<li>Implementação de um SIEM bem como tratamento e respostas a incidentes</li>'
            '<li>Utilização de MFA e captcha em todas aplicações (internas e externas)</li>'
            '<li>Utilização de cofre de senha para credenciais de alto privilégio e de credenciais de sistema</li>'
            '<li>Implementar controle e segregação de rede</li>'
            '<li>Monitoramento dos vazamentos de credenciais</li>'
            '<li>Hardenização de servidores quanto as melhores práticas</li>'
            '</ol>'
        ),
        'default_final_considerations': (
            '<p>Este relatório apresentou os resultados da avaliação de segurança realizada no ambiente da '
            '{company_name}. As vulnerabilidades identificadas foram documentadas com suas respectivas descrições, '
            'impactos, provas de conceito e remediações sugeridas.</p>'
            '<p>Recomenda-se que as vulnerabilidades críticas e de alta severidade sejam tratadas com prioridade, '
            'seguidas das de média e baixa severidade. A implementação das remediações sugeridas contribuirá '
            'significativamente para o fortalecimento da postura de segurança da organização.</p>'
            '<p>Após a aplicação das correções, é aconselhável a realização de um reteste para validar a eficácia '
            'das medidas implementadas.</p>'
        ),

        # 3.5 Results summary
        'severity_chart_intro': 'O gráfico a seguir mostra o número de vulnerabilidades encontradas por severidade:',
        'col_id': 'ID',
        'col_vulnerability': 'Vulnerabilidade',
        'col_severity': 'Severidade',
        'col_status': 'Status',
        'col_retest': 'Reteste',
        'col_description': 'Descrição',
        'severity_rows': [
            {
                'label': 'CRITICAL',
                'css': 'critical',
                'description': (
                    'Vulnerabilidade que permite comprometer toda a aplicação, host e/ou infraestrutura. Em alguns '
                    'casos, ela permite acesso, em leitura e/ou escrita, a dados altamente sensíveis, impactando '
                    'totalmente os recursos em termos de confidencialidade, integridade e disponibilidade. Geralmente, '
                    'tais vulnerabilidades podem ser exploradas sem a necessidade de credenciais válidas, sem '
                    'dificuldade considerável e com a possibilidade de ataques automatizados, altamente confiáveis e '
                    'acionáveis remotamente.'
                ),
            },
            {
                'label': 'HIGH',
                'css': 'high',
                'description': (
                    'Vulnerabilidade que afeta significativamente a confidencialidade, integridade e disponibilidade '
                    'de dados confidenciais e sensíveis. No entanto, os pré-requisitos para o ataque afetam a '
                    'probabilidade de sucesso, como a presença de controles ou mitigações e a necessidade de um '
                    'determinado conjunto de privilégios.'
                ),
            },
            {
                'label': 'MEDIUM',
                'css': 'medium',
                'description': (
                    'Vulnerabilidade que permite obter apenas um conjunto limitado ou menos sensível de dados, '
                    'comprometendo parcialmente a confidencialidade. Em alguns casos, pode afetar a integridade e a '
                    'disponibilidade das informações, mas com um nível de severidade menor. Além disso, as chances de '
                    'sucesso dessa vulnerabilidade podem depender de fatores externos e/ou condições fora do controle '
                    'do atacante.'
                ),
            },
            {
                'label': 'LOW',
                'css': 'low',
                'description': (
                    'Vulnerabilidade que resulta em uma perda limitada de confidencialidade, integridade e '
                    'disponibilidade dos dados. Em alguns casos, depende de condições que não estão alinhadas a um '
                    'cenário real ou exige que o atacante tenha acesso a credenciais com um alto nível de privilégios. '
                    'Além disso, uma vulnerabilidade de baixa severidade pode fornecer informações úteis para explorar '
                    'com sucesso uma vulnerabilidade de maior impacto.'
                ),
            },
            {
                'label': 'INFORMATIONAL',
                'css': 'info',
                'description': (
                    'Problemas que não impactam diretamente a confidencialidade, integridade e disponibilidade. '
                    'Geralmente, esses problemas indicam a ausência de mecanismos de segurança ou a configuração '
                    'inadequada deles. A mitigação desse tipo de problema aumenta o nível geral de segurança do '
                    'sistema e, em alguns casos, pode prevenir novas vulnerabilidades potenciais e/ou limitar o '
                    'impacto das vulnerabilidades existentes.'
                ),
            },
        ],

        # Attack chain
        'attack_chain_intro': (
            'O gráfico abaixo ilustra a cadeia de dependências entre os apontamentos identificados durante o teste. '
            'Atividades conectadas diretamente ao nó raiz não possuem dependências, enquanto as demais seguem a ordem '
            'de execução conforme suas relações de dependência.'
        ),

        # Blue team
        'detection_coverage': 'Cobertura de detecção',
        'mttd_label': 'MTTD (Tempo médio de detecção)',
        'mttr_label': 'MTTR (Tempo médio de resposta)',
        'simulation_efficiency': 'Eficiência da simulação',
        'handled_suffix': 'tratados',
        'detection_consolidated_intro': (
            'Os gráficos abaixo apresentam a taxa de detecção consolidada por canal, comparando as ferramentas de '
            'segurança e o SIEM:'
        ),
        'comparison': 'Comparativo',
        'col_tools': 'Ferramentas',
        'col_siem': 'SIEM',
        'gap_between_channels': 'Gap entre canais',
        'gap_note': (
            '<strong>Gap entre canais</strong> representa a diferença, em pontos percentuais (pp), entre a taxa de '
            'detecção das ferramentas de segurança e a taxa de detecção do SIEM. É calculado como: <em>Taxa de '
            'Detecção Ferramentas − Taxa de Detecção SIEM</em>. Um valor positivo indica que as ferramentas '
            'detectaram proporcionalmente mais atividades que o SIEM; um valor negativo indica o contrário.'
        ),
        'mttd_tools': 'MTTD Ferramentas',
        'mttd_siem': 'MTTD SIEM',
        'mttd_delta': 'Delta MTTD (SIEM / Ferramentas)',
        'mttc_tools': 'MTTC Ferramentas',
        'mttc_siem': 'MTTC SIEM',
        'col_tool': 'Ferramenta',
        'col_blocked': 'Bloqueado',
        'col_partial_block': 'Bloq. parcial',
        'col_detected': 'Detectado',
        'col_partial_detect': 'Detect. parcial',
        'col_not_detected': 'Não detectado',
        'col_score': 'Score',
        'tool_score_note': (
            'Score de 0 a 5 — ponderado pela criticidade e quantidade total de achados. Bloqueado=1.0 | '
            'Bloq. parcial=0.7 | Detectado=0.5 | Detect. parcial=0.3 | Não detectado=0.'
        ),
        'col_tactical_position': 'Posição tática',
        'col_critical': 'Crítico',
        'col_high': 'Alto',
        'col_medium': 'Médio',
        'col_low': 'Baixo',
        'col_info': 'Info',
        'col_total': 'Total',
        'position_score_note': (
            'Cenários agrupados por posição tática. Score ponderado de 0 a 5 pela criticidade e status de detecção.'
        ),
        'false_positive_rate': 'Taxa de falso positivo',
        'true_positives': 'Verdadeiros positivos',
        'col_quantity': 'Quantidade',

        # 4. Findings
        'details': 'Detalhamento',
        'details_intro': (
            'O detalhamento abaixo foi ordenado com base na sequência de cadeia de ataque, desta forma não '
            'necessariamente seguindo uma sequência cronológica, nem tampouco de criticidade.'
        ),
        'affected_resources': 'Recursos afetados',
        'retest_status': 'Status do Reteste',
        'description': 'Descrição',
        'caveats': 'Ressalvas',
        'proof_of_concept': 'Prova de conceito',
        'suggested_remediation': 'Remediação sugerida',
        'retest_result': 'Resultado do reteste',
        'retest_observations': 'Observações do reteste',
        'retest_evidences': 'Evidências do reteste',
        'figure': 'Figura',
        'detection_blue_team': 'Detecção — Blue Team',
        'tools': 'Ferramentas',
        'status_tools': 'Status Ferramentas',
        'status_siem': 'Status SIEM',
        'tool_detected_at': 'Detecção por ferramenta',
        'tool_contained_at': 'Contenção por ferramenta',
        'siem_detected_at': 'Detecção pelo SIEM',
        'siem_contained_at': 'Contenção pelo SIEM',
        'detection_observations': 'Observações da detecção',
        'detection_evidences': 'Evidências da detecção',
        'incident_response_single': 'Resposta a incidente',
        'responsible': 'Responsável',
        'response_started_at': 'Início da resposta',
        'response_completed_at': 'Conclusão da resposta',
        'containment_actions': 'Ações de contenção',
        'eradication_actions': 'Ações de erradicação',
        'recovery_actions': 'Ações de recuperação',
        'response_observations': 'Observações da resposta',

        # 5. Retest
        'retest_result_section': 'Resultado do Reteste',
        'retest_intro': (
            'O reteste "<strong>{retest_name}</strong>" foi realizado para validar as correções aplicadas nos '
            'apontamentos identificados durante o teste de invasão original.'
        ),
        'retest_total': 'Total de apontamentos',
        'retest_mitigated': 'Mitigados',
        'retest_not_fixed': 'Não corrigidos',
        'retest_not_reproducible': 'Não foi possível reproduzir',
        'retest_pending': 'Pendentes',
        'retest_details_per_finding': 'Detalhamento por apontamento',
        'col_original_status': 'Status Original',
        'col_retest_status': 'Status Reteste',

        # 6. Final considerations
        'final_considerations': 'Considerações finais',
    },

    'en': {
        # Page furniture
        'page_header_prefix': 'Technical report –',
        'page_footer_between': 'Confidential document between',
        'page_footer_and': 'and',
        'page_word': 'Page:',
        'page_of': 'of',

        # Cover
        'cover_title_line1': 'Technical',
        'cover_title_line2': 'Report',
        'cover_subtitle': 'Penetration Test',
        'cover_client_label': 'Performed for:',

        # 1. Document details
        'document_details': 'Document Details',
        'classification': 'Classification',
        'last_revision': 'Last revision',
        'author': 'Author',
        'version': 'Version',
        'col_identification': 'Identification',
        'col_date': 'Date',
        'col_author': 'Author',
        'stakeholders': 'Stakeholders',
        'col_company': 'Company',
        'col_name': 'Name',
        'col_contact': 'Contact',

        # 2. TOC
        'table_of_contents': 'Table of Contents',

        # 3. Executive summary
        'executive_summary': 'Executive Summary',
        'overview': 'Overview',
        'scope': 'Context and scope',
        'scope_table_title': 'Test scope',
        'schedule': 'Schedule',
        'schedule_intro': 'The schedule below shows the phases and milestones of the penetration test.',
        'methodology': 'Methodology',
        'methodology_applied_title': 'Applied Methodology',
        'methodology_applied_badge': 'Applied',
        'methodology_applied_intro': (
            'To conduct the penetration tests, we use one of three different approaches: '
            'Black Box, Gray Box or White Box. For this engagement, the {applied} approach '
            'was used:'
        ),
        'methodology_rows': [
            {
                'key': 'black_box',
                'label': 'Black Box',
                'description': (
                    'In this approach the project is conducted "blind", replicating scenarios '
                    'where attackers are external agents with no information about the target '
                    'beyond what is publicly available. During Black Box testing the '
                    'organization generally has no knowledge of the offensive activities, '
                    'except for stakeholders and direct participants.'
                ),
            },
            {
                'key': 'gray_box',
                'label': 'Gray Box',
                'description': (
                    'In the Gray Box methodology the project is conducted from within the '
                    'corporate network, replicating a threat actor with access to information '
                    'about the organization and some level of access to the infrastructure; '
                    'scenarios may also be run from the Internet. As with Black Box, during '
                    'Gray Box the organization has no knowledge of the engagement, except for '
                    'stakeholders and direct participants.'
                ),
            },
            {
                'key': 'white_box',
                'label': 'White Box',
                'description': (
                    'In the White Box approach the project is conducted from within the '
                    'organization\'s infrastructure with the privileges of an employee, '
                    'replicating the potential impact of an insider threat with full access to '
                    'the organization\'s information and systems.'
                ),
            },
        ],
        'observations': 'Key Improvement Observations on Controls and Processes',
        'results_summary': 'Summary of results',
        'severity_classification': 'Severity classification table',
        'attack_chain': 'Attack Chain',
        'blue_team_kpis': 'Blue Team Indicators',
        'detection_consolidated': 'Consolidated detection — Tools vs SIEM',
        'mttd_mttc': 'MTTD & MTTC — Tools vs SIEM',
        'tool_efficacy': 'Effectiveness by detection tool',
        'position_coverage': 'Coverage by tactical position',
        'detection_metrics': 'Detection metrics',
        'incident_response': 'Incident response',

        'exec_intro_p1': (
            'The purpose of this document is to highlight the conclusions identified during the '
            '"Security Assessment" of the "{company_name}" infrastructure, as described in section '
            '"3.2 Context and scope".'
        ),
        'exec_intro_p2': (
            'The results presented reflect the methodology and the process followed by the analyst while '
            'performing the tests, showing the stages and techniques used to identify and exploit '
            'vulnerabilities in the environment. The analysis includes a detailed view of the entry points, '
            'the exploitation of flaws and the paths taken to reach the objectives of the tests within the '
            'agreed timeframe.'
        ),
        'exec_intro_p3': 'For each finding, the following information is provided:',
        'finding_info_items': [
            {'label': 'Severity:', 'text': 'the score of the finding ("3.5.1 Severity classification table").'},
            {'label': 'Affected resources:', 'text': 'which components the finding is present in and/or related to.'},
            {'label': 'Status:', 'text': 'current status of the finding.'},
            {'label': 'Description:', 'text': 'type and context of the finding detected.'},
            {'label': 'Proof of Concept:', 'text': 'evidence and/or steps to reproduce.'},
            {'label': 'Suggested remediation:', 'text': 'settings or actions required to remediate the finding.'},
        ],

        # Default texts when the pentest content is empty
        'default_overview': (
            '<p>Between {start_date} and {end_date} the team performed the penetration test using the '
            '{pentest_type_display} methodology.</p>'
        ),
        'default_scope': (
            '<p>As this is a security test using the {pentest_type_display} methodology, the analysts involved '
            'carried out the security assessment with the scope of identifying vulnerabilities and obtaining '
            'access to confidential data.</p>'
        ),
        'default_methodology': (
            '<p>The tests were performed based on the PTES (Penetration Testing Execution Standard), OWASP '
            'Testing Guide v4.2 and MITRE ATT&amp;CK frameworks, with the penetration test activities following '
            'the stages described below:</p>'
            '<ul>'
            '<li><strong>Planning</strong> – gathering the client objectives and defining the rules of engagement;</li>'
            '<li><strong>Information gathering and enumeration</strong> – scanning, information gathering and '
            'enumeration of potential vulnerabilities and weaknesses for exploitation;</li>'
            '<li><strong>Discovery, Exploitation and Remediation</strong> – Validation of the vulnerabilities found, '
            'through exploitation and new discoveries made from the newly obtained access, providing the remediations '
            'and recommendations for anything found to be non-compliant;</li>'
            '<li><strong>Report</strong> – Documentation of all vulnerabilities and possible exploitations found, '
            'as well as the weaknesses and strengths of the client.</li>'
            '</ul>'
        ),
        'default_observations': (
            '<p>Among the main improvement observations made, we can highlight:</p>'
            '<ol>'
            '<li>Implementation of a SIEM as well as incident handling and response</li>'
            '<li>Use of MFA and captcha in all applications (internal and external)</li>'
            '<li>Use of a password vault for high-privilege and system credentials</li>'
            '<li>Implementation of network control and segregation</li>'
            '<li>Monitoring of credential leaks</li>'
            '<li>Server hardening according to best practices</li>'
            '</ol>'
        ),
        'default_final_considerations': (
            '<p>This report presented the results of the security assessment performed on the {company_name} '
            'environment. The vulnerabilities identified were documented with their respective descriptions, '
            'impacts, proofs of concept and suggested remediations.</p>'
            '<p>It is recommended that critical and high severity vulnerabilities be addressed as a priority, '
            'followed by those of medium and low severity. Implementing the suggested remediations will '
            'significantly contribute to strengthening the organization’s security posture.</p>'
            '<p>After the fixes have been applied, it is advisable to perform a retest to validate the '
            'effectiveness of the measures implemented.</p>'
        ),

        # 3.5 Results summary
        'severity_chart_intro': 'The chart below shows the number of vulnerabilities found by severity:',
        'col_id': 'ID',
        'col_vulnerability': 'Vulnerability',
        'col_severity': 'Severity',
        'col_status': 'Status',
        'col_retest': 'Retest',
        'col_description': 'Description',
        'severity_rows': [
            {
                'label': 'CRITICAL',
                'css': 'critical',
                'description': (
                    'A vulnerability that allows the entire application, host and/or infrastructure to be '
                    'compromised. In some cases it allows read and/or write access to highly sensitive data, fully '
                    'impacting the resources in terms of confidentiality, integrity and availability. Such '
                    'vulnerabilities can usually be exploited without valid credentials, without considerable '
                    'difficulty and with the possibility of automated, highly reliable and remotely triggerable '
                    'attacks.'
                ),
            },
            {
                'label': 'HIGH',
                'css': 'high',
                'description': (
                    'A vulnerability that significantly affects the confidentiality, integrity and availability of '
                    'confidential and sensitive data. However, the prerequisites for the attack affect the likelihood '
                    'of success, such as the presence of controls or mitigations and the need for a particular set of '
                    'privileges.'
                ),
            },
            {
                'label': 'MEDIUM',
                'css': 'medium',
                'description': (
                    'A vulnerability that only allows a limited or less sensitive set of data to be obtained, '
                    'partially compromising confidentiality. In some cases it may affect the integrity and '
                    'availability of the information, but at a lower severity level. In addition, the chances of '
                    'success of this vulnerability may depend on external factors and/or conditions outside the '
                    'attacker’s control.'
                ),
            },
            {
                'label': 'LOW',
                'css': 'low',
                'description': (
                    'A vulnerability that results in a limited loss of confidentiality, integrity and availability of '
                    'data. In some cases it depends on conditions that are not aligned with a real scenario or '
                    'requires the attacker to have access to credentials with a high level of privileges. In '
                    'addition, a low severity vulnerability may provide useful information to successfully exploit a '
                    'higher impact vulnerability.'
                ),
            },
            {
                'label': 'INFORMATIONAL',
                'css': 'info',
                'description': (
                    'Issues that do not directly impact confidentiality, integrity and availability. These issues '
                    'usually indicate the absence of security mechanisms or their inadequate configuration. '
                    'Mitigating this type of issue raises the overall security level of the system and, in some '
                    'cases, may prevent new potential vulnerabilities and/or limit the impact of existing ones.'
                ),
            },
        ],

        # Attack chain
        'attack_chain_intro': (
            'The chart below illustrates the dependency chain between the findings identified during the test. '
            'Activities connected directly to the root node have no dependencies, while the others follow the '
            'execution order according to their dependency relationships.'
        ),

        # Blue team
        'detection_coverage': 'Detection coverage',
        'mttd_label': 'MTTD (Mean time to detect)',
        'mttr_label': 'MTTR (Mean time to respond)',
        'simulation_efficiency': 'Simulation efficiency',
        'handled_suffix': 'handled',
        'detection_consolidated_intro': (
            'The charts below present the consolidated detection rate per channel, comparing the security tools and '
            'the SIEM:'
        ),
        'comparison': 'Comparison',
        'col_tools': 'Tools',
        'col_siem': 'SIEM',
        'gap_between_channels': 'Gap between channels',
        'gap_note': (
            '<strong>Gap between channels</strong> represents the difference, in percentage points (pp), between the '
            'detection rate of the security tools and the detection rate of the SIEM. It is calculated as: <em>Tools '
            'Detection Rate − SIEM Detection Rate</em>. A positive value indicates that the tools detected '
            'proportionally more activities than the SIEM; a negative value indicates the opposite.'
        ),
        'mttd_tools': 'MTTD Tools',
        'mttd_siem': 'MTTD SIEM',
        'mttd_delta': 'MTTD Delta (SIEM / Tools)',
        'mttc_tools': 'MTTC Tools',
        'mttc_siem': 'MTTC SIEM',
        'col_tool': 'Tool',
        'col_blocked': 'Blocked',
        'col_partial_block': 'Partial block',
        'col_detected': 'Detected',
        'col_partial_detect': 'Partial detect',
        'col_not_detected': 'Not detected',
        'col_score': 'Score',
        'tool_score_note': (
            'Score from 0 to 5 — weighted by criticality and total number of findings. Blocked=1.0 | '
            'Partial block=0.7 | Detected=0.5 | Partial detect=0.3 | Not detected=0.'
        ),
        'col_tactical_position': 'Tactical position',
        'col_critical': 'Critical',
        'col_high': 'High',
        'col_medium': 'Medium',
        'col_low': 'Low',
        'col_info': 'Info',
        'col_total': 'Total',
        'position_score_note': (
            'Scenarios grouped by tactical position. Score weighted from 0 to 5 by criticality and detection status.'
        ),
        'false_positive_rate': 'False positive rate',
        'true_positives': 'True positives',
        'col_quantity': 'Quantity',

        # 4. Findings
        'details': 'Findings',
        'details_intro': (
            'The findings below are ordered based on the attack chain sequence, therefore not necessarily following '
            'a chronological sequence nor a criticality order.'
        ),
        'affected_resources': 'Affected resources',
        'retest_status': 'Retest Status',
        'description': 'Description',
        'caveats': 'Remarks',
        'proof_of_concept': 'Proof of concept',
        'suggested_remediation': 'Suggested remediation',
        'retest_result': 'Retest result',
        'retest_observations': 'Retest observations',
        'retest_evidences': 'Retest evidence',
        'figure': 'Figure',
        'detection_blue_team': 'Detection — Blue Team',
        'tools': 'Tools',
        'status_tools': 'Tools Status',
        'status_siem': 'SIEM Status',
        'tool_detected_at': 'Detection by tool',
        'tool_contained_at': 'Containment by tool',
        'siem_detected_at': 'Detection by SIEM',
        'siem_contained_at': 'Containment by SIEM',
        'detection_observations': 'Detection observations',
        'detection_evidences': 'Detection evidence',
        'incident_response_single': 'Incident response',
        'responsible': 'Responsible',
        'response_started_at': 'Response start',
        'response_completed_at': 'Response completion',
        'containment_actions': 'Containment actions',
        'eradication_actions': 'Eradication actions',
        'recovery_actions': 'Recovery actions',
        'response_observations': 'Response observations',

        # 5. Retest
        'retest_result_section': 'Retest Result',
        'retest_intro': (
            'The retest "<strong>{retest_name}</strong>" was performed to validate the fixes applied to the findings '
            'identified during the original penetration test.'
        ),
        'retest_total': 'Total findings',
        'retest_mitigated': 'Mitigated',
        'retest_not_fixed': 'Not fixed',
        'retest_not_reproducible': 'Could not be reproduced',
        'retest_pending': 'Pending',
        'retest_details_per_finding': 'Details per finding',
        'col_original_status': 'Original Status',
        'col_retest_status': 'Retest Status',

        # 6. Final considerations
        'final_considerations': 'Final considerations',
    },
}


def _format_value(value, fmt):
    """Apply `str.format` to strings, recursing into lists/dicts."""
    if isinstance(value, str):
        try:
            return value.format(**fmt)
        except (KeyError, IndexError):
            return value
    if isinstance(value, list):
        return [_format_value(item, fmt) for item in value]
    if isinstance(value, dict):
        return {k: _format_value(v, fmt) for k, v in value.items()}
    return value


def get_strings(lang=None, **fmt):
    """Return the template string map for a language.

    Any `{placeholder}` present in a string is replaced with the matching
    keyword argument (e.g. `company_name`, `start_date`, `retest_name`).
    """
    strings = _STRINGS[normalize_language(lang)]
    if not fmt:
        return dict(strings)
    return {key: _format_value(value, fmt) for key, value in strings.items()}


def get_html_lang(lang=None):
    """Value for the `<html lang="...">` attribute."""
    return HTML_LANG[normalize_language(lang)]


def get_pptx_lang(lang=None):
    """Value for the `lang` attribute of the DrawingML runs of a PPTX."""
    return PPTX_LANG[normalize_language(lang)]


# ---------------------------------------------------------------------------
# PPTX strings (section names, slide titles and the text drawn into the
# matplotlib images the PPTX generator builds)
# ---------------------------------------------------------------------------

_PPTX_STRINGS = {
    'pt-br': {
        # Errors
        'error_template_not_parsed': 'Template PPTX não encontrado ou não foi processado.',

        # Section names (the PowerPoint section panel)
        'section_introduction': 'Introdução',
        'section_statistics': 'Estatísticas',
        'section_findings': 'Achados',
        'section_timeline': 'Timeline',
        'section_storytelling': 'Storytelling',
        'section_retest': 'Reteste',
        'section_considerations': 'Considerações',
        'section_closing': 'Encerramento',

        # Slide titles
        'title_overview': 'Visão geral',
        'title_scope': 'Escopo',
        'title_methodology': 'Metodologia',
        'title_stakeholders': 'Partes interessadas',
        'title_execution_summary': 'Resumo da execução',
        'title_detection_times': 'Tempos de detecção',
        'title_detection_consolidated': 'Detecção consolidada',
        'title_detection_comparison': 'Comparativo ferramentas vs SIEM',
        'title_detection_summary': 'Resumo de detecção',
        'title_tool_efficacy': 'Eficácia por ferramenta de detecção',
        'title_position_coverage': 'Cobertura por posição tática',
        'title_severity_chart': 'Distribuição de severidade',
        'title_findings_list': 'Listagem dos achados',
        'title_timeline': 'Timeline',
        'title_timeline_page': 'Timeline {index} de {total}',
        'title_findings': 'Achados',
        'title_attack_chain': 'Cadeia de ataque',
        'title_caveat': 'Ressalva',
        'title_recommendations': 'Recomendações',
        'title_retest': 'Reteste',
        'title_retest_summary': 'Resumo do reteste',
        'title_retest_finding': 'Reteste: {name}',
        'title_observations': 'Observações de melhorias',
        'title_final_considerations': 'Considerações finais',
        'figure': 'Figura {number}',

        # Findings list table
        'col_id': 'ID',
        'col_vulnerability': 'Vulnerabilidade',
        'col_severity': 'Severidade',
        'col_status': 'Status',

        # Finding header table
        'row_severity': 'Severidade',
        'row_affected_resources': 'Recursos Afetados',
        'row_tactical_position': 'Posição Tática',
        'row_status': 'Status',
        'row_execution_period': 'Período de Execução',
        'row_retest_status': 'Status do Reteste',
        'row_tool_status': 'Status Ferramenta',
        'row_tool_used': 'Ferramenta Utilizada',
        'row_tool_detected_at': 'Detecção Ferramenta em',
        'row_tool_contained_at': 'Contenção Ferramenta em',
        'row_siem_status': 'Status SIEM',
        'row_siem_detected_at': 'Detecção SIEM em',
        'row_siem_contained_at': 'Contenção SIEM em',
        'row_detected_by': 'Detectado por',
        'row_response_status': 'Status da Resposta',
        'row_responded_by': 'Respondido por',
        'row_response_started_at': 'Resposta iniciada em',
        'row_response_completed_at': 'Resposta concluída em',

        # Timeline cards
        'timeline_step': 'PASSO {number}',
        'timeline_detection': 'DETECÇÃO',
        'timeline_no_detection': 'Sem registro de detecção',
        'timeline_tool': 'Ferramenta',
        'timeline_siem': 'SIEM',
        'timeline_detected_abbr': 'Det',
        'timeline_contained_abbr': 'Cont',
        'timeline_response_abbr': 'Resp',

        # Tool efficacy table
        'col_tool': 'Ferramenta',
        'col_blocked': 'Bloqueado',
        'col_partial_block': 'Bloq. parcial',
        'col_detected': 'Detectado',
        'col_partial_detect': 'Detect. parcial',
        'col_not_detected': 'Não detectado',
        'col_score': 'Score',
        'tool_score_note': (
            'Score de 0 a 5 — Bloqueado=1.0 | Bloq. parcial=0.7 | Detectado=0.5 | '
            'Detect. parcial=0.3 | Não detectado=0'
        ),

        # Position coverage table
        'col_tactical_position': 'Posição tática',
        'col_critical': 'Crítico',
        'col_high': 'Alto',
        'col_medium': 'Médio',
        'col_low': 'Baixo',
        'col_info': 'Info',
        'col_total': 'Total',
        'position_score_note': (
            'Cenários agrupados por posição tática. Score ponderado de 0 a 5 pela '
            'criticidade e status de detecção.'
        ),

        # Tools vs SIEM comparison table
        'col_tools': 'Ferramentas',
        'col_siem': 'SIEM',
        'comparison_rates': 'Taxa Ferramentas: {tool_rate}%    Taxa SIEM: {siem_rate}%',
        'comparison_gap': 'Gap entre canais: {gap}pp',
    },

    'en': {
        # Errors
        'error_template_not_parsed': 'PPTX template not found or not processed yet.',

        # Section names (the PowerPoint section panel)
        'section_introduction': 'Introduction',
        'section_statistics': 'Statistics',
        'section_findings': 'Findings',
        'section_timeline': 'Timeline',
        'section_storytelling': 'Storytelling',
        'section_retest': 'Retest',
        'section_considerations': 'Considerations',
        'section_closing': 'Closing',

        # Slide titles
        'title_overview': 'Overview',
        'title_scope': 'Scope',
        'title_methodology': 'Methodology',
        'title_stakeholders': 'Stakeholders',
        'title_execution_summary': 'Execution summary',
        'title_detection_times': 'Detection times',
        'title_detection_consolidated': 'Consolidated detection',
        'title_detection_comparison': 'Security tools vs SIEM comparison',
        'title_detection_summary': 'Detection summary',
        'title_tool_efficacy': 'Efficacy per detection tool',
        'title_position_coverage': 'Coverage per tactical position',
        'title_severity_chart': 'Severity distribution',
        'title_findings_list': 'Findings list',
        'title_timeline': 'Timeline',
        'title_timeline_page': 'Timeline {index} of {total}',
        'title_findings': 'Findings',
        'title_attack_chain': 'Attack chain',
        'title_caveat': 'Remarks',
        'title_recommendations': 'Recommendations',
        'title_retest': 'Retest',
        'title_retest_summary': 'Retest summary',
        'title_retest_finding': 'Retest: {name}',
        'title_observations': 'Improvement observations',
        'title_final_considerations': 'Final considerations',
        'figure': 'Figure {number}',

        # Findings list table
        'col_id': 'ID',
        'col_vulnerability': 'Vulnerability',
        'col_severity': 'Severity',
        'col_status': 'Status',

        # Finding header table
        'row_severity': 'Severity',
        'row_affected_resources': 'Affected Resources',
        'row_tactical_position': 'Tactical Position',
        'row_status': 'Status',
        'row_execution_period': 'Execution Period',
        'row_retest_status': 'Retest Status',
        'row_tool_status': 'Tool Status',
        'row_tool_used': 'Tool Used',
        'row_tool_detected_at': 'Tool Detection at',
        'row_tool_contained_at': 'Tool Containment at',
        'row_siem_status': 'SIEM Status',
        'row_siem_detected_at': 'SIEM Detection at',
        'row_siem_contained_at': 'SIEM Containment at',
        'row_detected_by': 'Detected by',
        'row_response_status': 'Response Status',
        'row_responded_by': 'Responded by',
        'row_response_started_at': 'Response started at',
        'row_response_completed_at': 'Response completed at',

        # Timeline cards
        'timeline_step': 'STEP {number}',
        'timeline_detection': 'DETECTION',
        'timeline_no_detection': 'No detection recorded',
        'timeline_tool': 'Tool',
        'timeline_siem': 'SIEM',
        'timeline_detected_abbr': 'Det',
        'timeline_contained_abbr': 'Cont',
        'timeline_response_abbr': 'Resp',

        # Tool efficacy table
        'col_tool': 'Tool',
        'col_blocked': 'Blocked',
        'col_partial_block': 'Partial block',
        'col_detected': 'Detected',
        'col_partial_detect': 'Partial detect',
        'col_not_detected': 'Not detected',
        'col_score': 'Score',
        'tool_score_note': (
            'Score from 0 to 5 — Blocked=1.0 | Partial block=0.7 | Detected=0.5 | '
            'Partial detect=0.3 | Not detected=0'
        ),

        # Position coverage table
        'col_tactical_position': 'Tactical position',
        'col_critical': 'Critical',
        'col_high': 'High',
        'col_medium': 'Medium',
        'col_low': 'Low',
        'col_info': 'Info',
        'col_total': 'Total',
        'position_score_note': (
            'Scenarios grouped by tactical position. Score weighted from 0 to 5 by '
            'criticality and detection status.'
        ),

        # Tools vs SIEM comparison table
        'col_tools': 'Security tools',
        'col_siem': 'SIEM',
        'comparison_rates': 'Tools rate: {tool_rate}%    SIEM rate: {siem_rate}%',
        'comparison_gap': 'Channel gap: {gap}pp',
    },
}


def get_pptx_strings(lang=None):
    """Return the PPTX string map for a language.

    Entries containing `{placeholders}` (`title_timeline_page`, `figure`, ...)
    are formatted by the caller, which knows the per-slide values.
    """
    return dict(_PPTX_STRINGS[normalize_language(lang)])


# ---------------------------------------------------------------------------
# AI prompt language instruction
# ---------------------------------------------------------------------------

_AI_LANGUAGE_INSTRUCTION = {
    'pt-br': (
        'IDIOMA DE SAÍDA: escreva TODO o conteúdo gerado em português do Brasil (pt-BR). '
        'Mesmo que o conteúdo enviado esteja em outro idioma, traduza e produza os textos '
        'finais em português do Brasil. Não altere nomes próprios, identificadores técnicos '
        '(IDs MITRE/OWASP), comandos ou trechos de código.'
    ),
    'en': (
        'OUTPUT LANGUAGE: write ALL generated content in English (en-US). '
        'Even if the supplied content is in another language, translate it and produce the final '
        'texts in English. Do not translate proper nouns, technical identifiers (MITRE/OWASP IDs), '
        'commands or code snippets.'
    ),
}


def get_ai_language_instruction(lang=None):
    """Instruction appended to the ChatGPT system prompt to force the output language."""
    return _AI_LANGUAGE_INSTRUCTION[normalize_language(lang)]
