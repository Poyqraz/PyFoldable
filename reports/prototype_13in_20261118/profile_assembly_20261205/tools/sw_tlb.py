"""Look up SolidWorks type-library facts instead of guessing: sw_tlb.py <dir with sldworks.tlb> f:<member>... e:<enum-substring>...
f:Name prints every interface member called Name with its parameters; e:Text prints enum constants whose name contains Text."""
import sys
from pathlib import Path

import pythoncom

VT = {2: "i2", 3: "i4", 4: "r4", 5: "r8", 8: "str", 9: "disp", 11: "bool", 12: "variant", 13: "unk", 24: "void", 22: "int", 23: "uint", 25: "hresult", 26: "ptr", 29: "userdef"}


def tname(t):
    if isinstance(t, tuple):
        return tname(t[0]) + ("*" if t[0] == 26 else "") + (tname(t[1]) if t[0] in (26, 27) and not isinstance(t[1], int) else (VT.get(t[1], str(t[1])) if t[0] == 26 else ""))
    return VT.get(t, str(t))


d = Path(sys.argv[1])
want_f = {a[2:] for a in sys.argv[2:] if a.startswith("f:")}
want_e = [a[2:].lower() for a in sys.argv[2:] if a.startswith("e:")]
for lib in ("sldworks.tlb", "swconst.tlb"):
    tl = pythoncom.LoadTypeLib(str(d / lib))
    for i in range(tl.GetTypeInfoCount()):
        ti = tl.GetTypeInfo(i)
        ta = ti.GetTypeAttr()
        iname = tl.GetDocumentation(i)[0]
        if ta.typekind == pythoncom.TKIND_ENUM and want_e:
            for v in range(ta.cVars):
                vd = ti.GetVarDesc(v)
                n = ti.GetNames(vd.memid)[0]
                if any(w in n.lower() or w in iname.lower() for w in want_e):
                    print(f"{iname}.{n} = {vd.value}")
        elif ta.typekind in (pythoncom.TKIND_DISPATCH, pythoncom.TKIND_INTERFACE) and want_f:
            for f in range(ta.cFuncs):
                fd = ti.GetFuncDesc(f)
                names = ti.GetNames(fd.memid)
                if names[0] in want_f:
                    kind = {1: "call", 2: "get", 4: "put", 8: "putref"}.get(fd.invkind, "?")
                    args = ", ".join(f"{n}:{tname(a[0])}{'[out]' if a[1] & 2 else ''}" for n, a in zip(list(names[1:]) + ["value"] * len(fd.args), fd.args))
                    print(f"{iname}.{names[0]} [{kind}] ({args}) -> {tname(fd.rettype[0])}")
