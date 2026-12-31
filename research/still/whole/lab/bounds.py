"""Do the C functions stay inside their arrays?  Reads photos with a library built with -fsanitize=address,undefined.  Slow: 5 to 10 times as long.

    LD_PRELOAD="$(cc -print-file-name=libasan.so) $(cc -print-file-name=libubsan.so)" ASAN_OPTIONS=detect_leaks=0:abort_on_error=0:halt_on_error=0:detect_stack_use_after_return=0 python3 bounds.py photo [photo ...]

WORDS="-mno-avx512f" adds more words for the compiler, here to try what a processor without the instructions of 512 bits would run.  Why detect_stack_use_after_return=0
is there: ../tests/bounds.txt."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.pop('KEEP', None)
words = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-g', *os.environ.get('WORDS', '').split()]
path = os.path.join(HERE, '..', 'read.py')
text = open(path).read()
assert text.count('names = swift.put_in(') == 1
text = text.replace('names = swift.put_in(', f'swift.MORE = {words!r}\nnames = swift.put_in(')
g = dict(__name__='whole', __file__=os.path.abspath(path))
sys.argv = [path, *sys.argv[1:]]
exec(compile(text, path, 'exec'), g)
g['main'](sys.argv[1:])
