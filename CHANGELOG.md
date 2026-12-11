<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SPIKE-QUALITY-GATE — repository foundation
-->

# Changelog

## [Unreleased]

Repository foundation and validation tooling are being prepared. There is no released quality engine, qualified dataset report or hosted service.

### Security

- The development lock moves virtualenv to 21.14.13, which fixes PYSEC-2026-4402 (GHSA-cx6f-vjhg-g3cc, CVE-2026-115586): its bash activation script could copy an unescaped `--prompt` value into PS1. virtualenv is a transitive development tool only. The dependency receipt records the new wheel, its metadata and the dependency edge that selects it, and every pinned digest follows the changed files. No other package moves.
- The development lock moves filelock from 4.2.1 to 4.3.0, which fixes the 30 security advisories pip-audit reports for 4.2.1 (filelock is a development tool dependency). The dependency receipt records what moved, and every pinned digest follows the changed files.

### Added

- The `event_data_quality.report.v1` wire schema is hosted under `schemas/` as its reviewed design, with its identifier and its reference to the manifest in the `urn:gotm:schema:` namespace, with a pinned copy of the EVIDENCE-MANIFEST-TOOLKIT manifest schema it refers to. `tools/report_schema.py` validates a report's exact bytes against them offline: strict JSON first (UTF-8, no repeated member, no NaN or Infinity, no lone surrogate, integers within the IEEE 754 safe range, finite numbers, at most 4 MiB and 64 levels), then Draft 2020-12 with both schemas checked against their SHA-256 pins. Every issue is located and worded by the tool, never by the parser or the report, and no input makes it raise. As a program it prints one canonical JSON object and exits 0, 1, 2 or 3. The nine shape cases of the design's vector specification are its fixtures, each with its exact expected issues. This is structural validation only; no quality check is implemented.
- The validator refuses a boolean byte or depth bound, and its command line reads at most one byte beyond the byte bound, so a larger file or an unending stream is refused without being read whole; a test feeds it through a named pipe that stays open.

### Changed

- The archive metadata titles the record "SC NEUROMORPHIC COMPUTING SYSTEMS Spike Quality Gate", so it names the group the repository belongs to; only the title changes.
- The open Dependabot updates are adopted: the development lock moves griffelib to 2.4.1, markdown to 3.11.3, mkdocs-material to 9.8.1, mkdocstrings to 1.0.8, mkdocstrings-python to 2.0.11, ruff to 0.17.6 and types-pyyaml to 6.0.12.20261113; the workflows pin astral-sh/setup-uv at v10.4.0 and github/codeql-action at v4.39.5. The dependency and workflow receipts record what moved, and every pinned digest follows the changed files.
- The README shows the repository's header image, one badge block (CI, GitHub Sponsors, Buy Me a Coffee, the licence, REUSE, OpenSSF Best Practices), the group map linking `docs/ecosystem.md`, the page the group shares, a Standards section, and the PROTOSCIENCE, ANULUM and Fortis Studio logos at fixed heights; the brand marks are kept in `docs/assets/brand/`. `COMPLIANCE.md` and `PRACTICES.md` state, from measured facts, the standards and practices the repository implements and those planned.
- The brand marks and logos are the shared brand kit's files: their metadata is the house set (title, author, description, copyright, comment) with no tool name, and every repository of every group carries the same bytes. The decoded images are unchanged. The ANULUM logo, the Fortis Studio logo and the ANULUM company logo are owner-supplied marks like the others: `REUSE.toml` places them under `LicenseRef-Owner-Supplied-Emblem` instead of the repository licence, and that licence text names them. Every pinned size and digest follows.
- The source release v0.1.0 is archived on Zenodo. The README shows its DOI (10.5281/zenodo.24989317, all versions), `CITATION.cff` carries the version, the release date and both DOIs, and `COMPLIANCE.md` marks Semantic Versioning as implemented. The documentation policy accepts this one DOI and still refuses every other.
- The open Dependabot updates are adopted: the development lock moves coverage to 7.18.0, markdown to 3.11.4, mkdocs-material to 9.8.2, reuse to 6.3.0 and types-pyyaml to 6.0.12.20261122; the rejection lock moves coverage to 7.18.0; the workflows pin astral-sh/setup-uv at v10.4.2. The dependency and workflow receipts record what moved, and every pinned digest follows the changed files.
- The open Dependabot updates are adopted: the development lock moves types-pyyaml to 6.0.12.20261206. The dependency receipt records what moved, and every pinned digest follows the changed files.
- `codemeta.json` describes the repository in the CodeMeta vocabulary: name, version, DOI, licence, author, repository and keywords, read from `CITATION.cff`, `.zenodo.json` and `repository-domain.json`. A test fails when the files disagree, and the repository policy requires the file and its licence sidecar.
- The documentation workflow publishes the validated documentation on GitHub Pages. Its validation job keeps read-only permissions and uploads the site it built; a new `pages` job, run only for a push to `main`, deploys that site with the pinned `actions/deploy-pages` and is the only job that holds `pages: write` and `id-token: write`. The workflow policy admits exactly that job and that upload, and refuses any other permission, environment, trigger, runner, action pin or input; `workflow-provenance.json` records both actions.
