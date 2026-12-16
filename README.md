# SwarmLab

[![Benchmark tests](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml/badge.svg)](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml)

SwarmLab is a Python lab for comparing local coding models. It records drafts, retries failed examples and checks generated JavaScript in a separate QuickJS runtime. The included experiments compare Llama 3.2 and Qwen3 8B.

## Start with Python

With Python 3.11+ and Node 24 installed, run these commands from the repository root. The first command replays recorded routing decisions without downloading any model or installing dependencies.

```sh
python3 -m swarmlab cascade
npm ci --ignore-scripts
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests
npm test
npm run dashboard
```

Open [the dashboard](http://127.0.0.1:8040). For live trials on macOS, install Ollama.app, run `ollama pull llama3.2` and `ollama pull qwen3:8b`, then run `python3 -m swarmlab trial`. The launcher uses the bundled CPU server on port 18472 and runs one model at a time.

### Follow one task through the code

1. Open [tasks.py](swarmlab/tasks.py) and find `dedupe`. Its reference answer keeps the first occurrence of each value. The [test data](benchmarks/tasks.json) holds two public examples and five hidden checks per task.
2. Read `evaluate` in [bench.py](swarmlab/bench.py) to see what the model receives and when a repair is allowed.
3. Read `choose` in [cascade.py](swarmlab/cascade.py) to see how SwarmLab chooses a model. [test_cascade.py](tests/test_cascade.py) checks that hidden scores cannot influence the decision.
4. Run `python3 -m swarmlab.reports replay` to grade the archived code again.

| Folder | Contents |
| --- | --- |
| [swarmlab](swarmlab) | Python CLI, model management, agents, routing and reports |
| [tests](tests) | Python tests for the backend and dashboard |
| [benchmarks](benchmarks) | Frozen examples, model answers and timings |
| [sandbox](sandbox) | JavaScript execution limits and grader tests |
| [web](web) | React dashboard and HTML templates served by [FastAPI](dashboard.py) |
| [project](project) | Python project generator and runnable task manager |
| [scripts](scripts) | macOS launchers |
| [docs](docs/experiments.md) | Earlier experiments, limitations and reports |

## v0.9 · Can a second model rescue a failed draft?

The [Python router](swarmlab/cascade.py) starts with Qwen3 8B. If either public example fails, Llama 3.2 gets an independent attempt with the same prompt. A passing Llama draft replaces the failed answer. If both drafts fail, Qwen gets one repair using its original public failures. Only public examples affect selection. This policy requires runnable examples and applies to function benchmarks.

| Policy | Tasks solved | Hidden checks | Calls | Tokens | Inference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen with one repair | 14/20 | 84/100 | 24 | 4,804 | 184.7 s |
| v0.8 router | 13/20 | 83/100 | 28 | 5,594 | 190.1 s |
| v0.9 router | 16/20 | 92/100 | 26 | 4,947 | 184.4 s |

[Replaying the same archived responses](benchmarks/v09/replay.json) keeps model variation out of the comparison. Sixteen Qwen drafts passed immediately. Llama rescued `dedupe` and `rotate`, adding four checks each. On `balances` and `duration`, both drafts failed and the router still paid for a Qwen repair.

I designed the rule after inspecting these results. [Five additional inputs per task](swarmlab/audit_routes.py) gave the selected programs [88/100 versus 78/100](benchmarks/v09/extra-inputs.json). These inputs test the same tasks and the same saved programs. An evaluation on unseen tasks is still needed.

In a [fresh five-task Mac comparison](benchmarks/v09/live/report.json), the router solved 3/5 tasks (17/25 checks, 12 calls, 249.4 s of inference). Qwen alone solved 2/5 (13/25 checks, 9 calls, 236.9 s). Only `rotate` improved. Llama failed the public examples on `dedupe` this time. Four tasks were deliberately chosen for earlier Qwen failures and `slug` was the control. This sample overrepresents failures.

The 0.34-second inference difference is too small to claim a speedup. Live routing can start Qwen twice and Llama once. The comparison charges each policy for its own calls, shares identical drafts and repairs, and omits startup and grading. Tokens use each model's tokenizer.

### Reproduce the comparison

```sh
python3 -m swarmlab cascade                          # replay without model downloads
python3 -m swarmlab.audit_routes                     # additional cases, requires npm ci
python3 -m swarmlab cascade --live                    # run the router on all 20
python3 -m swarmlab cascade --compare dedupe balances duration rotate slug
```

With `--compare`, SwarmLab collects Qwen's baseline repairs even when the router would skip them. Only failed Qwen drafts trigger Llama calls. Each live batch gets a separate folder under `runs/`. Use `python3 -m swarmlab route` for the original v0.8 policy.

## v0.8 · When should a smaller model go first?

[The Python router](swarmlab/router.py) chooses a starting model for each coding task. The first replay favored **Qwen alone** over the router for both accuracy and inference time. Routing remains an opt-in experiment.

| Policy | Fully solved | Hidden checks | Calls | Recorded inference |
| --- | ---: | ---: | ---: | ---: |
| Llama 3.2 alone | 4/20 | 33/100 | 34 | 128.0 s |
| Qwen3 8B alone | 14/20 | 84/100 | 24 | 184.7 s |
| Always try Llama before Qwen | 14/20 | 88/100 | 36 | 197.2 s |
| Adaptive router | 13/20 | 83/100 | 28 | 190.1 s |

[Replay data](benchmarks/v08/replay.json) uses the same v0.4 traces for all four policies. The router tried Llama on six tasks and escalated four. The replay sums recorded request times and excludes server startup. These are exploratory results from a small, previously inspected benchmark.

### Decision rule

1. Exclude the target task. Find five neighbors by absolute difference in specification length, adding a 60-character penalty for a different first input shape. These features approximate difficulty.
2. Estimate direct Qwen time from its mean total call time on the neighbors. Estimate Llama-first time as mean Llama draft time plus its public failure rate times direct Qwen time.
3. Start with Llama only if its estimated route is faster and its first-attempt public pass count trails Qwen by at most one. A failed public example triggers a fresh Qwen attempt. Qwen gets one repair on public failure. Single-model baselines each allow one repair.
4. Score the selected answer on hidden checks. Hidden results never enter the decision. Live runs group calls by model to load each server at most once.

### Try it

After installing the dependencies below, run from the repository root.

```sh
npm run route                              # offline replay → runs/routing.json
npm run route -- --live singleton median slug
npm run dashboard                          # inspect the two archived runs
```

Omit task names after `--live` to run all 20 locally. New live traces, plans and timing reports stay under `runs/route.*`. The dashboard includes the [recorded three-task Mac run](benchmarks/v08/live/report.json). All three tasks passed (15/15 hidden checks, four calls, 56.9 s of inference). Qwen recovered median after Llama missed both public examples. These three paths do not estimate overall accuracy.
