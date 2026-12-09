<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SPIKE-QUALITY-GATE — repository foundation
-->

<p align="center">
  <img src="docs/assets/spike-quality-gate_header.png" width="1280" alt="Spike Quality Gate: Versioned event-data quality policies and reports">
</p>

# Spike Quality Gate

[![Repository correctness](https://github.com/anulum/spike-quality-gate/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/anulum/spike-quality-gate/actions/workflows/ci.yml)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-ea4aaa?logo=githubsponsors&logoColor=white)](https://github.com/sponsors/anulum)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-anulum-ffdd00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/anulum)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![REUSE status](https://api.reuse.software/badge/github.com/anulum/spike-quality-gate)](https://api.reuse.software/info/github.com/anulum/spike-quality-gate)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17644/badge)](https://www.bestpractices.dev/projects/17644)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24989317.svg)](https://doi.org/10.5281/zenodo.24989317)

Spike Quality Gate is being built to evaluate event datasets and closed capture windows against immutable, versioned quality policies. It will retain timestamp, population, exposure, polarity, rate and capture-coverage checks with complete located evidence and explicit unknowns. This checkout contains repository validation tooling and documentation. Full foundation qualification is in progress. There is no installed event-quality package, quality-check runner, public quality command or qualified quality report.

Spike Quality Gate is part of the **SC Neuromorphic Computing Systems** group (SC-NEUROMORPHIC-COMPUTING-SYSTEMS). The [group and project map](docs/ecosystem.md), shared by every repository of the group, shows the whole programme and where this repository sits in it.

<p align="center">
  <a href="docs/ecosystem.md"><img src="docs/assets/sc_neurocore_group_map.svg" width="960" alt="Group map of the SC Neuromorphic Computing Systems programme: every repository and where it sits"></a>
</p>

## Boundary

This project owns measurements, typed quality policy, scoped reports and independent replay of its semantics. Spike Log owns container decoding and capture closure; Spike Format Bridge owns conversion and loss ancestry. Evidence Manifest Toolkit owns shared evidence operations. Studio renders existing findings; dataset generators, benchmarks and the experiment ledger consume exact reports.

Sensor silence does not prove a capture gap or a dead pixel. Missing source, clock, exposure or coverage stays unavailable. Conversion attribution cannot remove an adverse measurement. A quality pass covers the declared checks and policy; it does not establish every downstream scientific claim.

## Current tooling

Seven repository controls inspect metadata, source attribution, workflows, dependency alignment, native documentation, inventory and preflight orchestration. Native-tool bootstrap checks selected executable and licence bytes. Domain capabilities, claims and qualified formats remain empty at architecture-only maturity.

Use the exact environment in [Contributing](CONTRIBUTING.md). Named commands are make metadata, make source-provenance, make workflows, make dependencies, make docs, make inventory and make licence. Full CI/preflight belongs in CI or an explicitly admitted pre-push environment. See [Validation](VALIDATION.md).

Read [Architecture](ARCHITECTURE.md), [support](SUPPORT.md), [security reporting](SECURITY.md) and [citation metadata](CITATION.cff). No released quality package, admitted measurement policy, actual dataset or live-capture evaluation, physical health result or hosted service is claimed.

## Licence

Source is licensed under [AGPL-3.0-or-later](LICENSE). A commercial licence is available through the contact in [NOTICE](NOTICE.md).

<!-- standards:start -->
<!-- tier0v2:hand-written pending-regeneration -->
## Standards

**Implements:** REUSE · SPDX 2.1 · CycloneDX 1.6 · CFF 1.2.0 · OpenSSF Best Practices (passing)

**Practices:** typed (mypy strict) · tested with 100 % statement and branch coverage · CodeQL · Bandit · Gitleaks · dependency-audited · hash-locked dependencies · independently reviewed. Details in [PRACTICES.md](PRACTICES.md); full statement with evidence in [COMPLIANCE.md](COMPLIANCE.md).
<!-- standards:end -->

<p align="center">
  <a href="https://www.anulum.li">
    <img src="docs/assets/protoscience_logo.png" height="44" alt="PROTOSCIENCE">
  </a>
  <br><br>
  <a href="https://www.anulum.li">
    <img src="docs/assets/brand/anulum_aaa_transparent.png" height="70" alt="ANULUM">
  </a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.anulum.li">
    <img src="docs/assets/fortis_studio_logo.jpg" height="70" alt="Fortis Studio">
  </a>
  <br>
  <em>Developed by <a href="https://www.anulum.li">ANULUM</a> / Fortis Studio under PROTOSCIENCE</em>
</p>

## Text and data mining reservation
The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-10-19. Requests for permission: contact the
rightsholder through the contact listed in this repository.
