"""Scene graphs: load them, turn them into ASP facts, and draw them.

A scene graph uses the same JSON shape as LogicVal's perception output and its
human annotations (``to_graph_dict`` in ccig-evaluation): objects keyed by id,
each with shape/color/material, a region r0-r3 and a pixel bounding box.
Facts are produced by LogicVal's own ``build_scene_facts``, so a hand-annotated
scene (Notebook 1) and a perceived one (Notebook 2) look identical to clingo.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import logicval

logicval.load()
from lveval.perception.detectors.base import BBox  # noqa: E402
from lveval.perception.scene_graph import build_scene_facts  # noqa: E402
from lveval.perception.types import DetectedObject  # noqa: E402

COLORS = {
    "gray": "#8a8a8a", "red": "#c8312b", "blue": "#2f62d9", "green": "#2e9a43",
    "brown": "#8a5a2b", "purple": "#7b3fb8", "cyan": "#1fa5b8", "yellow": "#e3c21b",
}
DATA = Path(__file__).resolve().parent.parent / "data"


def load_scenes(path: str | Path = DATA / "asp" / "scenes.json") -> dict:
    """{name: {"image": Path, "source": str, "scene_graph": {...}}}"""
    path = Path(path)
    scenes = json.loads(path.read_text())
    for s in scenes.values():
        s["image"] = path.parent / s["image"]
    return scenes


def to_objects(scene_graph: dict) -> list[DetectedObject]:
    objs = []
    for oid, o in scene_graph["objects"].items():
        x0, y0, x1, y1 = o["bbox"]
        props = {k: o[k] for k in ("shape", "color", "material") if k in o}
        objs.append(DetectedObject(int(oid), BBox(x0, y0, x1, y1, o["shape"], 1.0), props, o["region"]))
    return objs


def facts(scene_graph: dict) -> str:
    """ASP facts for a scene graph (LogicVal's build_scene_facts)."""
    return build_scene_facts(to_objects(scene_graph))


def describe(scene_graph: dict, oid) -> str:
    o = scene_graph["objects"][str(oid)]
    return f"{oid} ({o['color']} {o.get('material', '')} {o['shape']}, {o['region']})".replace("  ", " ")


# ── drawing ──────────────────────────────────────────────────────────────────

def show(scene: dict, ax=None, title: str | None = None, labels: bool = True):
    """Draw an annotated image: boxes, ids and the 2x2 region grid."""
    import matplotlib.pyplot as plt
    from PIL import Image

    img = Image.open(scene["image"])
    ax = ax or plt.subplots(figsize=(5, 5 * img.height / img.width))[1]
    ax.imshow(img)
    w, h = img.size
    ax.axvline(w / 2, color="#555", lw=0.8, ls="--")
    ax.axhline(h / 2, color="#555", lw=0.8, ls="--")
    for r, (x, y) in {"r0": (0, 0), "r1": (w / 2, 0), "r2": (0, h / 2), "r3": (w / 2, h / 2)}.items():
        ax.text(x + 8, y + 8, r, va="top", fontsize=9, color="#333")
    for oid, o in scene["scene_graph"]["objects"].items():
        x0, y0, x1, y1 = o["bbox"]
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="#b8432d", lw=1.6))
        if labels:
            ax.text(x0, y0 - 6, oid, color="#b8432d", fontsize=11, weight="bold")
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=11)
    return ax


_COLUMN = {"r0": 0, "r2": 0, "r1": 1, "r3": 1}
_ROW = {"r0": 0, "r1": 0, "r2": 1, "r3": 1}


def _order(objs, relations, group, direction):
    """Position (0..m-1) of each object among objects sharing its column/row.

    In LogicVal's background program, left/right between two objects in the
    same column (and front/behind in the same row) is a free choice of the
    solver; it is a strict total order, so counting works.
    """
    pos = {}
    for i, o in objs.items():
        peers = [j for j, p in objs.items() if j != i and group[p["region"]] == group[o["region"]]]
        pos[i] = sum(1 for r in relations if r["direction"] == direction
                     and str(r["from"]) == i and str(r["to"]) in peers)
    return pos


def draw_model(scene: dict, ax=None, title: str | None = None):
    """Draw a scene that clingo constructed (output of LogicVal's format_scene).

    Each object sits in its region. Where the answer set orders two objects
    that share a column (left/right) or a row (front/behind), the drawing
    follows that order. Metal objects get a
    white highlight.
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse

    ax = ax or plt.subplots(figsize=(4, 4))[1]
    ax.set_xlim(0, 2), ax.set_ylim(2, 0), ax.set_aspect("equal")
    ax.axvline(1, color="#999", lw=0.8), ax.axhline(1, color="#999", lw=0.8)
    origin = {"r0": (0, 0), "r1": (1, 0), "r2": (0, 1), "r3": (1, 1)}
    for r, (x, y) in origin.items():
        ax.text(x + 0.04, y + 0.04, r, va="top", fontsize=8, color="#666")
    objs, rels = scene["objects"], scene["relations"]
    right_of = _order(objs, rels, _COLUMN, "right")   # how many column peers it is right of
    front_of = _order(objs, rels, _ROW, "front")      # how many row peers it is in front of
    for i, o in objs.items():
        ox, oy = origin[o["region"]]
        m_col = sum(1 for p in objs.values() if _COLUMN[p["region"]] == _COLUMN[o["region"]])
        m_row = sum(1 for p in objs.values() if _ROW[p["region"]] == _ROW[o["region"]])
        cx = ox + 0.18 + 0.64 * right_of[i] / max(m_col - 1, 1) if m_col > 1 else ox + 0.5
        cy = oy + 0.26 + 0.42 * front_of[i] / max(m_row - 1, 1) if m_row > 1 else oy + 0.55
        c, s = COLORS.get(o.get("color"), "#999"), 0.1
        kw = dict(fc=c, ec="#222", lw=1.2)
        if o.get("shape") == "cube":
            ax.add_patch(plt.Rectangle((cx - s, cy - s), 2 * s, 2 * s, **kw))
        elif o.get("shape") == "sphere":
            ax.add_patch(plt.Circle((cx, cy), s, **kw))
        else:  # cylinder
            ax.add_patch(plt.Rectangle((cx - 0.8 * s, cy - s), 1.6 * s, 2 * s, **kw))
            ax.add_patch(Ellipse((cx, cy - s), 1.6 * s, 0.5 * s, **kw))
        if o.get("material") == "metal":
            ax.add_patch(plt.Circle((cx - 0.4 * s, cy - 0.4 * s), 0.25 * s, fc="white", ec="none", alpha=0.85))
        ax.text(cx, cy + s + 0.06, i, ha="center", va="top", fontsize=9)
    ax.set_xticks([]), ax.set_yticks([])
    if title:
        ax.set_title(title, fontsize=10)
    return ax
