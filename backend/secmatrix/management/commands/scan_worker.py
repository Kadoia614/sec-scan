import base64
import hashlib
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from django.utils import timezone

from secmatrix.models import ScanArtifact, ScanFinding, ScanJob, ScanTask
from secmatrix.services.scan_service import decrypt_credentials

from secscan.normalize import normalize_tool
from secscan.policy import validate_target
from secscan.tools import TOOL_SPECS, build_command
from secscan.zap_plan import build_zap_plan


TERMINAL = {'completed', 'failed', 'cancelled', 'timeout', 'skipped'}


def _safe_extract_zip(archive: Path, destination: Path, max_bytes=2 * 1024**3):
    total = 0
    root = destination.resolve()
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            total += item.file_size
            if total > max_bytes:
                raise ValueError('Source archive expands beyond 2 GiB.')
            target = (destination / item.filename).resolve()
            if root not in target.parents and target != root:
                raise ValueError('Unsafe path in source archive.')
            if (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Symbolic links are not accepted in source archives.')
        bundle.extractall(destination)


class Command(BaseCommand):
    help = 'Run queued SecScan jobs in an isolated worker.'

    def add_arguments(self, parser):
        parser.add_argument('--once', action='store_true')
        parser.add_argument('--poll-seconds', type=float, default=2.0)

    def handle(self, *args, **options):
        while True:
            task = self._claim()
            if task:
                self._run_task(task)
            elif options['once']:
                return
            else:
                time.sleep(max(0.2, options['poll_seconds']))

    @transaction.atomic
    def _claim(self):
        task = (ScanTask.objects.select_for_update(skip_locked=True)
                .select_related('job').filter(status='queued', job__status__in=['queued', 'running'],
                                               job__enabled=True).order_by('job__created', 'order').first())
        if not task:
            return None
        now = timezone.now()
        task.status, task.started_at = 'running', now
        task.save(update_fields=['status', 'started_at', 'updated'])
        job = task.job
        if job.status == 'queued':
            job.status, job.started_at = 'running', now
        job.current_tool, job.heartbeat_at = task.tool, now
        job.save(update_fields=['status', 'started_at', 'current_tool', 'heartbeat_at', 'updated'])
        return task

    def _workspace(self, job):
        root = Path(settings.SCAN_RESULTS_ROOT) / str(job.id)
        (root / 'output').mkdir(parents=True, exist_ok=True)
        return root

    def _input_artifact(self, job, artifact_id):
        if not artifact_id:
            return None
        artifact = job.artifacts.get(pk=artifact_id, enabled=True)
        return Path(artifact.file.path)

    def _prepare_repository(self, job, root, credentials):
        source = root / 'source'
        if source.exists():
            return source
        archive_id = job.inputs.get('source_archive_artifact') or job.inputs.get('source_archive')
        if archive_id:
            source.mkdir(parents=True)
            _safe_extract_zip(self._input_artifact(job, archive_id), source)
            children = [item for item in source.iterdir()]
            return children[0] if len(children) == 1 and children[0].is_dir() else source
        repository = job.inputs.get('repository')
        if not repository:
            return None
        env = os.environ.copy()
        git_auth = credentials.get('git') or {}
        if git_auth.get('token'):
            user = git_auth.get('username') or 'x-access-token'
            encoded = base64.b64encode(f"{user}:{git_auth['token']}".encode()).decode()
            env.update({'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.extraHeader',
                        'GIT_CONFIG_VALUE_0': f'Authorization: Basic {encoded}'})
        subprocess.run(['git', 'clone', '--no-local', '--', repository, str(source)], env=env,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, timeout=1200, check=True)
        return source

    def _run_task(self, task):
        job = ScanJob.objects.get(pk=task.job_id)
        root = self._workspace(job)
        raw_output = root / 'output' / f'{task.tool}.json'
        log_path = root / 'output' / f'{task.tool}.log'
        credentials = {}
        try:
            if job.status == 'cancelled':
                task.status = 'cancelled'
                return
            credentials = decrypt_credentials(job.credentials_encrypted)
            target = validate_target(job.inputs['url'], authorized=True,
                allow_private=bool(job.config.get('allow_private'))) if job.inputs.get('url') else None
            repository = self._prepare_repository(job, root, credentials) if TOOL_SPECS[task.tool].input_kind == 'repository' else None
            image_archive = self._input_artifact(job, job.inputs.get('image_archive_artifact'))
            api_spec = self._input_artifact(job, job.inputs.get('api_spec_file_artifact'))
            kind = TOOL_SPECS[task.tool].input_kind
            available = {'url': target, 'repository': repository,
                         'image': image_archive or job.inputs.get('image')}.get(kind)
            if not available:
                task.status = 'skipped'
                task.error = f'{task.tool} is not applicable to the supplied inputs'
                return
            if task.tool == 'testssl' and not target.url.startswith('https://'):
                task.status = 'skipped'
                task.error = 'testssl requires an HTTPS target'
                return
            executable = next((shutil.which(item) for item in TOOL_SPECS[task.tool].executables if shutil.which(item)), None)
            if not executable:
                raise RuntimeError(f'{task.tool} executable is unavailable in the worker image')
            zap_plan = None
            if task.tool == 'zap':
                zap_plan, zap_env = build_zap_plan(target.url, root / 'output',
                    auth=credentials.get('zap') or {}, active=job.active_scan, api_spec=api_spec)
            else:
                zap_env = {}
            command, raw_output = build_command(task.tool, executable, target, root / 'output',
                wordlist=os.environ.get('SECSCAN_WORDLIST', '/usr/share/dirb/wordlists/common.txt'),
                repository=repository, image=job.inputs.get('image'), image_archive=image_archive,
                api_spec=api_spec, active_scan=job.active_scan, zap_plan=zap_plan)
            # Commands are auditable, but arguments are never populated from credentials.
            task.command = command
            env = os.environ.copy()
            registry = credentials.get('registry') or {}
            if registry.get('username'): env['TRIVY_USERNAME'] = registry['username']
            if registry.get('password'): env['TRIVY_PASSWORD'] = registry['password']
            env.update(zap_env)
            completed = subprocess.run(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                timeout=TOOL_SPECS[task.tool].timeout_seconds, check=False)
            log_path.write_text(completed.stdout, encoding='utf-8')
            task.exit_code = completed.returncode
            accepted = completed.returncode == 0 or completed.returncode in TOOL_SPECS[task.tool].finding_exit_codes
            task.status = 'completed' if accepted else 'failed'
            if not accepted: task.error = f'{task.tool} exited with code {completed.returncode}'
            self._import_findings(job, task, raw_output)
            self._save_artifact(job, task, raw_output, 'raw')
            self._save_artifact(job, task, log_path, 'log')
            html = root / 'output' / 'zap.html'
            if task.tool == 'zap': self._save_artifact(job, task, html, 'report')
        except subprocess.TimeoutExpired:
            task.status, task.error = 'timeout', 'Tool execution timed out.'
        except Exception as exc:
            task.status, task.error = 'failed', str(exc)[:4000]
        finally:
            task.finished_at = timezone.now()
            task.save(update_fields=['status', 'command', 'exit_code', 'error', 'finished_at', 'updated'])
            finished = self._update_job(job.id)
            if finished:
                shutil.rmtree(root, ignore_errors=True)

    def _import_findings(self, job, task, path):
        for item in normalize_tool(task.tool, path):
            try:
                ScanFinding.objects.create(job=job, task=task, **item)
            except IntegrityError:
                continue

    def _save_artifact(self, job, task, path, kind):
        if not path.exists() or not path.is_file():
            return
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open('rb') as handle:
            ScanArtifact.objects.create(job=job, task=task, kind=kind, name=path.name,
                file=File(handle, name=f'{job.id}/{path.name}'), size=path.stat().st_size, sha256=digest,
                content_type='application/json' if path.suffix == '.json' else 'text/plain')

    @transaction.atomic
    def _update_job(self, job_id):
        job = ScanJob.objects.select_for_update().get(pk=job_id)
        tasks = list(job.tasks.all())
        done = sum(1 for item in tasks if item.status in TERMINAL)
        job.progress = round(done * 100 / len(tasks)) if tasks else 100
        job.heartbeat_at = timezone.now()
        if done == len(tasks):
            failures = [item for item in tasks if item.status in ('failed', 'timeout')]
            if job.status != 'cancelled':
                job.status = 'failed' if failures else 'completed'
            job.finished_at = timezone.now()
            job.current_tool = ''
            job.credentials_encrypted = ''
            counts = {}
            for severity in job.findings.values_list('severity', flat=True):
                counts[severity] = counts.get(severity, 0) + 1
            job.summary = {'finding_count': sum(counts.values()), 'by_severity': counts}
        job.save()
        return done == len(tasks)
