# pdk-templates

Templates used by `pdk init` and example projects in TypeScript, Python, Java and Go. Also runs the nightly cross-repository end-to-end suite that installs the latest release of every component together.

> Status: not started. Implementation follows the [pdk specification](https://github.com/pipeline-development-kit/pdk-spec/blob/main/docs/spec.md).

Part of the [pipeline-development-kit](https://github.com/pipeline-development-kit) project. The specification, architecture decisions and shared schemas live in [`pdk-spec`](https://github.com/pipeline-development-kit/pdk-spec).

## Work packages owned here

22 (`pdk init` templates), 26 (cross-repository end-to-end)

## Relevant spec sections

- Spec: the pdk CLI (lint, fix, upgrade)
- Standard pipelines
- Testing strategy

## Toolchain

Mixed; each template must synthesise cleanly and pass `pdk check`.

## Licence

Apache-2.0. The `LICENSE` file is added in work package 01.
