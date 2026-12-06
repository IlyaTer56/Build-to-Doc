"""Распаковка билда: APK/XAPK -> папка с индексом в общем кэше.

Запуск:  python -m fr.ingest path/to/game.apk [--cache DIR]

Один билд (пакет + версия) распаковывается один раз: если в кэше уже есть
готовый index.sqlite, повторная распаковка не делается.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from . import assets, dumpcs, index, xrefs

# Признаки SDK в коде (Java-часть и сборки IL2CPP)
SDK_MARKERS = {
    "AppLovin MAX": [b"Lcom/applovin/"], "ironSource / LevelPlay": [b"Lcom/ironsource/", b"IronSource"],
    "Google AdMob": [b"Lcom/google/android/gms/ads/"], "Meta Audience Network": [b"Lcom/facebook/ads/"],
    "Unity Ads": [b"Lcom/unity3d/ads/"], "Facebook SDK": [b"Lcom/facebook/FacebookSdk"],
    "Firebase Analytics": [b"Lcom/google/firebase/analytics/"], "Firebase Remote Config": [b"Lcom/google/firebase/remoteconfig/"],
    "AppsFlyer": [b"Lcom/appsflyer/"], "Adjust": [b"Lcom/adjust/sdk/"], "Helpshift": [b"Lcom/helpshift/"],
    "Google Play Billing": [b"Lcom/android/billingclient/"], "GameAnalytics": [b"Lcom/gameanalytics/"],
    "Pangle / TikTok": [b"Lcom/bytedance/sdk/"], "Mintegral": [b"Lcom/mbridge/"], "Vungle / Liftoff": [b"Lcom/vungle/"],
    "Chartboost": [b"Lcom/chartboost/"], "Amazon Ads": [b"Lcom/amazon/device/ads/"], "Singular": [b"Lcom/singular/sdk/"],
}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def default_cache():
    return os.environ.get("FR_CACHE_DIR") or os.path.join(os.path.expanduser("~"), "feature-reverse-cache")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_apks(src, tmp):
    """APK как есть; XAPK/APKS/APKM — достаём вложенные apk (base + split)."""
    with zipfile.ZipFile(src) as z:
        inner = [n for n in z.namelist() if n.lower().endswith(".apk")]
        if not inner:
            return [src]
        out = []
        for n in inner:
            p = os.path.join(tmp, os.path.basename(n))
            with z.open(n) as fi, open(p, "wb") as fo:
                shutil.copyfileobj(fi, fo)
            out.append(p)
        return out


def unpack(apks, dest):
    """Распаковываем нужное: нативные библиотеки arm64, Unity Data, dex, манифест."""
    want = re.compile(r"^(lib/arm64-v8a/.*|assets/bin/Data/.*|classes\d*\.dex|AndroidManifest\.xml"
                      r"|assets/.*\.(json|xml|txt|csv|bytes))$")
    for apk in apks:
        with zipfile.ZipFile(apk) as z:
            for n in z.namelist():
                if want.match(n) and not n.endswith("/"):
                    z.extract(n, dest)


def manifest_info(apk_paths):
    """Пакет и версия из бинарного манифеста (через pyaxmlparser, если установлен)."""
    try:
        from pyaxmlparser import APK  # type: ignore
        for p in apk_paths:
            a = APK(p)
            if a.package:
                return a.package, a.version_name or a.version_code or "unknown"
    except Exception:
        pass
    m = re.match(r"(?P<pkg>[a-z0-9_.]+?)[-_](?P<ver>\d[\w.\-]*)", os.path.basename(apk_paths[0]))
    if m:
        return m.group("pkg"), m.group("ver")
    return os.path.splitext(os.path.basename(apk_paths[0]))[0], "unknown"


def detect_sdks(work):
    found = set()
    blobs = []
    for n in os.listdir(work):
        if n.endswith(".dex"):
            blobs.append(os.path.join(work, n))
    managed = os.path.join(work, "assets", "bin", "Data", "Managed")
    for name, markers in SDK_MARKERS.items():
        for b in blobs:
            with open(b, "rb") as f:
                data = f.read()
            if any(m in data for m in markers):
                found.add(name)
                break
    return sorted(found), managed


def run_il2cppdumper(so, meta, out):
    tool = os.environ.get("FR_IL2CPPDUMPER") or os.path.join(os.path.dirname(os.path.dirname(__file__)), 'tools', 'Il2CppDumper', 'Il2CppDumper.dll')
    if not os.path.isfile(tool):
        raise SystemExit("Не задан путь к Il2CppDumper (переменная FR_IL2CPPDUMPER)")
    tool, so, meta, out = map(os.path.abspath, (tool, so, meta, out))
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, DOTNET_ROLL_FORWARD="Major")
    # Isolate configuration: RequireAnyKey causes a .NET crash dialog when
    # run without an interactive console on Windows. Never modify installed tools.
    with tempfile.TemporaryDirectory(prefix='fr_dumper_') as run_dir:
        for name in os.listdir(os.path.dirname(tool)):
            if name.lower().endswith(('.dll', '.exe', '.json')) and name != 'script.json':
                shutil.copy2(os.path.join(os.path.dirname(tool), name), run_dir)
        config_path = os.path.join(run_dir, 'config.json')
        config = {}
        if os.path.exists(config_path):
            with open(config_path, encoding='utf8') as f: config = json.load(f)
        config.update(RequireAnyKey=False, GenerateDummyDll=False, GenerateStruct=True)
        with open(config_path, 'w', encoding='utf8') as f: json.dump(config, f)
        executable = os.path.join(run_dir, os.path.basename(tool))
        cmd = [executable, so, meta, out] if executable.lower().endswith('.exe') else ['dotnet', executable, so, meta, out]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf8', errors='replace',
                           stdin=subprocess.DEVNULL, cwd=run_dir, env=env, timeout=3600)
    if r.returncode or not all(os.path.exists(os.path.join(out, name)) for name in ('dump.cs','script.json')):
        raise RuntimeError("Il2CppDumper завершился с ошибкой:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return r.stdout


def ingest(src, cache=None, force=False, decoder=None, dump_source=None, keep_native=False):
    cache = cache or default_cache()
    t0 = time.time()
    tmp = tempfile.mkdtemp(prefix="fr_")
    staging = None
    try:
        apks = collect_apks(src, tmp)
        pkg, ver = manifest_info(apks)
        out = os.path.join(cache, pkg, ver)
        db_path = os.path.join(out, "index.sqlite")
        source_hash = sha256(src)
        if os.path.exists(db_path) and not force:
            with open(os.path.join(out, 'build_info.json'), encoding='utf8') as f:
                old = json.load(f)
            if old.get('source_sha256') != source_hash:
                raise ValueError('В кэше другой APK с той же версией. Укажите другой --cache или --force.')
            if old.get('pipeline_version') == 2 and old.get('decoder') == decoder:
                log(f"Уже распаковано: {pkg} {ver} -> {out}")
                return out
        final_out = out
        os.makedirs(os.path.dirname(final_out), exist_ok=True)
        staging = tempfile.mkdtemp(prefix='.fr-', dir=os.path.dirname(final_out))
        out = staging
        db_path = os.path.join(out, 'index.sqlite')
        log(f"Распаковка {pkg} {ver}")
        work = os.path.join(tmp, "apk")
        unpack(apks, work)
        os.makedirs(out, exist_ok=True)

        data_dir = os.path.join(work, "assets", "bin", "Data")
        so = os.path.join(work, "lib", "arm64-v8a", "libil2cpp.so")
        meta = os.path.join(data_dir, "Managed", "Metadata", "global-metadata.dat")
        engine = "unknown"
        if os.path.exists(so) and os.path.exists(meta):
            engine = "unity-il2cpp"
        elif os.path.isdir(os.path.join(data_dir, "Managed")):
            engine = "unity-mono"
        info = {"package": pkg, "version": ver, "engine": engine, "source_file": os.path.basename(src),
                "source_sha256": source_hash, "limitations": [], "pipeline_version": 2, "decoder": decoder}
        sdks, _ = detect_sdks(work)
        info["sdks"] = sdks
        uv = os.path.join(data_dir, "globalgamemanagers")
        if os.path.exists(uv):
            with open(uv, "rb") as f:
                m = re.search(rb"20\d\d\.\d+\.\d+[abfp]\d+", f.read(4096))
                if m:
                    info["unity_version"] = m.group().decode()
        log(f"Движок: {engine}; SDK: {', '.join(sdks) or 'не найдено'}")

        if os.path.exists(db_path + ".tmp"):
            os.remove(db_path + ".tmp")
        con = index.create(db_path + ".tmp")
        search_rows = []

        if engine == "unity-il2cpp":
            dump_dir = os.path.join(out, "dump")
            os.makedirs(dump_dir, exist_ok=True)
            log("Il2CppDumper: классы и методы")
            if dump_source:
                for name in ('dump.cs', 'script.json'):
                    shutil.copy2(os.path.join(dump_source, name), os.path.join(dump_dir, name))
                info['dump_provenance'] = 'user-supplied precomputed dump; must match APK'
            else:
                run_il2cppdumper(so, meta, dump_dir)
            if keep_native:
                shutil.copy2(so, os.path.join(out, 'libil2cpp.so'))
                shutil.copy2(meta, os.path.join(out, 'global-metadata.dat'))
            images, types = dumpcs.parse(os.path.join(dump_dir, "dump.cs"))
            info["images"] = [i[0] for i in images]
            n_obf = 0
            for t in types:
                obf = dumpcs.is_obfuscated(t["name"])
                n_obf += obf
                con.execute("INSERT OR REPLACE INTO types VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (t["idx"], t["name"], t["namespace"], t["image"], t["kind"], t["base"],
                             t["attrs"], int(obf), t["line_start"], t.get("line_end")))
                fnames = []
                for fd in t["fields"]:
                    con.execute("INSERT INTO fields VALUES(?,?,?)", (t["idx"], fd["name"], fd["decl"]))
                    fnames.append(f"{fd['decl']} {fd['name']}")
                mnames = []
                for md in t["methods"]:
                    con.execute("INSERT INTO methods(type_id,name,signature,rva,obf) VALUES(?,?,?,?,?)",
                                (t["idx"], md["name"], md["signature"], md["rva"],
                                 int(dumpcs.is_obfuscated(md["name"]))))
                    mnames.append(md["signature"])
                full = f"{t['namespace']}.{t['name']}".strip(".")
                search_rows.append(("type", str(t["idx"]), full,
                                    f"{t['kind']} {full} : {t['base']} [{t['image']}]\n" + "\n".join(fnames + mnames)))
            info["types_total"] = len(types)
            info["types_obfuscated"] = n_obf
            if n_obf > len(types) * 0.05:
                info["limitations"].append(
                    f"Обфускация: {n_obf} из {len(types)} типов с бессмысленными именами; "
                    "их смысл восстанавливаем по строкам и вызовам")

            log("Ссылки в машинном коде: строки, типы, вызовы")
            with open(os.path.join(dump_dir, "script.json"), encoding="utf-8") as f:
                sj = json.load(f)
            method_addrs = sorted({m["Address"] for m in sj["ScriptMethod"]})
            slots = {}
            lit_ids = {}
            for i, s in enumerate(sj["ScriptString"]):
                lit_ids[s["Address"]] = i
                slots[s["Address"]] = ("lit", i)
                con.execute("INSERT INTO literals VALUES(?,?)", (i, s["Value"]))
            for s in sj["ScriptMetadata"]:
                slots[s["Address"]] = ("meta", s["Name"])
            for s in sj["ScriptMetadataMethod"]:
                slots[s["Address"]] = ("meta", s["Name"])
            slot_refs, calls = xrefs.scan(so, method_addrs, {a: k for a, k in slots.items()})
            lit_rows = [(m, v[1]) for m, v in slot_refs if v[0] == "lit"]
            meta_rows = [(m, v[1]) for m, v in slot_refs if v[0] == "meta"]
            con.executemany("INSERT INTO lit_refs VALUES(?,?)", lit_rows)
            con.executemany("INSERT INTO meta_refs VALUES(?,?)", meta_rows)
            con.executemany("INSERT INTO calls VALUES(?,?)", list(calls))
            info["xrefs"] = {"literal_refs": len(lit_rows), "metadata_refs": len(meta_rows), "calls": len(calls)}
            for s in sj["ScriptString"]:
                v = s["Value"]
                if 3 <= len(v) <= 2000:
                    search_rows.append(("literal", str(lit_ids[s["Address"]]), v[:120], v))
            # удаляем крупные промежуточные файлы, которые агенту не нужны
            for big in ("il2cpp.h",):
                p = os.path.join(dump_dir, big)
                if os.path.exists(p):
                    os.remove(p)
        elif engine == "unity-mono":
            info["limitations"].append("Mono-сборка: разбор управляемых DLL в MVP пока не реализован")

        if os.path.isdir(data_dir):
            log("Unity-ассеты: интерфейс и текстовые ассеты")
            profile = None
            if decoder == 'sf2':
                if pkg != 'com.nekki.shadowfight' or ver != '2.36.0':
                    raise ValueError('Профиль sf2 проверен только для com.nekki.shadowfight 2.36.0')
                from .decoders import SF2Decoder
                profile = SF2Decoder(meta)
            a = assets.extract(data_dir, os.path.join(out, "text_assets"), profile)
            with open(os.path.join(out, 'asset_manifest.json'), 'w', encoding='utf8') as f:
                json.dump(a['text_assets'], f, ensure_ascii=False, indent=2)
            for i, u in enumerate(a["ui_components"]):
                con.execute("INSERT INTO ui VALUES(?,?,?,?,?,?)",
                            (i, u["script"], u["namespace"], u["path"], u["file"], "\n".join(u["strings"])))
                search_rows.append(("ui", str(i), f"{u['path']} [{u['script']}]", "\n".join(u["strings"])))
            enc = 0
            for t in a["text_assets"]:
                con.execute("INSERT INTO text_assets VALUES(?,?,?,?)", (t["name"], t["file"], t["size"], t["status"]))
                con.execute('INSERT INTO config_details VALUES(?,?)', (t['file'], json.dumps(t, ensure_ascii=False)))
                body = ""
                if t["status"] == "text":
                    folder = 'decoded_assets' if t.get('decoded_file') else 'text_assets'
                    with open(os.path.join(out, folder, t["file"]), encoding="utf-8", errors="replace") as f:
                        body = f.read()
                else:
                    enc += 1
                search_rows.append(("text_asset", t["file"], t["name"], body))
            info["text_assets"] = {"total": len(a["text_assets"]), "unreadable": enc}
            info['text_assets']['decoded'] = sum(bool(t.get('decoded_file')) for t in a['text_assets'])
            if enc:
                info["limitations"].append(
                    f"{enc} из {len(a['text_assets'])} ассетов не представлены как текст; "
                    "среди них бинарные анимации, модели, сжатые данные и неизвестные форматы")

        con.executemany("INSERT INTO search VALUES(?,?,?,?)", search_rows)
        info["ingest_seconds"] = round(time.time() - t0)
        index.put_info(con, info)
        index.finish(con)
        os.replace(db_path + ".tmp", db_path)
        with open(os.path.join(out, "build_info.json"), "w", encoding="utf-8") as f:
            json.dump(info, f, ensure_ascii=False, indent=1)
        backup = None
        if os.path.exists(final_out):
            backup = tempfile.mkdtemp(prefix='.previous-', dir=os.path.dirname(final_out))
            os.rmdir(backup)
            os.replace(final_out, backup)
        try:
            os.replace(out, final_out)
            staging = None
        except BaseException:
            if backup: os.replace(backup, final_out)
            raise
        if backup: shutil.rmtree(backup, ignore_errors=True)
        log(f"Готово за {info['ingest_seconds']} c -> {final_out}")
        return final_out
    finally:
        if staging: shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="Распаковать билд игры в индекс")
    ap.add_argument("build", help="APK, XAPK, APKS или APKM")
    ap.add_argument("--cache", default=None, help="Папка общего кэша (по умолчанию FR_CACHE_DIR)")
    ap.add_argument("--force", action="store_true", help="Распаковать заново, даже если есть в кэше")
    ap.add_argument('--decoder', choices=['sf2'], help='Проверенный профиль расшифровки SF2 2.36.0')
    ap.add_argument('--dump-source', help='Готовые dump.cs и script.json от того же APK')
    ap.add_argument('--keep-native', action='store_true', help='Сохранить ELF и метаданные для проверки кода')
    a = ap.parse_args()
    ingest(a.build, a.cache, a.force, a.decoder, a.dump_source, a.keep_native)


if __name__ == "__main__":
    sys.exit(main())
