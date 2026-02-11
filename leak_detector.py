import os
import json
import subprocess
import time
import requests
import urllib3

from utils import extract_base_url, clean_directory

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

CLONE_DIR = 'repo_clone_temp'
AGGREGATED_FILE = 'aggregated_leaks.json'


class LeakDetector:
    def __init__(self, auth_manager):
        self.auth = auth_manager

    def get_last_commit(self, repo):
        base_url = extract_base_url(repo.get('web_url'))
        repo_id = repo.get('id')
        headers = self.auth.get_headers(base_url)

        try:
            response = requests.get(
                f'{base_url}/api/v4/projects/{repo_id}/repository/commits',
                headers=headers,
                verify=False
            )

            if response.status_code == 200 and response.json():
                return response.json()[0].get('id')

        except Exception as e:
            print(f'Error fetching commits: {e}')

        return None

    def check_repo(self, repo, last_commit):
        result = {
            'web_url': repo.get('web_url'),
            'id': repo.get('id'),
            'last_commit': last_commit,
            'visibility': repo.get('visibility', 'public'),
            'leak': None
        }

        clone_url = self._build_clone_url(repo)
        destination = os.path.abspath(CLONE_DIR)

        print(f'Cloning {repo.get("web_url")}...')

        if not self._clone_repo(clone_url, destination):
            return None

        print('Running Gitleaks analysis...')
        leak_result = self._run_gitleaks(repo, destination)

        clean_directory(destination)

        if leak_result is None:
            return None

        result['leak'] = leak_result
        return result

    def _build_clone_url(self, repo):
        url = repo.get('http_url_to_repo')
        base_url = extract_base_url(repo.get('web_url'))
        token = self.auth.get_clone_token(base_url)

        if token:
            url = url.replace('://', f'://oauth2:{token}@')

        return url

    def _clone_repo(self, url, destination):
        clean_directory(destination)

        try:
            subprocess.run(
                ['git', '-c', 'credential.helper=', 'clone', '--depth', '1', url, destination],
                check=True,
                capture_output=True
            )
            time.sleep(0.5)
            return True

        except subprocess.CalledProcessError:
            if os.path.isdir(os.path.join(destination, '.git')):
                return True
            print('Clone failed')
            return False

    def _run_gitleaks(self, repo, source_dir):
        timestamp = int(time.time())
        output_file = f"{repo.get('path')}_{timestamp}_output.json"

        try:
            subprocess.run(
                ['gitleaks', 'detect', '-s', source_dir, '-c', 'customrule.toml', '-v', '-r', output_file],
                check=True,
                capture_output=True
            )
            self._cleanup_file(output_file)
            return False

        except subprocess.CalledProcessError as e:
            if e.returncode == 1:
                print('Leaks detected')
                self._process_leak_results(repo.get('web_url'), output_file)
                self._cleanup_file(output_file)
                return True
            else:
                print('Gitleaks error')
                self._cleanup_file(output_file)
                return None

    def _process_leak_results(self, repo_url, output_file):
        if not os.path.exists(output_file):
            return

        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                leaks = json.load(f)

            valid_leaks = [
                leak for leak in leaks
                if leak.get('Secret') and leak.get('Match')
            ]

            if valid_leaks:
                self._update_aggregated_results(repo_url, valid_leaks)

        except json.JSONDecodeError as e:
            print(f'Error parsing leak results: {e}')

    def _update_aggregated_results(self, repo_url, leak_data):
        aggregated = []

        if os.path.exists(AGGREGATED_FILE):
            try:
                with open(AGGREGATED_FILE, 'r', encoding='utf-8') as f:
                    aggregated = json.load(f)
            except json.JSONDecodeError:
                aggregated = []

        aggregated = [entry for entry in aggregated if entry['repo'] != repo_url]
        aggregated.append({'repo': repo_url, 'leaks': leak_data})

        with open(AGGREGATED_FILE, 'w', encoding='utf-8') as f:
            json.dump(aggregated, f, indent=2, ensure_ascii=False)

    def _cleanup_file(self, filepath):
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass
