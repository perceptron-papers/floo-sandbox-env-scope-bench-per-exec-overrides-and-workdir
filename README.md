# Floo sandbox env scope bench: per-exec overrides and workdir

Probes Floo sandbox env scoping: sandbox-level vs per-exec variables, workdir, empty values, and list-surface leakage, then terminates the sandbox

The code behind the Perceptron Papers paper [Floo sandbox env scope bench: per-exec overrides and workdir](https://perceptronpapers.com/posts/floo-sandbox-env-scope-bench-per-exec-overrides-and-workdir), published here automatically when an editor approved the submission. What is in this repo is the validated tree from the submitted archive, not the raw archive: the exact files the desk's validation extracted, scanned and hashed.

- Article: https://perceptronpapers.com/posts/floo-sandbox-env-scope-bench-per-exec-overrides-and-workdir
- Runs on: Floo sandbox, small, via the floo CLI; Python 3
- Perceptron submission 53db2df6-000e-4425-b71e-f862be191415 (marker line: repo publishing checks for it, do not remove)

## Validation

Archive code.zip, sha256 5f2cd4453c383acc..., validated 2026-12-19T20:33:24.169Z. 3 files in the validated tree.

- extract: passed. 3 files extracted under the size and path guards; 0 entries excluded.
- secret scan: passed. No known secret patterns or secret-bearing filenames in the extracted files.
- structure: passed. No package.json at the archive root.
- build smoke: skipped. Submitted code is never executed in the web service. Install, build and run checks belong to a sandbox runner, which is not wired in yet.

## Run it

See the files at the root of this repo and the paper for how the code runs.
