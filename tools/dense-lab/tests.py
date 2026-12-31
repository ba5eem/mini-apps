"""Turns reader/MiniReaderTests/DenseTests.swift into a program that runs on Linux, where there is no Swift Testing."""
import re, sys
s = open(sys.argv[1]).read()
s = s.replace('import Testing\n', '').replace('@testable import MiniReader\n', '')
s = re.sub(r'#expect\(Bool\(false\), "[^"]*"\)', 'expect(false)', s).replace('#expect(', 'expect(')
s = re.sub(r'try #require\((.*)\)\n', r'\1!\n', s)
names = re.findall(r'@Test func (\w+)\(\)( throws)?', s); s = s.replace('@Test func', 'func')
calls = '\n'.join(f"    print(\"{n}\"); " + (f"do {{ try t.{n}() }} catch {{ failed += 1; print(\"FAILED: threw\", String(describing: error).prefix(160)) }}" if t else f"t.{n}()") for n, t in names)
s += f'''
nonisolated(unsafe) var failed = 0, passed = 0
func expect(_ ok: Bool, line: Int = #line) {{ if ok {{ passed += 1 }} else {{ failed += 1; print("FAILED line", line) }} }}
func expect<E: Error & Equatable>(throws want: E, line: Int = #line, _ body: () throws -> Any) {{ do {{ _ = try body(); expect(false, line: line) }} catch {{ expect(error as? E == want, line: line) }} }}
@main struct Run {{ static func main() throws {{
    let t = DenseTests()
{calls}
    print("passed", passed, "failed", failed)
}} }}
'''
open(sys.argv[2], 'w').write(s)
