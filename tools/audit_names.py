"""v1.0.1 denetim: tanımsız isim (NameError) avcısı. pyflakes yokken kaba ama hızlı bir kontrol.
Her fonksiyonda kullanılan ama ne o fonksiyonda, ne kapsayan fonksiyonlarda, ne modülde, ne de builtins'te
tanımlanan isimleri listeler. Kullanım: python3 tools/audit_names.py [klasör...]"""
import ast
import builtins
import os
import sys

BUILTINS = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__spec__", "__class__"}


def bound_names(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.arg):
            out.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                out.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            out.update(n.names)
        elif isinstance(n, ast.MatchAs) and n.name:
            out.add(n.name)
    return out


def module_names(tree):
    out = set()
    for n in tree.body:
        out |= bound_names(n) if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else {n.name}
    star = any(isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names) for n in ast.walk(tree))
    return out, star


def check(path):
    src = open(path, encoding="utf-8").read()
    try:
        tree = ast.parse(src, path)
    except SyntaxError as e:
        return ["%s:%s SÖZDİZİMİ %s" % (path, e.lineno, e.msg)]
    mod, star = module_names(tree)
    if star:
        return []
    probs = []

    def visit(node, scopes):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                visit(ch, scopes + [bound_names(ch)])
            elif isinstance(ch, ast.ClassDef):
                visit(ch, scopes)                       # sınıf gövdesi isimleri metotlara görünmez
            else:
                if isinstance(ch, ast.Name) and isinstance(ch.ctx, ast.Load) and len(scopes) > 1:
                    if not any(ch.id in s for s in scopes) and ch.id not in BUILTINS:
                        probs.append("%s:%d tanımsız isim: %s" % (path, ch.lineno, ch.id))
                visit(ch, scopes)
    visit(tree, [mod])
    return probs


def main(dirs):
    probs = []
    for d in dirs:
        if os.path.isfile(d):
            probs += check(d)
            continue
        for root, _, files in os.walk(d):
            if "__pycache__" in root or ".buildozer" in root:
                continue
            for f in files:
                if f.endswith(".py"):
                    probs += check(os.path.join(root, f))
    for p in sorted(set(probs)):
        print(p)
    print("toplam:", len(set(probs)))


if __name__ == "__main__":
    main(sys.argv[1:] or ["game", "ui", "main.py"])
