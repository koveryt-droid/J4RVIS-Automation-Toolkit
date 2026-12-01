"""Small local administration toolkit. No network listener, no telemetry."""
import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import psutil


def system_status():
    disk = psutil.disk_usage(str(Path.home().anchor or '/'))
    mem = psutil.virtual_memory()
    return {'cpu_percent': psutil.cpu_percent(interval=0.25),
            'memory_percent': mem.percent, 'memory_total_bytes': mem.total,
            'system_disk_percent': disk.percent, 'system_disk_free_bytes': disk.free}


def http_health(url, timeout=5):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('Provide an HTTP(S) URL without embedded credentials')
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return {'ok': 200 <= response.status < 300, 'status': response.status}
    except urllib.error.HTTPError as error:
        return {'ok': False, 'status': error.code}
    except (OSError, ValueError) as error:
        return {'ok': False, 'error': str(error)}


def service_status(name):
    if sys.platform != 'win32':
        raise RuntimeError('Windows is required for service operations')
    s = psutil.win_service_get(name).as_dict()
    return {k: s.get(k) for k in ('name', 'display_name', 'status', 'start_type')}


def recover_service(name, allowed, apply=False):
    if name.casefold() not in {s.casefold() for s in allowed}:
        raise ValueError('Service is not on the explicit allowlist')
    status = service_status(name)['status']
    if status != 'stopped':
        return {'service': name, 'status': status, 'action': 'none'}
    if not apply:
        return {'service': name, 'status': status, 'action': 'would_start'}
    sc = Path(__import__('os').environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'sc.exe'
    result = subprocess.run([str(sc), 'start', name], capture_output=True, text=True, timeout=30, check=False)
    return {'service': name, 'action': 'start_requested', 'ok': result.returncode == 0,
            'returncode': result.returncode, 'output': result.stdout.strip(), 'error': result.stderr.strip()}


def backup(source, destination):
    source = Path(source).resolve(strict=True)
    dest = Path(destination).resolve()
    if not source.is_dir():
        raise ValueError('Source must be a directory')
    if dest == source or source in dest.parents:
        raise ValueError('Destination must be outside source')
    dest.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target = dest / f'backup-{stamp}.zip'
    created = False
    try:
        with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            created = True
            for root, dirs, files in __import__('os').walk(source, followlinks=False):
                def safe(path):
                    # Reject symlinks, Windows junctions and paths resolving outside source.
                    if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
                        return False
                    if getattr(path.lstat(), 'st_file_attributes', 0) & 0x400:
                        return False
                    return source in path.resolve().parents
                dirs[:] = [d for d in dirs if safe(Path(root) / d)]
                for name in files:
                    p = Path(root) / name
                    if safe(p) and p.is_file():
                        archive.write(p, p.relative_to(source))
        return {'archive': str(target), 'bytes': target.stat().st_size}
    except BaseException:
        if created:
            target.unlink(missing_ok=True)
        raise


def ask_ollama(model, prompt, timeout=120):
    # Fixed local endpoint: this is a chat helper, not a command executor.
    data = json.dumps({'model': model, 'prompt': prompt, 'stream': False}).encode()
    req = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=data,
                                 headers={'Content-Type': 'application/json'})
    # Avoid proxy environment variables for local prompts.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as response:
        result = json.load(response)
    return {'model': model, 'response': result['response']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('status')
    health = sub.add_parser('health'); health.add_argument('url')
    svc = sub.add_parser('service'); svc.add_argument('name')
    rec = sub.add_parser('recover'); rec.add_argument('name'); rec.add_argument('--allow', action='append', required=True); rec.add_argument('--apply', action='store_true')
    b = sub.add_parser('backup'); b.add_argument('source'); b.add_argument('destination')
    ai = sub.add_parser('ask'); ai.add_argument('--model', required=True); ai.add_argument('prompt')
    a = parser.parse_args(argv)
    try:
        if a.command == 'status': result = system_status()
        elif a.command == 'health': result = http_health(a.url)
        elif a.command == 'service': result = service_status(a.name)
        elif a.command == 'recover': result = recover_service(a.name, a.allow, a.apply)
        elif a.command == 'backup': result = backup(a.source, a.destination)
        else: result = ask_ollama(a.model, a.prompt)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get('ok', True) else 1
    except (OSError, ValueError, RuntimeError, KeyError, psutil.Error, subprocess.TimeoutExpired) as error:
        print(json.dumps({'ok': False, 'error': str(error)}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
