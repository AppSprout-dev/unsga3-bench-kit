# Reference timings (bench-kit-v1.1)

These files are the first published timings from the reference machine
for kit tag `bench-kit-v1.1`. The JSON files in this directory are the
source records. Times are nanoseconds.

Run id: `53047257429`. Started `2026-12-31T22:17:58Z`, finished
`2026-12-31T22:24:01Z`. Kit commit
`677b15b9d50d5a083277a5178518d5e4d932a285`. Manifest SHA-256
`2fbc766514669a5d833c009947c3ee35c91bbd4f784635565b7f052b498bc191`.

## Port SHAs and toolchains

From `RUN.json`:

| Port | SHA |
|---|---|
| csharp | `35ee0517f6e1df02da1dcc82bc83336dfa33d3ce` |
| bend | `5ba5a864a6908d6f27b8ec0a6a04428d6238560d` |
| extropic | `81492c7627ed6a9f7c52dc95086b702f826a02d0` |
| blood | `bd4205d3a0111d67c65ef11e3ce03d779da61333` |

| Toolchain field | Value |
|---|---|
| `dotnet_sdks` | `8.0.428;10.0.405` |
| `bend` | `bend 2.0.41` |
| `bend_pin` | `2.0.41` |
| `bend_binary` | `job-local pinned Bend 2.0.41` |
| `python` | `3.12.16` |
| `pip_freeze_sha256` | `9a5f03c8ec85d6a1ff5f8487eb7b1874e93c1532e7e98fa5b1206accbde3f514` |
| `blood` | `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)` |
| `clang` | `clang version 19.1.7 (/home/runner/work/llvm-project/llvm-project/clang cd708029e0b2869e80abe31ddb175f7c35361f90)` |

Results files:

- `unsga3-bend.bench-kit-v1.1.json`
- `unsga3-blood.bench-kit-v1.1.json`
- `unsga3-csharp.bench-kit-v1.1.net10.0.json`
- `unsga3-csharp.bench-kit-v1.1.net8.0.json`
- `unsga3-extropic.bench-kit-v1.1.loop.json`
- `unsga3-extropic.bench-kit-v1.1.tiled.json`
- `unsga3-extropic.bench-kit-v1.1.jit.json`
- `unsga3-extropic.bench-kit-v1.1.jit_parallel.json`

## Caveats

- One session, a single run per port, on a shared self-hosted machine,
  so other CI can add noise. That is the limiter.
- The ports ran one after another in one session. `PROTOCOL.md` calls
  for interleaved runs, so treat these numbers as a first reading.
- Every Python backend (`loop`, `tiled`, `jit`, and `jit_parallel`)
  times the public `nondominated_mask`, which returns front 0 only.
  Those timings are not comparable to the full-rank sorts (C#, Bend,
  Blood).
- Blood's limiter field reads `unknown`.
- Bend's toolchain is unpinned upstream (the version is recorded in the
  file), and C# net10.0 shows a wide p25-p75 at n100.
- Parity status for each port is in [PARITY.md](../../../PARITY.md).
  From these results files: C# net10.0 and net8.0 each match 148 of 148
  cases; Blood matches 148 of 148; Bend matches 147 of 148, with the
  declared exception `nan_objectives`. Python matches 11 of 148 cases
  exactly, with declared exceptions.

## n100 (`bench_m3_n100`)

| Port | runs | median_ns | p25_ns | p75_ns |
|---|---|---|---|---|
| Bend | 12 | 1457914.5 | 1384933.75 | 1692358.5 |
| Blood | 12 | 74656 | 74106 | 75756 |
| C# net10.0 | 12 | 657801.5 | 480013 | 1258373.5 |
| C# net8.0 | 12 | 543192.5 | 523016 | 565794 |

## n1000 (`bench_m3_n1000`)

| Port | runs | median_ns | p25_ns | p75_ns |
|---|---|---|---|---|
| Bend | 12 | 65575906.5 | 62797762.5 | 69872119.75 |
| Blood | 12 | 7321675 | 7272796 | 7403381 |
| C# net10.0 | 12 | 13322848 | 11296987.75 | 18121899.75 |
| C# net8.0 | 12 | 11669015.5 | 11092670.5 | 12436775.5 |

## n5000 (`bench_m3_n5000`)

| Port | runs | median_ns | p25_ns | p75_ns |
|---|---|---|---|---|
| Bend | 12 | 2248389961.0 | 2001250537.0 | 2362394455.75 |
| Blood | 12 | 230098274 | 222526054 | 236666566 |
| C# net10.0 | 12 | 324117333.5 | 321449646.5 | 329993541.25 |
| C# net8.0 | 12 | 383248258 | 380487182.5 | 397533939.75 |

## Extropic port (Python; front-0 mask; CPU stand-in)

This port is the Extropic research track. It targets thermodynamic
sampling hardware, so these CPU numbers are a stand-in until that
hardware is available, and they are not a speed comparison with the
full-rank ports.

| Input | Port | runs | median_ns | p25_ns | p75_ns |
|---|---|---|---|---|---|
| n100 | Python loop | 12 | 2522448 | 2418940 | 2584828 |
| n100 | Python tiled | 12 | 665052 | 639451 | 768810.75 |
| n100 | Python jit | 12 | 14351.5 | 12476 | 17976.75 |
| n100 | Python jit_parallel | 12 | 41353 | 31152.75 | 52003.5 |
| n1000 | Python loop | 12 | 68512670 | 68102713 | 70781923 |
| n1000 | Python tiled | 12 | 57019380.5 | 56146586.75 | 57981056 |
| n1000 | Python jit | 12 | 233768.5 | 230368 | 258845 |
| n1000 | Python jit_parallel | 12 | 71455.5 | 56804.75 | 87856.5 |
| n5000 | Python loop | 12 | 1314955502 | 1306850585.25 | 1332024334.25 |
| n5000 | Python tiled | 12 | 1306768423.5 | 1296971396.25 | 1316877594 |
| n5000 | Python jit | 12 | 2345434 | 2321582.75 | 2362436 |
| n5000 | Python jit_parallel | 12 | 341577 | 319074.75 | 393306 |
