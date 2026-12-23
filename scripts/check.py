#!/usr/bin/env python3
"""Independent local verification for CampusShuttle Release Repair."""
import contextlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parent.parent


class CheckFailed(Exception):
    pass


def require(condition, message):
    if not condition:
        raise CheckFailed(message)


def run(args, *, timeout=30, input_text=None):
    result = subprocess.run(args, cwd=ROOT, input=input_text, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise CheckFailed(result.stdout.strip() or f'{args[0]} returned {result.returncode}')
    return result.stdout.strip()


@contextlib.contextmanager
def local_api(mode):
    env = dict(os.environ, SHUTTLE_HEALTH=mode, SHUTTLE_PORT='0', SHUTTLE_HOST='127.0.0.1')
    with subprocess.Popen([sys.executable, 'app/server.py'], cwd=ROOT, env=env,
                          stdout=subprocess.PIPE, text=True) as proc:
        try:
            banner = proc.stdout.readline().strip().split()
            require(len(banner) == 2 and banner[0] == 'LISTENING', 'The local test API did not start.')
            yield 'http://127.0.0.1:' + banner[1]
        finally:
            proc.terminate()
            proc.wait(timeout=5)


def task1():
    def status(url):
        return subprocess.run(['bash', 'scripts/health-check.sh', url], cwd=ROOT,
                              capture_output=True, text=True, timeout=5).returncode

    with local_api('ok') as url:
        good = status(url)
    with local_api('unavailable') as url:
        bad = status(url)
        missing = status(url + '/missing-prefix')
    unreachable = status(url)
    for label, code in [('healthy HTTP 200', good), ('unhealthy HTTP 503', bad),
                        ('unexpected HTTP 404', missing), ('unreachable endpoint', unreachable)]:
        print(f'{label}: exit {code}')
    require(good == 0 and all(code != 0 for code in (bad, missing, unreachable)),
            'Expected exit zero only for HTTP 200 at /health.')


def task2():
    rules = json.loads((ROOT / 'storage/lifecycle.json').read_text())['rule']
    require(isinstance(rules, list) and len(rules) == 1, 'Keep exactly one lifecycle rule.')
    action, condition = rules[0]['action'], rules[0]['condition']
    require(action == {'type': 'Delete'}, 'The lifecycle action must be Delete.')
    require(set(condition) == {'age', 'matchesPrefix'} and type(condition['age']) is int,
            'Use an integer age and the case-sensitive matchesPrefix condition.')
    prefixes = condition['matchesPrefix']
    require(isinstance(prefixes, list) and all(isinstance(p, str) for p in prefixes),
            'matchesPrefix must be a list of strings.')
    cases = [('exports/weekday.csv', 29, False), ('exports/weekday.csv', 30, True),
             ('exports/archive/trips.csv', 45, True), ('imports/trips.csv', 45, False),
             ('exports-old/trips.csv', 45, False), ('Exports/trips.csv', 45, False)]
    correct = True
    for name, age, expected in cases:
        eligible = age >= condition['age'] and any(name.startswith(p) for p in prefixes)
        correct &= eligible == expected
        print(f'{name:<27} age {age}: {"eligible" if eligible else "kept"}'
              f'{" (unexpected)" if eligible != expected else ""}')
    require(correct and condition == {'age': 30, 'matchesPrefix': ['exports/']},
            'Deletion eligibility must match the stated age and exact prefix.')


def task3():
    run(['terraform', '-chdir=infra', 'init', '-backend=false', '-input=false', '-no-color'], timeout=60)
    print(run(['terraform', '-chdir=infra', 'test', '-no-color'], timeout=60))


SAMPLER = '''
import json, time, urllib.request
for _ in range(240):
    try:
        with urllib.request.urlopen('http://campusshuttle/arrivals', timeout=1) as r:
            print(r.status, json.load(r)['version'], flush=True)
    except Exception as exc:
        print('ERROR', type(exc).__name__, flush=True)
    time.sleep(0.25)
'''


def task4():
    kubeconfig = ROOT / '.lab/kubeconfig'
    ctx = os.environ.get('CAMPUSSHUTTLE_CONTEXT', '')
    require(kubeconfig.is_file() and ctx.startswith('kind-campusshuttle-') and
            os.environ.get('CAMPUSSHUTTLE_ROOT') == str(ROOT) and
            os.environ.get('KUBECONFIG') == str(kubeconfig),
            'Run lab setup and source .lab/env.sh from this checkout first.')
    base = ['kubectl', '--kubeconfig', str(kubeconfig), '--context', ctx]
    namespace = 'rollout-' + uuid.uuid4().hex[:8]
    kn = base + ['-n', namespace]
    deployment = json.loads(run(base + ['create', '--dry-run=client', '-f', 'k8s/deployment.yaml', '-o', 'json']))
    spec = deployment['spec']
    container = spec['template']['spec']['containers'][0]
    require(container['image'] == 'campusshuttle-api:1.0', 'Preserve the starter image tag.')
    http_get = container.get('readinessProbe', {}).get('httpGet', {})
    strategy = spec.get('strategy', {})
    rolling = strategy.get('rollingUpdate', {})
    readiness_ok = http_get.get('path') == '/health' and http_get.get('port') == 8080
    rollout_ok = (strategy.get('type') == 'RollingUpdate' and rolling.get('maxUnavailable') == 0
                  and rolling.get('maxSurge') == 1)
    print(f'Readiness probe contract: {"OK" if readiness_ok else "FAIL"}')
    print(f'Rolling update contract: {"OK" if rollout_ok else "FAIL"}')
    require(readiness_ok and rollout_ok, 'Fix both contracts before starting the rollout test.')

    run(base + ['create', 'namespace', namespace])
    try:
        run(kn + ['apply', '-f', 'k8s/service.yaml'])
        run(kn + ['apply', '-f', 'k8s/deployment.yaml'])
        run(kn + ['rollout', 'status', 'deployment/campusshuttle', '--timeout=60s'], timeout=65)
        run(kn + ['run', 'sampler', '--restart=Never', '--image=campusshuttle-api:1.0',
                  '--image-pull-policy=Never', '--command', '--', 'python3', '-u', '-c', SAMPLER])
        run(kn + ['wait', '--for=condition=Ready', 'pod/sampler', '--timeout=45s'], timeout=50)

        def sample_until(version, seconds):
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                lines = run(kn + ['logs', 'sampler']).splitlines()
                if lines.count(f'200 {version}') >= 5:
                    return lines
                time.sleep(0.25)
            raise CheckFailed(f'Did not observe five HTTP 200 samples from version {version}.')

        before = sample_until('1.0', 15)
        baseline_index = before.index('200 1.0')
        run(kn + ['set', 'image', 'deployment/campusshuttle', 'api=campusshuttle-api:2.0'])
        print(run(kn + ['rollout', 'status', 'deployment/campusshuttle', '--timeout=45s'], timeout=50))
        lines = sample_until('2.0', 12)[baseline_index:]
        pod_state = json.loads(run(kn + ['get', 'deployment', 'campusshuttle', '-o', 'json']))
        require(pod_state['status'].get('readyReplicas') == spec['replicas'], 'Not all expected replicas are Ready.')
        good1, good2 = lines.count('200 1.0'), lines.count('200 2.0')
        bad = len(lines) - good1 - good2
        print(f'Service /arrivals: HTTP 200, version 2.0; Ready replicas: {spec["replicas"]}')
        print(f'Rollout samples: {good1} old-version OK, {good2} new-version OK, {bad} failed')
        require(good1 >= 5 and good2 >= 5 and bad == 0, 'Service sample requirements were not met.')
    finally:
        result = subprocess.run(base + ['delete', 'namespace', namespace, '--wait=false'],
                                capture_output=True, text=True, timeout=15)
        if result.returncode:
            print(f'Lab cleanup warning for {namespace}: {result.stderr.strip()}', file=sys.stderr)


def task5():
    spec = importlib.util.spec_from_file_location('reliability', ROOT / 'ops/reliability.py')
    library = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(library)
    cases = json.loads((ROOT / 'fixtures/reliability-cases.json').read_text())
    correct = True
    for case in cases:
        expected = case['expected']
        actual = library.summarize(case['records'], case['target'])
        matched = isinstance(actual, dict) and actual.keys() == expected.keys()
        if matched:
            for key, value in expected.items():
                got = actual[key]
                if isinstance(value, float):
                    matched &= type(got) in (int, float) and math.isclose(got, value, abs_tol=1e-9)
                else:
                    matched &= type(got) is type(value) and got == value
        correct &= matched
        print(f'{case["name"]}: {"OK" if matched else "FAIL"}; {actual}')
    require(correct, 'One or more reliability cases did not match the contract.')


def main():
    tasks = {'1': task1, '2': task2, '3': task3, '4': task4, '5': task5}
    if len(sys.argv) != 2 or sys.argv[1] not in tasks:
        print('Usage: python3 scripts/check.py [1-5]', file=sys.stderr)
        return 2
    number = sys.argv[1]
    try:
        tasks[number]()
    except (CheckFailed, OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        print(f'TASK {number} FAIL: {error}')
        return 1
    print(f'TASK {number} PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
