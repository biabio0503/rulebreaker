# Structured authoring acceptance contract V2.1

Frozen on 2026-12-04, against DSL schema version 1 at ed42483d4a55bbadd94514487870497171680885, before scoring the new authoring workflow. This is an additional contract for the new product scope. The hash-bearing V2.0 document, its data and previous attempts stay intact. V2.1 adopts all A/B/C, independent replay, strict repair, preservation, runtime and split gates of [V2.0](../../../BENCHMARK_V2.md). At the owner's request, automatic language conversion is historical, and this separately measured authoring suite is required. Neither old language scores nor released game identities count toward these new gates.

## Fixed feature inventory

One row number is one capability. A capability passes full structured support only when every listed operation can be authored and changed from a new project, round-tripped and exercised. For predicates a compiler expression pasted into a text box is partial support. Structured entry selects field/operator/typed operand, with independently editable children for compound predicates. A YAML-only preserved feature counts as YAML-only, not as structured support. An unexercised feature is unverified. Report full, partial, YAML-only and unverified counts and per-row evidence. Every row is in the denominator. Core targets 20/20. Whole schema targets at least 95% of 33 rows. A future schema revision adds rows in a separately frozen contract.

| # | Core executable schema capability |
|---|---|
| 1 | model ID and actors with stable actor identifiers |
| 2 | actor and shared scopes, selectable at creation and when editing |
| 3 | integer field, min/max and initial value |
| 4 | Boolean field and true/false initial value |
| 5 | enum domains, membership and enum initial value |
| 6 | action creation, deletion, action identifier and permitted actors |
| 7 | integer, Boolean and enum choice parameters and defaults |
| 8 | reusable state/parameter references and typed constants |
| 9 | all scalar comparison operators |
| 10 | nested AND, OR and NOT across typed predicates |
| 11 | integer addition, subtraction and signed operands |
| 12 | multiple atomic assignments and conditional effects |
| 13 | reward bounds, starting score and reward effects |
| 14 | named contribution ranges and contribution effects |
| 15 | shared turn state, initial player and conditional next-player behavior |
| 16 | explicit terminal predicate including combinations and denied post-terminal move |
| 17 | explicit invariants distinct from executable guards |
| 18 | action permission and transition duties with source, actor and action scope |
| 19 | editable state/graph duties for terminal, deadlock, closed cycle and reachability |
| 20 | editable resource conservation/growth, selected fields with weights and allowed supply |

| # | Further declared schema capability |
|---|---|
| 21 | enum display labels for state and parameters |
| 22 | endpoint predicate |
| 23 | comparison context field list |
| 24 | normal action list |
| 25 | normal paths with order/repetition |
| 26 | patch allowlist target action and effect index |
| 27 | patch candidate guard/reward lists and once-per-actor option |
| 28 | unconditional or filtered state invariant obligations with source |
| 29 | intent vs inferred provenance and condition timing |
| 30 | action-property parameter filters |
| 31 | response trigger, deadline, expected response and exemption |
| 32 | action quota, actor and reset action |
| 33 | literal-on-left comparison, chained comparison and unary sign on a reference |

Each modeled task additionally reports which requested real-world primitives were native, explicitly encoded with finite state, or unsupported. Object collections, variable ownership relations, hidden observations, probabilistic events, winner/draw priority, and distinct starting resources per player are tracked requirements independently of the frozen schema denominator. Report unsupported counts over these six requirements. Absence from the DSL cannot be used to claim game coverage.

## Frozen tasks and oracle

Execute each of three tasks in Chromium from a newly created project using structured controls. A starter skeleton may be edited. No seeded case-specific YAML, source/form injection, database edits, developer tools, or API-based authoring. Individual setup, actions, eligibility and transition outcomes, obligations, terminal predicates, and named choices must be authored by the user. Verify deterministic rulebook coverage (setup, legal moves, effects, duties and finish). Both registered supported desktop viewports run the same tasks. Count tasks once, requiring both viewports to pass.

1. **Single-pile normal-play Nim.** The entire modeled position is one pile of two counters, first player A. Legal choices remove one or two at or below the remaining count. Alternate actors after each accepted move. At zero the last mover wins and neither actor can move. Check every actor × count choice in every reachable state, including out-of-turn, overdraw, terminal denial, legal direct finish and the two-step finish. An explicit progress/finish duty is authored separately. Deliberately change the decrease by two to a decrease by one while preserving its displayed choice, then use the author-saved normal edition and required observables for mode C. Confirm a counterexample, recognized source, independent replay, accepted repair with preservation of both normal finishes, restored equivalence and export. Nim rules from [MIT SP.268, Normal Play](https://web.mit.edu/sp.268/www/nim.pdf).
2. **Purchase of the last available card (designer task).** A and B start with 3 coins and 0 cards each, supply one, A first. Correct purchase requires the current actor, 3 coins and one available card. Subtract three from the buyer, transfer the card, debit stock, pass the turn. Preserve B's untouched balance. Check both actors and all reachable positions, including denial after sellout. Model the designer's independently stated resource conservation duty. Make a version with the stock debit missing and require a reachable conservation breach in mode B.
3. **Chess promotion choice.** White king c3, black king h6, white pawn a7, white to move. Model only the quiet a7–a8 promotion decision. White must choose exactly Q, R, B or N on arrival, Black cannot promote, and a marked end of the *modeled position* follows each choice. Compare every chosen piece to the resulting piece, both actors and all four choices before and after the move. For a separately labeled training variant only rook is permitted and the normative permission is correspondingly different. Preserve the ability to choose a knight in standard play. The real game continues beyond the modeled position. [FIDE Laws of Chess 2023, 3.7.3.3–3.7.3.5](https://handbook.fide.com/chapter/E012023).

For each task freeze initial state, legal/denied actor and choices, post-state, scores, terminal status, each property and expected source attribution independently of product output. Equivalent field/action IDs may map by a declared bijection. Replay exported sources with an interpreter independent of the product's compiler, simulator and frontend form serializers. Compare the entire reachable graph to the task oracle, including denied choices, per-player values, winners and terminal nodes. A matching YAML string alone earns no credit.

## Inputs, scoring and loss checks

For each task measure valid generation, UI→YAML execution, UI→YAML→UI→YAML execution and YAML file export/import execution separately. Every metric has denominator three, even if a task is unsupported. UI task success additionally requires all prescribed authoring, rulebook and analysis actions. The core E2E is task 1 through revision save, source navigation, replay, verified repair in a new version, comparison, previous-version restore and results export. Record failures by first broken step plus separately exercised later steps. All mandatory rates are 100%. Extra tests are regression evidence and never additional votes. External network and external AI are disallowed during core E2E. Serve the API/UI on loopback only.

The error panel has five predeclared cases: malformed YAML; undeclared variable in a guard; assigning Boolean to an integer; unsupported mathematical operator; malformed action schema. Each must point to the offending field or a useful source line and preserve the last valid form and exact invalid editor text when navigating between views. Never auto-correct a syntactically valid executable semantic fault. A sixth data-loss challenge imports a valid advanced model (conditional effect, enum labels, declared obligations and a nonempty patch allowlist), edits an unrelated scalar in the form, and recompiles/reruns before and after. Retaining unrepresentable advanced portions by exposing a YAML-only area is acceptable for loss prevention. Check textual comment/format preservation separately from execution and disclose serialization changes. Required error detection is 5/5, loss incidents zero. Absent evidence is unverified.

This known development set drives UI work. A separate evaluator must prepare blind authoring tasks and the final three-game cohort after development gates, preserving all historical attempts. Passing these published tasks alone cannot establish final generalization.

## Scope proposed for the next schema revision

Report six new capability rows separately from the schema-1 rates above. Each is core to the new product and needs a from-blank structured edit, YAML round trip and execution/render evidence, as applicable: (1) game name, description and version; (2) actor-role and component definitions; (3) player-specific initial state; (4) player-specific initial reward and contributions; (5) action descriptions in authoring and rulebook; (6) win, loss, draw and precedence when two outcomes match. The first actor starts with an asymmetric advantage in the setup check; the other actor's live values must be unaffected by that override. For outcome ordering supply a win and a draw triggered simultaneously, swap only their priority, and require the displayed and exported adjudication to agree with the chosen priority. Score new capabilities 0–6 independently of the 20/33 baseline capabilities, and include the 26 essential and 39 total rows in the combined release report.
