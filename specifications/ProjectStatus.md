# Project Status

Version: v0.8

Status: Active

Last Updated: 2026-12-12

## Purpose

This document summarizes the current official state of the SPE project.

## 1. Current Phase

- Development Model: Milestone-based
- M1 — Migration Review Complete: Completed
- M2 — Migration Recovery Complete: Completed
- M3 — Specification Baseline Freeze: Completed
- M4 — Engine Prototype: Completed

[RP-022 §§1 and 51](RP-022.md) preserve the M1–M17 completion history. The Git references below show what was delivered for M5–M17. Each reference documents the implementation milestone and its scope.

| Milestone | Recorded completion history | Delivery evidence |
|---|---|---|
| M5 | Completed (existing record) | Provisional numeric dry run ([8edafab](https://github.com/spe-flatvat/SPE/commit/8edafabff636ac85cfe2311dd1ffff274e67a4dd)) |
| M6 | Completed (existing record) | Two-year state continuity ([2b77c35](https://github.com/spe-flatvat/SPE/commit/2b77c358a7a363426f20b581a9abfc806ac9e798)) |
| M7 | Completed (existing record) | Annual input runner ([0badde2](https://github.com/spe-flatvat/SPE/commit/0badde25304924adc161d71373f2b083765594b1)) |
| M8 | Completed (existing record) | External scenario inputs ([f6fec8e](https://github.com/spe-flatvat/SPE/commit/f6fec8e399fb47affd6c5ba08dcd3f5fbe0c37d5)) |
| M9 | Completed (existing record) | Multi-scenario comparison ([38bd0b7](https://github.com/spe-flatvat/SPE/commit/38bd0b71093d1f0ca5c62cfad310716540f85b4f)) |
| M10 | Completed (existing record) | Structured results interface ([1358b1c](https://github.com/spe-flatvat/SPE/commit/1358b1c3060319ebae4e08257ee50b513d6b8c86)) |
| M11 | Completed (existing record) | Scenario registry and batch comparison ([737713d](https://github.com/spe-flatvat/SPE/commit/737713dc5661ca74e3f0d66ff4e58ad8af79719d)) |
| M12 | Completed (existing record) | Scenario validation and integrity checks ([1d8b8cf](https://github.com/spe-flatvat/SPE/commit/1d8b8cfc8ead9fb41b712dee6a4d7c67eaf6c505)) |
| M13 | Completed (existing record) | Scenario input schema validation ([814215a](https://github.com/spe-flatvat/SPE/commit/814215ac23dd027152614c77cb08c7403d75da6f)) |
| M14 | Completed (existing record) | Real median wage anchor interpolation ([cb0dce3](https://github.com/spe-flatvat/SPE/commit/cb0dce3af970d321d0e6695712346a5947099249)) |
| M15 | Completed (existing record) | Optional wage anchors in annual transitions ([2d1067b](https://github.com/spe-flatvat/SPE/commit/2d1067b3262533bf1afb5a2f26003bab1320e2e7)) |
| M16 | Completed (existing record) | Optional real median wage outputs and validation ([0d018fd](https://github.com/spe-flatvat/SPE/commit/0d018fdef6ac1b9e475202d870d33189c0a56789)) |
| M17 | Completed (existing record) | Optional Gini anchor interpolation and validation ([2ecf9ea](https://github.com/spe-flatvat/SPE/commit/2ecf9eac52e6cff4b861b043a4869456da8d199f)) |

- **M18 — SUSPENDED.** [RP-022 §51](RP-022.md#515-m18-resumption-separation) and [DL-012](../docs/DecisionLog.md#dl-012-rp-022-retained-fiscal-model-application-to-m18) record the retained-model boundaries. [R2 regression acceptance](M18-R2_Regression_Acceptance.md) and [R3 static compatibility acceptance](M18-R3_Static_Compatibility_Acceptance.md) are scope-limited. The endpoint evaluator was subsequently committed ([e223892](https://github.com/spe-flatvat/SPE/commit/e2238922193107f204805d9f25d6ddd6f764eced)). Runtime compatibility, explicit implementation resumption and milestone completion remain unconfirmed.
- **M19 — HOLD.** The legacy M19–25 workstream remains on HOLD. Limited decisions and Slice A work are recorded in [the existing close-preparation report](https://github.com/spe-flatvat/SPE/blob/34a4eb5e6d258c8239e941441b22bdad2ba1b1c7/handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md).
- **M20 — COMPLETED.** The [Owner completion decision](https://github.com/spe-flatvat/SPE/blob/3d53c415509dbc7f83cd3d907c50c15266c3f47f/handoff/chatgpt-m20-completion-20261202/SPE_M20_Owner_Completion_Receipt_20261202.md) dated 2026-12-02 records completion of the limited fixed F / SQ / N3 development baseline. The [operational baseline](../engine/baselines/f-sq-n3-20261130/README.md) was placed on main at [cd70349](https://github.com/spe-flatvat/SPE/commit/cd7034983ebf857f7f1b343e87b9d16bdaaef4a0) under [DL-013](../docs/DecisionLog.md#dl-013-m20-共通経済財政シミュレーション固定開発基準整備). The completion scope includes the recorded Colab reproduction and its verification limitations. The legacy M19–25 HOLD workstream retains its own status.
- **RP-023 — HOLD.** See the [RP inventory](RPInventory.md) for review evidence.
- **RP-024 — PENDING (policy adoption completed).** Policy documents formally adopted on 2026-12-12 ([Owner receipt](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md), main commit `ed36668086af97f1b7cb43f86f694adab86c3b32`). HTML placed on main at `93cf2ed47837be6953de525fa5492348e2b7474f` for Colab retrieval. RP-024 remains PENDING overall; revised-policy model integration, calculation and publication remain incomplete. M18 SUSPENDED, M19/RP-023 HOLD, M20 COMPLETED and R4 deferred remain unchanged.

## 2. Current Canonical Specification

- Document: [Simulation Specification v6](SimulationSpecification_v6.md)
- Baseline: Post-RP-021, with the retained fiscal-model boundaries recorded in RP-022 and DL-012.
- Migration Omissions identified during M1 have been recovered through M2.

## 3. Known Specification Gaps

Known Specification Gaps are tracked independently.

A Specification Gap does not prevent completion of a Milestone unless explicitly included in that Milestone's completion criteria.

## 4. Development Direction

Post-M20 work continues to refine household and supply behavior, fiscal dynamics and recovery, and the integration of SQ, F and N3 (see the [integrated runner handoff](https://github.com/spe-flatvat/SPE/blob/9b687e8c56206df5f28eb7eb9b06651f74f46204/handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Report.md)). These are development handoffs. Provisional publication is in preparation and publication approval remains pending. See the [Project Roadmap](../docs/ProjectRoadmap.md).

Review Proposals remain change records. Project progress is measured by Milestones.
