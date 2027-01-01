# Project Roadmap

## Overview

SPE develops an executable policy simulation platform for comparing alternatives under common conditions. The [current project status](../specifications/ProjectStatus.md) records milestone and RP states.

## Current Project Status

[Simulation Specification v6](../specifications/SimulationSpecification_v6.md) is in place. M20 completed the limited adoption and reproduction of the [fixed F / SQ / N3 development baseline](../engine/baselines/f-sq-n3-20261130/README.md). M18 remains suspended. The legacy M19–25 workstream, including M-19/R4, remains on HOLD. RP-023 is CLOSED by Owner Decision under the [Final Owner ruling](https://github.com/spe-flatvat/SPE/blob/116192823212a8b943ece241ddb5817f6a2883d5/handoff/chatgpt-rp023-final-closure-owner-ruling-20270101/Owner_Ruling_Receipt.md). The Owner adopted the four Accepted limited Workflow reviews with no revision requests. Gemini could not retrieve the body of Review_Request.md and excluded its detailed requirements from its check. Earlier revision candidates are NOT ADOPTED, revision work has ended, and existing reviews, evidence and unresolved Findings are preserved. [New M-25 development](https://github.com/spe-flatvat/SPE/blob/bed75dea7b8849b0967aca5aa4a25c77a68d4aa2/handoff/chatgpt-m25-issuance-20270101/Owner_Ruling_Receipt.md) continues independently. RP-024 publication is complete. Overall RP-024 is COMPLETED by Owner ruling.

## Development Priorities

- Continue the development direction established by the [Second Milestone Declaration](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md). Make the mechanism for eliminating unrecoverable input VAT in F calculable and compare F with Status Quo under common conditions. Use N3 as the priority extension. N and C3 (formerly F3) are reference and stress-test policies; R4 remains deferred.
- Use the accepted Engine v7.0 fixed build for the current public comparisons and retain M20 as the earlier development baseline. See [Project Status](../specifications/ProjectStatus.md#4-development-direction) for the v5/v6/v7.0 comparison and its evidence limits.
- Remaining work includes expanded SIMULATE settings and verification on iPhone Safari and through the full Colab workflow. The v7.0 representative cases did not exercise the new-credit pathway because no new borrowing was requested. Policy-specific labour supply and endogenous interest-rate responses remain structural limitations. These are candidates for separate Owner decisions.

## Delivery and Verification

Preserve the link between policy text and model behavior. Record approximations, external assumptions, unimplemented effects and comparison limits. Use reproducibility, fiscal and numerical consistency, and controls against double counting to assess calculation results. Deliver the run entry point, inputs and output evidence with comparison data suitable for review.

## RP-024 Adoption and Publication

Policy documents formally adopted on 2026-12-12 ([Owner receipt](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md), main commit `ed36668086af97f1b7cb43f86f694adab86c3b32`). HTML placed on main at `93cf2ed47837be6953de525fa5492348e2b7474f` for Colab retrieval. [Version 1.0](https://github.com/spe-flatvat/SPE/commit/7b098232bc4abdc53366d3b70cf31302544e376d) was followed by [Version 1.01](https://github.com/spe-flatvat/SPE/commit/e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4) under the [Version 1.01 Owner publication ruling](https://github.com/spe-flatvat/SPE/blob/11ae94a57857fc1c0f32dc64517d422bbcac252d/handoff/chatgpt-rp024-v101-publication-owner-ruling-20270101/Owner_Ruling_Receipt.md). RP-024 was formally completed on 2027-01-01 ([Owner completion ruling](https://github.com/spe-flatvat/SPE/blob/f4eb3e626843c52e4d10ce8ad74fe2bd75f5506a/handoff/chatgpt-rp024-completion-owner-ruling-20270101/Owner_Ruling_Receipt.md)).

- **COMPARE:** 12 cases and 19 indicators. Six formal compound-risk cases and six peacetime cases approved for publication with disclosure of their different Python environment.
- **SIMULATE:** Six fixed compound-risk cases. **ADVANCED:** fixed source retrieval and reproduction guidance for Notebook, Colab and Linux.
- **Installation and operation:** The Work handoff [fixed delivery](https://github.com/spe-flatvat/SPE/commit/8911deb82712275f63114aee1c81f9bc4b871d29) contained 375 files. Owner reported 370/370 installed files verified after retrieval from fixed main and a successful Pages workflow #7 in 20 seconds. Owner also reported observing the peacetime 0% comparison screen and the independent indicator selectors. On the public site in Android Chrome, F at −0.5% non-labour growth and compound risk completed its 30-year run in 4 min 42 sec. The 2055 real GDP was ¥379.740 trillion and real household disposable income was ¥216.308 trillion. Screen observations cover the reported views and run. The 370/370 verification covers the installed files. These are Owner-reported results.
- **Verification limits:** iPhone Safari, the full Colab workflow and a public-site re-verification of all six SIMULATE cases remain unperformed.
