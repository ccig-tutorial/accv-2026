"""Thin bridge to the LogicVal code base (github.com/ccig-tutorial/logicval).

The tutorial never copies LogicVal code: it imports it. LogicVal is a set of
sibling pipelines, each a ``src`` package run from its own folder, so two of
them cannot simply be put on ``sys.path`` together. This module loads them
under distinct package names instead:

    lvgen   <- ccig-dataset-gen/src    (templates, verbalizer, background ASP, clingo wrapper)
    lveval  <- ccig-evaluation/src     (perception, scene graphs, metrics)

It also makes sure a ``clingo`` command exists, because LogicVal's ``solve()``
calls the clingo executable, and ``pip install clingo`` only installs the
Python module.
"""
from __future__ import annotations

import importlib
import importlib.util
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

_SEARCH = ("logicval", "../logicval", "../../logicval", "../../../logicval", "../../../../logicval",
           "../../../../../logicval", "/content/logicval")


def find_logicval() -> Path:
    """Locate a LogicVal checkout: $CCIG_LOGICVAL, then a few usual places."""
    candidates = [os.environ.get("CCIG_LOGICVAL")] + list(_SEARCH)
    for c in candidates:
        if c and (Path(c) / "ccig-dataset-gen" / "src").is_dir():
            return Path(c).resolve()
    raise FileNotFoundError(
        "LogicVal not found. Clone it next to this notebook "
        "(git clone https://github.com/ccig-tutorial/logicval) "
        "or set CCIG_LOGICVAL to its folder."
    )


def ensure_clingo_cli() -> str:
    """Return a working clingo command, creating a small shim if needed."""
    found = shutil.which("clingo")
    if found:
        return found
    importlib.import_module("clingo")  # raises if `pip install clingo` was skipped
    bindir = Path(tempfile.gettempdir()) / "ccig-bin"
    bindir.mkdir(exist_ok=True)
    shim = bindir / "clingo"
    shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m clingo "$@"\n')
    shim.chmod(shim.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    os.environ["PATH"] = f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"
    return str(shim)


def _alias(name: str, folder: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, folder / "__init__.py", submodule_search_locations=[str(folder)]
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load(root: str | Path | None = None):
    """Import LogicVal's pipelines as ``lvgen`` and ``lveval`` and return the root."""
    root = Path(root).resolve() if root else find_logicval()
    ensure_clingo_cli()
    _alias("lvgen", root / "ccig-dataset-gen" / "src")
    _alias("lveval", root / "ccig-evaluation" / "src")
    return root
