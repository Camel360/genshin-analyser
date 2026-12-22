"""Foreground Windows launch helper; opens the browser after readiness."""
import json
import socket
import threading
import time
import http.client
import webbrowser
from pathlib import Path
import os

URL = 'http://127.0.0.1:8000'


def is_our_server() -> bool:
    connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=1)
    try:
        connection.request("GET", "/api/health")
        response = connection.getresponse()
        if response.status != 200:
            return False
        body = response.read(4097)
        if len(body) > 4096:
            return False
        data = json.loads(body)
        return isinstance(data, dict) and data.get("application") == "Genshin Team Lab"
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def open_when_ready():
    for _ in range(60):
        if is_our_server():
            webbrowser.open(URL)
            return
        time.sleep(0.25)
    print('Open ' + URL + ' when the server is ready.')


def main():
    os.chdir(Path(__file__).resolve().parent)
    if is_our_server():
        print('Opening the already running Genshin Team Lab.')
        webbrowser.open(URL)
        return
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', 8000)) == 0:
            raise SystemExit('Port 8000 is used by another application. Close it or free that port, then retry.')
    import uvicorn
    print('Genshin Team Lab: ' + URL + '\nKeep this window open. Press Ctrl+C to stop.')
    threading.Thread(target=open_when_ready, daemon=True).start()
    uvicorn.run('backend.main:app', host='127.0.0.1', port=8000, access_log=False)


if __name__ == '__main__':
    main()
