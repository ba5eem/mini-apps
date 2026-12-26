"""The still code of ../final/cellcode.py with one size more, x100 (x100.py).  Everything else is that file, word for word.

    python3 cellcode.py x100 out.png [file]     draw one code (random bytes if no file is given)
    python3 cellcode.py list                    the sizes there are
"""
import importlib.util, os
_spec = importlib.util.spec_from_file_location('x100', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x100.py'))
x100 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(x100)
_at = os.path.join(x100.HERE, '..', 'final', 'cellcode.py')
_text, _end = open(_at).read(), "if __name__ == '__main__':"
assert _text.count(_end) == 1
_name, __name__, __file__ = __name__, 'cellcode', _at                       # it looks for its neighbours beside itself
exec(compile(_text[:_text.index(_end)], _at, 'exec'), globals())
x100.add(globals())
if _name == '__main__':
    __name__ = _name
    exec(compile(_text[_text.index(_end):], _at, 'exec'), globals())
