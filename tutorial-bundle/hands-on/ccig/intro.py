"""Part 1 (Session 0): judge generated images by eye, then compare with human verdicts.

Images and verdicts come from the LogicVal paper (Fig. 1 and Fig. 7): five
prompts, each rendered by GPT-Image-2, Gemini-3-Pro-Image, FLUX.1-dev and
Qwen-Image. Models are hidden behind the letters A-D while you guess.
Needs only matplotlib and Pillow: no solver, no GPU.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "intro"
_D = json.loads((DATA / "rounds.json").read_text(encoding="utf-8"))
ROUNDS = _D["rounds"]
LETTERS = "ABCD"


def _order(r: dict) -> list[dict]:
    """Images of round r in a fixed shuffled order, so letters do not reveal the model."""
    imgs = list(r["images"])
    random.Random(1000 + r["round"]).shuffle(imgs)
    return imgs


def _imshow(ax, file):
    from PIL import Image

    ax.imshow(Image.open(DATA / file))
    ax.set_xticks([]), ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#c9ced6")


def _wrap(text: str, width: int = 110) -> str:
    import textwrap

    return "\n".join(textwrap.wrap(text, width))


def show_running_example():
    import matplotlib.pyplot as plt

    ex = _D["running_example"]
    print(_wrap(_D["preamble"]), "\n")
    print(f"Prompt ({ex['n_objects']} objects): {ex['prompt']}")
    fig, ax = plt.subplots(figsize=(7, 4))
    _imshow(ax, ex["file"])
    ax.set_title(f"Running example · {ex['model']}", fontsize=10)
    plt.show()


def show_round(k: int):
    """Prompt k (1-5) and its four images, labelled A-D."""
    import matplotlib.pyplot as plt

    r = ROUNDS[k - 1]
    n = int(r["kind"][0])
    print(f"Round {k} · {r['n_objects']} objects · {n} constraint{'s' if n > 1 else ''}")
    print(_wrap("Prompt: " + r["prompt"]))
    fig, axs = plt.subplots(1, 4, figsize=(16, 3.4))
    for ax, letter, img in zip(axs, LETTERS, _order(r)):
        _imshow(ax, img["file"])
        ax.set_title(letter, fontsize=13, weight="bold")
    plt.tight_layout()
    plt.show()


def _parse(guess: str) -> list[bool | None]:
    marks = [c for c in guess.lower() if c in "✓✗yn10"]
    return [None if i >= len(marks) else marks[i] in "✓y1" for i in range(4)]


def reveal(guesses: dict[int, str]):
    """Compare your guesses with the human verdicts, round by round."""
    right = total = 0
    for r in ROUNDS:
        g = _parse(guesses.get(r["round"], ""))
        print(f"\nRound {r['round']}: {_wrap(r['prompt'], 100)}")
        for letter, img, mine in zip(LETTERS, _order(r), g):
            truth = img["verdict"] == "✓"
            mark = "" if mine is None else ("  ← you agree" if mine == truth else "  ← you said " + ("✓" if mine else "✗"))
            right += mine == truth
            total += mine is not None
            why = f" ({img['reason']})" if img["reason"] else ""
            print(f"  {letter}  {img['model']:<20} {img['verdict']}{why}{mark}")
    if total:
        print(f"\nYou agreed with the human annotators on {right} of {total} images.")


def tally():
    """Satisfied prompts per model on these five rounds."""
    import matplotlib.pyplot as plt

    models = [i["model"] for i in ROUNDS[0]["images"]]
    ok = [sum(r["images"][m]["verdict"] == "✓" for r in ROUNDS) for m in range(len(models))]
    fig, ax = plt.subplots(figsize=(6, 2.4))
    ax.barh(models, ok, color=["#b8432d" if v == max(ok) else "#8c95a3" for v in ok])
    for y, v in enumerate(ok):
        ax.text(v + 0.08, y, f"{v}/{len(ROUNDS)}", va="center", fontsize=10)
    ax.set_xlim(0, len(ROUNDS) + 0.8), ax.invert_yaxis(), ax.set_xticks([])
    for s in ("top", "right", "bottom"):
        ax.spines[s].set_visible(False)
    ax.set_title("Prompts satisfied, on these five examples", fontsize=10, loc="left")
    plt.show()
    print("On the whole benchmark (LogicVal, 2026):")
    for what, value in _D["headline"]:
        print(f"  {value:<10} {what}")
