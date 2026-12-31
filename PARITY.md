# Parity (NDS v1)

Exact parity against C# goldens is the default.

A port compares its front index lists with:

1. `nds/v1/golden_csharp/<case-stem>.json` when that file exists. Comparison is
   exact: same fronts, same 0-based indices, same C# `Sort` order.
2. Otherwise `nds/v1/golden_from_csharp_tests/<case-stem>.json` when that file
   exists. Every listed check must hold. A partial check is not a full match.
3. Otherwise the case is **pending**. Pending is not a match.

There is no float tolerance on the outputs. Fronts are integer index lists.

## Comparison modes

The default comparison is **ordered-front**: same fronts, same 0-based
indices, same C# `Sort` order. A port that uses **set-front** comparison
matches a front when the index sets are equal. Order within a front is then
outside that port's parity claim.

- Ordered-front: C# (the reference), Blood, and Extropic (Python).
- Set-front: Bend. Within-front order is not part of Bend parity.

A port uses ordered-front comparison unless this file names set-front for
that port.

## Known documented exceptions

These differences were read from the port sources. A port may declare an
exception only in its results file, by case name and reason. Exceptions are
never silent.

### Bend

- Objectives and constraint values are Bend `F32`, not IEEE-754 binary64.
  See `src/individual.bend` (`f: List<&2, F32>`, `cv: F32`) and
  `src/non_dominated_sort.bend` (`compare_pareto` uses `F32.is_lt`).
  Near-ties below F32 precision can merge fronts.
- Unequal-length objective vectors are treated as mutual non-domination.
  C# `ComparePareto` throws `ArgumentException` when lengths differ
  (`src/Unsga3/Core/NonDominatedSort.cs`). Bend returns `0` and documents the
  rule in `src/non_dominated_sort.bend` (`compare_pareto.go`) and
  `src/nds_unequal.bend`.
- NaN handling differs from C#. C# `ComparePareto` orders a NaN coordinate
  strictly worse than any non-NaN value. Bend `compare_pareto` in
  `src/non_dominated_sort.bend` uses `F32.is_lt`: a NaN comparison is false,
  so NaN rows end up mutually non-dominated. The kit names the affected
  fixture `nan_objectives`. `nan_cv` stores NaN in the constraint-violation
  column, not in the objective rows.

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

## Per-port notes

These notes were reported by each port's maintainer. They state what that
port's parity claim does and does not cover. They do not replace the
documented exceptions above. A mismatch that is not a documented exception
is still a failure.

### Bend

- Order within a front comes from a mid-split peel. For Bend, compare fronts
  as sets. Within-front order is not part of Bend parity. This is the
  set-front comparison mode above, not an exception.
- NaN is compared through F32 less-than, so NaN rows come out mutually
  non-dominated. This is the Bend NaN exception above. The affected fixture
  is `nan_objectives`.
- Near-ties below F32 precision can merge fronts. This is the F32-width
  exception above.
- Constraint domination matches the C# reference. This is not an exception.

### Extropic (Python)

- The public `nondominated_mask` returns only front 0, on every backend.
  Full ranks come only from the NumPy classical path. Parity for the Numba
  and CUDA backends covers front 0 only.
- A NaN row never dominates and is never dominated, so it always lands on
  front 0.
- Duplicate rows both stay on front 0. The archive dedupes later. Parity
  compares the raw mask and ranks, not the archive.
- The finite M=2 loop backend uses an O(n log n) sweep. Its M=2 timings are
  not comparable to M=3 timings and must be reported separately.
- The minimize flag defaults to True.

## Declaring an exception

In the port's results JSON, `parity.exceptions` is an array of objects:

```json
{"case": "nan_objectives", "reason": "IEEE NaN comparisons; C# orders NaN worse than finite"}
```

`case` is the fixture stem. `reason` is required and non-empty.
A mismatch that is not listed is a failure. A listed exception that the port
did not actually observe should not be declared.
