# SwarmLab

[![Benchmark tests](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml/badge.svg)](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml)

SwarmLab tests whether a second local model can fix a coding task that the first model missed. It records each attempt, measures inference time and checks answers against examples withheld from the models.

**v1.0 runs in Python 3.11+ with the standard library.** The default command replays real model outputs offline. It needs no model download, Node installation or API key.

## Try it

From the repository root, run the following commands.

```sh
python3 -m swarmlab
python3 -m swarmlab python --explain heartbeat
python3 -m unittest tests.test_python_track
```

Start with `heartbeat`. The task asks how many seconds remain until the next strictly later multiple of 45. At 90 seconds the answer is 45. Both public examples avoid exact multiples, so an incorrect formula can pass both and still fail the hidden checks.

## The Python experiment

Eight new tasks cover billing, scheduling and integer arithmetic. Each has two public examples and five hidden checks. The tasks were committed before model collection. This changes both the tasks and output language from the [earlier JavaScript experiments](docs/routing.md), so scores across tracks are not directly comparable.

1. Give Qwen3 8B and Llama 3.2 the same task description and two examples. Record both drafts for comparison.
2. If Qwen passes both examples, the router selects it immediately. Otherwise try the independent Llama draft.
3. If neither passes, give Qwen one repair using only its own public failures.
4. Compare the selected answers with Qwen alone using the same repair allowance. Report hidden checks, tasks passing all seven cases, calls, tokens and request times.

Each policy is charged only for the calls it would use. Request times exclude server startup and grading. Running both models for the comparison costs more than the sum shown for any single policy.

### Results from one local run

| Policy | Solved | Hidden checks | Calls | Request time |
| --- | ---: | ---: | ---: | ---: |
| Qwen3 8B with repair | 2/8 | 20/40 | 13 | 198.5 s |
| Qwen → Llama → Qwen repair | 2/8 | 20/40 | 18 | 221.7 s |
| Llama 3.2 draft only | 0/8 | 6/40 | 8 | 31.6 s |

**Qwen alone was more efficient on these tasks.** None of the five fallback attempts passed both public examples. The router spent another 23.2 seconds for the same score. The earlier gain on JavaScript functions did not carry over to this small Python experiment. [Inspect the recorded answers](benchmarks/v10) or replay them locally.

The Mac ran each model sequentially on CPU with temperature zero and a 120-token output cap. To grade the math consistently, the parser accepts a single surrounding pair of Markdown backticks after several Llama drafts used that formatting. Raw responses are preserved.

## Read the code

| Start here | What to look for |
| --- | --- |
| [formulas.py](swarmlab/formulas.py) | The eight prompts and their expected answers |
| [python_track.py](swarmlab/python_track.py) | Prompt construction, local model calls and offline replay |
| [integer_math.py](swarmlab/integer_math.py) | How the grader interprets a small subset of Python |
| [cascade.py](swarmlab/cascade.py) | The selection rule in `choose` |
| [test_python_track.py](tests/test_python_track.py) | Independent reference formulas, output limits and replay checks |

The grader supports one expression with integer input `x`, arithmetic, comparisons, conditional expressions, `min`, `max` and `abs`. It strips surrounding Markdown backticks and walks a bounded syntax tree. It never calls Python's `eval` or `exec` on model text. Unsupported syntax and non-integer outputs fail. The test measures constrained expression generation, not unrestricted Python programming.

## Run the models locally

On macOS install Ollama.app with its bundled CPU server. Pull the models once, then run the paired experiment.

```sh
ollama pull qwen3:8b
ollama pull llama3.2
python3 -m swarmlab python --live
```

One server runs at a time on loopback port 18472. The command prints a new folder under `runs/`. Regrade it with `python3 -m swarmlab python --folder runs/python.NAME` using the printed name. Add `--json` to export replay results.

## Optional dashboard and JavaScript track

The React dashboard shows archived Python results alongside earlier experiments. FastAPI serves the dashboard. Node 24 and QuickJS run the JavaScript grading tests.

```sh
npm ci --ignore-scripts
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests
npm test
npm run dashboard
```

Open [the dashboard](http://127.0.0.1:8040). See [earlier experiments](docs/experiments.md) for the task manager, multi-agent pilot and model comparisons. Run `python3 scripts/source_mix.py` in a Git checkout for a byte count that includes tests, JSX and HTML templates. Generated HTML reports are [release downloads](https://github.com/brandonvela/SwarmLab/releases/tag/v1.0.0). JSON data, documentation text, dependencies and configuration are outside that count.
