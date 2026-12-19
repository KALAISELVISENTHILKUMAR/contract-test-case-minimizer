# Contract Test Case Minimizer

An AI-assisted portfolio reference for solving a small CI planning problem: select a subset of synthetic integration cases so every critical scenario still has a named witness, while reducing the sum of estimated test runtimes. It plans selection only; it does not execute cases or use a CI service.

## Setup and demo

Python 3.10+. No dependencies.

```sh
python3 minimize_cases.py fixtures/tradeoff.json
python3 minimize_cases.py fixtures/tradeoff.json --mode greedy
python3 -m unittest -v
```

In the demo, the full suite totals 97 ms. Exact selection keeps payment-life and order-life at 60 ms. Greedy picks the high-coverage smoke test first, then needs both targeted cases anyway, for 90 ms. The JSON shows the cases, each critical requirement's witnesses, and the 30 ms greedy excess. Run modes are exact, greedy, or compare (default). Covered exits 0, impossible exits 1 with missing scenarios, and invalid input or an exceeded exact bound exits 2.

## Model and tradeoffs

A scenario file contains a nonempty list of critical labels and named cases with positive integer runtime_ms and a list of covers labels. Non-critical coverage does not affect selection. All goals must appear in at least one case. Exact minimizes total runtime, then case count, then lexicographic selection. It uses a bitmask dynamic program, capped at 15 goals and 80 useful cases. Time and memory can grow exponentially in goal count. Greedy picks the smallest runtime per newly covered goal; ties use runtime and name. It scans candidate tests across rounds, avoids exponential enumeration, and need not find an optimum.

The lower bound is the maximum of (a) the most costly cheapest individual witness and (b) the number of goals times the cheapest runtime per possible goal, rounded up. A greedy selection attaining this safe lower bound is proven minimum-runtime, though not necessarily optimal under exact's secondary tie-breaks. Other greedy selections carry no optimality certificate.

Weights are additive estimated milliseconds, not parallel CI wall-clock times. Coverage claims are user-provided; the tool cannot tell whether a test genuinely exercises a declared scenario. This model does not represent shared setup costs, flaky tests, or multiple independent witnesses per goal. No network or vulnerability testing is involved.

## Local CI intake (Linux)

Start `python3 stream.py --inbox inbox`. Export durations from your trusted CI timing catalogue and join them with human-maintained scenario coverage labels using the fixtures/tradeoff.json schema; save the combined data as inbox/metrics.json. Send `{"scenario":"metrics.json","mode":"compare"}` plus a newline. Supply refreshed measurements as subsequent events. Responses include the byte digest and optimizer result; check result.status before accepting a selection. No tests are executed by the intake, and it cannot infer semantic coverage from timings. Discuss why recorded additive test runtimes may be useful optimization weights but cannot predict parallel wall-clock time.

Each JSON line receives one reply before EOF. Malformed entries return accepted:false without stopping the service; an accepted report may still show impossible coverage. Only bounded requests and flat regular filenames inside a trusted Linux inbox are accepted, with no endpoint symlinks. This local process has no network, background deployment, test execution, or CI-provider integration. The batch CLI is unchanged.

## Hosted verification

GitHub Actions runs the CLI and live stdin integration tests on trusted `main`. In the verified run, a running process returned an exact selection, refused malformed JSON, and reported a newly uncovered contract before stdin closed. Coverage and timing are fixture inputs: the workflow does not execute the selected tests or provide an always-on service. [Successful workflow run](https://github.com/KALAISELVISENTHILKUMAR/contract-test-case-minimizer/actions/runs/50444564537).
