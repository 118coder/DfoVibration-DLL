"""把模拟服务端以「脱离当前进程树」的方式启动，避免 DSH 一次工具调用结束时把它一起收掉。

用法： python tools\\start_server_detached.py [--restart]
验证： 之后 netstat -ano | findstr :7001 应能看到 LISTENING
"""
import os
import subprocess
import sys

ROOT = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404"
SERVER_DIR = os.path.join(ROOT, "02-模拟服务端")
CLIENT_DIR = os.path.join(ROOT, "01-客户端")
PYTHON = r"<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000

args = [
    PYTHON, "server.py",
    "--client", "5382",
    "--entrance-port", "7001",
    "--game-port", "7002",
    "--game-ip", "127.0.0.1",
    "--role", "test01",
    "--key-file", r"_probe\real_keytable.bin",
    "--client-dir", CLIENT_DIR,
]

env = dict(os.environ)
env["WORN13"] = "1"
env["WORN_IMMEDIATE"] = "1"
env.pop("PYTHONPATH", None)          # 依赖已装进 site-packages，别带私货

log_path = os.path.join(SERVER_DIR, "logs", "console_detached.log")
os.makedirs(os.path.dirname(log_path), exist_ok=True)
out = open(log_path, "ab", buffering=0)

flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB
try:
    proc = subprocess.Popen(args, cwd=SERVER_DIR, env=env,
                            stdout=out, stderr=out, stdin=subprocess.DEVNULL,
                            creationflags=flags, close_fds=True)
    print("started pid=%d (breakaway)" % proc.pid)
except OSError as exc:
    print("breakaway failed (%r), retry without CREATE_BREAKAWAY_FROM_JOB" % (exc,))
    flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    proc = subprocess.Popen(args, cwd=SERVER_DIR, env=env,
                            stdout=out, stderr=out, stdin=subprocess.DEVNULL,
                            creationflags=flags, close_fds=True)
    print("started pid=%d (no breakaway)" % proc.pid)

print("log:", log_path)
sys.exit(0)
