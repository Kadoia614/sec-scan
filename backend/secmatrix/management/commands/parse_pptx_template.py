"""
Management command to parse a PPTX template and generate thumbnails.

Usage:
    python manage.py parse_pptx_template <template_uuid>
"""
import os
import traceback

from django.core.management.base import BaseCommand

from secmatrix.libs.log import StrataLogger
from secmatrix.models import PptxTemplate
from secmatrix.services.pptx_parser import (
    parse_pptx_template, generate_layout_thumbnails, _save_progress,
)


class Command(BaseCommand):
    help = 'Parse a PPTX template: extract layouts, placeholders and generate thumbnails'

    def add_arguments(self, parser):
        parser.add_argument('template_id', type=str, help='UUID of the PptxTemplate')

    def handle(self, *args, **options):
        template_id = options['template_id']
        logger = StrataLogger('parse_pptx_template')

        try:
            template = PptxTemplate.objects.get(pk=template_id)
        except PptxTemplate.DoesNotExist:
            msg = f'Template {template_id} não encontrado.'
            self.stderr.write(msg)
            logger.log(msg, save=True)
            return

        logger.log(f'Parsing template: {template.name} ({template_id})', save=True)
        self.stdout.write(f'Parsing template: {template.name} ({template_id})')

        # Store current PID
        _save_progress(template, parse_pid=os.getpid(), parse_error='')

        try:
            parse_pptx_template(template)
            msg = f'Layouts extraídos: {template.slide_layouts.count()}'
            self.stdout.write(msg)
            logger.log(msg, save=True)
        except Exception as e:
            error_msg = f'Erro ao extrair layouts: {e}\n{traceback.format_exc()}'
            self.stderr.write(error_msg)
            logger.log(error_msg, save=True)
            _save_progress(template, parse_stage='error', parse_error=str(e), parse_pid=0)
            return

        self.stdout.write('Gerando thumbnails...')
        logger.log('Gerando thumbnails...', save=True)
        try:
            generate_layout_thumbnails(template)
            self.stdout.write(self.style.SUCCESS('Thumbnails gerados com sucesso.'))
            logger.log('Thumbnails gerados com sucesso.', save=True)
        except Exception as e:
            error_msg = f'Erro ao gerar thumbnails: {e}\n{traceback.format_exc()}'
            self.stderr.write(error_msg)
            logger.log(error_msg, save=True)
            _save_progress(template, parse_stage='error', parse_error=str(e), parse_pid=0)
            return

        # Mark as fully done
        _save_progress(template, parsed=True, parse_stage='done', parse_pid=0)

        self.stdout.write(self.style.SUCCESS('Processamento concluído.'))
        logger.log('Processamento concluído.', save=True)
