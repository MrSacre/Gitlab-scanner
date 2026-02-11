import os
import stat
import shutil


def extract_base_url(url):
    parts = url.split('/')
    return f"{parts[0]}//{parts[2]}"


def normalize_url(url):
    return url.rstrip('/')


def get_urls_from_arg(url_arg):
    if os.path.isfile(url_arg):
        with open(url_arg, 'r') as f:
            return [normalize_url(line.strip()) for line in f if line.strip()]
    return [normalize_url(url_arg)]


def remove_readonly(func, path, exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clean_directory(path):
    if os.path.exists(path):
        shutil.rmtree(path, onerror=remove_readonly)
