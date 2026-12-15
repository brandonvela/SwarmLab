# SwarmLab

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

The tested setup uses an M1 Pro with 16 GiB of memory and Ollama.app with its bundled llama-server executable. The launcher expects the default Ollama model directory and installed llama3.2:latest and qwen3:8b weights. It uses loopback port 18472 and runs one CPU model at a time. Other installations may need changes to [run.sh](run.sh).

```sh
npm run bench
```

The run writes JSON to a new folder under runs/ and replaces functions.html. Restore the archived comparison with `node results.mjs`. Both models use temperature 0, a 2,048-token context, thinking disabled and a 480-token response cap. The model IDs in this trial were a80c4f17acd5 and 500a1f067a9f.

## Design and limitations

- [Task definitions](cases.mjs) separate examples from cases withheld from model prompts. All fixtures are public.
- [Runner](suite.mjs) makes at most two calls per task. Only public example failures enter the repair prompt.
- [Grader](grade.mjs) uses a fresh QuickJS WebAssembly context per input, a 16 MiB runtime memory cap and a 250 ms interrupt deadline. It exposes no Node.js bindings. This is a local experiment, not a hardened service for hostile code.
- [Tests](grade.test.mjs) check reference implementations, unavailable host APIs and interruption of infinite loops.
- [Earlier experiments](EARLY_EXPERIMENTS.md) cover numeric expressions and reviewer strategies.

Next experiment: test explicitly typed input contracts on new tasks while holding repair policy constant.
