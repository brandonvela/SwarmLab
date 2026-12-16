# SwarmLab
Does giving a local coding model a second pass improve correctness? This small experiment compares a solo draft, review with the draft visible, and an independent retry when public examples fail.

[Open the report](https://github.com/brandonvela/SwarmLab/releases/download/v1.0.0/report.html) or inspect the recorded JSON in benchmarks/. No account, package install or cloud key required.

## Run on this Mac
From this directory in Terminal:

    ./scripts/run.sh shipping
    ./scripts/run.sh
    BASELINE=1 ./scripts/run.sh
    node --test

The launcher uses Node 24 and Python 3.11+ (falls back to ChatGPT's bundled Node on this Mac), Ollama.app's bundled llama-server, and the installed llama3.2:latest model. It starts an offline CPU server on loopback port 18472 and stops it on exit. Choose shipping, overtime or clamp. No models are downloaded. Exit 1 indicates a failed task or runtime error. Check console output and runs/server.log.

## Design
Two sequential roles share one model. The coder sees a spec and two examples. In baseline mode the reviewer sees the draft and example outcomes. By default, failed drafts trigger a fresh attempt with a piecewise formula hint instead. Each call is capped at 160 output tokens and 180 seconds. Numeric expressions are filtered before evaluation with a short timeout. This is a toy arithmetic task runner, not isolation for arbitrary untrusted programs. Never use it to run arbitrary repository code.

The grader checks hidden cases after both calls. Each run writes a timestamped JSON trace to runs/. To refresh the report, replace the three JSON files in each benchmark directory with corresponding new traces and run python3 -m swarmlab.early_reports. The report compares the retry run's drafts with both review strategies.

## First experiment
M1 Pro, 16 GiB, CPU, llama3.2 (a80c4f17acd5), temperature 0. Both sets of drafts matched. Draft and baseline reviewer each passed 5/14 hidden checks. Independent retry reached 6/14 by gaining two clamp cases and losing one overtime case. Only shipping passed every check. The overtime retry used unsupported min/max calls. The clamp retry incorrectly converted interior percentages to fractions.

Three tasks and one trial per strategy cannot establish a general advantage. The retry changes both the prompt and draft visibility. Next experiment: vary those separately, reject invalid formulas before accepting a review, and compare task-level correctness, tokens and total latency on new held-out tasks.

## v0.2 • Local model comparison

Download the [comparison report](https://github.com/brandonvela/SwarmLab/releases/download/v1.0.0/comparison.html) or regenerate it locally. Run these commands from the project directory:

    MODEL=qwen3:8b ./scripts/run.sh
    ./scripts/benchmark.sh
    python3 -m swarmlab.early_reports

The first command runs Qwen alone. The second runs both models sequentially and refreshes comparison.html from a new batch in runs/. The last command restores the report from the six archived benchmarks/v02 traces. The original report.html remains the v0.1 review study.

Both models use the same CPU launcher, reasoning off, 2048-token context, same examples, temperature zero and 160 output tokens per call. Qwen3 8B (500a1f067a9f) passed 14/14 hidden checks before and after review. Llama 3.2 (a80c4f17acd5) moved from 5 to 6. Total request time was 34.688 s vs 11.650 s, excluding model loading. These are single-run measurements on tiny expression tasks. Keep Llama for fast smoke tests and try Qwen first for correctness. Next, measure whether selective review saves time on harder unseen tasks.
