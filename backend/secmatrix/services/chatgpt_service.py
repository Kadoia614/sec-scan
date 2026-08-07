import json
import logging
import re

import requests

from secmatrix.models import ChatGPTSettings
from secmatrix.services import report_i18n

logger = logging.getLogger(__name__)

# Models that use max_completion_tokens instead of max_tokens
NEW_TOKEN_PARAM_MODELS = {'gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'o1', 'o1-mini', 'o1-preview', 'o3-mini'}


def generate_pentest_texts(pentest):
    """Call the OpenAI ChatGPT API to generate/improve pentest report texts.

    Builds a text summary of the pentest (activities, findings, current texts)
    and sends it to ChatGPT with the configured prompt. The generated texts are
    produced in the language configured for the pentest company
    (`Company.report_language`), translating the existing content when needed.

    Returns a dict with keys: overview, scope, methodology, observations, final_considerations.
    Raises ValueError on configuration or API errors.
    """
    settings = ChatGPTSettings.get_settings()

    if not settings.api_key:
        raise ValueError('Chave da API do ChatGPT não configurada. Configure em Admin > ChatGPT.')

    # Output language comes from the company configuration
    lang = report_i18n.get_pentest_language(pentest)

    # Build pentest content text
    content_text = _build_pentest_text(pentest, lang)

    # Build messages — the language instruction is appended to the configured
    # prompt so it always wins over whatever the admin prompt says.
    system_prompt = f'{settings.prompt}\n\n{report_i18n.get_ai_language_instruction(lang)}'

    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': content_text},
    ]

    # Build request body — newer models use max_completion_tokens
    model = settings.model
    body = {
        'model': model,
        'messages': messages,
        'temperature': settings.temperature,
    }
    if any(model.startswith(prefix) for prefix in NEW_TOKEN_PARAM_MODELS):
        body['max_completion_tokens'] = settings.max_tokens
    else:
        body['max_tokens'] = settings.max_tokens

    # Call OpenAI API
    try:
        response = requests.post(
            'https://api.openai.com/v1/chat/completions',
            headers={
                'Authorization': f'Bearer {settings.api_key}',
                'Content-Type': 'application/json',
            },
            json=body,
            timeout=180,
        )
        response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        error_body = ''
        try:
            error_body = e.response.json().get('error', {}).get('message', '')
        except Exception:
            pass
        logger.error(f'OpenAI API error: {e} - {error_body}')
        raise ValueError(f'Erro na API do ChatGPT: {error_body or str(e)}')
    except requests.exceptions.RequestException as e:
        logger.error(f'OpenAI API request failed: {e}')
        raise ValueError(f'Erro de conexão com a API do ChatGPT: {e}')

    # Parse response
    try:
        data = response.json()
        content = data['choices'][0]['message']['content'].strip()
        result = _parse_json_response(content)

        expected_keys = ['overview', 'scope', 'methodology', 'observations', 'final_considerations']
        for key in expected_keys:
            if key not in result:
                result[key] = ''

        return result

    except (json.JSONDecodeError, KeyError, IndexError) as e:
        logger.error(f'Failed to parse ChatGPT response: {e}\nContent: {content[:1000]}')
        raise ValueError(
            'Não foi possível interpretar a resposta da IA. '
            'Tente novamente ou ajuste o prompt nas configurações.'
        )


def _parse_json_response(content):
    """Extract and parse JSON from ChatGPT response, handling various formats."""
    # Try direct JSON parse first
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    # Remove markdown code fences (```json ... ``` or ``` ... ```)
    fenced = re.search(r'```(?:json)?\s*\n?(.*?)\n?\s*```', content, re.DOTALL)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try to find JSON object in the text
    brace_match = re.search(r'\{.*\}', content, re.DOTALL)
    if brace_match:
        try:
            return json.loads(brace_match.group(0))
        except json.JSONDecodeError:
            pass

    # Nothing worked — raise so caller can handle
    raise json.JSONDecodeError('No valid JSON found in response', content, 0)


_PROMPT_MARKERS = {
    'pt-br': {
        'title': 'TESTE DE INVASÃO',
        'company': 'Empresa',
        'type': 'Tipo',
        'period': 'Período',
        'period_sep': 'a',
        'current_texts': 'TEXTOS ATUAIS DO RELATÓRIO',
        'overview': 'Overview',
        'scope': 'Contexto e Escopo',
        'methodology': 'Metodologia',
        'observations': 'Observações de Melhoria',
        'final_considerations': 'Considerações Finais',
        'empty': '(vazio)',
        'activities': 'ATIVIDADES / APONTAMENTOS',
        'activity': 'Atividade',
        'status': 'Status',
        'risk': 'Risco',
        'mitre': 'Técnica MITRE',
        'owasp': 'OWASP',
        'description': 'Descrição',
        'caveats': 'Ressalvas',
        'recommendation': 'Recomendação',
    },
    'en': {
        'title': 'PENETRATION TEST',
        'company': 'Company',
        'type': 'Type',
        'period': 'Period',
        'period_sep': 'to',
        'current_texts': 'CURRENT REPORT TEXTS',
        'overview': 'Overview',
        'scope': 'Context and Scope',
        'methodology': 'Methodology',
        'observations': 'Improvement Observations',
        'final_considerations': 'Final Considerations',
        'empty': '(empty)',
        'activities': 'ACTIVITIES / FINDINGS',
        'activity': 'Activity',
        'status': 'Status',
        'risk': 'Risk',
        'mitre': 'MITRE Technique',
        'owasp': 'OWASP',
        'description': 'Description',
        'caveats': 'Caveats',
        'recommendation': 'Recommendation',
    },
}


def _build_pentest_text(pentest, lang=report_i18n.DEFAULT_LANGUAGE):
    """Build a comprehensive text summary of the pentest for ChatGPT."""
    from secmatrix.models import Activity

    m = _PROMPT_MARKERS[report_i18n.normalize_language(lang)]
    empty = m['empty']

    lines = []
    lines.append(f'=== {m["title"]}: {pentest.name} ===')
    lines.append(f'{m["company"]}: {pentest.company.name}')

    if pentest.pentest_type:
        lines.append(f'{m["type"]}: {pentest.pentest_type.name}')

    lines.append(f'{m["period"]}: {pentest.start_date} {m["period_sep"]} {pentest.end_date}')
    lines.append('')

    # Current texts
    lines.append(f'=== {m["current_texts"]} ===')
    lines.append('')
    lines.append(f'--- {m["overview"]} ---')
    lines.append(pentest.overview or empty)
    lines.append('')
    lines.append(f'--- {m["scope"]} ---')
    lines.append(pentest.scope or empty)
    lines.append('')
    lines.append(f'--- {m["methodology"]} ---')
    lines.append(pentest.methodology or empty)
    lines.append('')
    lines.append(f'--- {m["observations"]} ---')
    lines.append(pentest.observations or empty)
    lines.append('')
    lines.append(f'--- {m["final_considerations"]} ---')
    lines.append(pentest.final_considerations or empty)
    lines.append('')

    # Activities/Findings
    activities = Activity.objects.filter(
        pentest=pentest, enabled=True,
    ).select_related(
        'technique', 'owasp_item',
    ).order_by('created')

    if activities.exists():
        lines.append(f'=== {m["activities"]} ===')
        lines.append('')

        for i, act in enumerate(activities, 1):
            lines.append(f'--- {m["activity"]} {i}: {act.name} ---')
            lines.append(f'{m["status"]}: {act.status}')
            lines.append(f'{m["risk"]}: {act.risk or "N/A"}')

            if act.technique:
                lines.append(f'{m["mitre"]}: {act.technique.name} ({act.technique.mitre_id})')
            if act.owasp_item:
                lines.append(f'{m["owasp"]}: {act.owasp_item.name}')

            if act.description:
                lines.append(f'{m["description"]}: {act.description}')
            if act.caveat_description:
                lines.append(f'{m["caveats"]}: {act.caveat_description}')
            if act.recommendation:
                lines.append(f'{m["recommendation"]}: {act.recommendation}')

            lines.append('')

    return '\n'.join(lines)
