"""System default Methodology text seeded into the built-in "Default" theme.

Maps framework slug -> standard Methodology text, **per language**, used as the
system default:

    DEFAULT_METHODOLOGY_BY_FRAMEWORK[framework_slug][lang] -> Markdown + HTML

The report renders the entry that matches the report language (falling back to
English, then Portuguese). Only frameworks with agreed standard text appear
here; others are left to be authored per theme. The text is intentionally
vendor-neutral and references public, industry-standard frameworks (MITRE
ATT&CK, PTES and the Cyber Kill Chain) so it can be used as-is or customized.
"""

# A tabela de fases (cards de duas colunas) é idêntica em estrutura nos dois
# idiomas; apenas os textos mudam. Mantida como HTML inline para o renderizador
# de relatório (WeasyPrint).
_PHASES_PT = """\
<table style="width:100%;border-collapse:collapse;margin:6px 0 2px;border:none;">
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #7030A0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#7030A0;font-weight:700;">Reconhecimento:</span> Coleta de informações sobre o alvo — ativos, domínios e subdomínios, tecnologias, credenciais expostas e possíveis superfícies de ataque.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #D81B60;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#D81B60;font-weight:700;">Acesso Inicial:</span> Obtenção do primeiro ponto de acesso via phishing, exploração de vulnerabilidades expostas ou uso de credenciais comprometidas.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #C00000;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#C00000;font-weight:700;">Execução e Persistência:</span> Execução de código no ambiente e estabelecimento de mecanismos para manter o acesso mesmo após reinicializações ou tentativas de remediação.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #E8601C;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#E8601C;font-weight:700;">Escalação de Privilégios:</span> Elevação dos privilégios obtidos para ampliar o controle sobre sistemas e dados sensíveis.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #BF8F00;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#BF8F00;font-weight:700;">Movimentação Lateral:</span> Expansão do acesso para outros hosts e sistemas internos, de forma furtiva, explorando relações de confiança e falhas de configuração.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #107C41;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#107C41;font-weight:700;">Coleta e Exfiltração:</span> Identificação e acesso a dados sensíveis (ativos críticos) e simulação controlada de exfiltração para fora do ambiente.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #00B0F0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#00B0F0;font-weight:700;">Impacto:</span> Demonstração do impacto potencial ao negócio — confidencialidade, integridade e disponibilidade — sem causar dano real à operação.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #2E75B6;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#2E75B6;font-weight:700;">Relatório:</span> Documentação dos achados com evidências e recomendações priorizadas por risco, para suportar a remediação e eventuais retestes.</div></td></tr>
</table>
"""

_PHASES_EN = """\
<table style="width:100%;border-collapse:collapse;margin:6px 0 2px;border:none;">
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #7030A0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#7030A0;font-weight:700;">Reconnaissance:</span> Gathering information about the target — assets, domains and subdomains, technologies, exposed credentials and possible attack surfaces.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #D81B60;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#D81B60;font-weight:700;">Initial Access:</span> Gaining the first foothold via phishing, exploitation of exposed vulnerabilities or use of compromised credentials.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #C00000;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#C00000;font-weight:700;">Execution &amp; Persistence:</span> Running code in the environment and establishing mechanisms to keep access even after restarts or remediation attempts.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #E8601C;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#E8601C;font-weight:700;">Privilege Escalation:</span> Elevating the obtained privileges to broaden control over systems and sensitive data.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #BF8F00;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#BF8F00;font-weight:700;">Lateral Movement:</span> Expanding access to other internal hosts and systems, stealthily, abusing trust relationships and misconfigurations.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #107C41;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#107C41;font-weight:700;">Collection &amp; Exfiltration:</span> Identifying and accessing sensitive data (crown jewels) and a controlled simulation of exfiltration out of the environment.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #00B0F0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#00B0F0;font-weight:700;">Impact:</span> Demonstrating the potential business impact — confidentiality, integrity and availability — without causing real harm to operations.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #2E75B6;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#2E75B6;font-weight:700;">Reporting:</span> Documenting findings with evidence and risk-prioritized recommendations to support remediation and any retests.</div></td></tr>
</table>
"""

_MITRE_PT = """\
## Abordagem

A metodologia adotada neste trabalho de simulação de adversário baseia-se em frameworks públicos e reconhecidos pela indústria de segurança ofensiva — **MITRE ATT&CK**, **PTES** (*Penetration Testing Execution Standard*) e o *Cyber Kill Chain* — combinados ao estudo de comportamentos observados em ameaças avançadas (*Advanced Persistent Threats* — APTs) e à experiência prática acumulada pela equipe. O objetivo é entregar uma avaliação de segurança de alta qualidade, fundamentada em cenários realistas que replicam o *modus operandi* de agentes de ameaça de nível técnico elevado, de forma controlada e sem causar impacto real à operação.

## Fases do Teste

O teste é conduzido em fases encadeadas, mapeadas às táticas do **MITRE ATT&CK** e às etapas do **PTES**. Cada fase alimenta a seguinte, reproduzindo a cadeia de ataque de ponta a ponta até os ativos críticos (*crown jewels*) do ambiente.

""" + _PHASES_PT

_MITRE_EN = """\
## Approach

The adversary-simulation methodology used in this engagement is based on public, industry-recognized frameworks — **MITRE ATT&CK**, **PTES** (*Penetration Testing Execution Standard*) and the *Cyber Kill Chain* — combined with the study of behaviors observed in advanced threats (*Advanced Persistent Threats* — APTs) and the team's hands-on experience. The goal is to deliver a high-quality security assessment grounded in realistic scenarios that replicate the *modus operandi* of highly skilled threat actors, in a controlled manner and without causing real impact to operations.

## Test Phases

The test is carried out in chained phases, mapped to **MITRE ATT&CK** tactics and **PTES** steps. Each phase feeds the next, reproducing the end-to-end attack chain up to the environment's crown jewels.

""" + _PHASES_EN

_OWASP_PHASES_PT = """\
<table style="width:100%;border-collapse:collapse;margin:6px 0 2px;border:none;">
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #7030A0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#7030A0;font-weight:700;">Levantamento de Informações:</span> Mapeamento de endpoints, tecnologias, parâmetros e superfícies de ataque da aplicação.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #D81B60;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#D81B60;font-weight:700;">Configuração e Implantação:</span> Análise de configurações de servidor, cabeçalhos de segurança, TLS e exposição de componentes.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #C00000;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#C00000;font-weight:700;">Autenticação e Sessão:</span> Teste dos fluxos de login, políticas de senha, MFA e gestão de sessão/tokens.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #E8601C;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#E8601C;font-weight:700;">Autorização (Controle de Acesso):</span> Verificação de controles por objeto e por função (IDOR, escalonamento horizontal/vertical).</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #BF8F00;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#BF8F00;font-weight:700;">Validação de Entrada:</span> Testes de injeção (SQL/NoSQL/comando), XSS, SSRF e desserialização.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #107C41;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#107C41;font-weight:700;">Lógica de Negócio:</span> Abuso de fluxos legítimos, condições de corrida e burla de regras de negócio.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #00B0F0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#00B0F0;font-weight:700;">Criptografia e Dados:</span> Proteção de dados sensíveis em trânsito e em repouso e uso correto de criptografia.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #2E75B6;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#2E75B6;font-weight:700;">Relatório:</span> Documentação dos achados com evidências e recomendações priorizadas por risco.</div></td></tr>
</table>
"""

_OWASP_PHASES_EN = """\
<table style="width:100%;border-collapse:collapse;margin:6px 0 2px;border:none;">
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #7030A0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#7030A0;font-weight:700;">Information Gathering:</span> Mapping endpoints, technologies, parameters and the application's attack surface.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #D81B60;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#D81B60;font-weight:700;">Configuration &amp; Deployment:</span> Reviewing server configuration, security headers, TLS and exposed components.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #C00000;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#C00000;font-weight:700;">Authentication &amp; Session:</span> Testing login flows, password policy, MFA and session/token management.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #E8601C;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#E8601C;font-weight:700;">Authorization (Access Control):</span> Checking per-object and per-function controls (IDOR, horizontal/vertical escalation).</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #BF8F00;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#BF8F00;font-weight:700;">Input Validation:</span> Injection (SQL/NoSQL/command), XSS, SSRF and deserialization testing.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #107C41;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#107C41;font-weight:700;">Business Logic:</span> Abuse of legitimate flows, race conditions and business-rule bypass.</div></td></tr>
<tr><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #00B0F0;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#00B0F0;font-weight:700;">Cryptography &amp; Data:</span> Protection of sensitive data in transit and at rest and correct use of cryptography.</div></td><td style="width:50%;vertical-align:top;padding:4px 12px;border:none;background:transparent;"><div style="border-left:4px solid #2E75B6;padding-left:12px;font-size:10pt;line-height:1.4;"><span style="color:#2E75B6;font-weight:700;">Reporting:</span> Documenting findings with evidence and risk-prioritized recommendations.</div></td></tr>
</table>
"""

_OWASP_PT = """\
## Abordagem

A avaliação seguiu uma metodologia reconhecida pela indústria, baseada no **OWASP Testing Guide** (WSTG/MASTG) e no **PTES** (*Penetration Testing Execution Standard*), combinada à experiência prática da equipe. O objetivo foi identificar vulnerabilidades exploráveis nas aplicações e serviços no escopo, de forma controlada e sem causar impacto real à operação.

## Fases do Teste

O teste é conduzido em fases encadeadas, alinhadas ao **OWASP Testing Guide** e ao **PTES**, cobrindo desde o levantamento até o reporte dos achados.

""" + _OWASP_PHASES_PT

_OWASP_EN = """\
## Approach

The assessment followed an industry-recognized methodology, based on the **OWASP Testing Guide** (WSTG/MASTG) and **PTES** (*Penetration Testing Execution Standard*), combined with the team's hands-on experience. The goal was to identify exploitable vulnerabilities in the in-scope applications and services, in a controlled manner and without causing real impact to operations.

## Test Phases

The test is carried out in chained phases, aligned with the **OWASP Testing Guide** and **PTES**, covering everything from information gathering to reporting of findings.

""" + _OWASP_PHASES_EN

# framework slug -> { language -> methodology text }. Cobre os frameworks dos
# tipos de teste criados no primeiro setup (OWASP web/api/mobile e MITRE
# ATT&CK / ATT&CK for ICS), de forma que todo teste padrão já tenha uma
# metodologia padrão bilíngue.
_MITRE = {'pt-br': _MITRE_PT, 'en': _MITRE_EN}
_OWASP = {'pt-br': _OWASP_PT, 'en': _OWASP_EN}

DEFAULT_METHODOLOGY_BY_FRAMEWORK = {
    'mitre_attack': dict(_MITRE),
    'mitre_ics': dict(_MITRE),
    'owasp_web': dict(_OWASP),
    'owasp_api': dict(_OWASP),
    'owasp_mobile': dict(_OWASP),
}
