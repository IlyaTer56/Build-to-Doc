"""Индекс билда в SQLite: одна база на версию игры.

Таблицы хранят факты, а таблица search (FTS5) даёт полнотекстовый поиск
по всему сразу: классам, методам, полям, строкам, интерфейсу и конфигам.
"""
import json
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS build_info(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS types(id INTEGER PRIMARY KEY, name TEXT, namespace TEXT, image TEXT,
  kind TEXT, base TEXT, attrs TEXT, obf INTEGER, line_start INTEGER, line_end INTEGER);
CREATE TABLE IF NOT EXISTS methods(id INTEGER PRIMARY KEY, type_id INTEGER, name TEXT,
  signature TEXT, rva INTEGER, obf INTEGER);
CREATE TABLE IF NOT EXISTS fields(type_id INTEGER, name TEXT, decl TEXT);
CREATE TABLE IF NOT EXISTS literals(id INTEGER PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS lit_refs(rva INTEGER, literal_id INTEGER);
CREATE TABLE IF NOT EXISTS meta_refs(rva INTEGER, name TEXT);
CREATE TABLE IF NOT EXISTS calls(caller_rva INTEGER, callee_rva INTEGER);
CREATE TABLE IF NOT EXISTS ui(id INTEGER PRIMARY KEY, script TEXT, namespace TEXT, path TEXT,
  file TEXT, strings TEXT);
CREATE TABLE IF NOT EXISTS text_assets(name TEXT, file TEXT, size INTEGER, status TEXT);
CREATE TABLE IF NOT EXISTS config_details(file TEXT PRIMARY KEY, details TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(kind, ref UNINDEXED, title, body,
  tokenize='unicode61 tokenchars ''_.$^''');
"""

INDEXES = """
CREATE INDEX IF NOT EXISTS ix_methods_type ON methods(type_id);
CREATE INDEX IF NOT EXISTS ix_methods_rva ON methods(rva);
CREATE INDEX IF NOT EXISTS ix_fields_type ON fields(type_id);
CREATE INDEX IF NOT EXISTS ix_types_name ON types(name);
CREATE INDEX IF NOT EXISTS ix_litrefs_rva ON lit_refs(rva);
CREATE INDEX IF NOT EXISTS ix_litrefs_lit ON lit_refs(literal_id);
CREATE INDEX IF NOT EXISTS ix_metarefs_rva ON meta_refs(rva);
CREATE INDEX IF NOT EXISTS ix_metarefs_name ON meta_refs(name);
CREATE INDEX IF NOT EXISTS ix_calls_caller ON calls(caller_rva);
CREATE INDEX IF NOT EXISTS ix_calls_callee ON calls(callee_rva);
"""


def create(db_path):
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    return con


def finish(con):
    con.executescript(INDEXES)
    con.commit()
    con.execute("VACUUM")
    con.close()


def put_info(con, info: dict):
    con.executemany("INSERT OR REPLACE INTO build_info VALUES(?,?)",
                    [(k, json.dumps(v, ensure_ascii=False)) for k, v in info.items()])
