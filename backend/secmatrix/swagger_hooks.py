"""drf-spectacular hooks for custom tag mapping and schema cleanup."""

# Map URL prefixes to Swagger tags
TAG_MAP = [
    ('/api/auth/', 'Auth'),
    ('/api/companies/', 'Companies'),
    ('/api/users/', 'Users'),
    ('/api/password-policy/', 'Password Policy'),
    ('/api/pentest-types/', 'Pentest Types'),
    ('/api/frameworks/', 'Pentest Types'),
    ('/api/owasp-items/', 'Pentest Types'),
    ('/api/pentests/{id}/dashboard/', 'Dashboard'),
    ('/api/pentests/{id}/activities/', 'Activities'),
    ('/api/pentests/{id}/reports/', 'Reports'),
    ('/api/pentests/{id}/retests/', 'Retests'),
    ('/api/pentests/{id}/requirements/', 'Requirements'),
    ('/api/pentests/{id}/detections/', 'Detections'),
    ('/api/pentests/{id}/refuted-detections/', 'Detections'),
    ('/api/pentests/{id}/generate-ai-texts/', 'ChatGPT'),
    ('/api/pentests/', 'Pentests'),
    ('/api/chatgpt-settings/', 'ChatGPT'),
    ('/api/detection-tools/', 'Detections'),
    ('/api/pptx-templates/', 'Templates PPTX'),
    ('/api/pptx-component-types/', 'Templates PPTX'),
    ('/api/profile/', 'Profile'),
    ('/api/evidences/', 'Activities'),
    ('/api/mitre/', 'MITRE ATT&CK'),
    ('/api/docs/', 'Documentation'),
]


def _get_tag_for_path(path):
    """Return the tag name for a given URL path."""
    # Normalize uuid path params to {id}
    import re
    normalized = re.sub(r'[a-f0-9-]{36}', '{id}', path)

    for prefix, tag in TAG_MAP:
        if normalized.startswith(prefix):
            return tag
    return None


def custom_preprocessing_hook(endpoints):
    """Filter out the schema endpoint itself from documentation."""
    return [
        (path, path_regex, method, callback)
        for path, path_regex, method, callback in endpoints
        if not path.startswith('/api/docs/')
    ]


def custom_postprocessing_hook(result, generator, **kwargs):
    """Assign tags to operations based on URL path."""
    paths = result.get('paths', {})
    for path, methods in paths.items():
        tag = _get_tag_for_path(path)
        if tag:
            for method, operation in methods.items():
                if isinstance(operation, dict) and 'tags' not in operation:
                    operation['tags'] = [tag]
                elif isinstance(operation, dict) and operation.get('tags'):
                    # Replace auto-generated tags with our mapping
                    operation['tags'] = [tag]
    return result
