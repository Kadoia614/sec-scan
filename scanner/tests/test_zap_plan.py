import tempfile
import unittest
from pathlib import Path

import yaml

from secscan.zap_plan import build_zap_plan


class ZapPlanTests(unittest.TestCase):
    def test_bearer_token_stays_out_of_plan_and_is_scoped_to_host(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            plan, environment = build_zap_plan(
                'https://app.example.com/', output,
                auth={'type': 'bearer', 'token': 'top-secret-token'},
            )
            content = plan.read_text(encoding='utf-8')
        self.assertNotIn('top-secret-token', content)
        self.assertEqual(environment['ZAP_AUTH_HEADER_VALUE'], 'Bearer top-secret-token')
        self.assertEqual(environment['ZAP_AUTH_HEADER_SITE'], 'app.example.com')

    def test_unauthenticated_jobs_do_not_emit_null_user(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, _ = build_zap_plan('https://example.com/', Path(directory))
            payload = yaml.safe_load(plan.read_text(encoding='utf-8'))
        spider = next(job for job in payload['jobs'] if job['type'] == 'spider')
        self.assertNotIn('user', spider['parameters'])

    def test_active_scan_is_opt_in(self):
        with tempfile.TemporaryDirectory() as directory:
            passive, _ = build_zap_plan('https://example.com/', Path(directory), active=False)
            passive_jobs = [job['type'] for job in yaml.safe_load(passive.read_text())['jobs']]
            active, _ = build_zap_plan('https://example.com/', Path(directory), active=True)
            active_jobs = [job['type'] for job in yaml.safe_load(active.read_text())['jobs']]
        self.assertNotIn('activeScan', passive_jobs)
        self.assertIn('activeScan', active_jobs)

    def test_admin_context_cannot_expand_scan_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'may only configure'):
                build_zap_plan('https://example.com/', Path(directory), auth={
                    'type': 'script', 'context': {'urls': ['https://other.example/']},
                })


if __name__ == '__main__':
    unittest.main()
