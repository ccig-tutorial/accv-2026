"""Auto-grader for the Notebook 1 exercise.

Each answer is an ASP constraint. It is compared with a reference encoding on
a fixed set of hidden scenes: the answer is correct when it accepts exactly
the scenes the reference accepts. Scenes are random CLEVR-style layouts with
pixel boxes, turned into facts by LogicVal's ``build_scene_facts`` (the same
facts the notebook uses everywhere else).
"""
from __future__ import annotations

import base64
import random

from .scenes import facts

EXERCISES = {
    "E1": "There is at least one red sphere.",
    "E2": "No cube is made of metal.",
    "E3": "Every cylinder has a sphere somewhere to its left.",
    "E4": "Exactly two objects are in region r3.",
    "E5": "There are more spheres than cubes.",
}

# Reference encodings, lightly hidden so the answers are not in plain sight.
_REF = {
    "E1": "Oi0gI2NvdW50e1g6IG9iamVjdChYKSwgaGFzUHJvcGVydHkoWCxjb2xvcixyZWQpLCBoYXNQcm9wZXJ0eShYLHNoYXBlLHNwaGVyZSl9ID0gMC4=",
    "E2": "Oi0gb2JqZWN0KFgpLCBoYXNQcm9wZXJ0eShYLHNoYXBlLGN1YmUpLCBoYXNQcm9wZXJ0eShYLG1hdGVyaWFsLG1ldGFsKS4=",
    "E3": "Oi0gb2JqZWN0KFgpLCBoYXNQcm9wZXJ0eShYLHNoYXBlLGN5bGluZGVyKSwgI2NvdW50e1k6IG9iamVjdChZKSwgaGFzUHJvcGVydHkoWSxzaGFwZSxzcGhlcmUpLCBoYXNSZWxhdGlvbnNoaXAoWSxYLGxlZnQpfSA9IDAu",
    "E4": "Oi0gI2NvdW50e1g6IG9iamVjdChYKSwgaGFzUHJvcGVydHkoWCxyZWdpb24scjMpfSAhPSAyLg==",
    "E5": "bnNwaGVyZXMoTikgOi0gTiA9ICNjb3VudHtYOiBvYmplY3QoWCksIGhhc1Byb3BlcnR5KFgsc2hhcGUsc3BoZXJlKX0uCm5jdWJlcyhNKSA6LSBNID0gI2NvdW50e1g6IG9iamVjdChYKSwgaGFzUHJvcGVydHkoWCxzaGFwZSxjdWJlKX0uCjotIG5zcGhlcmVzKE4pLCBuY3ViZXMoTSksIE4gPD0gTS4=",
}

_SHAPES = ["cube", "sphere", "cylinder"]
_COLORS = ["gray", "red", "blue", "green", "brown", "purple", "cyan", "yellow"]


def _reference(name: str) -> str:
    return base64.b64decode(_REF[name]).decode()


def hidden_scenes(n: int = 60, seed: int = 2026) -> list[dict]:
    """Random 3-6 object scenes on a 480x320 canvas, weighted toward red spheres,
    cubes and cylinders so every exercise has both kinds of scene."""
    rng = random.Random(seed)
    scenes = []
    for _ in range(n):
        objs = {}
        for i in range(rng.randint(3, 6)):
            cx, cy = rng.uniform(30, 450), rng.uniform(30, 290)
            r = rng.uniform(12, 28)
            objs[str(i)] = {
                "shape": rng.choice(_SHAPES),
                "color": rng.choice(["red"] * 3 + _COLORS),
                "material": rng.choice(["rubber", "metal"]),
                "region": "r" + str((cx >= 240) + 2 * (cy >= 160)),
                "bbox": [cx - r, cy - r, cx + r, cy + r],
            }
        scenes.append({"objects": objs})
    return scenes


def _verdict(fact_text: str, rule: str) -> tuple[bool | None, str]:
    """(satisfied?, error message) using the clingo Python API, so syntax errors are readable."""
    import clingo

    messages: list[str] = []
    ctl = clingo.Control(["--models=1"], logger=lambda code, msg: messages.append(msg))
    try:
        ctl.add("base", [], fact_text + "\n" + rule)
        ctl.ground([("base", [])])
    except RuntimeError:
        import re
        offset = fact_text.count("\n") + 1
        msg = "\n".join(messages) or "clingo could not parse the rule"
        msg = re.sub(r"<block>:(\d+):", lambda m: f"your rule, line {int(m.group(1)) - offset}:", msg)
        return None, msg
    return ctl.solve().satisfiable, ""


def check(name: str, rule: str, verbose: bool = True) -> bool:
    """Grade one exercise answer. Prints a short report; returns True if correct."""
    if not rule or "TODO" in rule:
        print(f"{name}: not answered yet")
        return False
    ref = _reference(name)
    scenes = hidden_scenes()
    wrong = []
    for k, sc in enumerate(scenes):
        f = facts(sc)
        mine, err = _verdict(f, rule)
        if err:
            print(f"{name}: clingo error\n{err.strip()}")
            return False
        if mine != _verdict(f, ref)[0]:
            wrong.append((k, sc, mine))
    ok = not wrong
    print(f"{name}: {'correct' if ok else 'not yet'} — {len(scenes) - len(wrong)}/{len(scenes)} hidden scenes agree"
          f"  ({EXERCISES[name]})")
    if wrong and verbose:
        k, sc, mine = wrong[0]
        objs = ", ".join(f"{i}: {o['color']} {o['material']} {o['shape']} in {o['region']}" for i, o in sc["objects"].items())
        print(f"   first disagreement, scene {k}: your rule says {'satisfied' if mine else 'violated'}, "
              f"but it should be {'violated' if mine else 'satisfied'}.\n   objects: {objs}")
    return ok


def check_all(answers: dict[str, str]) -> int:
    score = sum(check(n, answers.get(n, "")) for n in EXERCISES)
    print(f"\nScore: {score}/{len(EXERCISES)}")
    return score
