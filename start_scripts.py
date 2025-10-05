#!/usr/bin/env python3
import subprocess as sp
import time

for i in range(3):
    sp.Popen([
    
        "konsole",
        "-e",
        "bash", "-c",
        "source .venv/bin/activate && python crawler.py; exec bash"
    ])

time.sleep(60)

sp.Popen([
        "konsole",
        "-e",
        "bash", "-c",
        "source .venv/bin/activate && python indexer.py; exec bash"
    ])
