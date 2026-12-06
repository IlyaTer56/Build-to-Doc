"""Запросы к индексу билда. Это то, что агент вызывает как инструменты.

Каждая функция возвращает компактный текст: агенту нужен не весь дамп,
а ровно кусок, относящийся к вопросу.
"""
import json
import os
import re
import sqlite3
from pathlib import Path


class Build:
    def __init__(self, build_dir):
        self.dir = build_dir
        self.con = sqlite3.connect(Path(build_dir, 'index.sqlite').resolve().as_uri() + '?mode=ro', uri=True)
        self.con.row_factory = sqlite3.Row

    def close(self):
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    # ---------- общее
    def info(self):
        rows = self.con.execute("SELECT key, value FROM build_info").fetchall()
        d = {r["key"]: json.loads(r["value"]) for r in rows}
        d.pop("images", None)
        return d

    # ---------- поиск
    def search(self, query, kinds=None, limit=30):
        """Полнотекстовый поиск. kinds: type, literal, ui, text_asset."""
        q = " ".join(f'"{t}"*' for t in re.findall(r"[\w.$^]+", query))
        if not q:
            return []
        sql = "SELECT kind, ref, title, snippet(search, 3, '[', ']', '…', 12) AS snip FROM search WHERE search MATCH ?"
        args = [q]
        if kinds:
            sql += " AND kind IN (%s)" % ",".join("?" * len(kinds))
            args += list(kinds)
        sql += " ORDER BY rank LIMIT ?"
        args.append(limit)
        return [dict(r) for r in self.con.execute(sql, args)]

    # ---------- типы и методы
    def _type_row(self, name_or_id):
        c = self.con
        if str(name_or_id).isdigit():
            return c.execute("SELECT * FROM types WHERE id=?", (int(name_or_id),)).fetchone()
        exact = c.execute('SELECT * FROM types WHERE name=? ORDER BY obf,id LIMIT 1', (str(name_or_id),)).fetchone()
        if exact:
            return exact
        ns, _, short = str(name_or_id).rpartition(".")
        if ns:
            r = c.execute("SELECT * FROM types WHERE name=? AND namespace=?", (short, ns)).fetchone()
            if r:
                return r
        return c.execute("SELECT * FROM types WHERE name=? ORDER BY obf, id LIMIT 1", (short or name_or_id,)).fetchone()

    def method_literals(self, rva, limit=40):
        if rva is None:
            return []
        return [r[0] for r in self.con.execute(
            "SELECT l.value FROM lit_refs r JOIN literals l ON l.id=r.literal_id WHERE r.rva=? LIMIT ?", (rva, limit))]

    def method_label(self, rva):
        r = self.con.execute(
            "SELECT m.name, t.name AS tname, t.namespace FROM methods m JOIN types t ON t.id=m.type_id WHERE m.rva=? LIMIT 1",
            (rva,)).fetchone()
        return f"{r['tname']}.{r['name']}" if r else hex(rva)

    def get_class(self, name, with_refs=True, max_methods=80):
        t = self._type_row(name)
        if not t:
            return f"Тип не найден: {name}"
        out = [f"{t['kind']} {t['namespace']}.{t['name']} : {t['base']}  [{t['image']}]  id={t['id']}"
               + ("  (имя обфусцировано)" if t["obf"] else "")]
        if t["attrs"]:
            out.append(t["attrs"])
        fields = self.con.execute("SELECT name, decl FROM fields WHERE type_id=?", (t["id"],)).fetchall()
        if fields:
            out.append("Поля:")
            out += [f"  {f['decl']} {f['name']}" for f in fields]
        methods = self.con.execute("SELECT * FROM methods WHERE type_id=? LIMIT ?", (t["id"], max_methods)).fetchall()
        if methods:
            out.append("Методы:")
        for m in methods:
            line = f"  {m['signature']}"
            if with_refs and m["rva"] is not None:
                lits = self.method_literals(m["rva"], 12)
                callees = self.callees(m["rva"], 8)
                if lits:
                    line += "\n      строки: " + " | ".join(repr(x)[:80] for x in lits)
                if callees:
                    line += "\n      вызывает: " + ", ".join(callees)
            out.append(line)
        subs = self.con.execute("SELECT namespace, name FROM types WHERE base=? OR base LIKE ? LIMIT 20",
                                (t["name"], t["name"] + ",%")).fetchall()
        if subs:
            out.append("Наследники: " + ", ".join(f"{s['namespace']}.{s['name']}".strip(".") for s in subs))
        return "\n".join(out)

    def callees(self, rva, limit=20):
        rows = self.con.execute("SELECT callee_rva FROM calls WHERE caller_rva=? LIMIT ?", (rva, limit * 3)).fetchall()
        labels = []
        for r in rows:
            lab = self.method_label(r[0])
            if not lab.startswith(("System.", "UnityEngine.")):
                labels.append(lab)
        return labels[:limit]

    def callers(self, rva, limit=20):
        return [self.method_label(r[0]) for r in self.con.execute(
            "SELECT caller_rva FROM calls WHERE callee_rva=? LIMIT ?", (rva, limit))]

    # ---------- кто использует
    def find_usages(self, what, limit=30):
        """Где используется строка (точное или частичное совпадение) или тип."""
        out = []
        lits = self.con.execute("SELECT id, value FROM literals WHERE value LIKE ? LIMIT 50",
                                (f"%{what}%",)).fetchall()
        for l in lits:
            rvas = [r[0] for r in self.con.execute("SELECT rva FROM lit_refs WHERE literal_id=? LIMIT ?",
                                                    (l["id"], limit))]
            if rvas:
                out.append(f"строка {l['value']!r} используется в: " + ", ".join(self.method_label(r) for r in rvas))
        metas = self.con.execute("SELECT DISTINCT name FROM meta_refs WHERE name LIKE ? LIMIT 10",
                                 (f"%{what}%",)).fetchall()
        for m in metas:
            rvas = [r[0] for r in self.con.execute("SELECT rva FROM meta_refs WHERE name=? LIMIT ?", (m[0], limit))]
            out.append(f"{m[0]} используется в: " + ", ".join(self.method_label(r) for r in rvas))
        ui = self.con.execute("SELECT path, script FROM ui WHERE strings LIKE ? OR script=? LIMIT ?",
                              (f"%{what}%", what, limit)).fetchall()
        for u in ui:
            out.append(f"интерфейс: {u['path']} [{u['script']}]")
        return "\n".join(out) or f"Использований не найдено: {what}"

    # ---------- конфиги
    def list_configs(self):
        return [dict(r) for r in self.con.execute("SELECT name, file, size, status FROM text_assets ORDER BY size DESC")]

    def config_details(self, file):
        if not self.con.execute("SELECT 1 FROM sqlite_master WHERE name='config_details'").fetchone():
            return {}
        row = self.con.execute('SELECT details FROM config_details WHERE file=?', (file,)).fetchone()
        return json.loads(row[0]) if row else {}

    def config_path(self, name):
        row = self.con.execute('SELECT * FROM text_assets WHERE file=?', (name,)).fetchone()
        if not row:
            rows = self.con.execute('SELECT * FROM text_assets WHERE name=?', (name,)).fetchall()
            if len(rows) != 1:
                raise ValueError(f'Конфиг не найден или имя неоднозначно: {name}; укажите file из list_configs')
            row = rows[0]
        if row['status'] != 'text':
            raise ValueError(f'Конфиг {name}: формат {row["status"]}, текст не декодирован')
        detail = self.config_details(row['file'])
        folder = 'decoded_assets' if detail.get('decoded_file') else 'text_assets'
        base = Path(self.dir, folder).resolve()
        path = (base / row['file']).resolve()
        if not path.is_relative_to(base):
            raise ValueError('Invalid config path')
        return path

    def read_config(self, name, offset=0, length=8000):
        if offset < 0 or length < 1 or length > 1000000:
            raise ValueError('offset >= 0, 1 <= length <= 1000000')
        try:
            data = self.config_path(name).read_text(encoding='utf-8-sig')
        except ValueError as e:
            return str(e)
        return data[offset:offset + length] + (f"\n… (ещё {len(data) - offset - length} символов)"
                                               if len(data) > offset + length else "")
