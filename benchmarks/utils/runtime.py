import asyncio
import os
import socket
import subprocess
import sys
import tempfile
from contextlib import ExitStack, asynccontextmanager
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / 'benchmarks'


def seconds_ms(start):
    return round((perf_counter() - start) * 1000, 3)


def loopback(url):
    return urlsplit(url).hostname in {'127.0.0.1', 'localhost', '::1'}


def api_url(value):
    parts = urlsplit(value)
    if (parts.scheme not in {'https', 'http'} or not parts.hostname or parts.username is not None
            or parts.password is not None or parts.query or parts.fragment):
        raise ValueError('Use an HTTP(S) base URL without credentials, a query or a fragment.')
    if parts.scheme == 'http' and not loopback(value):
        raise ValueError('Use HTTPS for remote benchmark targets.')
    value = value.rstrip('/')
    return value + ('/' if value.endswith('/api/v1') else '/api/v1/')


def client(url, args, workspace=None, *, authenticated=False):
    headers = {'X-Workspace-ID': workspace} if workspace else {}
    if authenticated and (token := os.getenv('SEASONFORGE_API_TOKEN')):
        headers['Authorization'] = f'Bearer {token}'
    return httpx.AsyncClient(base_url=api_url(url), headers=headers, timeout=args.timeout,
                             trust_env=False, follow_redirects=False)


def python_for(service):
    configured = os.getenv(f'SEASONFORGE_{service.upper()}_PYTHON')
    if configured:
        return str(Path(configured).resolve())
    relative = 'Scripts/python.exe' if os.name == 'nt' else 'bin/python'
    existing = ROOT / service / '.venv' / relative
    return str(existing) if existing.is_file() else sys.executable


def start_service(stack, service, port, settings):
    logs = stack.enter_context(tempfile.TemporaryFile(mode='w+b'))
    env = os.environ | settings | {'PYTHON_DOTENV_DISABLED': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
    env.pop('SEASONFORGE_API_TOKEN', None)
    process = subprocess.Popen(
        [python_for(service), '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1',
         '--port', str(port), '--no-access-log', '--log-level', 'warning'],
        cwd=ROOT / service, env=env, stdout=logs, stderr=subprocess.STDOUT,
    )

    def stop():
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    stack.callback(stop)
    return process, logs


def free_port():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        return listener.getsockname()[1]


async def wait_ready(session, process):
    start = perf_counter()
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError(f'Local service exited during startup ({process.returncode}).')
        try:
            reply = await session.get('health', timeout=0.5)
            if reply.status_code == 200:
                return reply.json(), seconds_ms(start)
        except httpx.RequestError:
            pass
        await asyncio.sleep(0.25)
    raise RuntimeError('Local service failed its health check.')


@asynccontextmanager
async def services(args, metadata):
    workspace = f'bench_{uuid4().hex}'
    metadata['workspace'] = workspace
    if args.backend_url:
        async with client(args.backend_url, args, workspace, authenticated=True) as backend:
            yield backend, None, {}, {}
        return

    backend_port, agent_port = free_port(), free_port()
    while backend_port == agent_port:
        agent_port = free_port()
    backend_url = f'http://127.0.0.1:{backend_port}'
    agent_url = f'http://127.0.0.1:{agent_port}'
    with ExitStack() as stack:
        agent_proc, agent_logs = start_service(stack, 'agent', agent_port, {
            'APP_ENV': 'benchmark', 'USE_MOCK_MODEL': 'true', 'USE_MOCK_BACKEND': 'false',
            'BACKEND_BASE_URL': f'{backend_url}/api/v1',
            'ENABLE_OPTIMIZER': 'false', 'MAX_PLAN_ATTEMPTS': '3', 'MAX_TOOL_CALLS': '12',
            'MAX_MODEL_CALLS': '12', 'MAX_ACTIONS_PER_PLAN': '5', 'LOG_LEVEL': 'INFO',
        })
        backend_proc, backend_logs = start_service(stack, 'backend', backend_port, {
            'ENVIRONMENT': 'benchmark', 'STORAGE_BACKEND': 'memory', 'DATABASE_URL': '',
            'SYNC_DATABASE_URL': '', 'REDIS_URL': '', 'RATE_LIMIT_ENABLED': 'false',
            'AGENT_ENABLED': 'true', 'AGENT_BASE_URL': agent_url, 'AGENT_TIMEOUT_SECONDS': '20',
            'API_V1_PREFIX': '/api/v1', 'LOG_LEVEL': 'INFO',
        })
        async with client(backend_url, args, workspace) as backend, client(agent_url, args) as agent:
            health, agent_ms = await wait_ready(agent, agent_proc)
            if not health['use_mock_model'] or health['use_mock_backend']:
                raise RuntimeError('Expected a mock planner with the HTTP backend adapter.')
            _, backend_ms = await wait_ready(backend, backend_proc)
            metadata['local_startup_health_poll_ms'] = {'agent': agent_ms, 'backend': backend_ms}
            yield (backend, agent, {'backend': backend_proc.pid, 'agent': agent_proc.pid},
                   {'backend_log': backend_logs, 'agent_log': agent_logs})


def log_text(handle):
    position = handle.tell()
    handle.seek(0)
    value = handle.read().decode('utf-8', 'replace')
    handle.seek(position)
    return value


def distribution(values):
    ordered = sorted(values)
    size = len(ordered)
    result = {'n': size}
    if size:
        result.update(min=ordered[0], max=ordered[-1], mean=round(sum(ordered) / size, 3))
    for percentile, minimum in ((50, 1), (90, 10), (95, 20), (99, 100)):
        if size >= minimum:
            rank = (size - 1) * percentile / 100
            lower = int(rank)
            upper = min(lower + 1, size - 1)
            result[f'p{percentile}'] = round(ordered[lower] + (rank - lower)
                                             * (ordered[upper] - ordered[lower]), 3)
    return result
