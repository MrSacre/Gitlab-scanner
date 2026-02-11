import json
import os


class ScanDatabase:
    def __init__(self, db_file='scanner_state.json'):
        self.db_file = db_file
        self.index = {}
        self._load()

    def _load(self):
        if not os.path.exists(self.db_file):
            return
        try:
            with open(self.db_file, 'r') as f:
                data = json.load(f)
                self.index = {item['web_url']: item for item in data}
        except (json.JSONDecodeError, KeyError):
            self.index = {}

    def _save(self):
        with open(self.db_file, 'w') as f:
            json.dump(list(self.index.values()), f, indent=2)

    def get(self, repo_url):
        return self.index.get(repo_url)

    def update(self, repo_url, state):
        self.index[repo_url] = state
        self._save()

    def should_scan(self, repo_url, last_commit, rescan=False):
        existing = self.get(repo_url)

        if existing is None:
            return True

        if rescan and existing.get('leak') is not False:
            return True

        if existing.get('last_commit') != last_commit:
            return True

        return False
