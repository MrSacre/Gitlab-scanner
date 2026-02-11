import requests
import urllib3
from urllib.parse import urlparse, quote

from utils import extract_base_url, get_urls_from_arg

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class GitLabScanner:
    def __init__(self, auth_manager):
        self.auth = auth_manager

    def scan_urls(self, url_arg, silent=True):
        urls = get_urls_from_arg(url_arg)
        all_repos = []

        for url in urls:
            print(f'Scanning: {url}')
            repos = self._fetch_all_projects(url)
            all_repos.extend(repos)

        self._sort_by_visibility(all_repos)

        if not silent:
            for repo in all_repos:
                visibility = repo.get('visibility', 'unknown').upper()
                print(f'[{visibility}] {repo.get("web_url")}')

        return all_repos

    def scan_repo_list(self, list_file, silent=True):
        urls = get_urls_from_arg(list_file)
        all_repos = []

        for repo_url in urls:
            print(f'Fetching: {repo_url}')
            repo = self._fetch_single_project(repo_url)
            if repo:
                all_repos.append(repo)

        self._sort_by_visibility(all_repos)

        if not silent:
            for repo in all_repos:
                visibility = repo.get('visibility', 'unknown').upper()
                print(f'[{visibility}] {repo.get("web_url")}')

        return all_repos

    def _fetch_all_projects(self, base_url):
        headers = self.auth.get_headers(base_url)
        repos = []
        page = 1

        while True:
            try:
                response = requests.get(
                    f'{base_url}/api/v4/projects',
                    headers=headers,
                    verify=False,
                    params={'page': page, 'per_page': 100}
                )

                if response.status_code != 200:
                    print(f'Request failed on {base_url} (status {response.status_code})')
                    break

                data = response.json()
                if not data:
                    break

                repos.extend(data)
                page += 1

            except Exception as e:
                print(f'Error fetching projects: {e}')
                break

        return repos

    def _fetch_single_project(self, repo_url):
        parsed = urlparse(repo_url)
        base_url = f'{parsed.scheme}://{parsed.netloc}'
        path = parsed.path.lstrip('/')
        encoded_path = quote(path, safe='')

        headers = self.auth.get_headers(base_url)

        try:
            response = requests.get(
                f'{base_url}/api/v4/projects/{encoded_path}',
                headers=headers,
                verify=False
            )

            if response.status_code != 200:
                print(f'Failed to fetch {repo_url} (status {response.status_code})')
                return None

            return response.json()

        except Exception as e:
            print(f'Error fetching project: {e}')
            return None

    def _sort_by_visibility(self, repos):
        order = {'public': 0, 'internal': 1, 'private': 2}
        repos.sort(key=lambda r: order.get(r.get('visibility', 'unknown'), 3))
