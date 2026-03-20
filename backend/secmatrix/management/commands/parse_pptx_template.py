"""
Management command to parse a PPTX template and generate thumbnails.

Usage:
    python manage.py parse_pptx_template <template_uuid>
"""
import logging

from django.core.management.base import BaseCommand

from secmatrix.models import PptxTemplate
from secmatrix.services.pptx_parser import parse_pptx_template, generate_layout_thumbnails

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Parse a PPTX template: extract layouts, placeholders and generate thumbnails'

    def add_arguments(self, parser):
        parser.add_argument('template_id', type=str, help='UUID of the PptxTemplate')

    def handle(self, *args, **options):
        template_id = options['template_id']

        try:
            template = PptxTemplate.objects.get(pk=template_id)
        except PptxTemplate.DoesNotExist:
            self.stderr.write(f'Template {template_id} não encontrado.')
            return

        self.stdout.write(f'Parsing template: {template.name} ({template_id})')

        try:
            parse_pptx_template(template)
            self.stdout.write(
                f'Layouts extraídos: {template.slide_layouts.count()}'
            )
        except Exception as e:
            self.stderr.write(f'Erro ao extrair layouts: {e}')
            logger.exception(f'Failed to parse template {template_id}')
            return

        self.stdout.write('Gerando thumbnails...')
        try:
            generate_layout_thumbnails(template)
            self.stdout.write(self.style.SUCCESS('Thumbnails gerados com sucesso.'))
        except Exception as e:
            self.stderr.write(f'Erro ao gerar thumbnails: {e}')
            logger.exception(f'Failed to generate thumbnails for {template_id}')

        # Mark as fully done
        template.parsed = True
        template.parse_stage = 'done'
        template.save(update_fields=['parsed', 'parse_stage'])

        self.stdout.write(self.style.SUCCESS('Processamento concluído.'))
