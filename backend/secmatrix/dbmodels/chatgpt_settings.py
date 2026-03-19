from django.db import models

from secmatrix.dbmodels.base import Base


class ChatGPTSettings(Base):
    """Singleton settings for ChatGPT/OpenAI integration."""
    api_key = models.CharField(max_length=255, blank=True, default='')
    model = models.CharField(max_length=100, default='gpt-4o')
    temperature = models.FloatField(default=0.7)
    max_tokens = models.IntegerField(default=4096)
    prompt = models.TextField(
        blank=True,
        default=(
            'Com base nos frameworks PTES, OWASP Testing Guide e MITRE ATT&CK, '
            'levando em consideração as melhores práticas de segurança ofensiva, '
            'analise o texto anexo que contém todo o detalhamento dos apontamentos, '
            'identificações e incidentes gerados durante o teste de invasão. '
            'Utilize os textos de base das seções Overview, Contexto e Escopo, '
            'Metodologia, Observações de Melhoria e Considerações Finais e '
            'melhore/escreva os textos para cada uma destas seções.\n\n'
            'IMPORTANTE sobre o campo "observations" (Observações de Melhoria):\n'
            'Este campo DEVE conter uma lista detalhada e específica de melhorias '
            'recomendadas, baseada nos achados do teste de invasão. '
            'Use formato markdown com bullet points (- item). '
            'Cada item deve ser objetivo, técnico e acionável, referenciando '
            'as vulnerabilidades ou fraquezas encontradas. '
            'NÃO escreva textos genéricos — cada recomendação deve estar '
            'diretamente relacionada aos apontamentos do teste.\n\n'
            'Retorne a resposta EXATAMENTE no seguinte formato JSON (sem markdown, sem ```json), '
            'exceto no campo "observations" que deve conter markdown com bullet points:\n'
            '{\n'
            '  "overview": "texto melhorado do overview",\n'
            '  "scope": "texto melhorado do contexto e escopo",\n'
            '  "methodology": "texto melhorado da metodologia",\n'
            '  "observations": "lista markdown com itens específicos de melhoria",\n'
            '  "final_considerations": "texto melhorado das considerações finais"\n'
            '}\n\n'
            'Mantenha o conteúdo técnico e profissional. '
            'Os textos devem estar em português do Brasil.'
        ),
    )

    class Meta:
        verbose_name = 'ChatGPT Settings'
        verbose_name_plural = 'ChatGPT Settings'

    def __str__(self):
        return f'ChatGPT Settings (model={self.model})'

    @classmethod
    def get_settings(cls):
        """Return the singleton settings instance, creating one if needed."""
        obj = cls.objects.filter(enabled=True).first()
        if not obj:
            obj = cls.objects.create()
        return obj
