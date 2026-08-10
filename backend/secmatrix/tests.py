import hashlib

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from secmatrix.models import (
    Activity,
    ActivityEvidence,
    Company,
    Pentest,
    PentestMember,
    PentestType,
)
from secmatrix.views.activity import ActivityEvidenceDocumentView


def _digest(evidence):
    evidence.refresh_from_db()
    if not evidence.file:
        return None
    evidence.file.open('rb')
    data = evidence.file.read()
    evidence.file.close()
    return hashlib.sha256(data).hexdigest()


class EvidenceDocumentViewTests(TestCase):
    """The document editor must round-trip the evidence list without churn."""

    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = get_user_model().objects.create(
            email='doc@example.com', first_name='Doc', last_name='Editor',
            is_admin=True,
        )
        self.company = Company.objects.create(name='ACME')
        self.pentest_type = PentestType.objects.create(name='Red', slug='red')
        self.pentest = Pentest.objects.create(
            name='Pentest doc',
            company=self.company,
            pentest_type=self.pentest_type,
            start_date='2026-01-01',
            end_date='2026-01-31',
        )
        PentestMember.objects.create(
            pentest=self.pentest, user=self.user, team='red_team'
        )
        self.activity = Activity.objects.create(
            pentest=self.pentest, name='Cenário'
        )

        self.body = self._evidence('body_text', 'contexto.txt', '## Contexto\n\nTexto.')
        self.note = self._evidence('note', 'nota.txt', 'Cuidado com o AD.', name='Observação')
        self.code = self._evidence('source_code', 'cmd.txt', 'dig axfr @ns1 x.com')
        self.image = self._evidence('image', 'tela.png', b'\x89PNG\r\n\x1a\n', name='Tela')
        self.blue = self._evidence('note', 'blue.txt', 'Detectado.', detection=True)

    def _evidence(self, file_type, file_name, content, name='', detection=False):
        evidence = ActivityEvidence.objects.create(
            activity=self.activity,
            file='',
            name=name,
            file_name=file_name,
            file_type=file_type,
            order=self.activity.evidences.count() + 1,
            detection=detection,
            uploaded_by=self.user,
        )
        payload = content if isinstance(content, bytes) else content.encode('utf-8')
        evidence.file = default_storage.save(
            f'test-evidences/{evidence.id}', ContentFile(payload)
        )
        evidence.save(update_fields=['file'])
        return evidence

    def _call(self, method, data=None):
        url = f'/api/pentests/{self.pentest.id}/activities/{self.activity.id}/evidences/document/'
        if method == 'get':
            request = self.factory.get(url)
        else:
            request = self.factory.post(url, data, format='json')
        force_authenticate(request, user=self.user)
        request.auth_scope = 'auth'
        view = ActivityEvidenceDocumentView.as_view()
        return view(request, pk=self.pentest.id, activity_pk=self.activity.id)

    # ------------------------------------------------------------------ read

    def test_get_inlines_text_and_marks_blue_team_read_only(self):
        response = self._call('get')
        self.assertEqual(response.status_code, 200)
        blocks = {b['id']: b for b in response.data['blocks']}

        self.assertEqual(blocks[str(self.body.id)]['content'], '## Contexto\n\nTexto.')
        self.assertTrue(blocks[str(self.body.id)]['editable'])
        self.assertIsNone(blocks[str(self.image.id)]['content'])
        self.assertIn('token=', blocks[str(self.image.id)]['image_url'])
        self.assertFalse(blocks[str(self.blue.id)]['editable'])

    # --------------------------------------------------------------- no-op

    def test_saving_an_untouched_document_changes_nothing(self):
        before = {
            e.id: (e.order, e.file.name, _digest(e), e.name, e.file_type)
            for e in self.activity.evidences.all()
        }
        blocks = [
            {'id': str(self.body.id), 'file_type': 'body_text', 'content': '## Contexto\n\nTexto.'},
            {'id': str(self.note.id), 'file_type': 'note', 'name': 'Observação', 'content': 'Cuidado com o AD.'},
            {'id': str(self.code.id), 'file_type': 'source_code', 'name': '', 'content': 'dig axfr @ns1 x.com'},
            {'id': str(self.image.id), 'name': 'Tela'},
            {'id': str(self.blue.id), 'keep': True},
        ]
        response = self._call(
            'post',
            {'blocks': blocks, 'known_ids': [str(i) for i in before]},
        )
        self.assertEqual(response.status_code, 200, response.data)

        after = {
            e.id: (e.order, e.file.name, _digest(e), e.name, e.file_type)
            for e in self.activity.evidences.filter(enabled=True)
        }
        self.assertEqual(before, after)

    # ------------------------------------------------------------- mutation

    def test_create_update_delete_and_reorder(self):
        response = self._call(
            'post',
            {
                'blocks': [
                    {'id': str(self.image.id), 'name': 'Tela de login'},
                    {'id': str(self.body.id), 'file_type': 'body_text', 'content': '# Novo\n\nOutro texto.'},
                    {'id': None, 'file_type': 'body_text', 'name': '', 'content': 'Parágrafo novo.'},
                    {'id': str(self.blue.id), 'keep': True},
                ],
                'known_ids': [
                    str(self.body.id), str(self.note.id), str(self.code.id),
                    str(self.image.id), str(self.blue.id),
                ],
            },
        )
        self.assertEqual(response.status_code, 200, response.data)

        self.image.refresh_from_db()
        self.assertEqual(self.image.name, 'Tela de login')
        self.assertEqual(self.image.order, 1)

        self.body.refresh_from_db()
        self.assertEqual(self.body.order, 2)
        self.body.file.open('rb')
        self.assertEqual(self.body.file.read().decode(), '# Novo\n\nOutro texto.')
        self.body.file.close()

        self.note.refresh_from_db()
        self.code.refresh_from_db()
        self.assertFalse(self.note.enabled)
        self.assertFalse(self.code.enabled)

        created = self.activity.evidences.filter(enabled=True, order=3).first()
        self.assertIsNotNone(created)
        self.assertEqual(created.file_type, 'body_text')

        self.assertEqual(len(response.data['block_ids']), 4)
        self.assertEqual(response.data['block_ids'][2], str(created.id))

    def test_evidence_created_elsewhere_is_kept_and_reported(self):
        stranger = self._evidence('note', 'outra.txt', 'De outra aba.')
        response = self._call(
            'post',
            {
                'blocks': [{'id': str(self.body.id), 'file_type': 'body_text', 'content': '## Contexto\n\nTexto.'}],
                # `stranger` is absent from known_ids: the client never saw it.
                'known_ids': [
                    str(self.body.id), str(self.note.id), str(self.code.id),
                    str(self.image.id), str(self.blue.id),
                ],
            },
        )
        self.assertEqual(response.status_code, 200, response.data)
        stranger.refresh_from_db()
        self.assertTrue(stranger.enabled)
        self.assertEqual(response.data['conflicts'], [str(stranger.id)])

        self.note.refresh_from_db()
        self.assertFalse(self.note.enabled)  # known and dropped -> deleted

    def test_blue_team_evidence_cannot_be_edited(self):
        response = self._call(
            'post',
            {
                'blocks': [{'id': str(self.blue.id), 'file_type': 'note', 'content': 'hack'}],
                'known_ids': [str(self.blue.id)],
            },
        )
        self.assertEqual(response.status_code, 400)
        self.blue.file.open('rb')
        self.assertEqual(self.blue.file.read().decode(), 'Detectado.')
        self.blue.file.close()

    def test_image_cannot_be_created_from_the_document(self):
        response = self._call(
            'post',
            {'blocks': [{'id': None, 'file_type': 'image', 'name': 'x'}], 'known_ids': []},
        )
        self.assertEqual(response.status_code, 400)

    def test_affected_resources_are_deduplicated(self):
        from secmatrix.services.report_generator import _build_finding_data

        self.activity.origin = ['192.168.100.49', '10.0.0.1']
        self.activity.destination = ['192.168.100.49', ' 10.0.0.1 ', '']
        self.activity.save(update_fields=['origin', 'destination'])

        finding, _ = _build_finding_data(self.activity, 1)
        self.assertEqual(finding['affected_resources'], '192.168.100.49, 10.0.0.1')

    def test_type_change_keeps_the_evidence_row(self):
        response = self._call(
            'post',
            {
                'blocks': [
                    {'id': str(self.note.id), 'file_type': 'body_text', 'name': '', 'content': 'Virou texto.'}
                ],
                'known_ids': [str(self.note.id)],
            },
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.note.refresh_from_db()
        self.assertEqual(self.note.file_type, 'body_text')
        self.assertTrue(self.note.enabled)
