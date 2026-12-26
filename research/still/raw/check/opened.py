#!/usr/bin/env python3
"""What did a reader open?   python3 opened.py STRACE.txt [...]     (strace -f -e trace=%file,%network, hung on to the reader the moment it began)
Files of the system, of Python and of the compiler are only counted.  Lines that failed (the file is not there) are counted too, for asking is looking."""
import re, sys
for path in sys.argv[1:]:
    seen, net, system = {}, set(), 0
    for line in open(path, errors='replace'):
        if re.search(r'\b(socket|connect|sendto|bind)\(', line):
            net.add(re.sub(r'^\S+\s+\S+\s+', '', line.strip())[:110])
        cwd = re.search(r'AT_FDCWD<([^>]*)>', line)
        for name in re.findall(r'"((?:[^"\\]|\\.)*)"', line.split(' = ')[0])[:1]:
            if not re.search(r'\b(open|openat|stat|newfstatat|access|readlink|unlink|rename|execve|mkdir)\b', line):
                continue
            full = name if name.startswith('/') else (cwd.group(1) + '/' + name if cwd else name)
            import os
            full = os.path.normpath(full)
            if re.match(r'/(usr|lib|lib64|etc|proc|sys|bin|sbin|dev|opt|root/.local)(/|$)', full):
                system += 1
                continue
            how = 'written' if re.search(r'O_WRONLY|O_RDWR|O_CREAT', line) else 'opened' if 'open' in line and '= -1' not in line else 'asked about'
            seen.setdefault(full, set()).add(how)
    print(f'{path.split("/")[-1]}: {system} calls on files of the system, Python and the compiler; network: {sorted(net) or "none"}')
    for f in sorted(seen):
        if 'opened' in seen[f] or 'written' in seen[f]:
            print('   ', ' and '.join(sorted(seen[f] - {'asked about'})), f.replace('/tmp/claude-0/s/527848912626/scratchpad/raw/checker/', '(scratch)/'))
