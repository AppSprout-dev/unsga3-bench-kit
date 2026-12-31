# C# golden fronts (pending)

This directory will hold Unsga3 C# outputs at C# SHA
`383392d18d19e70d94eefd887abb104217595782`, produced by the Unsga3 C# owner.

Write one file per fixture:

`nds/v1/golden_csharp/<case-stem>.json`

for every `nds/v1/cases/<case-stem>.nds`.

Each file is JSON **numbers only**: an array of fronts, each front an array of
0-based population indices in the order `NonDominatedSort.Sort` returns.
See `nds/v1/FORMAT.md`.

Until a file exists, parity for that case is pending, not a match.
