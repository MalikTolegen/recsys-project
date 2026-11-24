"""Mechanical checks of the final report's LaTeX (no TeX installation needed).

Checks every file of docs/final/overleaf: balanced braces, matching \\begin/\\end, every \\input file
exists, every \\ref has a \\label, every \\cite key is in bib.bib.

usage: python docs/final/check_tex.py
"""
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent / "overleaf"


def strip_comments(s):
    return re.sub(r"(?<!\\)%.*", "", s)


def main():
    files = [DIR / "main.tex"] + sorted((DIR / "Chapters").glob("*.tex")) + sorted((DIR / "Chapters" / "tables").glob("*.tex"))
    labels, refs, cites, problems = set(), set(), set(), []
    for f in files:
        s = strip_comments(f.read_text(encoding="utf-8"))
        body = s.replace("\\{", "").replace("\\}", "")
        if body.count("{") != body.count("}"):
            problems.append(f"{f.name}: braces {body.count('{')} open vs {body.count('}')} close")
        stack = []
        for kind, env in re.findall(r"\\(begin|end)\{([^}]+)\}", s):
            if kind == "begin":
                stack.append(env)
            elif not stack or stack.pop() != env:
                problems.append(f"{f.name}: \\end{{{env}}} does not match")
        if stack:
            problems.append(f"{f.name}: unclosed {stack}")
        for p in re.findall(r"\\input\{([^}]+)\}", s):
            if not (DIR / f"{p}.tex").exists() and not (DIR / p).exists():
                problems.append(f"{f.name}: missing input {p}")
        labels |= set(re.findall(r"\\label\{([^}]+)\}", s))
        refs |= set(re.findall(r"\\ref\{([^}]+)\}", s))
        for c in re.findall(r"\\cite[pt]?\{([^}]+)\}", s):
            cites |= {x.strip() for x in c.split(",")}
    bib = set(re.findall(r"@\w+\{([^,]+),", (DIR / "bib.bib").read_text(encoding="utf-8")))
    problems += [f"undefined ref: {r}" for r in sorted(refs - labels)]
    problems += [f"missing bib key: {c}" for c in sorted(cites - bib)]
    print(f"{len(files)} files checked")
    print("\n".join(problems) if problems else "no problems found")
    unused = sorted(bib - cites)
    if unused:
        print("bib entries not cited (harmless):", ", ".join(unused))


if __name__ == "__main__":
    main()
