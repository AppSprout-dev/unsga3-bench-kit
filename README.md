# unsga3-bench-kit

Shared, versioned benchmark and parity kit for every U-NSGA-III port
(C#, Bend, Extropic, Blood). v1 covers **non-dominated sorting only**.

The kit holds data, docs, and one stdlib-only Python checker. It does not
contain any port's implementation.

## What is in v1

| Path | Role |
|---|---|
| `nds/v1/cases/` | 148 sorting fixtures (13 named, 135 seeded) |
| `nds/v1/bench/` | 3 timing inputs |
| `nds/v1/golden_from_csharp_tests/` | 4 partial goldens taken from C# unit tests |
| `nds/v1/golden_csharp/` | Full C# `NonDominatedSort.Sort` outputs for all 148 cases |
| `nds/v1/FORMAT.md` | Fixture format and golden JSON schema |
| `MANIFEST.sha256` | SHA-256 of every data file, sorted by path |
| `PROTOCOL.md` | Timing protocol |
| `PARITY.md` | Exact parity default and documented exceptions |
| `schema/results.schema.json` | Results file schema |
| `tools/kit_check.py` | Manifest, fixture, results, and compare checker |

The fixture bytes were copied from the Blood fixture set. Do not regenerate them.

## How a port pins the kit

Pin **both** of the following in the port's CI. Fail closed on any mismatch.

1. Git tag `bench-kit-v1`.
2. The SHA-256 of `MANIFEST.sha256` itself, then `sha256sum -c MANIFEST.sha256`
   (or `python tools/kit_check.py verify` from a checkout of that tag).

A moved tag cannot silently change the fixtures: the manifest hash check fails
if any listed data file changed, and the pinned manifest hash fails if the
manifest itself changed.

```sh
# after checking out the kit at tag bench-kit-v1
python tools/kit_check.py verify
sha256sum MANIFEST.sha256
```

Record the kit tag in every results file.

## How to bump versions

Publish a new tag (`bench-kit-v2`, and so on). Old tags are immutable.
Do not move or replace `bench-kit-v1`. Ports that want the new data pin the
new tag and the new manifest hash.

## Ownership

- **Forge** owns this kit.
- **Unsga3 C#** supplies the golden outputs in `nds/v1/golden_csharp/`.
- Each port's bot pins the kit and publishes its own results file.

## Check

```sh
python tools/kit_check.py verify
python tools/kit_check.py results path/to/results.json
python tools/kit_check.py compare a.json b.json
```

`compare` prints a markdown table of median times. It refuses to put results
from different machines or different kit tags in one speed table.
