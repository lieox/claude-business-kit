#!/usr/bin/env python3
# Mac runner for the launchd service (see docs/duet-remote-control.md).
# Keeps `claude remote-control` serving one folder so the Claude app and Claude Duet
# can start sessions on this computer. Answers the one-time "Enable Remote Control? (y/n)"
# prompt and keeps stdin open.
# Usage: remote-control-server.py <folder> "<session name>" [permission-mode]
import os
import shutil
import subprocess
import sys

folder = os.path.expanduser(sys.argv[1])
name = sys.argv[2] if len(sys.argv) > 2 else "Mac · claude"
mode = sys.argv[3] if len(sys.argv) > 3 else "default"
claude = shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")

os.chdir(folder)
proc = subprocess.Popen(
    [claude, "remote-control", "--name", name, "--permission-mode", mode, "--capacity", "3"],
    stdin=subprocess.PIPE,
)
try:
    proc.stdin.write(b"y\n")
    proc.stdin.flush()
except OSError:
    pass
sys.exit(proc.wait())
