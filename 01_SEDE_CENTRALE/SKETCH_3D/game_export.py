"""Esporta i dati di gioco (Fase B) dal builder della Sede Centrale Casardi.

Legge le borse catturate dal builder (GAME_TPL, GAME_INST, GAME_RAMPS,
GAME_ROOMS) e scrive un file JSON compatto consumabile da 09_GIOCO/.

Coordinate: Blender (metri, asse Y su, Z su? no: Blender Z-up, ma il builder
usa Y come asse avanti/indietro sul piano orizzontale e Z come altezza).
Il motore di gioco (three.js) ricevera' (x, z, -y) e rot.y = angolo Blender.

Formato JSON:
{
  "version": 1,
  "coords": "blender",
  "units": "meters",
  "tri_count": <int>,
  "glb_path": "<str>",        # GLB v8 con geometria statica completa
  "blend_path": "<str>",
  "templates": [              # mesh statiche in pose chiuse (coord. locali)
    {
      "id": <int>,
      "kind": "door|dleaf|sash|chair|desk",
      "meta": {...},
      "parts": [              # una parte per materiale
        {"mat": "<str>", "v": [x,y,z,...], "i": [i1,i2,i3,...]}
      ]
    }
  ],
  "instances": [              # istanze posizionate nel mondo
    {"tpl": <int>, "x": f, "y": f, "z": f, "ry": f, "state0": f, "meta": {...}}
  ],
  "ramps": [                  # superfici calpestabili + esenzione voxel
    {"axis": "x"|"y", "c0": f, "c1": f, "r0": f, "r1": f, "z0": f, "z1": f}
  ],
  "rooms": [                  # volumi navigabili (pavimenti)
    {"x0": f, "y0": f, "x0m": f, "y0m": f, "z": f}
  ]
}
"""

import json
from pathlib import Path


def _round_list(vals, nd=4):
    return [round(float(v), nd) for v in vals]


def export_game_data(out_dir, tpl, inst, ramps, rooms, glb_path, blend_path, tri_count):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- Templates -----------------------------------------------------------
    game_tpl = []
    for tid, t in enumerate(tpl):
        parts = []
        for mk, (verts, idx) in t.get("local", {}).items():
            flat_v = []
            for v in verts:
                flat_v.extend(v)  # v e' (x, y, z)
            flat_i = []
            for f in idx:
                if len(f) == 3:
                    flat_i.extend(f)  # triangolo
                elif len(f) == 4:
                    # quad -> due triangoli a ventaglio
                    flat_i.extend([f[0], f[1], f[2], f[0], f[2], f[3]])
                else:
                    # poligono N -> ventaglio dal primo vertice
                    for k in range(1, len(f) - 1):
                        flat_i.extend([f[0], f[k], f[k + 1]])
            parts.append({
                "mat": mk,
                "v": _round_list(flat_v),
                "i": _round_list(flat_i, nd=0),
            })
        game_tpl.append({
            "id": tid,
            "kind": t.get("kind", "?"),
            "sig": t.get("sig"),
            "meta": t.get("meta", {}),
            "parts": parts,
        })

    # --- Instances -----------------------------------------------------------
    game_inst = []
    for it in inst:
        game_inst.append({
            "tpl": it["tpl"],
            "x": round(float(it["x"]), 4),
            "y": round(float(it["y"]), 4),
            "z": round(float(it["z"]), 4),
            "ry": round(float(it["ry"]), 6),
            "state0": round(float(it["state0"]), 6),
            "meta": it.get("meta", {}),
        })

    # --- Ramps ---------------------------------------------------------------
    game_ramps = []
    for r in ramps:
        z0, z1 = float(r["z0"]), float(r["z1"])
        # normalizza: z0 e' sempre la quota minore, z1 la maggiore
        if z0 > z1:
            z0, z1 = z1, z0
        game_ramps.append({
            "axis": r["axis"],
            "c0": round(float(r["c0"]), 4),
            "c1": round(float(r["c1"]), 4),
            "r0": round(float(r["r0"]), 4),
            "r1": round(float(r["r1"]), 4),
            "z0": round(z0, 4),
            "z1": round(z1, 4),
        })

    # --- Rooms ---------------------------------------------------------------
    game_rooms = []
    for r in rooms:
        game_rooms.append({
            "x0": round(float(r["x0"]), 4),
            "y0": round(float(r["y0"]), 4),
            "x0m": round(float(r["x0m"]), 4),
            "y0m": round(float(r["y0m"]), 4),
            "z": round(float(r["z"]), 4),
        })

    data = {
        "version": 1,
        "coords": "blender",
        "units": "meters",
        "tri_count": int(tri_count),
        "glb_path": str(glb_path),
        "blend_path": str(blend_path),
        "n_templates": len(game_tpl),
        "n_instances": len(game_inst),
        "n_ramps": len(game_ramps),
        "n_rooms": len(game_rooms),
        "templates": game_tpl,
        "instances": game_inst,
        "ramps": game_ramps,
        "rooms": game_rooms,
    }

    out_path = out_dir / "game_data.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))

    print(f"GAME EXPORT -> {out_path} "
          f"(tpl={len(game_tpl)}, inst={len(game_inst)}, "
          f"ramps={len(game_ramps)}, rooms={len(game_rooms)}, tri={tri_count})")
    return out_path


if __name__ == "__main__":
    # Consentito per test standalone: legge da env se esiste, altrimenti stampa help.
    import os
    print("game_export.py: usare export_game_data() dal builder con GAME=1.")
