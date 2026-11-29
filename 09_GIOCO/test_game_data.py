#!/usr/bin/env python3
"""Test automatici Fase C su game_data.json (dati di gioco).

Verifica:
- Struttura del JSON (version, coords, units, tri_count)
- Template: ogni kind ha parti con v, i, mat
- Instanze: posizioni finite, rotazioni, stato iniziale
- Rampe: asse valide, z0<z1, c0<c1, r0<r1
- Stanze: x0<x0m, y0<y0m
- Coerenza: tpl id riferiti esistono
- Budget triangoli: entro 5-7,5 M
"""

import json
import sys
import math

GAME_DATA = "assets/game_data.json"
GLB_PATH = "assets/casardi_sede_centrale.glb"


def load():
    with open(GAME_DATA, "r", encoding="utf-8") as f:
        return json.load(f)


def test_structure(d):
    errors = []
    for key in ("version", "coords", "units", "tri_count", "n_templates",
                "n_instances", "n_ramps", "n_rooms", "glb_path", "blend_path"):
        if key not in d:
            errors.append(f"Manca chiave {key}")
    if d.get("version") != 1:
        errors.append(f"version attesa 1, trovata {d.get('version')}")
    if d.get("coords") != "blender":
        errors.append(f"coords atteso 'blender', trovato {d.get('coords')}")
    if d.get("units") != "meters":
        errors.append(f"units atteso 'meters', trovato {d.get('units')}")
    tri = d.get("tri_count", 0)
    if not (5_000_000 <= tri <= 7_500_000):
        errors.append(f"tri_count {tri} fuori budget 5-7,5 M")
    if d.get("n_templates") != len(d.get("templates", [])):
        errors.append(f"n_templates {d.get('n_templates')} != len(templates)")
    if d.get("n_instances") != len(d.get("instances", [])):
        errors.append(f"n_instances {d.get('n_instances')} != len(instances)")
    if d.get("n_ramps") != len(d.get("ramps", [])):
        errors.append(f"n_ramps {d.get('n_ramps')} != len(ramps)")
    if d.get("n_rooms") != len(d.get("rooms", [])):
        errors.append(f"n_rooms {d.get('n_rooms')} != len(rooms)")
    return errors


def test_templates(d):
    errors = []
    valid_kinds = {"door", "dleaf", "sash", "chair", "desk"}
    for t in d.get("templates", []):
        tid = t.get("id")
        if t.get("kind") not in valid_kinds:
            errors.append(f"tpl {tid}: kind invalido {t.get('kind')}")
        parts = t.get("parts", [])
        if not parts:
            errors.append(f"tpl {tid}: nessuna parte")
        for p in parts:
            if "mat" not in p:
                errors.append(f"tpl {tid}: parte senza mat")
            v = p.get("v", [])
            i = p.get("i", [])
            if len(v) % 3 != 0:
                errors.append(f"tpl {tid} parte {p.get('mat')}: v non multiplo di 3 ({len(v)})")
            if len(i) % 3 != 0:
                errors.append(f"tpl {tid} parte {p.get('mat')}: i non multiplo di 3 ({len(i)})")
            if v and (min(v) < -100 or max(v) > 100):
                errors.append(f"tpl {tid} parte {p.get('mat')}: vertici fuori range plausibile")
    return errors


def test_instances(d):
    errors = []
    tpl_ids = {t["id"] for t in d.get("templates", [])}
    for it in d.get("instances", []):
        iid = it.get("_id", "?")
        tpl = it.get("tpl")
        if tpl not in tpl_ids:
            errors.append(f"inst {iid}: tpl {tpl} non esiste")
        for coord in ("x", "y", "z"):
            v = it.get(coord)
            if v is None or not math.isfinite(v):
                errors.append(f"inst {iid}: {coord} non valido ({v})")
            if abs(v) > 1000:
                errors.append(f"inst {iid}: {coord}={v} fuori range plausibile")
        ry = it.get("ry")
        if ry is None or not math.isfinite(ry):
            errors.append(f"inst {iid}: ry non valido ({ry})")
        state0 = it.get("state0")
        if state0 is None or not math.isfinite(state0):
            errors.append(f"inst {iid}: state0 non valido ({state0})")
        if abs(state0) > 2 * math.pi:
            errors.append(f"inst {iid}: state0={state0} angolo non plausibile")
    return errors


def test_ramps(d):
    errors = []
    for r in d.get("ramps", []):
        if r["axis"] not in ("x", "y"):
            errors.append(f"rampa: axis invalido {r['axis']}")
        if not (r["c0"] < r["c1"]):
            errors.append(f"rampa: c0>=c1 ({r['c0']} >= {r['c1']})")
        if not (r["r0"] < r["r1"]):
            errors.append(f"rampa: r0>=r1 ({r['r0']} >= {r['r1']})")
        if not (r["z0"] < r["z1"]):
            errors.append(f"rampa: z0>=z1 ({r['z0']} >= {r['z1']})")
        if r["z1"] - r["z0"] > 5.0:
            errors.append(f"rampa: dislivello >5m ({r['z1']-r['z0']:.2f})")
    return errors


def test_rooms(d):
    errors = []
    for r in d.get("rooms", []):
        if not (r["x0"] < r["x0m"]):
            errors.append(f"stanza: x0>=x0m ({r['x0']} >= {r['x0m']})")
        if not (r["y0"] < r["y0m"]):
            errors.append(f"stanza: y0>=y0m ({r['y0']} >= {r['y0m']})"
                        if "y0m" in r else "stanza: y0m mancante")
    return errors


def test_kinds_balance(d):
    kinds = {}
    for t in d.get("templates", []):
        kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
    inst_kinds = {}
    for it in d.get("instances", []):
        tpl = next((t for t in d["templates"] if t["id"] == it["tpl"]), None)
        if tpl:
            inst_kinds[tpl["kind"]] = inst_kinds.get(tpl["kind"], 0) + 1
    print("  Template per kind:", dict(sorted(kinds.items())))
    print("  Instanze per kind:", dict(sorted(inst_kinds.items())))
    # Almeno una porta, una finestra, una sedia, un banco
    for k in ("door", "dleaf", "sash", "chair", "desk"):
        if kinds.get(k, 0) == 0:
            print(f"  AVVISO: nessun template di tipo {k}")
    return []


def main():
    d = load()
    all_errors = []
    all_errors += test_structure(d)
    all_errors += test_templates(d)
    all_errors += test_instances(d)
    all_errors += test_ramps(d)
    all_errors += test_rooms(d)
    all_errors += test_kinds_balance(d)

    print(f"=== Test game_data.json ===")
    print(f"File: {GAME_DATA}")
    print(f"Templates: {d['n_templates']}, Instanze: {d['n_instances']}")
    print(f"Rampe: {d['n_ramps']}, Stanze: {d['n_rooms']}")
    print(f"Triangoli: {d['tri_count']:,} (budget 5-7,5 M)")
    print()
    if all_errors:
        print(f"FALLITO: {len(all_errors)} errore(i):")
        for e in all_errors:
            print(f"  - {e}")
        return 1
    else:
        print("TUTTI I TEST SUPERATI ✅")
        return 0


if __name__ == "__main__":
    sys.exit(main())
