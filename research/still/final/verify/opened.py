"""What the reader opened, connected to and started in one check, from the list that strace made.      python3 opened.py NAME.trace"""
import re, sys
seen, conn, ex = set(), [], []
for l in open(sys.argv[1]):
    if 'connect(' in l: conn.append(l.strip()[:160])
    m=re.search(r'execve\("([^"]+)"',l)
    if m and '= 0' in l: ex.append(m[1])
    m=re.search(r'open(?:at)?\((?:AT_FDCWD, )?"([^"]+)", ([A-Z_|]+)',l)
    if m and not re.search(r'= -1',l): seen.add((m[1],m[2]))
own=[s for s in sorted(seen) if not re.match(r'(/usr/|/lib|/etc/|/proc|/sys|/dev)',s[0])]
print(len(seen),'files opened; not in the system folders:'); print('\n'.join(' '.join(s) for s in own)); print('connections:',conn); print('programs:',sorted(set(ex)))
print('system ones that are not code or libraries:', sorted({s[0] for s in seen if re.match(r'(/etc/|/proc|/sys|/dev)',s[0])}))
