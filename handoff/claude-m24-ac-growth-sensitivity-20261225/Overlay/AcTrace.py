"""Diagnostic only (default OFF, SPE_AC_TRACE=<file>): record which keys of the effective route options (SPE_RISK_OPTIONS) are read at run time.
Does not change any value that is returned to the caller."""
import atexit, json
from collections import Counter

_log = Counter()
_orig_loads = json.loads

class _D(dict):
    def __init__(self, data, path):
        super().__init__(data); self._p = path
    def _w(self, key, value):
        p = f"{self._p}/{key}"
        if isinstance(value, dict): return _D(value, p)
        if isinstance(value, list): return _L(value, p)
        return value
    def __getitem__(self, key):
        v = super().__getitem__(key); _log[f"{self._p}/{key}"] += 1; return self._w(key, v)
    def get(self, key, default=None):
        _log[f"{self._p}/{key}"] += 1
        return self._w(key, super().get(key)) if key in self else default
    def __contains__(self, key):
        _log[f"{self._p}/{key}?"] += 1; return super().__contains__(key)
    def items(self):
        _log[f"{self._p}/*items"] += 1; return [(k, self._w(k, v)) for k, v in super().items()]
    def values(self):
        _log[f"{self._p}/*values"] += 1; return [self._w(k, v) for k, v in super().items()]
    def __iter__(self):
        _log[f"{self._p}/*iter"] += 1; return super().__iter__()
    def keys(self):
        _log[f"{self._p}/*keys"] += 1; return super().keys()
    def __deepcopy__(self, memo):
        _log[f"{self._p}/*deepcopy"] += 1
        import copy; return _D({k: copy.deepcopy(dict.__getitem__(self, k), memo) for k in dict.keys(self)}, self._p)
    def __copy__(self):
        _log[f"{self._p}/*copy"] += 1; return _D(dict(dict.items(self)), self._p)
    def __reduce__(self):
        return (dict, (dict(dict.items(self)),))

class _L(list):
    def __init__(self, data, path):
        super().__init__(data); self._p = path
    def __getitem__(self, i):
        v = super().__getitem__(i); _log[f"{self._p}[]"] += 1
        if isinstance(v, dict): return _D(v, f"{self._p}[]")
        if isinstance(v, list): return _L(v, f"{self._p}[]")
        return v
    def __iter__(self):
        _log[f"{self._p}[*iter]"] += 1; return super().__iter__()
    def __deepcopy__(self, memo):
        _log[f"{self._p}[*deepcopy]"] += 1
        import copy; return _L([copy.deepcopy(v, memo) for v in list.__iter__(self)], self._p)
    def __reduce__(self):
        return (list, (list(list.__iter__(self)),))

def install(path):
    def loads(s, *a, **k):
        r = _orig_loads(s, *a, **k)
        if isinstance(r, dict) and "b10_technology_growth" in r:
            _log["<<options loaded>>"] += 1
            return _D(r, "")
        return r
    json.loads = loads
    def dump():
        with open(path, "w", encoding="utf-8") as f:
            for k, v in sorted(_log.items()): f.write(f"{v}\t{k}\n")
    atexit.register(dump)
