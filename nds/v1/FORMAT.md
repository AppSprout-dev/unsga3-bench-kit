# NDS fixture format (nds-fixture v1)

Language-neutral inputs for non-dominated sorting. One case per file.
These files were copied byte-for-byte from the Blood fixture set; do not
regenerate them when comparing ports.

## File layout

UTF-8 text.

```
# nds-fixture 1
# optional comment
n <N>
m <M>
<obj_0> <obj_1> ... <obj_{M-1}> <constraint_violation>
...
```

- Blank lines and lines whose first non-whitespace character is `#` are ignored.
- The first two data lines must be `n <N>` then `m <M>` (`N` and `M` are decimal integers).
- Exactly `N` point lines follow.
- Each point line has exactly `M + 1` tokens: `M` objectives, then the aggregate constraint violation.
- Tokens are separated by ASCII whitespace.
- Empty population: `n 0` and `m <M>` and no point lines. The empty case in this kit uses `m 0`.

`constraint_violation <= 0` is feasible, matching C# `Individual.IsFeasible`.
A NaN violation is infeasible.

## f64 encoding

Finite values are written with Python `format(x, ".17g")`, which round-trips IEEE-754 binary64.
Readers must parse tokens as IEEE-754 binary64, not as decimal32/64 and not as binary32.

Special tokens (exact spelling used by the writers of this kit):

| Token | Value |
|---|---|
| `nan` | NaN |
| `inf` | +Infinity |
| `-inf` | -Infinity |

Readers may also accept `NaN`, `Infinity`, `+inf`, `+Infinity`, and `-Infinity`.
Writers of these files emit only `nan`, `inf`, and `-inf`.

Signed zero may appear as `-0` or `-0.0`. `-0.0 == 0.0`.

## Golden JSON schema (C# outputs)

Path: `nds/v1/golden_csharp/<case-stem>.json`

One file per fixture `nds/v1/cases/<case-stem>.nds`.

The file is JSON containing **numbers only**: an array of fronts, each front an array of
0-based indices into that fixture's population, in the order C# `NonDominatedSort.Sort` returns.

```json
[[0, 1, 2], [3]]
```

Empty input:

```json
[]
```

No NaN or Infinity appears in golden JSON: fronts are integer index lists.
Do not wrap the array in an object.

Until the Unsga3 C# owner writes a file, that case is pending, not a match.

## Goldens taken from the C# tests

Path: `nds/v1/golden_from_csharp_tests/<case-stem>.json`

These are **not** C# run outputs. They record only assertions written in the C# tests
at commit `383392d18d19e70d94eefd887abb104217595782`. Schema:

```json
{
  "source": "taken from C# tests",
  "csharp_test": "Namespace.Class.Method",
  "checks": [
    {"front": 0, "indices": [2]},
    {"front": 0, "count": 3},
    {"front_count": 1}
  ]
}
```

A check may set `indices`, `count`, or `front_count`. Parity applies every listed check.
These partial goldens do not replace a full C# output file.

## Seeded populations

`nds/v1/cases/rand_m{M}_n{N}_s{S}.nds` were generated with Python `random.Random(S)`:
each objective is `rng.random()` in `[0, 1)`; with probability 0.2 the point is
infeasible with `cv = rng.random() * 2`. After generation, the **file contents**
are the input. Do not regenerate from the seed when comparing languages.

Benchmark inputs live in `nds/v1/bench/bench_m3_n{N}.nds` with the same generator and seed 1.
