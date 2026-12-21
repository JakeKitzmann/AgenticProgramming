#!/usr/bin/env python
"""Search the project's SuperBuild ITK for classes and functions (R1.3: search, don't recall).

    pixi run python $ITK_SKILL_DIR/scripts/itk-search.py <term> [<term> ...]
    pixi run python $ITK_SKILL_DIR/scripts/itk-search.py --doc <Name>

Terms are case-insensitive substrings and must all match. Names come from the real
`itk` package (built-in filters, enabled remote modules and this project's modules).
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    import itk  # the SuperBuild ITK, via WrapITK.pth (pixi run Link)

    if argv[0] == "--doc":
        for name in argv[1:]:
            obj = getattr(itk, name, None)
            doc = (getattr(obj, "__doc__", None) or "(no docstring)").strip().splitlines()
            print(f"== itk.{name}\n" + "\n".join(doc[:25]))
        return 0

    terms = [t.lower() for t in argv]
    names = sorted(n for n in dir(itk) if not n.startswith("_") and all(t in n.lower() for t in terms))
    classes = [n for n in names if n[:1].isupper()]
    functions = [n for n in names if n[:1].islower()]
    print(f"ITK {itk.Version.GetITKVersion()} — {len(names)} match(es) for {' + '.join(argv)}")
    print("Classes:   " + (", ".join(classes) or "-"))
    print("Functions: " + (", ".join(functions) or "-"))
    return 0 if names else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
