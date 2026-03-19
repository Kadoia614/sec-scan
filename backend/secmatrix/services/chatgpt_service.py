import json
import logging
import re

import requests

from secmatrix.models import ChatGPTSettings

logger = logging.getLogger(__name__)

# Models that use max_completion_tokens instead of max_tokens
NEW_TOKEN_PARAM_MODELS = {'gpt-4o', 'gpt-4o-mini', 'gpt-4-turbo', 'o1', 'o1-mini', 'o1-preview', 'o3-mini'}


def generate_pentest_texts(pentest):
    """Call the OpenAI ChatGPT API to generate/improve pentest report texts.

    Builds a text summary of the pentest (activities, findings, current texts)
    and sends it to ChatGPT with the configured prompt.

    Returns a dict with keys: overview, scope, methodology, observations, final_considerations.
    Raises ValueError on configuration or API errors.
    """
    settings = ChatGPTSettings.get_settings()

    if not settings.api_key:
        raise ValueError('Chave da API do ChatGPT não configurada. Configure em Admin > ChatGPT.')

    # Build pentest content text
    content_text = _build_pentest_text(pentest)

    # Build messages
    messages = [
        {'role': 'system', 'content': settings.prompt},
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


def _build_pentest_text(pentest):
    """Build a comprehensive text summary of the pentest for ChatGPT."""
    from secmatrix.models import Activity

    lines = []
    lines.append(f'=== TESTE DE INVASÃO: {pentest.name} ===')
    lines.append(f'Empresa: {pentest.company.name}')

    if pentest.pentest_type:
        lines.append(f'Tipo: {pentest.pentest_type.name}')

    lines.append(f'Período: {pentest.start_date} a {pentest.end_date}')
    lines.append('')

    # Current texts
    lines.append('=== TEXTOS ATUAIS DO RELATÓRIO ===')
    lines.append('')
    lines.append('--- Overview ---')
    lines.append(pentest.overview or '(vazio)')
    lines.append('')
    lines.append('--- Contexto e Escopo ---')
    lines.append(pentest.scope or '(vazio)')
    lines.append('')
    lines.append('--- Metodologia ---')
    lines.append(pentest.methodology or '(vazio)')
    lines.append('')
    lines.append('--- Observações de Melhoria ---')
    lines.append(pentest.observations or '(vazio)')
    lines.append('')
    lines.append('--- Considerações Finais ---')
    lines.append(pentest.final_considerations or '(vazio)')
    lines.append('')

    # Activities/Findings
    activities = Activity.objects.filter(
        pentest=pentest, enabled=True,
    ).select_related(
        'technique', 'owasp_item',
    ).order_by('created')

    if activities.exists():
        lines.append('=== ATIVIDADES / APONTAMENTOS ===')
        lines.append('')

        for i, act in enumerate(activities, 1):
            lines.append(f'--- Atividade {i}: {act.name} ---')
            lines.append(f'Status: {act.status}')
            lines.append(f'Risco: {act.risk or "N/A"}')

            if act.technique:
                lines.append(f'Técnica MITRE: {act.technique.name} ({act.technique.mitre_id})')
            if act.owasp_item:
                lines.append(f'OWASP: {act.owasp_item.name}')

            if act.description:
                lines.append(f'Descrição: {act.description}')
            if act.caveat_description:
                lines.append(f'Ressalvas: {act.caveat_description}')
            if act.recommendation:
                lines.append(f'Recomendação: {act.recommendation}')

            lines.append('')

    return '\n'.join(lines)
