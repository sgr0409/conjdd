"""picireny interestingness test: forwards the candidate file's path to the
study driver's oracle server over a Unix socket ($CONJDD_ORACLE_SOCKET) and
exits 0 iff the driver answers that the candidate is interesting. Kept
dependency-free so it starts quickly under any Python 3.
"""

import os
import socket
import sys

s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect(os.environ["CONJDD_ORACLE_SOCKET"])
s.sendall(os.path.abspath(sys.argv[1]).encode() + b"\n")
answer = s.recv(1)
sys.exit(0 if answer == b"1" else 1)
