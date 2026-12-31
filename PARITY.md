# Parity (NDS v1)

Exact parity against C# goldens is the default.

A port compares its front index lists with:

1. `nds/v1/golden_csharp/<case-stem>.json` when that file exists. Comparison is
   exact: same fronts, same 0-based indices, same C# `Sort` order.
2. Otherwise `nds/v1/golden_from_csharp_tests/<case-stem>.json` when that file
   exists. Every listed check must hold. A partial check is not a full match.
3. Otherwise the case is **pending**. Pending is not a match.

There is no float tolerance on the outputs. Fronts are integer index lists.

## Known documented exceptions

These differences were read from the port sources. A port may declare an
exception only in its results file, by case name and reason. Exceptions are
never silent.

### Bend

- Objectives and constraint values are Bend `F32`, not IEEE-754 binary64.
  See `src/individual.bend` (`f: List<&2, F32>`, `cv: F32`) and
  `src/non_dominated_sort.bend` (`compare_pareto` uses `F32.is_lt`).
- Unequal-length objective vectors are treated as mutual non-domination.
  C# `ComparePareto` throws `ArgumentException` when lengths differ
  (`src/Unsga3/Core/NonDominatedSort.cs`). Bend returns `0` and documents the
  rule in `src/non_dominated_sort.bend` (`compare_pareto.go`) and
  `src/nds_unequal.bend`.

The v1 fixtures give every point in a file the same objective count `m`, so
the unequal-length rule is not exercised by these cases. The F32 width still
applies to every case.

### Extropic (Python)

- Dominance uses a `1e-12` slack. See `src/unsga3_extropic/archive.py`
  (`_ND_EPS = 1e-12`) and `src/unsga3_extropic/classical/unsga3.py` (`_fronts`).
- Constraint violations are ignored. `_fronts` and `nondominated_mask` take
  objective rows only; they do not read the fixture's constraint-violation
  column. C# `CompareConstraintDominated` uses that column.
- NaN handling differs from C#. C# `ComparePareto` orders a NaN coordinate
  strictly worse than any non-NaN value. Extropic uses IEEE comparisons
  (`<=` / `<` with the slack): a NaN comparison is false, so a NaN row does
  not dominate a finite row and a finite row does not dominate a NaN row.
  See `src/unsga3_extropic/kernels/nondominated.py`.

## Declaring an exception

In the port's results JSON, `parity.exceptions` is an array of objects:

```json
{"case": "nan_objectives", "reason": "IEEE NaN comparisons; C# orders NaN worse than finite"}
```

`case` is the fixture stem. `reason` is required and non-empty.
A mismatch that is not listed is a failure. A listed exception that the port
did not actually observe should not be declared.
