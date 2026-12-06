"""Spike for CE-279: does a child spawned from a tool call outlive the call? usage: launch.py <hb-file> <flavour>"""
import subprocess, sys, os
hb, flavour = sys.argv[1], sys.argv[2]
child = ("import time,subprocess,sys\n"
         "for i in range(90):\n"
         "    open(%r,'a').write(str(i)+chr(10))\n"
         "    if i==2: subprocess.run(['cmd','/c','echo','x'],capture_output=True)\n"
         "    time.sleep(1)\n") % hb
kw = dict(stdin=subprocess.DEVNULL, stdout=open(hb+".out","w"), stderr=subprocess.STDOUT, close_fds=True)
base = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
if flavour == "breakaway":
    flags = base | 0x01000000
elif flavour == "plain":
    flags = base
p = subprocess.Popen([sys.executable, "-c", child], creationflags=flags, **kw)
print("pid", p.pid)
