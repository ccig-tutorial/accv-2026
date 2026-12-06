"""Small helpers around LogicVal's clingo wrapper: check, explain, construct, conflict.

All solving goes through LogicVal's own ``solve()`` (ccig-dataset-gen); this
module only builds programs and reads the answer sets.
"""
from __future__ import annotations

import itertools
import re

from . import logicval

logicval.load()
from lvgen.common.verbalize import verbalize  # noqa: E402,F401  (re-exported)
from lvgen.eval_dataset_gen.domain import background_asp  # noqa: E402
from lvgen.eval_dataset_gen.instantiate import apply_assignment, load_template  # noqa: E402
from lvgen.eval_dataset_gen.solve import format_scene, solve  # noqa: E402

from .logicval import find_logicval  # noqa: E402

TEMPLATES = find_logicval() / "ccig-dataset-gen" / "src" / "eval_dataset_gen" / "constraint_templates"


def _text(rule) -> str:
    return rule if isinstance(rule, str) else "\n".join(rule)


def template(name: str) -> tuple[str, str]:
    """(description, ASP text with placeholders) of a LogicVal template, e.g. 'C6_1prop'."""
    return load_template(TEMPLATES / f"{name}.txt")


def instantiate(name: str, assignment: dict[str, str]) -> dict:
    """Fill a LogicVal template: returns {'rule', 'short', 'medium', 'long'}."""
    _, text = template(name)
    rule = apply_assignment("clevr", text, assignment)
    nl = verbalize(name, assignment)
    return {"rule": rule, **{k: nl[k] for k in ("short", "medium", "long")}}


def status(program: str) -> str:
    return solve(program, n_models=1, time_limit=10)[0]


def satisfied(facts: str, rule) -> bool:
    """Does the scene described by `facts` satisfy the constraint `rule`?"""
    st = status(facts + "\n" + _text(rule))
    if st not in ("SAT", "UNSAT"):
        raise RuntimeError(f"clingo returned {st}: check the rule's syntax")
    return st == "SAT"


# ── explanations ─────────────────────────────────────────────────────────────

_COUNT = re.compile(r"#count\s*\{([^:}]*):([^}]*)\}")
_VAR = re.compile(r"(?<![\w'])([A-Z][A-Za-z0-9_]*)")


def _statements(rule: str) -> list[str]:
    rule = re.sub(r"%[^\n]*", "", rule)
    return [s.strip() for s in re.split(r"\.(?=\s|$)", rule) if s.strip()]


def _outer_text(body: str) -> str:
    """The statement with everything inside {...} blanked out."""
    flat, depth = [], 0
    for ch in body:
        depth += ch == "{"
        flat.append(ch if depth == 0 else " ")
        depth -= ch == "}"
    return "".join(flat)


def _outer_vars(body: str) -> list[str]:
    seen = []
    for v in _VAR.findall(_outer_text(body)):
        if v not in seen:
            seen.append(v)
    return seen


def explain(facts: str, rule) -> list[dict]:
    """Which parts of `rule` fail on this scene, and for which objects.

    Every integrity constraint ``:- body.`` becomes ``ccig_violated_k(Vars) :- body.``
    and every helper rule ``head :- body.`` also gets a ``ccig_why_k(Vars)`` twin,
    so one answer set lists each violation together with the variable bindings
    that cause it. For a counting constraint (``#count{X : ...}``), the objects
    that were counted are recorded too (``ccig_counted_k(X)``).
    """
    stmts, program, info = _statements(_text(rule)), [facts], {}
    for k, st in enumerate(stmts):
        if st.startswith(":-"):
            body = st[2:].strip()
            vs = _outer_vars(body)
            program.append(f"ccig_violated_{k}({', '.join(vs)}) :- {body}." if vs else f"ccig_violated_{k} :- {body}.")
            info[f"ccig_violated_{k}"] = ("violated", st, vs)
            for j, (terms, elem_body) in enumerate(_COUNT.findall(body)):
                tv = [t.strip() for t in terms.split(",") if t.strip()]
                program.append(f"ccig_counted_{k}_{j}({', '.join(tv)}) :- {elem_body.strip()}.")
                info[f"ccig_counted_{k}_{j}"] = (f"counted {k}", st, tv)
        else:
            program.append(st + ".")
            if ":-" in st:
                head, body = st.split(":-", 1)
                vs = _outer_vars(st)
                program.append(f"ccig_why_{k}({', '.join(vs)}) :- {body.strip()}." if vs else f"ccig_why_{k} :- {body.strip()}.")
                info[f"ccig_why_{k}"] = ("derived " + head.strip(), st, vs)
    st, models = solve("\n".join(program), n_models=1, time_limit=10)
    out = []
    for atom in (models[0] if models else []):
        name = atom.split("(")[0]
        if name in info:
            kind, stmt, vs = info[name]
            args = re.findall(r"[\w]+", atom[len(name):])
            out.append({"kind": kind, "statement": stmt, "bindings": dict(zip(vs, args))})
    return out


# ── construction and conflicts ───────────────────────────────────────────────

def construct(rule, n_objects: int = 4, n_models: int = 2, seed: int | None = None):
    """Ask clingo for scenes with `n_objects` objects that satisfy `rule`.

    Returns (status, [scene, ...]) with scenes in LogicVal's format_scene shape.
    By default this calls LogicVal's solve(), which returns the first answer
    sets clingo finds (often similar). With `seed`, clingo is run with random
    choices instead, giving one varied answer set per seed (seed, seed+1, ...).
    """
    program = background_asp("clevr", n_objects) + "\n" + _text(rule)
    if seed is None:
        st, models = solve(program, n_models=n_models, time_limit=20)
        return st, [format_scene(m) for m in models]
    import clingo

    scenes_out, st = [], "UNSAT"
    for k in range(n_models):
        ctl = clingo.Control(["--models=1", "--rand-freq=0.5", "--sign-def=rnd", f"--seed={seed + k}"])
        ctl.add("base", [], program)
        ctl.ground([("base", [])])
        with ctl.solve(yield_=True) as handle:
            for m in handle:
                st = "SAT"
                scenes_out.append(format_scene([str(a) for a in m.symbols(shown=True)]))
                break
    return st, scenes_out


def smallest_conflict(constraints: dict[str, str], n_objects: int = 4):
    """Smallest set of named constraints that no scene can satisfy together (None if all fit)."""
    names = list(constraints)
    for size in range(1, len(names) + 1):
        for subset in itertools.combinations(names, size):
            st, _ = construct("\n".join(constraints[n] for n in subset), n_objects, 1)
            if st == "UNSAT":
                return list(subset)
    return None


def why(scene_graph: dict, rule) -> None:
    """Print whether a scene satisfies `rule` and, if not, which objects break it."""
    from .scenes import describe, facts

    def show(e):
        objvars = set(re.findall(r"(?<![\w])object\((\w+)\)", _outer_text(e["statement"])))
        return ", ".join(f"{v} = {describe(scene_graph, o) if v in objvars else o}" for v, o in e["bindings"].items())

    f = facts(scene_graph)
    if satisfied(f, rule):
        print("✓ satisfied")
        return
    expl = explain(f, rule)
    for e in [e for e in expl if e["kind"] == "violated"]:
        print(f"✗ violated:  {e['statement']}" + (f"\n             for {show(e)}" if e["bindings"] else ""))
        counted = [c for c in expl if c["kind"].startswith("counted") and c["statement"] == e["statement"]]
        if counted:
            objs = [describe(scene_graph, o) for c in counted for o in c["bindings"].values()]
            print(f"  counted {len(objs)}: " + "; ".join(objs))
    for e in [e for e in expl if e["kind"].startswith("derived") and e["bindings"]]:
        print(f"  because {e['kind'][len('derived '):]} holds for {show(e)}")
