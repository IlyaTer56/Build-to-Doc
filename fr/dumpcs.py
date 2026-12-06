"""Разбор dump.cs, который выдаёт Il2CppDumper.

Из текстового дампа достаём типы (классы, структуры, enum), их поля и методы
с адресами (RVA). Адреса нужны, чтобы потом связать метод с найденными
в машинном коде ссылками на строки и вызовами других методов.
"""
import re

IMAGE_RE = re.compile(r"^// Image \d+: (\S+) - (\d+)$")
NS_RE = re.compile(r"^// Namespace: ?(.*)$")
TYPE_RE = re.compile(
    r"^(?P<mods>[\w ]*?)\b(?P<kind>class|struct|enum|interface) (?P<name>[^\s:{]+(?:<[^>]*>)?)"
    r"(?: : (?P<base>[^/]+?))? // TypeDefIndex: (?P<idx>\d+)$"
)
RVA_RE = re.compile(r"^\t// RVA: (0x[0-9A-Fa-f]+|-1)")
METHOD_RE = re.compile(r"^\t(?P<sig>[^/;=]*?\b(?P<name>[\w.<>`|$]+)\((?P<args>[^)]*)\)) \{ \}$")
FIELD_RE = re.compile(r"^\t(?P<decl>[^/(){}]+?) (?P<name>[\w<>`$]+)(?: = [^;]*)?; // (?P<off>0x[0-9A-Fa-f]+)")
CONST_RE = re.compile(r'^\t(?P<decl>[^;]+?\bconst\s+[^;]+?) (?P<name>[\w<>`$]+) = (?P<value>.*);$')

OBF_RE = re.compile(r"^[A-Z]{11}$")  # имена вида HGEMJBIBFJG — работа обфускатора


def is_obfuscated(name: str) -> bool:
    return bool(OBF_RE.match(name))


def parse(path):
    """Возвращает (images, types). types — список dict с полями и методами."""
    images = []  # (имя сборки, первый TypeDefIndex)
    types = []
    ns = ""
    cur = None
    pending_rva = None
    pending_attrs = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            m = IMAGE_RE.match(line)
            if m:
                images.append((m.group(1), int(m.group(2))))
                continue
            m = NS_RE.match(line)
            if m and cur is None:
                ns = m.group(1).strip()
                pending_attrs = []
                continue
            if cur is None:
                if line.startswith("["):
                    pending_attrs.append(line)
                    continue
                m = TYPE_RE.match(line)
                if m:
                    cur = {
                        "idx": int(m.group("idx")),
                        "kind": m.group("kind"),
                        "name": m.group("name"),
                        "namespace": ns,
                        "base": (m.group("base") or "").strip(),
                        "attrs": " ".join(pending_attrs),
                        "line_start": lineno,
                        "fields": [],
                        "methods": [],
                    }
                    pending_attrs = []
                continue
            # внутри типа
            if line == "}":
                cur["line_end"] = lineno
                types.append(cur)
                cur = None
                pending_rva = None
                continue
            m = RVA_RE.match(line)
            if m:
                v = m.group(1)
                pending_rva = None if v == "-1" else int(v, 16)
                continue
            m = METHOD_RE.match(line)
            if m:
                cur["methods"].append({
                    "name": m.group("name"),
                    "signature": m.group("sig").strip(),
                    "rva": pending_rva,
                })
                pending_rva = None
                continue
            m = FIELD_RE.match(line)
            if m:
                cur["fields"].append({"name": m.group("name"), "decl": m.group("decl").strip()})
                continue
            m = CONST_RE.match(line)
            if m:
                cur['fields'].append({'name': m.group('name') + ' = ' + m.group('value'),
                                      'decl': m.group('decl').strip()})
    # сборка (dll), к которой относится тип, по диапазонам TypeDefIndex
    images.sort(key=lambda x: x[1])
    for t in types:
        img = ""
        for name, start in images:
            if t["idx"] >= start:
                img = name
            else:
                break
        t["image"] = img
    return images, types
