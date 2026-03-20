"""Generate PPTX reports using a template + placeholder mappings + report data."""
import base64
import io
import logging
from datetime import datetime

from pptx import Presentation
from pptx.util import Inches, Pt, Emu

from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)


# Data fields available for each component type
COMPONENT_DATA_FIELDS = {
    'cover': [
        'pentest_name', 'company_name', 'classification',
        'classification_display', 'version', 'report_date',
        'consultant_company', 'pentest_type_display',
    ],
    'summary': [
        'overview', 'title',
    ],
    'scope': [
        'scope', 'title', 'start_date', 'end_date',
    ],
    'methodology': [
        'methodology', 'title',
    ],
    'severity_chart': [
        'chart_image', 'title',
    ],
    'attack_chain': [
        'chart_image', 'title',
    ],
    'finding': [
        'name', 'risk', 'risk_display', 'status_display',
        'description', 'recommendation', 'affected_resources',
        'framework_ref_label', 'framework_ref_value',
        'technique_name', 'technique_id',
        'owasp_item_name', 'owasp_item_id',
        'caveat_description',
    ],
    'evidence': [
        'evidence_image', 'evidence_name', 'figure_number',
    ],
    'retest_summary': [
        'retest_name', 'total', 'mitigated', 'not_fixed',
        'not_reproducible', 'pending', 'title',
    ],
    'retest_finding': [
        'name', 'risk_display', 'retest_status_display',
        'retest_observations', 'title',
    ],
    'detection_summary': [
        'detection_coverage', 'mttd_formatted', 'mttr_formatted',
        'simulation_efficiency', 'fully_handled', 'title',
    ],
    'detection_chart': [
        'chart_image', 'title',
    ],
    'observations': [
        'observations', 'title',
    ],
    'final_considerations': [
        'final_considerations', 'title',
    ],
    'stakeholders': [
        'stakeholder_name', 'stakeholder_company',
        'stakeholder_contact', 'title',
    ],
}


def get_component_data_fields(component_type):
    """Return the list of available data fields for a component type."""
    return COMPONENT_DATA_FIELDS.get(component_type, [])


def _set_placeholder_text(slide, ph_idx, text):
    """Set text in a placeholder by index, preserving formatting."""
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            # Clear existing text but keep formatting
            if ph.has_text_frame:
                for paragraph in ph.text_frame.paragraphs:
                    for run in paragraph.runs:
                        run.text = ''
                if ph.text_frame.paragraphs:
                    if ph.text_frame.paragraphs[0].runs:
                        ph.text_frame.paragraphs[0].runs[0].text = str(text or '')
                    else:
                        ph.text_frame.paragraphs[0].text = str(text or '')
            return True
    return False


def _set_placeholder_image(slide, ph_idx, image_b64):
    """Replace a placeholder with an image from base64 data."""
    if not image_b64:
        return False

    for ph in slide.placeholders:
        if ph.placeholder_format.idx == ph_idx:
            try:
                image_data = base64.b64decode(image_b64)
                image_stream = io.BytesIO(image_data)
                ph.insert_picture(image_stream)
                return True
            except Exception as e:
                logger.warning(f'Failed to insert image into placeholder {ph_idx}: {e}')
                return False
    return False


def _get_field_value(data, field_name, component_type=None):
    """Extract a field value from the report data dict."""
    return data.get(field_name, '')


def _fill_slide_placeholders(slide, mappings, data):
    """Fill all mapped placeholders in a slide with data."""
    for mapping in mappings:
        if not mapping.data_field:
            continue

        value = _get_field_value(data, mapping.data_field)

        # Check if this is an image field
        image_fields = {'chart_image', 'evidence_image'}
        if mapping.data_field in image_fields:
            _set_placeholder_image(slide, mapping.placeholder_idx, value)
        else:
            _set_placeholder_text(slide, mapping.placeholder_idx, value)


def generate_pptx_report(report):
    """Generate a PPTX report using the template and placeholder mappings.

    Opens the PPTX template, iterates through mapped layouts, creates slides
    for each component, and fills placeholders with report data.
    """
    from secmatrix.services.report_data_collector import collect_report_data
    from secmatrix.models import PptxSlideLayout, PptxPlaceholderMapping

    report.status = 'generating'
    report.save()

    try:
        template = report.pptx_template
        if not template or not template.parsed:
            raise ValueError('Template PPTX não encontrado ou não foi processado.')

        # Collect report data
        data = collect_report_data(report)

        # Open the template PPTX
        template.file.open('rb')
        prs = Presentation(template.file)
        template.file.close()

        # Remove all existing slides (we'll build from scratch using layouts)
        while len(prs.slides) > 0:
            rId = prs.slides._sldIdLst[0].rId
            prs.part.drop_rel(rId)
            del prs.slides._sldIdLst[0]

        # Get all mapped layouts ordered by component type priority
        component_order = [
            'cover', 'summary', 'scope', 'methodology',
            'severity_chart', 'attack_chain',
            'finding', 'evidence',
            'retest_summary', 'retest_finding',
            'detection_summary', 'detection_chart',
            'observations', 'final_considerations', 'stakeholders',
        ]

        mapped_layouts = PptxSlideLayout.objects.filter(
            template=template, enabled=True,
        ).exclude(component_type='').prefetch_related('placeholder_mappings')

        # Organize layouts by component type
        layouts_by_type = {}
        for layout in mapped_layouts:
            layouts_by_type[layout.component_type] = layout

        # Build the slide layout map from template
        template_layouts = {}
        for master in prs.slide_masters:
            for sl_layout in master.slide_layouts:
                template_layouts[sl_layout.name] = sl_layout

        def _get_pptx_layout(db_layout):
            """Find the python-pptx layout object matching the DB layout."""
            return template_layouts.get(db_layout.layout_name)

        def _add_component_slide(component_type, slide_data):
            """Add a slide for a component type with the given data."""
            db_layout = layouts_by_type.get(component_type)
            if not db_layout:
                return

            pptx_layout = _get_pptx_layout(db_layout)
            if not pptx_layout:
                logger.warning(
                    f'Layout "{db_layout.layout_name}" not found in template PPTX'
                )
                return

            slide = prs.slides.add_slide(pptx_layout)
            mappings = list(db_layout.placeholder_mappings.filter(enabled=True))
            _fill_slide_placeholders(slide, mappings, slide_data)

        # --- Generate slides in order ---

        # Cover
        cover_data = {
            'pentest_name': data['pentest_name'],
            'company_name': data['company_name'],
            'classification': data['classification'],
            'classification_display': data['classification_display'],
            'version': data['version'],
            'report_date': data['report_date'],
            'consultant_company': data['consultant_company'],
            'pentest_type_display': data['pentest_type_display'],
        }
        _add_component_slide('cover', cover_data)

        # Summary / Overview
        _add_component_slide('summary', {
            'overview': data.get('overview_raw', ''),
            'title': 'Visão Geral',
        })

        # Scope
        _add_component_slide('scope', {
            'scope': data.get('scope_raw', ''),
            'title': 'Escopo',
            'start_date': data['start_date'],
            'end_date': data['end_date'],
        })

        # Methodology
        _add_component_slide('methodology', {
            'methodology': data.get('methodology_raw', ''),
            'title': 'Metodologia',
        })

        # Severity Chart
        _add_component_slide('severity_chart', {
            'chart_image': data['severity_chart_b64'],
            'title': 'Distribuição de Severidade',
        })

        # Attack Chain
        _add_component_slide('attack_chain', {
            'chart_image': data['attack_chain_b64'],
            'title': 'Cadeia de Ataque',
        })

        # Findings (one slide per finding)
        for finding in data['findings']:
            _add_component_slide('finding', finding)

            # Evidences (one slide per evidence)
            for ev in finding.get('evidences', []):
                _add_component_slide('evidence', {
                    'evidence_image': ev.get('base64', ''),
                    'evidence_name': ev.get('name', ''),
                    'figure_number': f'Figura {ev.get("figure_num", "")}',
                })

        # Retest
        if data['has_retest']:
            rs = data['retest_summary']
            _add_component_slide('retest_summary', {
                'retest_name': rs.get('name', ''),
                'total': rs.get('total', 0),
                'mitigated': rs.get('mitigated', 0),
                'not_fixed': rs.get('not_fixed', 0),
                'not_reproducible': rs.get('not_reproducible', 0),
                'pending': rs.get('pending', 0),
                'title': 'Resumo do Reteste',
            })

            for finding in data['findings']:
                if finding.get('retest_status'):
                    _add_component_slide('retest_finding', {
                        'name': finding['name'],
                        'risk_display': finding['risk_display'],
                        'retest_status_display': finding.get('retest_status_display', ''),
                        'retest_observations': finding.get('retest_observations', ''),
                        'title': f'Reteste: {finding["name"]}',
                    })

        # Detection
        if data['has_detections'] and data.get('detection_data'):
            det = data['detection_data']
            _add_component_slide('detection_summary', {
                'detection_coverage': det.get('detection_coverage', ''),
                'mttd_formatted': det.get('mttd_formatted', ''),
                'mttr_formatted': det.get('mttr_formatted', ''),
                'simulation_efficiency': det.get('simulation_efficiency', ''),
                'fully_handled': det.get('fully_handled', 0),
                'title': 'Resumo de Detecção',
            })

            _add_component_slide('detection_chart', {
                'chart_image': det.get('donuts_b64', ''),
                'title': 'Detecção Consolidada',
            })

        # Observations
        _add_component_slide('observations', {
            'observations': data.get('observations_raw', ''),
            'title': 'Observações',
        })

        # Final Considerations
        _add_component_slide('final_considerations', {
            'final_considerations': data.get('final_considerations_raw', ''),
            'title': 'Considerações Finais',
        })

        # Stakeholders
        if data['stakeholders'] and 'stakeholders' in layouts_by_type:
            # For stakeholders, we can put all on one slide or one per stakeholder
            # Here we put all stakeholder names into a single slide
            stakeholder_names = ', '.join(
                s['name'] for s in data['stakeholders']
            )
            stakeholder_companies = ', '.join(
                s['company'] for s in data['stakeholders']
            )
            stakeholder_contacts = ', '.join(
                s['contact'] for s in data['stakeholders']
            )
            _add_component_slide('stakeholders', {
                'stakeholder_name': stakeholder_names,
                'stakeholder_company': stakeholder_companies,
                'stakeholder_contact': stakeholder_contacts,
                'title': 'Partes Interessadas',
            })

        # Save the generated PPTX
        output = io.BytesIO()
        prs.save(output)
        output.seek(0)

        pentest = report.pentest
        company = pentest.company
        epoch = int(datetime.now().timestamp())
        filename = (
            f'report_{company.name}_{pentest.name}_{report.version}_{epoch}'
            .replace(' ', '_')
            .replace('/', '-')
            + '.pptx'
        )
        filepath = f'reports/{company.id}/{filename}'
        report.file.save(filepath, ContentFile(output.read()), save=False)
        report.status = 'completed'
        report.save()

        logger.info(f'PPTX report generated successfully: {report.id}')
        return report

    except Exception as e:
        logger.exception(f'Failed to generate PPTX report {report.id}: {e}')
        report.status = 'failed'
        report.error_message = str(e)
        report.save()
        raise
