# Hands-on

One 60-minute hands-on session after the talks, in five parts that follow the five sessions and share one running example from LogicVal: *"There must be at least one blue object. Some green object is to the right of every blue object."* (5 objects).

Each part runs in Colab (the first cell installs and clones what it needs) or locally with `logicval` cloned next to `accv-2026`. Parts with exercises also have a solved version in `notebooks/solutions/`. `ccig/` holds the helper code the notebooks import, `data/` the images and labels they use.

| Part | Session | Notebook | Time | Compute | Open |
|---|---|---|---|---|---|
| 0 | before the day | [Setup: install clingo and test the solver](notebooks/nb0_setup.ipynb) | 5 min | CPU | [Colab](https://colab.research.google.com/github/ccig-tutorial/accv-2026/blob/main/tutorial-bundle/hands-on/notebooks/nb0_setup.ipynb) |
| 1 | S0 · Motivation | [Spot the error](notebooks/nb1_intro.ipynb) | 3 min | CPU | [Colab](https://colab.research.google.com/github/ccig-tutorial/accv-2026/blob/main/tutorial-bundle/hands-on/notebooks/nb1_intro.ipynb) |
| 2 | S1 · ASP constraints | [Constraints in ASP](notebooks/nb2_asp.ipynb) | 15 min | CPU | [Colab](https://colab.research.google.com/github/ccig-tutorial/accv-2026/blob/main/tutorial-bundle/hands-on/notebooks/nb2_asp.ipynb) |
| 3 | S2 · Text-to-image models | Before and after fine-tuning *(in preparation)* | 15 min | cached images | |
| 4 | S3 · Conditioning and evaluation | Perception and metrics *(draft: [nb4_perception](notebooks/nb4_perception.ipynb))* | 12 min | GPU or cached | |
| 5 | S4 · Neuro-symbolic future | Solver in the loop *(in preparation)* | 10 min | CPU, cached images | |

Local setup:

```bash
git clone https://github.com/ccig-tutorial/accv-2026
git clone https://github.com/ccig-tutorial/logicval
pip install -r accv-2026/tutorial-bundle/hands-on/requirements.txt jupyter
jupyter lab accv-2026/tutorial-bundle/hands-on/notebooks
```

## Refreshing the perception cache (part 4)

Without a GPU, part 4 loads `data/perception/perception_cache.json`. To create or refresh it, run LogicVal's perception (Grounding DINO + CLIP) once on a GPU machine, from `tutorial-bundle/hands-on/`:

```bash
CCIG_LOGICVAL=../../../logicval python -m ccig.perceive data/perception/scenes.json --out data/perception/perception_cache.json
```
