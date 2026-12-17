

import os
import socket
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import uvicorn

HOST = "127.0.0.1"
PORT = 8790


def already_running():
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex((HOST, PORT)) == 0


if __name__ == "__main__":
    if already_running():
        print(f"The assistant is already running at http://{HOST}:{PORT}")
        print("Stop that window, then run this file again.")
        sys.exit(1)
    print(f"Open http://{HOST}:{PORT}")
    uvicorn.run("backend.main:app", host=HOST, port=PORT)
