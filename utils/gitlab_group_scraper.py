#!/usr/bin/env python3
import requests
import argparse
import getpass
import sys
from urllib.parse import quote

try:
    sys.path.insert(0, '..')
    from auth import AuthManager
    HAS_AUTH_MODULE = True
except ImportError:
    HAS_AUTH_MODULE = False


def get_group_projects(base_url, group_path, auth=None, token=None, user=None, password=None):
    encoded_group = quote(group_path, safe='')
    api_url = f'{base_url}/api/v4/groups/{encoded_group}/projects'

    if auth and HAS_AUTH_MODULE:
        headers = auth.get_headers(base_url)
        http_auth = None
    elif token:
        headers = {'Private-Token': token}
        http_auth = None
    elif user and password:
        headers = {}
        http_auth = (user, password)
    else:
        headers = {}
        http_auth = None

    all_projects = []
    page = 1

    while True:
        params = {
            'page': page,
            'per_page': 100,
            'include_subgroups': True
        }

        try:
            response = requests.get(
                api_url,
                headers=headers,
                auth=http_auth,
                params=params,
                verify=False
            )

            if response.status_code != 200:
                print(f'Error: {response.status_code} - {response.text}')
                break

            projects = response.json()
            if not projects:
                break

            all_projects.extend(projects)
            print(f'Page {page}: {len(projects)} projects fetched')
            page += 1

        except Exception as e:
            print(f'Request failed: {e}')
            break

    return all_projects


def main():
    parser = argparse.ArgumentParser(description='Fetch all projects from a GitLab group')
    parser.add_argument('base_url', help='GitLab base URL (e.g., https://gitlab.com)')
    parser.add_argument('-g', '--group', required=True, help='GitLab group path')
    parser.add_argument('-t', '--token', help='GitLab access token')
    parser.add_argument('-u', '--user', help='Username')
    parser.add_argument('-p', '--password', help='Password')
    parser.add_argument('-o', '--output', help='Output file for URLs')

    args = parser.parse_args()

    if not args.token and not args.user:
        parser.error('Either --token or --user must be provided')

    password = args.password
    if args.user and not password:
        password = getpass.getpass(f'Password for {args.user}: ')

    if HAS_AUTH_MODULE:
        auth = AuthManager(token=args.token, login=args.user, password=password)
        projects = get_group_projects(args.base_url, args.group, auth=auth)
    else:
        projects = get_group_projects(
            args.base_url, args.group,
            token=args.token, user=args.user, password=password
        )

    urls = [p.get('web_url') if isinstance(p, dict) else p for p in projects]

    print(f'\nTotal: {len(urls)} projects')

    if args.output:
        with open(args.output, 'w') as f:
            f.write('\n'.join(urls))
        print(f'URLs saved to {args.output}')
    else:
        for url in urls:
            print(url)


if __name__ == '__main__':
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    main()