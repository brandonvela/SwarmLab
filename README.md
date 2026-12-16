# SwarmLab

[![Benchmark tests](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml/badge.svg)](https://github.com/brandonvela/SwarmLab/actions/workflows/test.yml)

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

## v0.7 · Python benchmark backend

SwarmLab runs local coding experiments and measures whether a second attempt fixes mistakes. Python manages inference and experiment decisions. React displays live results through FastAPI. JavaScript task definitions and the QuickJS grader keep the same execution environment across versions.

| Component | Responsibility |
| --- | --- |
| [Model manager](swarmlab/models.py) | Resolve Ollama weights, start one CPU server, wait for readiness, time requests and stop the process on exit |
| [Benchmark runner](swarmlab/bench.py) | Send public examples, request one repair on failure, grade hidden cases and atomically save traces |
| [Agent pilot](swarmlab/agents.py) | Validate Llama inputs, ask Qwen to plan and review, reject patches that fail visible tests |
| [Project generator](project/generate.py) | Generate and verify two cooperating task manager modules |
| [Grading bridge](swarmlab/bridge.mjs) | Pass JSON between Python and the JavaScript reference functions and sandbox |

### Reproduce the migration check

Use Python 3.11+ and Node 24 from the repository root. These checks run offline after installation. They feed recorded model responses back through the Python pipeline and compare the complete traces for 40 model/task pairs and three agent tasks.

```sh
npm ci --ignore-scripts
python3 -m unittest swarmlab.test_backend
npm test
```

### Run live on macOS

Install Ollama.app and pull both models first. The default server is bundled with Ollama.app. Set `LLAMA_SERVER` or `OLLAMA_MODELS` to override its executable or weights directory. Run one experiment at a time on port 18472. For the dashboard, install `requirements.txt` and start `npm run dashboard` in another terminal.

```sh
ollama pull llama3.2
ollama pull qwen3:8b
python3 -m swarmlab trial       # 20 tasks per model
python3 -m swarmlab agents      # three collaborative tasks
python3 -m swarmlab functions   # original four-task comparison
```

The existing npm commands call the Python backend. The archived scores below come from earlier trials.

### Live smoke test · dedupe

Both models treated a flat array of numbers as nested data. For input `[2,3,2]`, Llama returned `[2]` and Qwen raised an exception. The Python runner requested one repair from each model. Neither improved on the five hidden checks. [Llama](benchmarks/v07/llama3.2-dedupe.json) passed 2/5 and [Qwen](benchmarks/v07/qwen3-8b-dedupe.json) passed 1/5. This single task exercises failure handling and cannot rank the models overall.

## v0.6 · Can a local model build two cooperating modules?

[Python orchestration](project/generate.py) runs planning, coding, test generation and review through local Ollama. Qwen3 8B writes title validation and task operations in JavaScript. SwarmLab supplies the REST API, SQLite storage, UI and independent checks. The brief is scoped to this task manager template.

Try the archived app with Node 24, without downloading a model.

```sh
npm ci --ignore-scripts
npm run tasks
```

Open http://127.0.0.1:8060. To replay the checks with Python 3.11+ or generate a new candidate on macOS with Ollama and qwen3:8b installed, run the following from the repository root.

```sh
python3 -m project.audit
npm run generate -- "Build a task tracker with title validation, completion and deletion"
```

Run `npm run tasks -- runs/project.NAME` with the verified output directory after stopping the original server. Generated code runs inside QuickJS with resource limits. Only passing candidates get packaged.

An [early draft](benchmarks/v06/initial) passed the original tests but reused IDs after deletion. The expanded suite rejects it. A [fresh run](benchmarks/v06/trace.json) passed 17/17 checks in 214 seconds of model calls without repair. This is one run on one template. The [offline audit](project/audit.py) rechecks saved code against the current suite.

## v0.5 · Can generated tests catch a bad draft?

Run `npm run agents` after installing the dependencies and local models described below. Start `npm run dashboard` separately to watch the pilot. The original 20-task trial is still available with `npm run bench`. The pilot runs three selected tasks and writes JSON traces and candidate source as .js.txt under runs/. The dashboard shows the latest run, while `npm run snapshot` exports the archived trials.

Llama 3.2 proposes edge inputs. The runner validates them and computes expected answers with independent JavaScript reference functions. Qwen3 8B handles planning, coding, review and at most one repair in separate sequential calls. This is fixed role assignment on a single CPU host. A repair replaces the draft only if it passes all public and generated examples. The five benchmark checks run after selection.

| Task | Archived v0.4 Qwen | Planned draft | After review | Final excluding overlaps |
| --- | ---: | ---: | ---: | ---: |
| [Deduplication](benchmarks/v05/dedupe.json) | 1/5 | 5/5 | 5/5 | 5/5 |
| [Unique words](benchmarks/v05/words.json) | 3/5 | 4/5 | 5/5 | 4/4 |
| [Median](benchmarks/v05/median.json) | 5/5 | 5/5 | 5/5 | 4/4 |

The tester independently produced two benchmark inputs, whitespace-only text and an empty list. The reviewer caught a whitespace bug, but that improvement was on an overlapping input. On the remaining 13 checks the draft and final answer both passed 13, compared with 8 for the archived baseline. Tasks were selected after seeing previous results and prompts changed, so this pilot cannot isolate the effect of extra agents. Use `npm test` to replay the pilot and verify candidate selection without running models.

**Can a second attempt fix a coding agent's mistakes?** Run two local models on the same JavaScript functions, follow each draft and repair in a React dashboard, and replay every result without model weights.

## v0.4 · 20 functions, 100 hidden checks per model

| Policy | Solved | Hidden checks | Calls | Tokens | Request time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Llama 3.2 | 4/20 | 33 → 33 | 34 | 8,475 | 128.0 s |
| Qwen3 8B | 14/20 | 79 → 84 | 24 | 4,804 | 184.7 s |
| Llama draft → Qwen on example failure (simulated) | 14/20 | 33 → 88 | 36 | 6,997 | 197.2 s |

The fallback policy reuses recorded responses. Its timing is a sum of recorded requests, excluding model swaps. It gained four checks over Qwen alone but solved no additional tasks and used more time and tokens. The two tokenizers differ.

Qwen fixed a call to a nonexistent static String.padStart method in [duration](benchmarks/v04/qwen3-8b-duration.json). Llama passed all five [deduplication checks](benchmarks/v04/llama3.2-dedupe.json) while Qwen treated a flat array as a batch. Neither model solved interval merging with the one-unit gap check now included. This run changed the test set from v0.3. Each model was sampled once per task, so treat these as observations on this suite.

## Try it without a model

Use Node.js 22+ and npm. The [archived traces](benchmarks/v04) include code, timings, and test outcomes. The snapshot command writes a self-contained HTML file to the parent folder.

```sh
npm ci --ignore-scripts
npm test
npm run replay
npm run snapshot
```

## Live dashboard

Use Python 3.11+ with the dependencies in requirements.txt. The read-only FastAPI server listens on 127.0.0.1:8040. React polls every two seconds. Select a model, filter failures, and expand a row to compare drafts with repairs. Archived data is used until a local trial exists.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PYTHON="$PWD/.venv/bin/python" npm run dashboard
```

In another terminal, run `npm run bench` for a new 20-task comparison. See the macOS launcher prerequisites below. Trial data stays in runs/. Use `node replay.mjs runs/trial.NAME` or `node snapshot.mjs runs/trial.NAME` with the printed folder for a specific completed trial. The [task definitions](extended.mjs) include reference functions for new cases. Only examples and task descriptions are sent to the models.

## Earlier study · v0.3

A local benchmark for coding agents. How much does a second attempt help when a model can see failing examples but cannot see the grader's other cases?

SwarmLab asks a model to write a complete JavaScript function, runs two examples, and offers one repair only if an example fails. It scores both attempts against the same five withheld cases per task. Every response is saved so you can reproduce the grading without downloading model weights.

## First function trial · v0.3

| Task | Llama 3.2 draft → final | Qwen3 8B draft → final |
| --- | ---: | ---: |
| Merge time intervals | 1 → 1 | 5 → 5 |
| Aggregate inventory events | 0 → 0 | 5 → 5 |
| Compare version strings | 2 → 2 | 5 → 5 |
| Rolling window sums | 0 → 0 | 5 → 5 |
| **Hidden checks** | **3/20** | **20/20** |
| Repairs requested | 4 | 0 |
| Total request time | 67.5 s | 82.8 s |
| Total tokens, including prompts | 2,718 | 942 |

**A perfect score missed a bug.** Qwen used `start <= end + 1`, merging [1,2] and [3,4] even though they do not touch. Llama kept these separate but missed other merges. The [report](functions.html) shows this post-run check separately. Llama also misread the input shape on inventory, treating each individual event as iterable. Repeating the prompt with failing examples did not fix that mistake.

One trial per model on four small functions. This measures outputs, not asymptotic complexity or repository-level engineering. One model needed twice as many calls, so total time measures the workflow. It excludes model startup. Tokenizers differ.

## Reproduce the grading

Use Node.js 22 or newer and npm. No API key or model required for replay.

```sh
npm ci --ignore-scripts
npm test
node results.mjs
```

Open **functions.html** locally and expand a draft or repair to inspect the code and failing inputs. Replay runs the [saved responses](benchmarks/v03) and checks the results against the recorded traces.

## Generate fresh responses on macOS

The tested setup uses an M1 Pro with 16 GiB of memory and Ollama.app with its bundled llama-server executable. The launcher expects the default Ollama model directory and installed llama3.2:latest and qwen3:8b weights. It uses loopback port 18472 and runs one CPU model at a time. Other installations may need changes to [the model manager](swarmlab/models.py).

```sh
npm run bench:v03
```

The run writes JSON to a new folder under runs/ and replaces functions.html. Restore the archived comparison with `node results.mjs`. Both models use temperature 0, a 2,048-token context, thinking disabled and a 480-token response cap. The model IDs in this trial were a80c4f17acd5 and 500a1f067a9f.

## Design and limitations

- [Task definitions](cases.mjs) separate examples from cases withheld from model prompts. All fixtures are public.
- [Runner](swarmlab/bench.py) makes at most two calls per task. Only public example failures enter the repair prompt.
- [Grader](grade.mjs) uses a fresh QuickJS WebAssembly context per input, a 16 MiB runtime memory cap and a 250 ms interrupt deadline. It exposes no Node.js bindings. This is a local experiment, not a hardened service for hostile code.
- [Tests](grade.test.mjs) check reference implementations, unavailable host APIs and interruption of infinite loops.
- [Earlier experiments](EARLY_EXPERIMENTS.md) cover numeric expressions and reviewer strategies.

Next experiment: test explicitly typed input contracts on new tasks while holding repair policy constant.
