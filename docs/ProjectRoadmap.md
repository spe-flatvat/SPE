# Project Roadmap

## Overview

SPE develops an executable policy simulation platform for comparing alternatives under common conditions. The [current project status](../specifications/ProjectStatus.md) records milestone and RP states.

## Current Project Status

[Simulation Specification v6](../specifications/SimulationSpecification_v6.md) is in place. M20 completed the limited adoption and reproduction of the [fixed F / SQ / N3 development baseline](../engine/baselines/f-sq-n3-20261130/README.md). M18 remains suspended. The legacy M19–25 workstream and RP-023 remain on HOLD, and RP-024 policy documents are formally adopted; overall RP-024 remains PENDING.

## Development Priorities

- Continue the development direction established by the [Second Milestone Declaration](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md). Make the mechanism for eliminating unrecoverable input VAT in F calculable and compare F with Status Quo under common conditions. Use N3 as the priority extension. N and C3 (formerly F3) are reference and stress-test policies; R4 remains deferred.
- Use the fixed M20 baseline for reproducible comparisons. Continue refining household distribution, demand and supply, fiscal dynamics and shock recovery in separately identified development handoffs. The [integrated runner handoff](https://github.com/spe-flatvat/SPE/blob/9b687e8c56206df5f28eb7eb9b06651f74f46204/handoff/chatgpt-common-integrated-runner-20261211/Stage_B/Report.md) records the current integrated calculation and its limitations.
- Prepare provisional publication materials with traceable annual results, comparison data and readable explanations of policy mechanisms, assumptions and known limitations. Policy documents may precede calculation results; verified revised-policy results are targeted for 2027-01-01. Colab retrieval and display preparation remain pending. Publication remains subject to an Owner decision under the existing [Workflow](Workflow.md).

## Delivery and Verification

Preserve the link between policy text and model behavior. Record approximations, external assumptions, unimplemented effects and comparison limits. Use reproducibility, fiscal and numerical consistency, and controls against double counting to assess calculation results. Deliver the run entry point, inputs and output evidence with comparison data suitable for review.

## RP-024 Adoption

Policy documents formally adopted on 2026-12-12 ([Owner receipt](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md), main commit `ed36668086af97f1b7cb43f86f694adab86c3b32`). HTML placed on main at `93cf2ed47837be6953de525fa5492348e2b7474f` for Colab retrieval. RP-024 remains PENDING overall; revised-policy model integration, calculation and publication remain incomplete. M18 SUSPENDED, M19/RP-023 HOLD, M20 COMPLETED and R4 deferred remain unchanged.
