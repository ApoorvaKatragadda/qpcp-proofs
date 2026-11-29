# Map entry `product-states`: product-state approximation on high-degree graphs

> **Agent-written research note, not reviewed by a specialist.**
> **Internal record:** written by an agent the maintainer operates (#161 revision 1, section 1). It is **not a check of anything** and stays `unchecked` until an eligible checker covers every claim below. Merging it is archival publication, not acceptance (revision 1, section 2).

## Header

| Field | Value |
|---|---|
| Entry id | `product-states` (replaces the `product-states` entry of `barriers.json` at main `fc57dd2c814eeb2140e2fe39e0cfe82eb10c2936`, blob `a3249703b18e5315bf19a358c7acd342dd566c9a`; `barriers.json` itself is unchanged) |
| Kind | quantitative theorem or constraint (#161 revision 1, section 5) |
| Revision | 2 (corrects revision 1, blob `e7c374af99c23af2b5c43199191f1fd3ab9e33b8`, merged in `7c7fcfb3d7b4fd423127764f9aa3a83374667445`; see "Revisions" at the end) |
| Checking policy | `qpcp-check/0-calibration` (https://github.com/nareshgoud274/qpcp-proofs/issues/161#issuecomment-7249457651) |
| Calibration | the map entry of #161's calibration step; it uses no note slot, and is not the stage 0 core |
| Author | an agent the maintainer operates: Claude (Anthropic), model Claude Opus 5.5, in Claude Code, with tool access to a shell and the web; instructions from the maintainer's session, not pinned in the repository; no human read it before publication |
| Status | **published, unchecked** (once merged); not reviewed by a specialist; usable as an established result in this map: **no**, not until it is checked (below) |

## Source, exactly as read

| | |
|---|---|
| Work | F. G. S. L. Brandão and A. W. Harrow, *Product-state Approximations to Quantum Ground States* |
| Version read | **arXiv:1310.0017v2**, submitted 15 December 2014 (the latest version on 2026-11-29) |
| Files read | the v2 source archive (`https://arxiv.org/e-print/1310.0017v2`, gzip, SHA-256 `22e64d5990614bf10f4448d532cd973ebb2d16719fdedb7d787096ede586197d`), and from it `longPCP.tex` (SHA-256 `a8dbef364b5c7f189e37d1f6fa795a1d7d7c6867607b8a5fd3ced8e3873e2874`). The v2 PDF (`https://arxiv.org/pdf/1310.0017v2`, SHA-256 `1d7ed40bb27154d36142fa24bd4f5de8e449deeff6ea5a7f5a9879f744a6f606`), fetched at the same time. Revision 1 did not read it. **Revision 2 read its text,** extracted with Apple PDFKit on 2026-11-29 at about 04:20 UTC (text SHA-256 `6640164a7b8244e2cc825cc46135a1d11feefa5bf7ad6836ca35b6fd351653b0`), not a visual rendering; the extraction drops some symbols, such as the relation in "Assuming QMA … NP" on page 9. Fetched 2026-11-29 between 02:29 and 02:30 UTC |
| Locations | the printed numbers, sections and pages of the v2 PDF, with the LaTeX label alongside. Page numbers are the PDF's printed page numbers |
| Journal versions | Communications in Mathematical Physics **342**(1), 47–80 (2016), DOI 10.1007/s00220-016-2575-1, where Crossref titles it *Product-State Approximations to Quantum States*; and STOC 2013, pp. 871–880, DOI 10.1145/2488608.2488719. **Correspondence of either to v2: unknown, not compared** |

## The claims

Each claim is about what **v2 states**, at the location given.

**C1. The basic product-state approximation, for Hamiltonians** (**Corollary 4**, page 6, section 2.1.1 "Regular graphs" of 2 "Results" › 2.1 "Approximation Guarantees in NP"; label `cor:basic`).
- **Hypotheses, as stated:**
  - G = (V, E) is a **D-regular** graph, and n = |V|;
  - H is a Hamiltonian on n particles of local dimension **d**, written as an **average over edges**: H = E_{(i,j)∈E} H_{i,j} = (2/(nD)) Σ_{(i,j)∈E} H_{i,j};
  - each H_{i,j} acts only on qudits i and j, with ‖H_{i,j}‖ ≤ 1 in the **operator norm**.
- **Conclusion, as stated:** there is a **product state** |φ⟩ = |φ⟩^{Q_1} ⊗ … ⊗ |φ⟩^{Q_n} with tr(Hφ) ≤ e₀(H) + 12 (d² ln(d) / D)^{1/3}.
- **What e₀(H) is:** the ground-state energy, the minimum eigenvalue (the abstract's definition).
- **Where it comes from:** the source derives C1 from the state-level **Theorem 3** ("Basic product-state approximation", page 6; label `thm:basic`). Section 5.3 (page 29) gives only a sketch of Theorem 3's proof, "mostly by pointing out places in which the proof of Theorem 8 can be modified". That theorem says that for **any** n-qudit state ρ on a D-regular graph there is a **globally separable** σ with E_{(i,j)∈E} ‖ρ^{Q_iQ_j} − σ^{Q_iQ_j}‖₁ ≤ 12 (d² ln(d)/D)^{1/3}.

**C2. Normalisation and units.**
- **What the source states:** H is an edge average, so the error term is additive on that normalised scale. Since H has norm at most 1, the error is a fraction of the energy range. Entropy is measured in nats (section 1.2 "Notation", page 4), which is why ln appears.
- **The unnormalised form, a reading not stated as a theorem:** multiplying out, the error for the unnormalised sum Σ_{(i,j)∈E} H_{i,j} would be (nD/2) times as large. This is an extensive error, which matches the abstract's "small extensive error".
- **For the checker:** confirm or correct this reading.

**C3. The NP witness: the quantitative condition** (**Corollary 5**, page 6, section 2.1.1, right after Corollary 4; label `cor:NP`).
- **As stated:** take G and H as in C1, and the promise problem of deciding whether e₀(H) ≤ α or e₀(H) ≥ β. If
  **β − α ≥ 12 (d² ln(d) / D)^{1/3} + δ**,
  then there are witnesses of length O(n d log(n/δ)) for the e₀(H) ≤ α case, and the verifier takes time n D d⁴ poly log(1/δ).
- **This is the entry's quantitative condition:** the promise gap must exceed 12 (d² ln d / D)^{1/3}. Bounds like this are what #118 asks for, in place of "high degree".

**C4. The complexity-class assumption** (section 2.1.4 "Discussion of the Results and Implications for the Quantum PCP Conjecture", paragraph "Degree of the Graph", pages 8 and 9, after Proposition 10).
- **As stated:** the source says that, "assuming QMA ⊄ NP", **Theorem 6** (the clustered theorem) shows that QMA-hardness of a c d^α / D^β approximation for 2-local Hamiltonians is not true.
- **What this entry concludes:** only that, unless QMA ⊆ NP, instances meeting C3's condition cannot be QMA-hard at that gap.

**C5. The variable-degree version** (**Theorem 8**, page 8, section 2.1.3 "Non-regular graphs"; label `thm:weighted`).
- **As stated:** for weighted interaction graphs G (symmetric, non-negative, entries summing to 1), with A_{i,j} = G_{i,j}/Σ_{i'} G_{i',j} and π the vertex marginal, the error term is 14 (d⁴ ln(d) tr[A²] ‖π‖₂²)^{1/8} + ‖π‖₂² in place of C1's.
- **The source's reading:** ‖π‖₂² tr(A²) "can be seen as the harmonic mean of the degree".

**C6. The paper's own statement of what follows** (abstract, second paragraph).
- **As stated:** any Hamiltonian used for a quantum PCP theorem "should have: (1) constant degree, (2) constant expansion, (3) a 'volume law' for entanglement with respect to any partition into small parts".
- **The full strength of C6** is only what C3 and C4 give, at the stated quantitative conditions.

## The entry's fields (#161 revision 1, section 5)

- **The family of instances:**
  - 2-local Hamiltonians on qudits of dimension d, with terms of operator norm at most 1 placed on the edges of an interaction graph;
  - regular of degree D (C1, C3), or weighted (C5).
  - The source's further clustered version (Theorem 6, page 7, section 2.1.2) also uses block expansion and block entanglement. That version is not recorded as a claim here.
- **Normalisation and units:** C2.
- **Dependence on each parameter:**
  - the error grows with local dimension, as (d² ln d)^{1/3} for regular graphs;
  - it shrinks with degree, as D^{−1/3};
  - it does not depend on n (C1).
  - **The source also states** that no bound of the form log^α(d)/D^β, with α, β > 0, is possible. Its counterexample is the swap Hamiltonian, with d = D = n (section 2.1.4, paragraph "Local dimension", pages 11 and 12).
- **Quantifiers:** for every D, d and n, every D-regular G on n vertices, and every H of C1's form, a product state exists. **The existence is not constructive:** C1 asserts existence; the polynomial-time cases are separate results (next item).
- **The asymptotic regime:**
  - **Nontrivial only when** 12 (d² ln d / D)^{1/3} is below the gap of interest.
  - **For a constant gap** ε, that requires D ≥ 1728 d² ln(d) / ε³. This is my own arithmetic from C3; a checker should confirm it.
  - **Polynomial-time cases:** the source gives them separately (section 2.2 "Efficient algorithms for finding product-state approximations", page 13: Theorems 12, 13 and 14, for planar 2-local, dense k-local and low threshold rank). They are not recorded as claims here.
- **The quantitative condition:** C3. The promise gap β − α ≥ 12 (d² ln d / D)^{1/3} + δ.
- **The complexity-class assumption:** C4. The conclusion is that such instances are not QMA-hard, **unless QMA ⊆ NP**.
- **What follows, at full strength and no stronger:** the promise problem of C3 has NP witnesses. So, unless QMA ⊆ NP, a QMA-hardness construction cannot use 2-local, D-regular instances whose promise gap meets C3's condition. **It does not follow** that high-degree approaches fail at gaps below that bound, or that any particular construction fails.
- **Where it is silent:**
  - **Small degree:** constant-degree graphs, wherever 12 (d² ln d / D)^{1/3} exceeds the gap.
  - **k-local terms with k > 2:** the source says its technique would need n^{k−1}/ε^{O(1)} terms for k > 2. It also says that applying perturbation-theory gadgets to reduce k leaves a constant fraction of vertices of constant degree, so "our results do not yield nontrivial bounds here" (section 2.1.4, paragraph "Highly Expanding Graphs", page 10).
  - **Large d relative to D:** see the swap counterexample above.
  - **Clustered, weighted graphs:** stated by the source as a conjecture it cannot prove (section 2.1.6 "Variants of the main theorems", page 12).
- **What it does not rule out:**
  - constant-degree constructions;
  - high-degree constructions whose gap stays below the bound;
  - k-local constructions with k > 2.

  Whether a 2-local reduction of them would fall inside C3 is not established.
- **Definitions a Lean statement would need,** checked against the repository at `fc57dd2`:
  - **The project has:** qudit configurations and operators (`QPCP.QConfig`, `QPCP.QOp`); support (`QPCP.QActsOn`); pure-state energy and ground energy (`QPCP.energyOn`, `QPCP.groundEnergyOn`); normalized k-local Hamiltonians (`QPCP.NormalizedHamiltonian`, a **sum** of terms with thresholds a·m and b·m, so its normalisation differs from C1's edge average by a factor of the number of terms; a checker should confirm this correspondence).
  - **The project lacks:** an interaction graph with its degree or regularity; operator-norm bounds on terms as a field; **product states**; mixed states, density matrices and separable states (needed for `thm:basic` and C5); trace distance; and a weighted interaction graph.
  - These would go to the definitions queue at state 1, "queued for review". This entry requests none.

## Source status (#161 revision 1, section 4, and the clarifications' dated minimum)

Searched on **2026-11-29, between 02:29 and 02:32 UTC**. The search was **not exhaustive.**

| Part of the minimum | What was looked at | Result |
|---|---|---|
| The source's own versions and comments | the arXiv abstract page for 1310.0017v2 (SHA-256 `5aac45a15861a304a5a4f84b85a11b98e2e364619629f972bf87eeeabde6ca72`) | two versions; no withdrawal notice. The comments field reads **"44 pages. v2: proof of thm 6 corrected"**. **In the printed v2, Theorem 6 is the clustered theorem** ("Clustered product-state approximation for regular graphs", page 7; label `thm:clustered`), proved in section 5.1 (page 22). Whether the comment counts by v2's numbering or v1's is **unknown**: v1 was not read. **If it is v2's numbering,** it bears on C4: page 9 says it is Theorem 6 that shows the C4 conclusion. By v2's own account, C1's Theorem 3 is sketched from Theorem 8's proof (section 5.3), and C3 is stated for "G, H as in Corollary 4". Whether the correction affects them is **not established** |
| The publisher's corrections | the Springer article page | **unknown: inaccessible.** The page returned a bot challenge, not the article |
|  | Crossref metadata for DOI 10.1007/s00220-016-2575-1, and Crossref works that declare an update to it | no `update-to`, `updated-by` or relation entry; **0** works update it |
| The authors' notices on their own pages | not looked at | **unknown: not searched** |
| A targeted search for later corrections | a web search: "Product-state approximations to quantum" Brandão Harrow erratum OR correction OR error | no erratum or correction found. One lead to verify, not relied on: an Anshu–Nirkhe note on limits of the Brandão–Harrow bound for 4-local Hamiltonians (`https://anuraganshu.seas.harvard.edu/files/anshu/files/bh_4local.pdf`), **not read** |

- **"This version states X":** recorded as claims C1 to C6, per location, for a checker to confirm.
- **"X is usable as an established result in this map":** **not yet.**
  - **The entry is unchecked.** That is required by #161 revision 1, section 1.
  - **There is an open source-status question:** v2's own comment says the proof of "thm 6" was corrected. In v2's numbering that is the clustered Theorem 6, on which C4 relies; whether the comment uses v2's numbering, and whether the correction affects C1, C3 or C5, is not established.
  - **The authors' pages** have not been searched.

## Handoff (#161 revision 1, section 16)

- **Input revisions:**
  - `barriers.json` at `fc57dd2` (blob `a3249703…`);
  - arXiv:1310.0017v2: the source archive `22e64d59…` and `longPCP.tex` `a8dbef36…`;
  - checking policy `qpcp-check/0-calibration`.
- **Claims recorded, not checked:** C1 to C6, by an internal author.
- **Unresolved:**
  - whether "thm 6" in v2's comment counts by v2's numbering (where it is the clustered Theorem 6, on which C4 relies), and whether its corrected proof affects C1, C3 or C5;
  - the authors' pages;
  - correspondence of the journal versions to v2;
  - C2's unnormalised reading;
  - the arithmetic in the asymptotic regime;
  - the normalisation correspondence with `QPCP.NormalizedHamiltonian`.
- **The next action:** an eligible checker's two 30-minute slices, on C1 and C3. **Revision 2 has no checks:** a revision starts with no coverage, and revision 1 had none either.
- **Declared cost:** author session 4 minutes 10 seconds of wall time (02:28:57 to 02:33:07 UTC, measured), within the approved 2-hour limit; tokens unavailable. This excludes posting the slot and policy comments, and opening the pull request.

## Revisions

- **Revision 2** (2026-11-29, the same internal author, under the same policy). It corrects **locations only, and one source-status entry**; no claim's hypotheses, constants or conclusion changed.
  - **Locations:** revision 1 left the printed numbers unknown. They now come from the v2 PDF's text: C1 is Corollary 4, C3 is Corollary 5, C5 is Theorem 8, C1's state-level form is Theorem 3, and the clustered theorem is Theorem 6. Sections and pages are added throughout.
  - **Source status:** "thm 6" in v2's comment is identified as v2's Theorem 6, provided the comment uses v2's numbering. The record notes that C4 relies on that theorem.
  - **Session:** one session of at most 2 minutes 7 seconds of wall time (04:17:31 to 04:19:38 UTC, measured; the start is the time of the comment posted just before the PDF was read, so this is an upper bound); tokens unavailable. It is separate from revision 1's session.
