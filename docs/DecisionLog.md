# Decision Log

**Version:** v0.7

**Last Updated:** 2027-01-01

**Updated By:** Project Owner

## Purpose

The Decision Log records **project-level architectural and modelling decisions** together with their rationale.

Its purpose is to preserve the reasoning behind accepted design choices and to prevent unnecessary reopening of settled discussions.

Documentation mistakes and factual corrections are **not** recorded here; they belong in **Errata.md**.

---

## Status Legend

| Status | Meaning |
|---------|---------|
| Accepted | Agreed and currently in effect. |
| Pending | Principle agreed, implementation details still under discussion. |
| Planned | Scheduled for a future phase. |
| Deferred | Explicitly postponed to a later phase. |

---

## Decisions

| ID | Status | Decision | Rationale | Phase |
|----|--------|----------|-----------|-------|
| **DL-014** | Approved | Adopt RP-024 revised policy documents as canonical policy design baseline. | Four-AI review and twenty Owner decisions; model integration and publication remain separate. | Post-M20 |
| **DL-001** | Approved | Adopt **SUZUME Model** as the canonical internal model name and apply the transition retrospectively to Canonical Documents only. | The GitHub repository remains the sole Canonical Source. Retrospective updates are limited to Canonical Documents, while Non-Canonical materials are preserved as historical artifacts. See detailed resolution below. | 0.5 |
| **DL-002** | Accepted | Remove the population target (85 million) as a hard evaluation constraint. | Since Specification v5, population is treated as a comparative indicator rather than a pass/fail criterion. | 0.5 |
| **DL-003** | Accepted | Fix **α = 0.35**. | Prevent unnecessary model instability. Reconsider only if Phase 2 demonstrates a concrete analytical need. | 0.5 |
| **DL-004** | Accepted | Fix **φ = 0.15**. | Same rationale as DL-003. Sensitivity analysis is intentionally deferred to Phase 2. | 0.5 |
| **DL-005** | Accepted | Use the **Noble Shift Anchor version** as the official comparison baseline. | Maintains compatibility with historical reports. Machine-calculated results remain available as a comparison reference because they indicate that the Anchor version may represent a slightly stricter scenario. | 0.5 |
| **DL-006** | Accepted | Treat the R4 Tax Leakage Resolution effect as a **reference scenario**, not the main comparison case. | Prevents self-favouring bias while preserving the hypothesis for future evaluation. | 0.5 |
| **DL-007** | Accepted | Introduce explicit Source Tags with documented classification rules. | Each tag shall include a one-line criterion defining when it applies. Current tag set: **[Document]**, **[User Design]**, **[Model Assumption]**, **[Co-design]**, **[Future Concept]**. | 0.5 |
| **DL-008** | Planned | Separate documentation into **Part A (Implemented Model)** and **Part B (Future SPE Architecture)**. | Prevent confusion between implemented simulation behaviour and future architectural concepts. | 0.5 |
| **DL-009** | Approved | Formal Freeze of Original SimulationSpecification_v5. | Original v5 is adopted as Frozen Baseline and Canonical Source. Reconstructed v5 is excluded/discarded due to Reconstruction Regression risks. | 1.0 |
| **DL-010** | Approved | Repository Governance & AI Review Policy. | Establish Authority, AI role, and Owner-confirmed snapshot requirements. | 1.0 |
| **DL-011** | Approved | Simulation Specification v5 → v6 Migration completed. | Records completion of RP-017 migration and separation of Migration (RP-017) from Authoring (RP-018). | 1.0 |
| **DL-012** | Approved | Apply the RP-022 retained fiscal-model decision to the M18 endpoint evaluation contract. | Preserve approved fiscal semantics and prevent unapproved PB or fiscal-divergence compliance judgments. | M18 Resumption Preparation |
| **DL-013** | Approved | Adopt the 2026-11-30 F / SQ / N3 fixed development baseline within the limited M20 scope. | Preserve a reproducible comparison baseline with fixed inputs and provenance. | M20 |

### DL-013: M20 共通経済財政シミュレーション固定開発基準整備

- **Status:** Approved, limited scope
- **Date:** 2026-12-02
- **Decision:** Adopt the 12 unchanged source artifacts and one operational README in `engine/baselines/f-sq-n3-20261130/` as the fixed F / SQ / N3 development baseline.
- **Completion:** Formal placement, source byte identity, fixed dependency retention, and reproduction from the formal placement. The final reproduction is scheduled for the subsequent Colab execution.
- **Retention:** Annotated tags `m20-baseline-20261130-source` at `cd441e1c24d79ebd0ea9eb718081bf201deeed68` and `m20-baseline-20261130-claude-deps` at `b1ef97216018c737e7675a9dced5b474ea457504`.
- **Boundary:** Existing M19–25 HOLD work and RP-023 HOLD remain in force. RP-024 remains PENDING. Policy adoption, national estimate validity, publication approval, acceptance and closure of existing HOLD work are outside the decision. The N3 medical draft is retained as a fixed replay dependency.
- **Evidence:** [Owner execution request](https://github.com/spe-flatvat/SPE/blob/bfa823ab4666b92bdf17a92f850798c9a4050c2d/handoff/chatgpt-m20-formal-baseline-adoption-request-20261202/SPE_Work_M20_Formal_Baseline_Adoption_Request_20261202.md), [Owner approval receipt](https://github.com/spe-flatvat/SPE/blob/38dbc0de202f02e6bfab3a55901aba23b913d902/handoff/chatgpt-m20-formal-baseline-adoption-request-20261202/SPE_M20_Owner_Approval_Receipt_20261202.md).

- **Completion outcome (2026-12-02 JST):** Completed by Owner decision. All four M20 conditions satisfied: formal placement (14/14 including DecisionLog), source identity (12/12), fixed dependency retention (2 tags, 41 commits, 339/339 originals), formal-version Colab reproduction (11 stages, 121/121 outputs, exit 0). Claude independent verification: PASS_WITH_LIMITATIONS, zero mismatches; 134/134 generated files verified. Colab execution evidence is record-based; direct observation, clean-clone/setup evidence, Git/openpyxl versions, tag protection and full generation-time custody remain unverified. X2 partially supplemented; X1, D1–D6, V1–V2 and existing boundaries remain unchanged.
- **Completion evidence:** [Owner completion receipt](https://github.com/spe-flatvat/SPE/blob/3d53c415509dbc7f83cd3d907c50c15266c3f47f/handoff/chatgpt-m20-completion-20261202/SPE_M20_Owner_Completion_Receipt_20261202.md), [Colab results](https://github.com/spe-flatvat/SPE/tree/fa0597bae0ff61c2a6cef9c1e24c48af0f9b08ed/handoff/colab-m20-reproduction-20261202), [Claude independent verification](https://github.com/spe-flatvat/SPE/blob/114596c9c4179e4c86e746cd438e17023f03a501/handoff/claude-m20-formal-reproduction-verification-20261202/Report.md).

### DL-012: RP-022 Retained Fiscal Model Application to M18

- **Status:** Approved
- **Decision:** Apply the RP-022 retained fiscal-model decision to the M18 endpoint evaluation contract.
- **Phase:** M18 Resumption Preparation
- **Rationale:**
  - RP-022 Sections 49 and 51 establish the approved fiscal-model semantics and audit closure boundaries.
  - `bonds = max(expenditure - tax_revenue, 0)` remains unchanged.
  - `bonds` represents a model-defined nonnegative fiscal funding gap, not verified total government bond issuance or Primary Balance.
  - Annual and 2055 `bonds` values remain valid outputs and descriptive cross-scenario comparison inputs.
  - Independent PB calculation and PB compliance judgment are not adopted.
  - No automatic fiscal divergence pass/fail threshold is authorized.
  - Population remains a reference indicator. Existing Gini and Tax Revenue / Nominal GDP constraints remain applicable.
  - The historical PB-related mandatory-constraint wording in `SimulationSpecification_v6.md` is not an operative M18 compliance requirement under the approved RP-022 decision.
- **Boundary:** This decision does not modify historical specifications, authorize fiscal-schema migration, certify regression execution, or authorize M18 implementation resumption.
- **Evidence:** RP-022 Sections 45, 49, 50, and 51; commit `af4e42af1a66b22891301e70758e422b93cb2bb6`.

### DL-001: Model Name Transition (TSUBAME to SUZUME)

- **Status:** Approved
- **Date:** 2026-07-19
- **Resolution:**
  The transition from TSUBAME Model to SUZUME Model shall be applied retrospectively only to Canonical Documents (i.e., files maintained within the GitHub repository). Materials outside this repository—such as historical chat logs, private archives, or drafts—are classified as Non-Canonical. Mandatory updates do not apply to Non-Canonical materials, allowing them to retain their historical context.
- **Rationale:**
  The scope boundary is based on the governance principle established by DL-009 and DL-010:
  1. The GitHub repository (`main` branch) remains the sole Canonical Source.
  2. Repository consistency and integrity have priority over historical reconstruction.
  3. Non-Canonical materials are preserved as historical artifacts rather than governed specifications.
  4. Limiting retrospective updates to Canonical Documents minimizes potential copyright-related risk while ensuring that the current specifications remain coherent and consistent.

### Governance Principles (DL-010)
- AI reviews are valid only against an Owner-confirmed snapshot.
- Technical means do not imply authority to determine the canonical repository state.
- The Project Owner remains the sole authority for confirming the canonical repository state.

---

# Deferred (Phase 2)

| ID | Topic | Reason |
|----|-------|--------|
| **DF-001** | Sensitivity analysis of α and φ | Stable baseline takes priority during Phase 1. |
| **DF-002** | Population model recalibration | Requires additional demographic validation. |
| **DF-003** | GDP–Real Wage resource constraint | Future model enhancement after baseline validation. |
| **DF-004** | State Score implementation | Depends on completion of the SPE architecture. |
| **DF-005** | State Machine implementation | Depends on State Score and Engine Layer definitions. |

---

# Relationship to Other Governance Documents

| Document | Purpose |
|----------|---------|
| **Glossary.md** | Terminology and model definitions (Single Source of Truth). |
| **DecisionLog.md** | Records architectural and modelling decisions. |
| **Errata.md** | Records documentation errors and factual corrections. |

Together these documents form the project's **Governance Documents**.

---

# Maintenance Policy

- Decisions are recorded **only after consensus**.
- Documentation errors belong in **Errata.md**, not here.
- A single event may appear in both documents when a design decision requires a documentation correction.
- Deferred items are **intentional postponements**, not rejected ideas.



### DL-014: RP-024 Policy Document Adoption

- **Status:** Approved
- **Decision Date:** 2026-12-12 JST
- **Decision Authority:** Project Owner
- **Decision:** Adopt revised RP-024 policy documents as canonical policy design baseline.
- **Scope:** SQ, F, N3, N, C3, common risks, comparison, proposals and explanatory documents.
- **Rationale:** Establish consistent policy design for subsequent simulation and provisional publication after four-AI review and twenty Owner decisions.
- **Boundary:** Existing simulation specifications, historical calculations and fixed M20 baseline remain unchanged. Policy adoption does not authorize publication or validate simulation results.
- **Evidence:** Policy documents formally adopted on 2026-12-12 ([Owner receipt](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md), main commit `ed36668086af97f1b7cb43f86f694adab86c3b32`). HTML placed on main at `93cf2ed47837be6953de525fa5492348e2b7474f` for Colab retrieval. RP-024 remains PENDING overall; revised-policy model integration, calculation and publication remain incomplete. M18 SUSPENDED, M19/RP-023 HOLD, M20 COMPLETED and R4 deferred remain unchanged.
- **Source:** `6d0db5e062c88e936fa4fa5f6611dd9ece8b135b`.

### DL-015: RP-023 Option A Closure and Limited Workflow Amendment

- **Status:** Approved
- **Decision Date:** 2027-01-01 JST. Effective upon the Owner’s formal main placement.
- **Decision Authority:** Project Owner.
- **Decision:** RP-023 is **CLOSED by Owner Decision**. Earlier RP-023 revision candidates are **NOT ADOPTED** and their revision work has ended. Existing reviews, evidence and unresolved Findings retain their recorded status.
- **Scope:** Adopt only the incident-handling rule added to Workflow §2 and the four management-document updates recording this decision. Apply STOP to the affected work and Reject to affected deliverables when a serious deviation occurs. Preserve unaffected valid results and independent work. The Owner determines resumption or substitute work.
- **Boundary:** Legacy M19–25 and M-19/R4 remain on HOLD. [New M-25 development](https://github.com/spe-flatvat/SPE/blob/bed75dea7b8849b0967aca5aa4a25c77a68d4aa2/handoff/chatgpt-m25-issuance-20270101/Owner_Ruling_Receipt.md) continues independently. This decision grants no Finding closure, Freeze, or acceptance of the earlier RP-023 candidates.
- **Evidence:** [Final Owner ruling](https://github.com/spe-flatvat/SPE/blob/116192823212a8b943ece241ddb5817f6a2883d5/handoff/chatgpt-rp023-final-closure-owner-ruling-20270101/Owner_Ruling_Receipt.md). The Owner adopted the four Accepted limited Workflow reviews with no revision requests. Gemini could not retrieve the body of Review_Request.md and excluded its detailed requirements from its check. Earlier evidence: [Option A Owner ruling](https://github.com/spe-flatvat/SPE/blob/4bec8c72a774a5e0b127f49ed416b144c7f4981b/handoff/chatgpt-rp023-closure-owner-ruling-20270101/Owner_Ruling_Receipt.md) and the [RP inventory](../specifications/RPInventory.md).
