# Timing protocol (NDS v1)

Every port times the same algorithm on the same input files. This protocol
covers non-dominated sorting only.

## Inputs

Use the files in `nds/v1/bench/` exactly as stored:

- `bench_m3_n100.nds`
- `bench_m3_n1000.nds`
- `bench_m3_n5000.nds`

Do not regenerate a fixture from its seed. Load the file, then start the clock.

## Build

Time an optimized build of the port under test:

| Port | Optimized build |
|---|---|
| C# (Unsga3) | Release |
| Blood | `blood build` |
| Bend | the compiled or fastest documented mode |
| Python / Extropic | the named backend under test (`loop`, `tiled`, `jit`, `jit_parallel`, or `cuda`) |

Record the backend or build mode in the results file toolchain fields.

## What to time

Time only the sorting algorithm after the input is loaded and parsed.
Do not include file I/O, process startup, or result serialization.

## Runs

1. Warm up with 3 untimed runs.
2. Collect at least 12 timed runs.
3. When several ports run on the same box, interleave them (one timed run of
   each port, then the next run) so thermal drift is shared.

## Report

For each fixture cell report:

- run count
- median
- min
- max
- IQR, stored as `p25_ns` and `p75_ns`
- `limiter`: a short string naming what bounded the measurement, or `"unknown"`

Times are nanoseconds. A number that was not measured is written as `"unknown"`.
Do not invent a timing.

## Machine and identity

Record these in the results file, not in this kit's prose:

- machine: CPU model, cores, RAM, OS
- toolchain versions
- port commit SHA
- kit tag

The reference machine is the designated self-hosted runner used for published
speed tables. A speed comparison is valid only between results from the same
machine and the same kit tag. `tools/kit_check.py compare` refuses to put
mismatched machines or kit tags in one speed table.

## Results file

One JSON file per port per run, matching `schema/results.schema.json`.
See `schema/results.example.json`.
