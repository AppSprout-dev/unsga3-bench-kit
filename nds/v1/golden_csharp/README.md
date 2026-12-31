# C# golden fronts

This directory holds Unsga3 C# outputs at C# SHA
`383392d18d19e70d94eefd887abb104217595782`, produced by
`tools/NdsBench` from AppSprout-dev/Unsga3 PR #25
(head `fb63e4c0eb25d8dc7f6845164fee364c9e732a67`).

There is one file per fixture:

`nds/v1/golden_csharp/<case-stem>.json`

for every `nds/v1/cases/<case-stem>.nds`.

Each file is JSON **numbers only**: an array of fronts, each front an array of
0-based population indices in the order `NonDominatedSort.Sort` returns.
See `nds/v1/FORMAT.md`.

U-NSGA-III is Seada & Deb's published method. Non-dominated sorting is Deb's
NSGA-II fast NDS. These files record the Unsga3 C# implementation of that sort.
