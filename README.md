# pdk-templates

Templates used by `pdk init` and example projects in TypeScript, Python, Java and Go. Also runs the nightly cross-repository end-to-end suite that installs the latest release of every component together.

> Status: repository skeleton (WP-01). Implementation follows the [pdk specification](https://github.com/pipeline-development-kit/pdk-spec/blob/main/docs/spec.md).

Part of the [pipeline-development-kit](https://github.com/pipeline-development-kit) project. The specification, architecture decisions and shared schemas live in [`pdk-spec`](https://github.com/pipeline-development-kit/pdk-spec).

## Work packages owned here

22 (`pdk init` templates), 26 (cross-repository end-to-end). WP-26's scope is being clarified in `pdk-spec`; the nightly end-to-end suite described below remains the intended content.

## Relevant spec sections

- Spec: the pdk CLI (lint, fix, upgrade)
- Standard pipelines
- Testing strategy

## Supported pdk-spec versions

None yet. `spec.lock` stays unpinned until `pdk-spec` v0.1.0 is tagged.

## Layout

What exists today:

```text
pdk-templates/
├─ .github/workflows/ci.yml  # bootstrap CI: installs tools, runs `just bootstrap` then `just ci`
├─ scripts/
│  ├─ sync-spec.sh           # vendors the pinned pdk-spec release (copy of pdk-cli's)
│  ├─ check_json.py          # JSON well-formedness lint
│  └─ check_yaml.py          # YAML well-formedness lint (PyYAML)
├─ tests/                    # repository tests; `just test` runs them
├─ spec.lock                 # pinned pdk-spec release: {"version", "sha256"}
├─ requirements-dev.txt      # pinned development tools
└─ justfile
```

Intended layout, added by later work packages:

- `templates/<language>/<template>/`: the `pdk init` templates (`library`, `service`, `empty`) for TypeScript, Python, Java and Go. Each must synthesise cleanly and pass `pdk check` (WP22).
- `examples/<language>/`: example projects per language, used by the act smoke tests.
- The nightly cross-repository end-to-end suite: a scheduled workflow that installs the latest release of every component together and fails if any pair is incompatible.
- `vendor/spec/`: schemas and conformance fixtures from the pinned `pdk-spec` release. Never edit these by hand.

## Commands

| Recipe | What it does here |
| --- | --- |
| `just bootstrap` | Installs pinned development tools (`requirements-dev.txt`). |
| `just test` / `just test-all` | Python unit tests and the `sync-spec` shell tests. |
| `just lint` | JSON and YAML well-formedness. clippy, rustfmt and eslint have nothing to check until templates land. |
| `just sync-spec` | Vendors the `pdk-spec` release pinned in `spec.lock` into `vendor/spec/`. |
| `just golden`, `just e2e`, `just mutants` | Nothing to do yet; print that and exit 0. |
| `just ci` | Exactly what CI runs: `lint`, then `test`. |

## spec.lock and `just sync-spec`

`spec.lock` is JSON, `{"version": "<semver>", "sha256": "<hex>"}`, committed with both values `null` until a release is pinned. `just sync-spec` downloads the release asset `pdk-spec-<version>.tar.gz` from the `v<version>` tag of `pdk-spec` (or uses `$PDK_SPEC_TARBALL` when set), checks its SHA-256, and only then replaces `vendor/spec/`. The contract is recorded in pdk-spec ADR 015.

scripts/sync-spec.sh is a byte-identical copy of pdk-cli's; change it there first.

## Toolchain

Mixed; each template must synthesise cleanly and pass `pdk check`. Today: POSIX sh, Python 3 with PyYAML, and `just`.

## Licence

Apache-2.0 (see `LICENSE`).
