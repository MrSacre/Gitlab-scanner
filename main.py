#!/usr/bin/env python3
import argparse
import sys
import os
import getpass
import platform
import io
import zipfile
import tarfile
import requests

from auth import AuthManager
from scanner import GitLabScanner
from leak_detector import LeakDetector
from database import ScanDatabase


def get_gitleaks_binary():
    return 'gitleaks.exe' if platform.system() == 'Windows' else 'gitleaks'


def ensure_gitleaks():
    binary = get_gitleaks_binary()
    if os.path.exists(binary):
        return

    system = platform.system().lower()
    machine = platform.machine().lower()

    os_map = {'windows': 'windows', 'linux': 'linux', 'darwin': 'darwin'}
    arch_map = {
        'x86_64': 'x64', 'amd64': 'x64',
        'arm64': 'arm64', 'aarch64': 'arm64',
        'i386': 'x32', 'i686': 'x32'
    }

    os_name = os_map.get(system)
    arch_name = arch_map.get(machine)

    if not os_name or not arch_name:
        sys.exit(f'Unsupported platform: {system} {machine}')

    print('Downloading gitleaks...')

    try:
        release = requests.get('https://api.github.com/repos/gitleaks/gitleaks/releases/latest').json()
        extension = '.zip' if os_name == 'windows' else '.tar.gz'
        suffix = f'{os_name}_{arch_name}{extension}'

        asset = next(a for a in release['assets'] if suffix in a['name'])
        archive = io.BytesIO(requests.get(asset['browser_download_url']).content)

        if extension == '.zip':
            with zipfile.ZipFile(archive) as z:
                z.extract(binary, path='.')
        else:
            with tarfile.open(fileobj=archive, mode='r:gz') as t:
                t.extract(binary, path='.')
                os.chmod(binary, 0o755)

        print('Gitleaks ready')

    except Exception as e:
        sys.exit(f'Failed to download gitleaks: {e}')


def create_auth_manager(args):
    password = None
    if getattr(args, 'user', None):
        password = getattr(args, 'password', None) or getpass.getpass(f'Password for {args.user}: ')

    return AuthManager(
        token=getattr(args, 'token', None),
        login=getattr(args, 'user', None),
        password=password
    )


def require_auth(auth):
    if not auth.is_authenticated:
        sys.exit('Authentication required: use --token or --user')


def run_scan(args, auth):
    scanner = GitLabScanner(auth)

    if args.mode == 'public':
        scanner.scan_urls(args.url, silent=False)
    else:
        require_auth(auth)
        scanner.scan_urls(args.url, silent=False)


def run_leak_detection(args, auth):
    scanner = GitLabScanner(auth)
    detector = LeakDetector(auth)
    db = ScanDatabase()
    rescan = getattr(args, 'rescan', 'false') == 'true'

    if args.mode == 'public':
        repos = scanner.scan_urls(args.url)
    elif args.mode == 'internal':
        require_auth(auth)
        repos = scanner.scan_urls(args.url)
    else:
        require_auth(auth)
        repos = scanner.scan_repo_list(args.list)

    total = len(repos)
    for i, repo in enumerate(repos, 1):
        repo_url = repo.get('web_url')
        last_commit = detector.get_last_commit(repo)

        if db.should_scan(repo_url, last_commit, rescan):
            result = detector.check_repo(repo, last_commit)
            if result:
                db.update(repo_url, result)
            print(f'[{i}/{total}] Scanned: {repo_url}')
        else:
            print(f'[{i}/{total}] Skipped: {repo_url}')


def main():
    ensure_gitleaks()

    parser = argparse.ArgumentParser(description='GitLab Repository Scanner')
    subparsers = parser.add_subparsers(dest='command', required=True)

    scan_parser = subparsers.add_parser('scan', help='List repositories')
    scan_sub = scan_parser.add_subparsers(dest='mode', required=True)

    scan_public = scan_sub.add_parser('public')
    scan_public.add_argument('-U', '--url', required=True)

    scan_internal = scan_sub.add_parser('internal')
    scan_internal.add_argument('-U', '--url', required=True)
    scan_internal.add_argument('-t', '--token')
    scan_internal.add_argument('-u', '--user')
    scan_internal.add_argument('-p', '--password')

    leaks_parser = subparsers.add_parser('leaks', help='Detect leaks in repositories')
    leaks_sub = leaks_parser.add_subparsers(dest='mode', required=True)

    leaks_public = leaks_sub.add_parser('public')
    leaks_public.add_argument('-U', '--url', required=True)
    leaks_public.add_argument('--rescan', choices=['true', 'false'], default='false')

    leaks_internal = leaks_sub.add_parser('internal')
    leaks_internal.add_argument('-U', '--url', required=True)
    leaks_internal.add_argument('-t', '--token')
    leaks_internal.add_argument('-u', '--user')
    leaks_internal.add_argument('-p', '--password')
    leaks_internal.add_argument('--rescan', choices=['true', 'false'], default='false')

    leaks_list = leaks_sub.add_parser('list')
    leaks_list.add_argument('-l', '--list', required=True)
    leaks_list.add_argument('-t', '--token')
    leaks_list.add_argument('-u', '--user')
    leaks_list.add_argument('-p', '--password')
    leaks_list.add_argument('--rescan', choices=['true', 'false'], default='false')

    args = parser.parse_args()
    auth = create_auth_manager(args)

    if args.command == 'scan':
        run_scan(args, auth)
    elif args.command == 'leaks':
        run_leak_detection(args, auth)


if __name__ == '__main__':
    main()
