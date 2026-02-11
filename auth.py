import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class AuthManager:
    def __init__(self, token=None, login=None, password=None):
        self.pat_token = token
        self.login = login
        self.password = password
        self._oauth_cache = {}

    @property
    def is_authenticated(self):
        return self.pat_token is not None or self.login is not None

    @property
    def mode(self):
        return 'authenticated' if self.is_authenticated else 'public'

    def get_headers(self, base_url):
        if self.pat_token:
            return {'Private-Token': self.pat_token}
        if self.login:
            oauth_token = self._get_oauth_token(base_url)
            if oauth_token:
                return {'Authorization': f'Bearer {oauth_token}'}
        return {}

    def get_clone_token(self, base_url):
        if self.pat_token:
            return self.pat_token
        if self.login:
            return self._get_oauth_token(base_url)
        return None

    def _get_oauth_token(self, base_url):
        if base_url in self._oauth_cache:
            return self._oauth_cache[base_url]

        token = self._fetch_oauth_token(base_url)
        if token:
            self._oauth_cache[base_url] = token
        return token

    def _fetch_oauth_token(self, base_url):
        data = {
            'grant_type': 'password',
            'username': self.login,
            'password': self.password
        }

        try:
            response = requests.post(
                f'{base_url}/oauth/token',
                verify=False,
                headers={
                    'Accept': 'application/json',
                    'Content-Type': 'application/json',
                    'Referer': base_url
                },
                json=data,
                timeout=10
            )

            if response.status_code == 404:
                print(f'OAuth endpoint not found on {base_url}')
                return None

            token = response.json().get('access_token')
            if not token:
                print('Authentication failed: no token returned')
            return token

        except Exception as e:
            print(f'Authentication error: {e}')
            return None
