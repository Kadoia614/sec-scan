from django.db import models

from secmatrix.dbmodels.base import Base


COMPONENT_TYPE_CHOICES = [
    ('', '(Não mapeado)'),
    ('cover', 'Capa'),
    ('summary', 'Visão Geral'),
    ('scope', 'Escopo'),
    ('context_scope', 'Contexto e Escopo'),
    ('schedule', 'Cronograma'),
    ('methodology', 'Metodologia'),
    ('applied_methodology', 'Metodologia Aplicada'),
    ('generic_image', 'Imagem Genérica'),
    ('severity_chart', 'Gráfico de Severidade'),
    ('attack_chain', 'Cadeia de Ataque'),
    ('execution_stats', 'Resumo de Execução'),
    ('timeline_cover', 'Capa Timeline'),
    ('timeline', 'Timeline'),
    ('findings_cover', 'Capa dos Achados'),
    ('findings_list', 'Listagem dos Achados'),
    ('finding', 'Achado/Atividade'),
    ('caveat', 'Ressalva'),
    ('evidence', 'Evidência (Imagem)'),
    ('evidence_text', 'Evidência (Texto/Código)'),
    ('evidence_note', 'Evidência (Nota)'),
    ('recommendation', 'Recomendações'),
    ('retest_cover', 'Capa do Reteste'),
    ('retest_summary', 'Resumo do Reteste'),
    ('retest_finding', 'Achado do Reteste'),
    ('detection_summary', 'Resumo de Detecção'),
    ('detection_times', 'Tempos de Detecção (MTTD/MTTC/MTTR)'),
    ('detection_chart', 'Gráfico de Detecção'),
    ('detection_comparison', 'Comparativo Ferramentas vs SIEM'),
    ('detection_tool_efficacy', 'Eficácia por Ferramenta de Detecção'),
    ('detection_position_coverage', 'Cobertura por Posição Tática'),
    ('observations', 'Observações de Melhorias'),
    ('final_considerations', 'Considerações Finais'),
    ('stakeholders', 'Partes Interessadas'),
    ('end', 'Encerramento'),
]


class PptxSlideLayout(Base):
    template = models.ForeignKey(
        'secmatrix.PptxTemplate',
        on_delete=models.CASCADE,
        related_name='slide_layouts',
    )
    master_name = models.CharField(max_length=255)
    master_index = models.IntegerField()
    layout_name = models.CharField(max_length=255)
    layout_index = models.IntegerField()
    thumbnail = models.ImageField(
        upload_to='pptx_thumbnails', blank=True, default='',
    )
    placeholder_count = models.IntegerField(default=0)
    placeholders_json = models.JSONField(
        default=list, blank=True,
        help_text='Lista de placeholders: [{idx, name, type, left, top, width, height}]',
    )
    component_type = models.CharField(
        max_length=80,
        blank=True, default='',
    )
    layout_hash = models.CharField(
        max_length=64, blank=True, default='',
        help_text='SHA256 do XML do layout para detectar alterações',
    )

    class Meta:
        verbose_name = 'PPTX Slide Layout'
        verbose_name_plural = 'PPTX Slide Layouts'
        ordering = ['master_index', 'layout_index']

    def __str__(self):
        return f'{self.master_name} → {self.layout_name}'
