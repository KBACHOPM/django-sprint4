"""Start the local demo without modifying the system Python."""
from pathlib import Path
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
HOST = '127.0.0.1'


def environment():
    folder = ROOT / '.venv'
    python = folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not python.is_file():
        print('Preparing Python environment...', flush=True)
        subprocess.run([sys.executable, '-m', 'venv', str(folder)], check=True)
    check = 'import django, django_bootstrap5, PIL.Image, PIL._webp; assert django.get_version() == "5.1.1"'
    if subprocess.run([str(python), '-c', check], stderr=subprocess.DEVNULL).returncode:
        install = [str(python), '-m', 'pip', 'install', '--disable-pip-version-check',
                   '--no-index', '--find-links', 'wheels', '-r', 'runtime.txt']
        if sys.platform != 'win32' or sys.version_info[:2] != (3, 12) or subprocess.run(install).returncode:
            print('Using online packages for this Python version.', flush=True)
            install.remove('--no-index')
            subprocess.run(install, check=True)
        subprocess.run([str(python), '-c', check], check=True)
    return str(python)


def get_port():
    for port in range(8080, 8100):
        with socket.socket() as sock:
            try:
                sock.bind((HOST, port))
                return port
            except OSError:
                continue
    raise RuntimeError('No free local port in the range 8080-8099.')


def open_page(url):
    browser = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(90):
        try:
            with browser.open(url, timeout=1) as page:
                if page.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            time.sleep(0.35)


def main():
    os.chdir(ROOT)
    if not (ROOT / 'blogicum/manage.py').is_file():
        sys.exit('Please extract the whole ZIP before starting.')
    fresh = not (ROOT / 'blogicum/db.sqlite3').exists()
    os.environ['BLOGICUM_LOCAL'] = '1'
    python = environment()
    subprocess.run([python, 'blogicum/manage.py', 'migrate', '--noinput'], check=True)
    if fresh:
        subprocess.run([python, 'blogicum/manage.py', 'loaddata', 'db.json'], check=True)
    address = f'{HOST}:{get_port()}'
    url = f'http://{address}/'
    print(f'Opening {url}  |  Press Ctrl+C to stop.', flush=True)
    threading.Thread(target=open_page, args=(url,), daemon=True).start()
    subprocess.run([python, 'blogicum/manage.py', 'runserver', address, '--noreload', '--insecure'], check=True)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
