"""python3 clock.py NAME command ...: runs a command and says how long the processor and the clock ran, the most memory, what else ran.  MEASURED."""
import os, subprocess, sys, time
name, *what = sys.argv[1:]
load, t = os.getloadavg()[0], time.time()
p = subprocess.Popen(what, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(3)
mine = str(p.pid)
busy = [l.split()[2:5] for l in subprocess.run(['ps', '-eo', 'pid,pcpu,args', '--no-headers'], capture_output=True, text=True).stdout.splitlines() if float(l.split()[1]) > 40 and l.split()[0] != mine]
said = p.stdout.read()
_, status, u = os.wait4(p.pid, 0)
last = said.strip().splitlines()[-1][:90] if said.strip() else ''
print(f'{name:28s} exit {os.waitstatus_to_exitcode(status)}  clock {time.time() - t:6.1f} s  processor {u.ru_utime + u.ru_stime:6.1f} s  {u.ru_maxrss // 1024} MB  load {load:.1f}, {len(busy)} others: '
      f'{", ".join("/".join(b[1].split("/")[-3:]) if len(b) > 1 else b[0] for b in busy)[:100]} | {last}', flush=True)
