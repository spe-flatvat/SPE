# Project Status

Version: v0.9

Status: Active

Last Updated: 2027-01-01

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
- **M24 — COMPLETED.** The [existing M24 main integration receipt](https://github.com/spe-flatvat/SPE/blob/c2a228924f186ba61e9bbdb478b0487409ee862f/handoff/chatgpt-m24-main-integration-receipt-20261229/Main_Integration_Receipt.md) records completion for `engine/m24_v1/` at `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1`. The subsequent [Owner Acceptance](https://github.com/spe-flatvat/SPE/blob/62ef3516e5cc2b7c3332abb7debb5446c4e61d10/handoff/chatgpt-v7-final-acceptance-owner-ruling-20261231/Owner_Ruling_Receipt.md) confirmed Engine v7.0, placed on [main at `d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`](https://github.com/spe-flatvat/SPE/tree/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate). Its scope includes the retained N3 zero net issuance goal, guarded F LEDGER and BASE foreign-currency assumption.
- **RP-023 — CLOSED by Owner Decision.** The earlier RP-023 revision candidates are **NOT ADOPTED**. Revision work has ended. Existing reviews, evidence, and unresolved Findings are preserved in their recorded states. See the [RP inventory](RPInventory.md) and [Owner ruling](https://github.com/spe-flatvat/SPE/blob/4bec8c72a774a5e0b127f49ed416b144c7f4981b/handoff/chatgpt-rp023-closure-owner-ruling-20270101/Owner_Ruling_Receipt.md). The [Final Owner ruling](https://github.com/spe-flatvat/SPE/blob/116192823212a8b943ece241ddb5817f6a2883d5/handoff/chatgpt-rp023-final-closure-owner-ruling-20270101/Owner_Ruling_Receipt.md) records the final adoption. The Owner adopted the four Accepted limited Workflow reviews with no revision requests. Gemini could not retrieve the body of Review_Request.md and excluded its detailed requirements from its check.
- **M19–25 / M-19 / R4 — legacy HOLD maintained.** The [new M-25 development](https://github.com/spe-flatvat/SPE/blob/bed75dea7b8849b0967aca5aa4a25c77a68d4aa2/handoff/chatgpt-m25-issuance-20270101/Owner_Ruling_Receipt.md) continues independently.
- **RP-024 — COMPLETED (Owner-approved formal completion).** Policy documents formally adopted on 2026-12-12 ([Owner receipt](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md), main commit `ed36668086af97f1b7cb43f86f694adab86c3b32`). HTML placed on main at `93cf2ed47837be6953de525fa5492348e2b7474f` for Colab retrieval. Version 1.0 and Version 1.01 were formally published. See [publication scope and post-installation evidence](../docs/ProjectRoadmap.md#rp-024-adoption-and-publication). RP-024 was formally completed on 2027-01-01 ([Owner completion ruling](https://github.com/spe-flatvat/SPE/blob/f4eb3e626843c52e4d10ce8ad74fe2bd75f5506a/handoff/chatgpt-rp024-completion-owner-ruling-20270101/Owner_Ruling_Receipt.md)).

## 2. Current Canonical Specification

- Document: [Simulation Specification v6](SimulationSpecification_v6.md)
- Baseline: Post-RP-021, with the retained fiscal-model boundaries recorded in RP-022 and DL-012.
- Migration Omissions identified during M1 have been recovered through M2.

## 3. Known Specification Gaps

Known Specification Gaps are tracked independently.

A Specification Gap does not prevent completion of a Milestone unless explicitly included in that Milestone's completion criteria.

## 4. Development Direction

Claude's [read-only v5/v6/v7.0 comparison](https://github.com/spe-flatvat/SPE/tree/3f92b9146421b841d8e9ccecd0f38c564cc80e12/handoff/claude-engine-v5-v6-v7-comparison-20270101) uses the v5 specification and the v6 specification plus M4–M18 prototypes as analytical groupings. The v5 specification compared five policies with simplified annual formulas and lacks runnable source in the repository. The v6 implementation standardized inputs, code and outputs for a three-year prototype without policy comparison. The accepted v7.0 engine applies common accounting and linked production, investment, consumption, prices and external balances to 30-year SQ / F / N3 comparisons. The study did not rerun v5 or v6 or validate predictive accuracy. See the [Project Roadmap](../docs/ProjectRoadmap.md#development-priorities) for remaining limitations.

Review Proposals remain change records. Project progress is measured by Milestones.
