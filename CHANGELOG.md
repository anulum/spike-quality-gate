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

### Added

- The `event_data_quality.report.v1` wire schema is hosted under `schemas/`, byte for byte as its reviewed design, with a pinned copy of the EVIDENCE-MANIFEST-TOOLKIT manifest schema it refers to. `tools/report_schema.py` validates a report's exact bytes against them offline: strict JSON first (UTF-8, no repeated member, no NaN or Infinity, no lone surrogate, integers within the IEEE 754 safe range, finite numbers, at most 4 MiB and 64 levels), then Draft 2020-12 with both schemas checked against their SHA-256 pins. Every issue is located and worded by the tool, never by the parser or the report, and no input makes it raise. As a program it prints one canonical JSON object and exits 0, 1, 2 or 3. The nine shape cases of the design's vector specification are its fixtures, each with its exact expected issues. This is structural validation only; no quality check is implemented.
