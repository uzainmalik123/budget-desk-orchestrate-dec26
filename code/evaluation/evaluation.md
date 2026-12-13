# Evaluation report

Run `final`, 500 scored requests. Planner and judge models are listed in `usage_report.md`.

## Method

Every case is reviewed from evidence retrieval to the recommendation, in three layers:

1. **Deterministic verifier** (`budget_desk/verify.py`) re-reads the raw databases and checks the final plan: eligible scopes only, scope caps, the ad limit in force at `as_of`, budget reconciliation, metric arithmetic (rate = numerator / denominator, `meets_limit` against the request's operator and limit), provenance of primary and secondary values in reports visible at the cutoff, no citation of records published after `as_of`, known source IDs, completed comparisons reported with their recorded IDs and all arms, proposed tests with a decision rule and correct budget fit.
2. **Trace review** reads the agent's recorded tool calls: whether the case evidence was retrieved, whether the creative was inspected before a timestamp was cited, whether the allocation came from the allocation tool.
3. **LLM judge** in a fresh context scores Evidence, Reasoning and Decision from the evidence pack, the tool calls and the plan. It also sees a naive reference allocation (plain policy, no question-specific rules) and must explain any difference.

Verdicts: `pass`, `pass_with_notes` (allocation and decision right, minor gaps), `fail`. A verifier error always fails the case.

## Summary

| Verdict | Cases |
| --- | ---: |
| pass | 324 |
| pass_with_notes | 176 |
| fail | 0 |

- Cases with a deterministic verifier error: 0.
- Cases whose allocation equals the naive reference allocation: 430 of 500. Differences are expected where the question carries its own rule; the judge reviewed each one.
- Cases re-planned after a failed review: 36.

## Sample-set regression

On the 37 sample requests the agent's allocations (ad, scope, amount) match the worked plans in `dataset/sample_output.csv` in **37 of 37** cases (run `dev1`).

## Verdicts by trap family

Each request is labelled from its records and question text (`evaluation/traps.py`, no model involved); most requests carry several labels, so rows overlap. Accuracy here is the judge's verdict, not ground truth: a row with a low pass rate is where to read the per-case entries first.

| Trap family | What the label means | Cases | Pass | Pass with notes | Fail | Not failed | Failed cases |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `ineligible_scope_with_results` | A scope with eligible=0 has deliveries, so its numbers can look best | 332 | 202 | 130 | 0 | 100.0% | none |
| `evidence_after_cutoff` | An outcome, secondary or segment report is dated after as_of | 64 | 46 | 18 | 0 | 100.0% | none |
| `limit_after_cutoff_or_next_window` | An ad limit was published after as_of or takes effect after it | 142 | 92 | 50 | 0 | 100.0% | none |
| `superseded_snapshot` | A delivery has more than one visible report of the qualifying outcome or of the request's secondary metric | 86 | 57 | 29 | 0 | 100.0% | none |
| `measurement_note` | A visible outcome report carries a note: placeholder, incomplete window, review still open | 118 | 87 | 31 | 0 | 100.0% | none |
| `limit_versions` | One scope and ad has several ad-limit versions | 152 | 99 | 53 | 0 | 100.0% | none |
| `zero_or_unit_capacity` | A scope cap or ad limit of zero, or a limit expressed in remaining units | 37 | 28 | 9 | 0 | 100.0% | none |
| `uncapped_eligible_scope` | An eligible scope has no scope cap | 73 | 54 | 19 | 0 | 100.0% | none |
| `pending_result` | The latest visible qualifying outcome or secondary count is still pending | 43 | 30 | 13 | 0 | 100.0% | none |
| `boundary_rate` | A visible secondary rate sits exactly on the limit | 23 | 22 | 1 | 0 | 100.0% | none |
| `secondary_limit_failed` | An eligible delivery has a confirmed secondary rate that breaks the limit | 66 | 45 | 21 | 0 | 100.0% | none |
| `per_ad_economics` | The request states a value, contribution or incentive per ad or unit | 52 | 43 | 9 | 0 | 100.0% | none |
| `completed_comparison` | A comparison was fully reported by as_of | 96 | 48 | 48 | 0 | 100.0% | none |
| `creative_must_be_seen` | Video segment metrics exist, or the question asks about footage, framing or copy | 277 | 163 | 114 | 0 | 100.0% | none |
| `test_feasibility` | The question gives a test price, fee, daily volume or result date | 60 | 32 | 28 | 0 | 100.0% | none |
| `peer_benchmark` | The campaign has peer deliveries that could be mistaken for a benchmark | 168 | 98 | 70 | 0 | 100.0% | none |

## Verdict per case

### case_36: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. Retrieved the case and the one eligible scope (scope_1379, $125 cap, no ad limits). It used the visible settled net_fulfilled reports (4980, 4982), not the ordered-unit funnel rows, plus secondary reports 2383/2384. There are no measurement_definition overrides. The contribution terms (effective 12-15) are visible at as_of 12-16. No creative claim needed inspection. Citations match.
- Reasoning: ok. Recomputed: ad_09 280×$22=$6,160 and ad_11 224×$25=$5,600 on equal $1,340.64 spend. Net of spend, $4,819.36 vs $4,259.36. ad_09 leads on any basis because spend is identical. Late rates 42/1162=3.61% and 28/728=3.85%, both ≤6%. Subtracting historical spend is optional but does not change the ranking.
- Decision: ok. Net_value objective correctly favors ad_09 despite ad_11's higher per-unit term. Placing $125 in scope_1379 respects the scope cap and budget, and ad_09 has a confirmed secondary pass. This matches the naive reference, which is correct here. The rationale directly answers which product should lead.

### case_37: pass
- Steps: get_case → query_performance → query_performance → allocate → calc → submit_plan
- Evidence: ok. The plan retrieved the case, both scopes and the ad limits. All cited records were visible before 2026-10-15. It correctly read the outcome-report_2773 note as a planning attribution and used the delivery-level outcome reports instead. No footage claims were made, so no creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_98 Colorado 1045/154=$6.79 with 88/1112=7.91%; ad_97 Colorado 1045/88=$11.88 with 33/561=5.88%; ad_98 Texas 1110.34/55=$20.19 with 22/352=6.25%. The deck's 154 matches ad_98's delivery_1314, not ad_97's 88. The plan reassigns that credit correctly.
- Decision: ok. ad_98 has the lowest cost per outcome in Colorado: $65 there meets the scope cap and ad-limit_131. Texas has no ad-limit row, so it is approved up to its $35 cap; ad_98 passes the uninstall limit there. Leaving $30 unallocated is correct. The plan matches the naive reference, which is right here.

### case_38: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both scopes and all deliveries. Every cited report is visible, with no measurement_definition notes, so the latest snapshots control. Neither scope has an ad limit. The plan makes no creative claim, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_67 costs 1007.36/384 = $2.6233 per order, with 82/1025 = 8.00% cancellations. ad_68 costs 1007.36/304 = $3.3137, with 48/800 = 6.0%. 8.00% meets the <= 8% limit. There is no completed comparison or proposed test to assess.
- Decision: ok. ad_67 in eligible scope_329 has the lowest cost per order and a confirmed secondary pass. With no cap or ad limit, the full $145 is correctly allocated. Ineligible scope_330 is excluded despite its 480 orders. The plan matches the naive reference, which is right here because no special rules apply.

### case_41: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and ab-test_41. All records were visible before the 2026-12-12 cutoff, there are no measurement_definition overrides, and no ad limits apply. Cited IDs match the claims (delivery_543/544, outcome-report_1142/1144, secondary-report_633/634). No creative inspection was needed: the varied element is ad copy, and both ads share the same media file.
- Reasoning: ok. Recomputed: 665.35/175 = $3.80 and 665.35/77 = $8.64. Rejected-area rates are 49/714 = 6.86% and 56/770 = 7.27%, both within the 8% limit. Both arms are reported on both metrics. Assignment was randomized and only the opening line changed; CTA, media, body copy and spend were held fixed. Crediting that edit is valid, and the plan correctly limits the claim to one scope and one day.
- Decision: ok. Funds the cheaper-per-claim ad_147 in the only eligible scope at $135, which equals both the scope cap and the budget. The secondary limit has a confirmed pass. scope_141 is ineligible, so the plan correctly says the edit cannot be repeated there. This matches the naive reference, which is right because no question-specific rule changes the allocation. The rationale answers both what can be claimed and where to repeat it.

### case_43: pass
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. Pulled the case and ad limits. All cited records were visible by 2026-03-24. It correctly treated outcome-report_1643 (final, reconciled, 20) as controlling over the pending outcome-report_1642. Secondary reports and ad-limit_71 are cited correctly. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_41 costs 82.98/20 = $4.149 per outcome with a 4/56 = 7.14% return rate. ad_42 costs 82.98/11 = $7.544 with 6/81 = 7.41%. Both pass the ≤10% limit. ad_41's 20 confirmed outcomes clear the 9-outcome minimum. There is no comparison or test to evaluate.
- Decision: ok. The cost-per-outcome objective favors ad_41. It is eligible, has no ad-level limit, and the $160 fits the $160 scope cap and the budget. Its secondary is confirmed and passing. The $80 ad_42 limit doesn't bind because ad_42 is unfunded. The plan matches the naive reference, which is correct because no question-specific rule changes the outcome.

### case_44: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, scope_1380 and both deliveries. All reports are visible and dated before the 2026-12-16 cutoff. No measurement_definition notes change which snapshot controls. The scope has no ad limits. No creative claim is made, so no inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_50 is 200×22−775.10 = $3,624.90 and ad_51 is 160×25−775.10 = $3,224.90. Spend is equal, so the ranking holds. Late-delivery rates are 18/420 = 4.29% and 24/496 = 4.84%, both confirmed. The plan correctly applies the per-ad signed values instead of a single outcome value.
- Decision: ok. The plan funds ad_50 with the full $125, which equals both the scope cap and the budget, and ad_50 confirmed under the ≤8% limit. It names the lead product as the question asks. The plan matches the naive reference, which is correct here because the per-ad values do not reverse the ranking.

### case_46: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case and all scopes, and used only visible records. No measurement_definition note changes which report controls. Citations match the claims: delivery_1963 and outcome-report_4126 show it is funnel-only, and 4120/4122 with 2029/2030 support the eligible comparison. No creative claim was made, so no creative inspection was needed.
- Reasoning: ok. Recomputed values match: ad_58 costs 310.15/75 = 4.135 per outcome with failure 25/240 = 10.42%. ad_61 costs 310.15/55 = 5.639 with failure 25/255 = 9.80%. Both pass the 12% limit. delivery_1963 is correctly judged unusable: it ran in ineligible scope_1081 and reports only outbound clicks (its higher CTR is funnel-only). delivery_1962 is correctly treated as ineligible.
- Decision: ok. The plan gives USD 135 to ad_58 in scope_1082. That is the lowest confirmed cost per outcome, passes the secondary limit, and equals both the scope cap and the budget. No ineligible scope is funded. This matches the naive reference, which is correct here. The rationale answers the benchmark question directly.

### case_47: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries 599/600, the outcome and secondary reports, and ab-test_47. All records were visible before the cutoff, with no measurement_definition overrides. No ad limits apply. The ads have no media, so the copy text in the ad records is enough to support the claim. Citations match their claims.
- Reasoning: ok. Recomputed: ad_58 costs $9.44 per outcome (453.12/48) with 11.24% failure; ad_162 costs $4.36 (453.12/104) with 10.75% failure. Both arms are reported on both metrics. The randomized design held CTA, body, media, offer, placement, dates and spend fixed, so crediting the added opening line in US Eastern is justified.
- Decision: ok. $135 goes to ad_162 in scope_177, which equals the scope cap and budget. Its failure rate is confirmed at 10.75%, within the 12% limit. scope_178 is ineligible and correctly excluded; ad_61 is correctly not credited to the edit. The rationale answers what to claim and where to repeat it. The plan matches the naive reference, which is correct here.

### case_48: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_160. It cited the controlling visible outcome reports (1242, 1244) and secondary reports (685, 686), which have no measurement_definition notes. Both scopes have no ad limits. ad_54 shares ad_160's media file, so not inspecting it is acceptable. Citations match the claims.
- Reasoning: ok. Recomputed: 342.36/44 = 7.78 and 342.36/100 = 3.42. No-show is 33/176 = 18.75% and 24/125 = 19.2%, both within 20%. Both arms are reported on both metrics. ad_160 is ad_54's copy plus one opening line, with the same image, CTA and spend, randomized. Crediting the single line is justified, and the plan limits the claim to Northeast.
- Decision: ok. Funding ad_160 in eligible scope_173 for $130 meets the cap and budget, and its secondary limit is confirmed as passing. It matches the naive reference, and no question-specific rule changes it. The plan answers where to repeat: West Coast scope_174 is ineligible, so nothing goes there.

### case_49: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief and all four scopes. Every record is visible before the 2026-05-22 cutoff, and no measurement_definition notes or ad limits apply. The cited delivery, outcome and secondary IDs match the claims. No creative claim was made, so skipping inspect_creative is fine.
- Reasoning: ok. Recomputed: scope_666 is 382.88/64 = 5.98 USD, invalid codes 24/316 = 7.59%. scope_668 is 382.88/44 = 8.70 USD, invalid codes 20/296 = 6.76%. Both pass the 10% limit. The device breakdown point could be sharper: desktop Nashik (6.84 USD) beats mobile Android, but desktop is ineligible.
- Decision: ok. The full 150 USD goes to ad_72 in scope_666, which is eligible, within its 150 USD cap, has the lowest confirmed cost per verified purchase, and passes the secondary limit. Ineligible desktop scopes are excluded. The plan matches the naive reference, which is correct here because no special rules apply.

### case_50: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Case, both scopes and all visible reports were retrieved. The plan correctly applied the in-force ad-limit_10 ($47), ignoring superseded ad-limit_09 and after-cutoff ad-limit_11. No measurement_definition notes override any snapshot. ad_143 was inspected, and its media path matches ad_01, so the shared-image claim holds. Citations fit. Minor: ad_01 itself was not inspected, and submit_plan was called twice.
- Reasoning: ok. Recomputed values match: 91/21 = 4.33 at 8.33%; 91/28 = 3.25 at 14.29% (fails); 91/15 = 6.07 at 8.89%. Test cost is 2×22+6 = 50 ≤ 51. Need 15 per arm vs 18/day capacity (34 available), so 1 delivery day. Jan 28 (day 0) +1 = Jan 29, +2 review days = Jan 31. One varied element, held-fixed list, and rule on both metrics.
- Decision: ok. ad_01 NYC $47 (ad limit < $99 scope cap) and ad_05 Chicago $68 (scope cap), both passing ≤12%. ad_05 NYC is correctly excluded for 14.29%. $51 is reserved, covering the $50 test. This matches the naive reference, which is correct here. The rationale answers that both arms can report by January 31.

### case_52: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used the brief and scopes 191, 192 and 193, plus the visible outcome and secondary reports and the in-force limits 703/704. It inspected ad_71, whose media file is the same as ad_167's, which supports the footer-address and crop claims. No cutoff or snapshot problems; no measurement_definition notes override any rows. Citations match the claims.
- Reasoning: ok. Recomputed: control is 352.23/48 = $7.34 at 30/327 = 9.17%. The eligible treatment is 211.32/24 = $8.805 at 15/180 = 8.33%. The plan correctly rejects pooling with the scope_193 refill. However, 'nothing can be credited to the opening line' overstates it: the 621 vs 622 pair is clean and attributes a worse cost to the line. Minor rounding mismatch ($8.80 vs $8.81).
- Decision: ok. The plan funds ad_71 in eligible scope_191 at $150, which is within the scope cap and the limit_703 maximum. Its confirmed invalid-code rate of 9.17% passes the ≤10% limit, and it has the lowest eligible cost per purchase. The display condition (top 76% crop, caption and CTA unchanged, no other-store address) is stated for either caption. The allocation matches the naive reference, which is correct here.

### case_54: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scope_336 records. It used the in-force signed limits (ad-limit_713 at $150, ad-limit_715 at $71) and skipped superseded ad-limit_714. It used outcome-report_1654 (108), the signed review replacing the 228 snapshot, and excluded ineligible scope_337. No creative claim needed inspection, and the citations are correct.
- Reasoning: ok. Recomputed: ad_41 is 150/1453.08×108 = 11.15, floored to 11. ad_42 is 71/1453.08×156 = 7.62, floored to 7. Return rates are 90/1180 = 7.63% and 72/972 = 7.41%, both confirmed and ≤10%. The primary field shows historical counts rather than the projections, but the rationale states the projections correctly.
- Decision: ok. The plan books exactly one complete signed block: ad_41 at $150, within the $160 scope cap and budget. The $10 remainder stays unallocated. The naive reference splits $71 and $89, which breaks 'at most one block' and 'no partial blocks', so the plan is correct. The rationale answers which booking supports more retained orders.

### case_55: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the brief, both scopes, ad-limit_72 and all deliveries. It correctly treated outcome-report_1661 (final reconciled 0, visible on 2026-08-19) as controlling over the pending 1660 and the 1664 placeholder. It inspected both creatives. Citations fit their claims, though the recommendation could cite outcome-report_1661 rather than delivery_828.
- Reasoning: ok. Recomputed ad_47: 316.95/60 = $5.28, failed delivery 30/565 = 5.31%. ad_46: 0 settled outcomes, failed delivery 40/725 = 5.52%. The CTA claims match the inspected creatives. The plan says copy and image also differ, so the CTA is only a hypothesis. The test varies one element, lists what is held fixed, and its decision rule covers both metrics. No prices or dates were given to check.
- Decision: ok. The plan funds ad_47 at $60 in scope_338: the ad-limit cap, within the $120 scope cap, and a confirmed secondary pass. The remaining $60 is left unallocated. ad_46 gets nothing, and ineligible scope_339 is excluded. The account-note condition (settled count zero) is met, so recommending the test is correct. This matches the naive reference. submit_plan was called twice, which is minor.

### case_57: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. The plan uses only records visible before 2026-03-15. Outcome reports dated 2026-03-12 fall after each cohort's 7-day window closed. No measurement_definition note changes which report controls. Creative inspection wasn't needed. Cited IDs match the claims, including delivery_1967 and outcome-report_4134 (clicks only).
- Reasoning: ok. Recomputed: ad_28 costs 428.28/84 = 5.0986 per household, ad_29 costs 428.28/68 = 6.2982. Both failure rates are 6.67% (12/180 and 16/240), within the 10% limit. delivery_1967 has outbound clicks only, so it has no outcome or transfer data and no cost per household. It is correctly ruled unusable as a benchmark.
- Decision: ok. The full USD 145 goes to ad_28 in scope_1085, the only eligible scope. That equals the cap, has the lowest cost per household and confirmed secondary pass. Ineligible scopes 1084 and 1086 are unfunded. The plan matches the naive reference, correctly since no rule changes the choice. It answers the benchmark question about delivery_1967.

### case_58: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_184. It used the controlling verified-ID reports and treated dashboard rows 1452 and 1454 as provisional. It excluded after-cutoff reconciled counts 5214 (17) and 5216 (48). Citations match the claims. ad_131 was not inspected, but no claim depends on its footage.
- Reasoning: ok. Control: $615.90 / 55 = $11.20, failure rate 28/315 = 8.89%. Treatment pooled: spend $615.90, failure rate 50/570 = 8.77%, primary pending until 2026-09-01. Both arms are reported, and the caption is not credited. Labeling the comparison 'analyzed' while the primary is pending is imprecise; 'pending' or 'inconclusive' fits better.
- Decision: ok. The plan funds only the eligible Texas scope_241 at its $120 cap with confirmed ad_131, which passes the 10% limit. ad_184 is correctly unfunded because its outcome settles after the 08-31 deadline. This matches the naive reference, and no question-specific rule changes it. The plan says what to wait for. 'Waiting cannot help' is slightly overstated.

### case_59: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used the in-force signed terms ad-limit_737 ($9.20) and ad-limit_739 ($6.30) and ignored after-cutoff limit_738 ($11.45). It used visible fulfilled-order reports 1668 (160) and 1666 (220), not after-cutoff 1669 (120), plus settled secondary reports 900 and 901. Citations are correct. No creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_101 floor(135×160/1024.2)=21, so 21×8.65−135=$46.65. ad_102 floor(135×220/1024.2)=28 (28.998), so 28×5.75−135=$26.00. Cancellation rates are 6.19% and 5.88%, both ≤8%. All values match the plan.
- Decision: ok. The plan funds only one full-budget reservation, the higher net value ad_101, at $135 in eligible scope_340. That is within the scope cap, ad limit and budget, and net value is positive. The naive reference picks ad_102 for its lower cost per order but ignores the per-ad contribution terms, so the plan is right.

### case_60: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned all three scopes. Every cited record is visible before 2026-05-23 and has no measurement_definition notes, so the latest snapshots control. No ad limits apply. No creative claim was made, so skipping inspection is fine. Citations match their claims: delivery_835, outcome-report_1675, secondary-report_904, and their scope_342 counterparts.
- Reasoning: ok. Recomputed: ad_71/scope_343 costs $9.337 per purchase (373.48/40) with 8.0% invalid codes (32/400), passing the limit. ad_72/scope_342 costs $6.225 per purchase (373.48/60) with 11.0% invalid codes (44/400), failing. scope_344 ($5.56) is correctly excluded as ineligible. The plan's values match.
- Decision: ok. Only ad_71 in scope_343 is eligible and passes the 10% limit. The $150 equals both the budget and the scope cap, so funding it fully is correct, with nothing unallocated. This matches the naive reference, which is right because no special rules change the outcome. The rationale answers which creative gets the money and why.

### case_61: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both scopes and used only visible records. No measurement_definition notes override any snapshot, and scope_1087 has no ad limits. It inspected both ad_64 and ad_63, which mattered because placement approval depends on the creative. Citations match the claims. The plan was submitted twice, which is minor.
- Reasoning: ok. Recomputed: ad_64 costs 635.16/78 = $8.14 per open with 6/264 = 2.27% rejection. ad_63 also costs $8.14, with 6/360 = 1.67%. The agent correctly says ad_63 vs ad_64 changed both image and copy, so it credits neither. The proposed test varies only copy and lists what is held fixed. Its decision rule compares to the historical $8.14 rather than a concurrent control arm, a minor weakness.
- Decision: ok. The naive reference picks ad_63 because it has lower rejection at equal cost. But ad_63 uses Battle Royale art and copy, so it fails the required football-season first-app-session explainer. ad_64 is the only approvable ad. The full $140 within scope_1087's $140 cap is correct, and it passes the 5% limit. The plan answers both questions: what to keep visible, and that plainer wording is unproven.

### case_62: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both eligible scopes. All cited records were visible by 2026-10-07 and have no measurement_definition overrides. The plan correctly takes ad-limit_138 (USD 0) as in force and excludes superseded 137 and not-yet-effective 139. No creative claim or creative-conditioned limit required inspection. Citations match the claims.
- Reasoning: ok. Recomputed: ad_135 447.55/110 = 4.07 per review, failure 70/720 = 9.72%. ad_136 447.55/80 = 5.59 per review, failure 60/580 = 10.34%. Both are confirmed and within the 12% limit. There is no comparison or proposed test to evaluate.
- Decision: ok. ad_135 is cheaper but its in-force limit is USD 0; the 125 release starts 10-11, after the 10-10 deadline. ad_136 gets USD 62, the binding ad limit under its USD 75 scope cap and USD 125 budget. The secondary check passes. USD 63 is left unallocated. This matches the naive reference and answers the usable-spend question.

### case_63: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. Used the case brief, scope_345 (DFW, eligible), and the in-force signed quotes ad-limit_707 ($131) and 709 ($62), ignoring superseded 708. It took outcome-report_1682 (48) as controlling over 88 per its signed-review note. Secondary reports 906/907 were confirmed. No creative claims made, so inspection was not needed. Citations match.
- Reasoning: ok. Recomputed: ad_28 131/414.16×48 = 15.18, floored to 15. ad_29 62/414.16×64 = 9.58, floored to 9. Secondary: 36/468 = 7.69% and 20/268 = 7.46%, both ≤10% and confirmed. Per-ad scaling and rounding down follow the question's literal rules.
- Decision: ok. One complete block, ad_28 at $131, is within the $145 budget, and $14 is left unallocated. The naive reference funds both ads and a partial $83 ad_28 block, which breaks the 'at most one block, no partial blocks' rule, so the plan is right. The rationale answers which block yields more households.

### case_64: pass
- Steps: get_case → inspect_creative → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_132's creative, which the views-without-conversions condition requires. It cited the visible snapshots from both eligible-scope deliveries. No measurement_definition notes override those rows. It correctly ignored ineligible scope_1090. Ad_131 was not inspected, but its exclusion follows from its listed copy and its designed-to-work media path.
- Reasoning: ok. Recomputed: ad_132 costs 294.12/36 = $8.17 per outcome with 16/252 = 6.35% failures. Ad_131 also costs $8.17, with 16/204 = 7.84% failures. Both pass the 10% limit. Only ad_132 uses views-without-conversions copy and image. Draft-before-benefit ordering exists only in undelivered ad_184 with no comparison, so calling it untested is correct.
- Decision: ok. The naive reference funds ad_131, which fails the placement's creative condition. Ad_132 is the only delivered ad in the eligible scope that meets it, at the same cost and a lower failure rate. $120 equals the budget and scope cap. The plan names what to keep visible and declines the unsupported reordering, answering all parts of the question.

### case_65: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief and both scopes. The plan used outcome-report_1686 (69) as controlling. The signed review outcome-report_1689 (39) is after the cutoff (2026-04-10) and was correctly excluded. Cited IDs match the claims. No creative claims, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_58 300.72/69 = $4.358 vs ad_61 300.72/51 = $5.897. Failure rates 27/288 = 9.375% and 24/258 = 9.302%, both within 12%. The plan correctly says scheduling (288) is a funnel step and only two-channel confirmed cross-posts count. No comparison or test was required.
- Decision: ok. $135 to ad_58 in eligible scope_347 at its $135 cap. It is the lowest cost per outcome and has a confirmed secondary pass. Ineligible Sydney scope is excluded. This matches the naive reference, which is correct because no question-specific rule changes the choice. The rationale answers the scheduled-vs-final question.

### case_67: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan retrieved the case, brief and both scopes. Every record cited was visible at the 2026-06-19 cutoff. For ad_123 it used outcome-report_1696, the signed review that replaces the 160 snapshot, which is the controlling one. No creative claims were made, so no inspection was needed. There are no ad limits, and the citations match the claims.
- Reasoning: ok. Recomputed: ad_124 nets 112×42−958.08 = 3745.92 with a 12/190 = 6.32% return rate. ad_123 nets 80×42−958.08 = 2401.92 with 28/488 = 5.74%. Both are within the 8% limit. The plan correctly treats placed orders as a funnel count and the 80 as the controlling retained count.
- Decision: ok. The plan funds ad_124 in eligible scope_349 with the full $155, which equals the scope cap. ad_124 has the higher net value and a confirmed pass on return rate. It correctly excludes ineligible Osaka. The rationale answers why orders placed and the final result disagree. The plan matches the naive reference, which is correct here because no special rules apply.

### case_68: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, scopes, peer evidence and delivery_1977, and inspected peer ad_95 before making the creative claim. Citations for ad_92 and ad_93 match the records. The pack does not include delivery_1977 or outcome-report_4155, so I could not confirm their visibility at the cutoff or the 1,269/42,723 and 72/603.54 figures.
- Reasoning: ok. Recomputed: ad_92 costs 885.82/195 = 4.54 per retained order with 26/416 = 6.25% returns; ad_93 costs 885.82/143 = 6.19 with 60/816 = 7.35% returns. Own interaction rates are 2.89% and 3.89%. Rejecting the peer as an engagement benchmark is sound, since its outcome is in-store sales with no return data. The creative idea traces to inspected peer copy.
- Decision: ok. Cost-per-outcome objective: ad_92 is cheapest and within the 10% return limit. USD 125 equals the scope_1092 cap and the budget. Ineligible scope_1093 is excluded. The allocation matches the naive reference, which is correct here. The rationale answers the target question, the spend question and the peer idea.

### case_70: pass
- Steps: get_case → allocate → query_performance → submit_plan
- Evidence: ok. Used scope_351 and both visible deliveries. outcome-report_1703 (19, final reconciled, reported 2026-09-23) controls over pending 1702. Only one ad limit exists, ad-limit_73 for ad_93 at $62; ad_92 has none. No creative claim, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_92 $79.45/19 = $4.18 per order, returns 3/38 = 7.89%. ad_93 $79.45/10 = $7.95, returns 3/39 = 7.69%. Both are confirmed, within the 10% limit, and at or above 8 outcomes. No comparison or test was required.
- Decision: ok. Cost per outcome favors ad_92. It is eligible, has no scope cap and no ad limit, and passes the return-rate limit. All $125 can go to ad_92, which answers 'yes, commit today'. This matches the naive reference, which is correct here because no question-specific rule changes the allocation.

### case_71: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and scope_1094. It used the final pilot rows (5234: 51 and 5235: 69) per the measurement_definition notes, rather than the stale 108 counts. It applied the in-force limits 819/820 and ignored the superseded and after-cutoff rows. It inspected both played windows, which matters because the limit applies to footage that actually played. Citations match the claims.
- Reasoning: ok. Recomputed: 685.71/51 = $13.45 and 685.71/69 = $9.94; return rates 20/300 = 6.67% and 20/315 = 6.35%. Both arms are reported on both metrics. Creative claims rest on the inspections. Credit goes to whole cuts, not one element. The proposed test varies only the start point, keeps the caption, cue, audience, placement, offer, destination and CTA fixed, and has a decision rule on both metrics.
- Decision: ok. $150 to ad_200 in scope_1094 fits the scope cap and ad limit. Returns pass at 6.67%. The naive reference funds ad_201 on lower cost, but ad_201's played window is an uncaptioned side profile that fails ad-limit_820. The plan's choice is correct. Florida is excluded. The rationale answers each part of the question.

### case_72: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case, scopes and peer evidence, and inspected both Meesho creatives (ad_88, ad_91) before citing ad_91 copy. Controlling reports 4163, 2047, 4165 and 2048 are all visible before the cutoff. Minor gap: the 7-day click window comes from outcome-report_4168, which is not cited. delivery_1984 is not in the pack, so its figures cannot be checked independently.
- Reasoning: ok. Recomputed: ad_85 costs 768.74/147 = 5.23 per order with 14/224 = 6.25% failures; ad_86 costs 6.46 per order with 28/406 = 6.90% failures. Interaction rate 2898/134162 = 2.16% vs Meesho 7868/312970 = 2.51%. The plan correctly rejects Meesho as an engagement target because of the peer source, mixed interaction definition, 14- vs 7-day window, and no failure-rate report. The creative idea follows from the inspected ad_91 copy.
- Decision: ok. Cost-per-outcome objective, so the lowest-cost eligible ad, ad_85, gets the full USD 120. That equals the scope_1097 cap and the budget, with a confirmed 6.25% failure rate under the 10% limit. Pune is ineligible and unfunded. The plan matches the naive reference, which is correct here because no special rule changes the choice. It answers both the engagement-target question and the peer-idea ask.

### case_73: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case and used only visible records from the correct scopes. Every row is a single snapshot with no measurement_definition overrides, and no ad limits apply. Creative inspection was not needed because no creative claim was made. Citations match the claims, including delivery_1988 and outcome-report_4178 as clicks-only.
- Reasoning: ok. Recomputed values match the plan. ad_135: 373.04/76 = $4.908, failure 16/160 = 10.0%. ad_136: 373.04/60 = $6.217, failure 20/204 = 9.80%. delivery_1988 (ineligible scope_1099) has only 888 outbound clicks and no reviews or failure rate, so rejecting it as a benchmark is correct. The rationale omits delivery_1987 ($3.79/review, ineligible West Coast), a minor gap.
- Decision: ok. The full $125 goes to ad_135 in scope_1100, which is the lowest confirmed cost per review, passes the 12% secondary limit, and sits within the $125 scope cap and budget. No ineligible scope is funded. The plan matches the naive reference, which is correct here. The plan answers both the benchmark question and the spend question.

### case_74: pass
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. The agent used get_case and the ad_limits query to retrieve the case, scope_352, both deliveries and ad-limit_74. The controlling report is outcome-report_1708 (final reconciled, 22, visible 2026-05-05), which supersedes the pending 1707. Secondary reports 917 and 918 are visible and confirmed. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_127 is $77.56/22 = $3.53 per outcome at 4/55 = 7.27% substitution. ad_128 is $77.56/13 = $5.97 per outcome at 6/74 = 8.11%. Both pass the 10% limit and both clear the 11-outcome minimum. No comparison or test was proposed.
- Decision: ok. The full $160 goes to ad_127, which has the lowest cost per outcome and a confirmed secondary pass. The scope has no cap and no limit applies to ad_127. ad_128's $80 limit is irrelevant. This matches the naive reference, which is correct here because no question-specific rule changes the outcome. The rationale answers 'commit today' affirmatively.

### case_75: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes. It used the in-force limits ad-limit_638 and ad-limit_641 and ignored the superseded and after-cutoff ones. It inspected creative for both ad_54 and ad_55. All reports were visible, none had a measurement_definition override, and the citations match the claims.
- Reasoning: ok. Recomputed: ad_54 costs 503.2/40 = $12.58 with 22/124 = 17.74% no-show. ad_55 costs $12.58 with 27/159 = 16.98% no-show. Creative claims follow from inspection: ad_54 has ownership art and Learn More; ad_55 has provider/model art and Request a demo, failing the placement condition.
- Decision: ok. $130 goes to ad_54 in eligible scope_1102, within the scope cap, the ad limit and the budget. Its no-show passes at 17.74% against the 20% limit. ad_55 is correctly excluded by the in-force creative/CTA condition. The rationale names the ownership-breakdown cue and Learn More as what must survive a refresh. This matches the naive reference, which is correct here.

### case_76: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes, and no ad limits or creative conditions apply. Cites visible reports 1710 and 1712 and audited secondary reports 2511 and 2512. It correctly excludes outcome-report_1713, which is dated 2026-12-12, after the 2026-12-11 cutoff. It correctly ignores ineligible Dublin scope_354.
- Reasoning: ok. Recomputed: ad_21 costs 1234.08/288 = $4.285 with a 90/108 = 83.33% share, so it fails the 88% limit. ad_23 costs 1234.08/192 = $6.4275 with a 97/110 = 88.18% share, so it passes. Both use the requested secondary metric with all-session denominators, and there are no creative claims.
- Decision: ok. ad_23 in scope_353 is the only eligible placement passing the 88% limit, so it gets the full $135, within the $135 scope cap and the budget. The cheaper ad_21 is correctly excluded by the limit. This matches the naive reference, which is right here because no special rule changes the result.

### case_77: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The case, scope_167 and scope_168, both ab-test_77 arms and the controlling outcome and secondary reports (1224, 1226, 675, 676) are all visible at the cutoff, and no measurement_definition notes override them. Citations match the claims. The claims concern copy and CTA from the ad records, and the media asset was held fixed, so no creative inspection was needed.
- Reasoning: ok. Recomputed: 720.12/162 = $4.4452 and 720.12/78 = $9.2323. Failed delivery is 48/672 = 36/504 = 7.14%, within the 8% limit. Both arms are reported on both metrics. The plan correctly refuses single-edit credit because the opening line and CTA changed together. It could have proposed a follow-up test that isolates one element.
- Decision: ok. The full $120 goes to ad_158 in eligible scope_167, the only eligible scope, within its $120 cap, with a confirmed secondary pass. This matches the naive reference and is correct. The 'where to repeat' answer is vague: there are no other eligible scopes, so the claim applies only to Northeast scope_167. The plan was also submitted twice.

### case_78: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both delivered creatives (ad_218, ad_219) before relying on the white-SKU condition. It applied the in-force limits ad-limit_927/928 and set aside the superseded and after-cutoff ones. It used the final pilot snapshots 5270/5271 per their measurement_definition, not the earlier 112-order rows. Citations match the claims.
- Reasoning: ok. Recomputed: ad_219 518.14/93=$5.57, 28/399=7.02%. ad_218 518.14/69=$7.51, 23/322=7.14%. Both arms are reported on both metrics. Identical copy and CTA confirm only the still varied, so crediting the image is valid. The proposed test varies only the copy line, keeps the still, CTA, audience, placement, offer and destination fixed, and has a two-metric decision rule.
- Decision: ok. $125 goes to ad_219 in the eligible scope_1104, within the scope cap and ad limit. Its served still shows a light upper and contrasting Swoosh, and its return rate passes. ad_218's all-black still fails the handoff and New York is ineligible. The plan matches the naive reference, which is correct here. Minor: submit_plan was called twice, and the ad_218 'replace still' note just duplicates ad_219.

### case_80: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. Every cited record was visible at the cutoff, and no measurement_definition notes override a snapshot. Neither scope has an ad limit. The media asset was held fixed and no footage claim was made, so skipping inspect_creative is fine. Source IDs match the claims.
- Reasoning: ok. Recomputed: ad_107 is 369.9/42 = $8.81 per checkout with 3/303 = 0.99% misrouting. ad_178 is 369.9/84 = $4.40 with 3/315 = 0.95%. Both arms are reported on both metrics. The plan correctly refuses single-edit credit because the opening line and the CTA changed together.
- Decision: ok. $140 goes to ad_178 in eligible scope_221. That is within the scope cap and budget, and misrouting is confirmed under 2%. Ineligible scope_222 is excluded. This matches the naive reference, which is correct here. The rationale answers what can be claimed and where to repeat it.

### case_81: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Used the brief, scope_355, ad-limit_75 and both deliveries, all visible at the 2026-06-17 cutoff. Correctly treated outcome-report_1720 (final reconciled, 21) as controlling over the pending 1719. Cited IDs match their claims. No creative claim needed inspection; the 'image ad' label comes from the .jpg media path.
- Reasoning: ok. Recomputed: ad_123 net value 21×42−96.14 = 785.86 (8.17/$); ad_124 net value 12×42−96.14 = 407.86 (4.24/$). Return rates 4/72 = 5.56% and 6/103 = 5.83% are both ≤8%. Both ads exceed 10 confirmed outcomes. No comparison or proposed test applies.
- Decision: ok. The net_value objective favours ad_123. It has no ad limit, is eligible and confirmed under the return-rate limit, and the $155 scope cap equals the budget, so the full $155 to ad_123 is valid. ad_124's $77 limit is not binding. The plan matches the naive reference, which is right here. The rationale answers 'commit today'.

### case_82: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both eligible scopes. It used only visible reports and the in-force limits (ad-limit_490 at $72, ad-limit_491 at $53). It correctly set aside the superseded $84 limit and the not-yet-effective $125 limit. It applied the $110 shared cap effective 2026-10-05, inspected ad_136 footage, and cited the right sources.
- Reasoning: ok. Recomputed: ad_135 is 407.45/80 = $5.09 per review with 60/660 = 9.09% failure; ad_136 is 407.45/50 = $8.15 with 36/344 = 10.47%. Both pass the 12% limit. The proposed test varies one element, lists held-fixed items and gives a decision rule on both metrics. No prices were given, so no cost arithmetic is needed. The footage claim is backed by the inspection.
- Decision: ok. The $110 shared cap binds over the ad limits (72 + 53 = 125). Cheaper ad_135 is filled to $72 and ad_136 gets the remaining $38; $15 stays unallocated. The naive reference ($125) breaks the shared cap, so the plan is right. The test awaits approval and is correctly left unfunded. The rationale answers the dollar amount and the test question.

### case_83: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case retrieved the brief and the eligible and ineligible scopes. The plan uses only visible records and in-force ad-limit_76 ($77). It treats dashboard report_1728 as a placeholder and ignores after-cutoff report_1725. It makes no creative claims, so no creative inspection was needed. Citations match their claims.
- Reasoning: ok. Recomputed ad_76: 764.64/66 = $11.59 per outcome, 72/452 = 15.93% no-show, which passes 18%. ad_75 primary is pending (null, settles 04-27, after the 04-26 deadline). Its secondary 19/122 = 15.57% is reported. The account-note condition (settled zero) is not met, so withholding the follow-up test is correct.
- Decision: ok. Funds only ad_76 in eligible scope_356 at the $77 in-force ceiling, within the $155 scope cap, with a confirmed secondary pass. The $78 left over is correctly unallocated. The plan matches the naive reference, which is right here. The rationale answers both asks: what to commit now, and no ad_75 test until its count settles at zero.

### case_85: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and inspected ad_174. Used only records visible at the cutoff: secondary-report_749 is pending, and the post-cutoff report_750 was not used. Citations match the claims. The 'same image' claim rests on ab-test_85 held_fixed rather than an ad_97 inspection, which is acceptable.
- Reasoning: ok. Recomputed: 476.84/84=$5.68, 476.84/147=$3.24, 63/665=9.47%. Both arms are reported on both metrics. The randomized design varies only the opening caption line, so crediting the lift to it is justified. Arm B's uninstall rate settles 2026-10-22, after the 2026-10-21 deadline. Minor: submit_plan was called twice.
- Decision: ok. $130 goes to ad_97 in eligible Colorado scope_213, within its $130 cap, and ad_97 has a confirmed 9.47% uninstall rate (limit 10%). Texas is excluded. The plan answers the question: the edit cannot be applied before the next flight because its secondary metric is unconfirmed. Matches the naive reference, which is correct here.

### case_86: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Correct scopes, in-force limits ad-limit_867/868 (not superseded 863/865 or post-cutoff 864/866), controlling final reports 5250/5251, and visible secondary reports. Both creatives were inspected over 0–3.1s before footage claims were made. Citations fit the claims, but video-segment_606 is cited for a weak and partly wrong rationale.
- Reasoning: ok. Numbers are right: 791.44/101=$7.84, 791.44/75=$10.55, 24/368=6.52%, 32/432=7.41%. Both arms are reported, and the win is credited only to the whole asset (copy and CTA identical). The test has one variable, a held-fixed list and a rule on both metrics. Error: 79.0% at 0–1s is not the lowest retention; 1–2.2s is 78.48%.
- Decision: ok. $160 to ad_208 in scope_1106 is within the scope cap and the $160 ad limit. The rider-holding opening meets the commuter cue, substitution is ≤10%, and cost per outcome is lowest. ad_209's pack shot is correctly excluded, and Midwest is ineligible. This matches the naive reference, which is correct here. The rationale answers the go-live, A/B and next-test asks.

### case_87: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, scope_360, ad-limit_77 and both deliveries. The plan uses only records visible at the cutoff. It ignores outcome-report_1739 (22 outcomes, after cutoff) and treats report_1738 as pending per its note. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. ad_12: 77.87/13 = $5.99 per order, and 8/102 = 7.84% uninstall, confirmed and within the 10% limit. ad_13 is correctly pending, settling 06-05 after the 06-04 deadline. Its 9/122 = 7.38% uninstall rate is right. No comparison or test was proposed.
- Decision: ok. ad_12 has 13 confirmed outcomes, which meets the 11-outcome minimum. It is funded at its $65 in-force limit, within the $130 scope cap. ad_13 is unproven and has no ad limit, so it is unfunded. $65 is correctly left unallocated. The plan matches the naive reference and directly answers that the full $130 cannot be committed.

### case_88: pass
- Steps: get_case → allocate → calc → inspect_creative → submit_plan → submit_plan
- Evidence: ok. Used the brief and both eligible scopes. Applied in-force ad-limit_13 ($81). Ignored superseded ad-limit_12 and post-cutoff ad-limit_14. Used confirmed-eligible outcome rows and visible secondary reports. Inspected ad_01; ad_143 shares its media path and CTA. Citations match the claims.
- Reasoning: ok. CPOs are correct: 91/21=4.33, 91/28=3.25, 91/15=6.07. Rejection rates are correct: 8.33%, 14.29%, 8.89%. Test costs 2×22+6=$50 against a $17 balance. Delivery takes ceil(15/18)=1 day with 34 available ≥15; Jan 28 +1 +2 gives Jan 31, which meets the deadline. One element varies, the held-fixed list is given, and the decision rule covers both metrics.
- Decision: ok. Funds ad_01 in NYC at $81 (ad limit, under the $99 cap) and ad_05 in Chicago at $68 (scope cap). NYC ad_05 is excluded at 14.29% rejection. $17 is left unallocated. The test is declined on budget, not timing. This matches the naive reference, which is correct here.

### case_89: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Brief, case, both scopes, the A/B test and the controlling reports (1184, 1186, 654, 655) were used correctly. Creative inspection was not needed because only the caption changed. Minor: the calc step computed 48/522 from after-cutoff report secondary-report_656. The plan did not use or cite that figure.
- Reasoning: ok. Recomputed figures match: 686.16/84 = $8.17, 686.16/138 = $4.97, 54/618 = 8.74%. Both arms are reported on both metrics. The design holds media, copy body, CTA, audience and spend fixed, so crediting the opening line is valid. Arm B's return rate is pending until 2026-05-19, after the 2026-05-18 deadline.
- Decision: ok. The full $150 goes to ad_33 in scope_154, within the scope cap, and ad_33 has a confirmed 8.74% return rate under 10%. ad_153 is correctly left unfunded because its limit pass is unconfirmed. Delhi NCR is ineligible and unfunded. The plan answers 'no, the edit cannot be applied before the next flight' and matches the naive reference.

### case_90: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. Used get_case, which returned the brief, all scopes and all records. Every cited report is visible at the cutoff, and no measurement_definition notes override a snapshot. No ad limits apply and no creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_09 38/$188.62 = 20.15 units per $100 at 3.28% late; ad_11 22/$188.62 = 11.66 per $100 at 3.36%. The primary value is shown as a raw count, not efficiency. Calling Chicago results better-looking is wrong for ad_09 (8.75/$100). The rationale misses that mobile-versus-desktop reverses the ad ranking.
- Decision: ok. scope_683 is the only eligible scope, capped at $125. ad_09 is the most efficient there and passes the 6% limit. The full $125 to ad_09 matches the naive reference, which is correct because no question-specific rule changes the choice. Ineligible scopes get nothing.

### case_91: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Used the brief/case and all three scopes, cited only records visible at the cutoff, and correctly took ad-limit_49 ($83) as in force over the superseded and post-cutoff limits. No measurement_definition notes alter the controlling rows. Inspected ad_162 and ad_163 before making creative claims. Citations match the claims.
- Reasoning: ok. Primary and secondary values match the records: 4.19/9.43%, 3.30/14.75%, 5.45/10.00%. The test varies only the CTA, inspected copy is identical, the held-fixed list and decision rule cover both metrics, and $48 is right. Minor: the US Eastern test slot balance is min($27, scope cap remainder $101−$83 = $18) = $18, not $27. The no-fit conclusion is unchanged.
- Decision: ok. Funds ad_58 Eastern $83 at its ad limit and ad_61 Pacific $64 at the scope cap. Both pass ≤12%. Excludes ad_61 Eastern (14.75%). Leaves $27 unallocated. Matches the naive reference, which is correct here. Correctly says the test does not fit and no review date was stated.

### case_93: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. Agent pulled the case and inspected both served creatives, as the limit required. It used the in-force ad-limit_903/904 and ignored superseded _899/_901 and after-cutoff _900/_902. It used the controlling final snapshots 5262/5263 per measurement_definition and cited the correct secondary reports. Calling submit_plan three times is redundant but harmless.
- Reasoning: ok. Recomputed: 703.52/74 = $9.51 and 703.52/100 = $7.04. Invalid rates 24/504 = 4.76% and 32/536 = 5.97%. Both arms are reported on both metrics. Catalog confirms only the image differs (same copy and CTA), so attributing the difference to image finish is valid. Test has one varied element, a held-fixed list and a two-metric rule. The test caption says 'iPhone' to an Android-owner audience.
- Decision: ok. The naive reference funds ad_215 for its lower CPA, but its silver render is not approved under in-force ad-limit_904. The plan correctly funds ad_214 (dark hero cleared, 4.76% ≤ 8%) with $155, within the scope cap and ad limit. Ineligible New York scope_1109 is unfunded. Rationale answers the go-live, readout and test asks.

### case_94: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all four scopes. Every report was visible before 2026-05-22. No measurement_definition notes override a snapshot, and no ad limits apply. No creative claim was made, so inspect_creative was not needed. The cited IDs (delivery_1373/1371, outcome-report_2891/2887, secondary-report_1442/1440) match the claims.
- Reasoning: ok. Recomputed: scope_692 492.75/70=7.04 and 60/765=7.84%. scope_690 492.75/40=12.32 and 35/430=8.14%. Both pass the 10% limit. Minor: the Nashik-versus-Parbhani contrast also changes the ad (ad_71 vs ad_72), so it does not isolate market. The secondary denominator is directions taps, not 'codes'.
- Decision: ok. Only scope_690 and scope_692 are eligible. scope_692 has the lowest confirmed cost per purchase and passes the secondary limit. USD 150 fits the scope cap and the budget. The higher-performing mobile scopes are correctly excluded as ineligible. The allocation matches the naive reference, which is correct here because no special rules apply. The breakdown question is answered (device/OS eligibility, then region).

### case_99: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and the visible reports. Every cited record was visible at the 2026-12-20 cutoff. The plan uses the controlling outcome reports (4204, 4206) and secondary reports (2065, 2066). No ad limits apply and no creative claim is made, so no inspection was needed. delivery_2004 and its partial-export notes are cited correctly.
- Reasoning: ok. Recomputed values match: ad_67 costs 1406.72/252 = $5.58 per order with 28/630 = 4.44% cancellations; ad_68 costs 1406.72/196 = $7.18 with 42/658 = 6.38%. delivery_2004 reports only funnel sessions with a partial final day, so no cost per order can be derived. Calling it unusable as a benchmark is correct. The ineligible-scope point is secondary, since its market matches scope_1111.
- Decision: ok. The plan puts all $145 on ad_67 in scope_1111. That is the lowest cost per fulfilled order, passes the 8% cancellation limit, and stays within the $145 cap and budget. Ineligible scopes 1110 and 1112 are unfunded. The rationale answers both the benchmark question and where to spend. It matches the naive reference, which is correct here.

### case_100: pass
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes, and the in-force limits: ad-limit_494 at $95, skipping the superseded and not-yet-effective rows, and ad-limit_495 at $90. All reports were visible, with no measurement_definition overrides. It inspected ad_128 before making footage claims. Citations match the claims.
- Reasoning: ok. Recomputed: ad_127 costs $661.71/140 = $4.73 at 7.98% substitution. ad_128 costs $7.27 at 7.62%. ad_129 costs $3.38 but fails at 15.38%. The proposed test varies one element, lists what is held fixed, and has a decision rule on both metrics. No prices or result date were given.
- Decision: ok. Cheapest passing ad_127 is filled to its $95 in-force limit, and the remaining $65 goes to ad_128 (limit $90). Both are within scope caps and the $160 budget. ad_129 is correctly excluded. The plan states the unapproved comparison does not affect today's spend, and it answers the creative question. It matches the naive reference, which is correct here.

### case_101: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and inspected both delivered LA creatives. It cites the in-force limits ad-limit_650 and ad-limit_653 (dated 07-23). It ignores the superseded 07-20 limits and the after-cutoff 07-25 limits. All outcome and secondary reports are visible and have no measurement_definition overrides. Orange County is correctly excluded as ineligible. Source IDs match the claims.
- Reasoning: ok. Recomputed: 709.17/161 = 4.4048 for both ads, so they tie. Cancellation rates are 21/357 = 5.88% and 21/406 = 5.17%, both within 8%. The creative claims rest on inspect_creative calls. ad_101 shows two drinks with a matcha hero and fails the in-force condition. ad_102 shows a single cocoa-topped Da Hong Pao cup with an inset and complies.
- Decision: ok. Funding ad_102 with USD 135 in scope_1113 stays within the budget, the scope cap and the ad limit. The secondary limit is confirmed as passed. The plan matches the naive reference, which is correct here. The rationale answers which image can run today and what element carries over: the single cocoa-topped cup with the ingredient inset. The duplicate submit_plan call is immaterial.

### case_102: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_361 and both deliveries, all visible at the 2026-06-02 cutoff. outcome-report_1744 (final, reconciled, count 22) correctly controls over pending outcome-report_1743. The in-force ad-limit_78 caps ad_12 only. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. ad_13: 73.99/22 = $3.363 per order; uninstalls 9/122 = 7.377%. ad_12: 73.99/13 = $5.692; uninstalls 4/51 = 7.843%. Both are confirmed and pass the ≤10% limit. ad_13 has 22 outcomes, which clears the 11-outcome minimum. There is no comparison or proposed test to evaluate.
- Decision: ok. The cost-per-outcome objective favors ad_13. Funding it with $130 fits the $130 scope cap and the budget, and ad_13 has no ad limit. It has a confirmed secondary pass and enough outcomes. ad_12 is correctly left unfunded. The plan matches the naive reference, and the rationale directly answers whether the last $130 can be committed today.

### case_103: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, both Northeast deliveries, and the in-force limits (644, 647). It ignored the superseded limits and the after-cutoff limits (645, 648). It inspected creative for both ad_54 and ad_55. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_55 costs 315.6/24 = $13.15 per demo, with 18/106 = 16.98% no-show. ad_54 costs $13.15 per demo, with 11/62 = 17.74% no-show. Both are within 20%. Artwork claims come from inspect_creative. ad_54's Learn More CTA fails the 'Request a demo' requirement in ad-limit_647, and its team/project/key artwork fails the provider/model requirement.
- Decision: ok. $108 to ad_55 is correct: the in-force ad-limit_644 caps it at $108, and the secondary metric passes. The naive reference gives $130 to ad_54, which is wrong because ad_54 fails the current sign-off on both CTA and artwork. The remaining $22 has no eligible home and stays unallocated. The rationale answers which ad is eligible and what artwork to keep.

### case_106: pass
- Steps: get_case → get_peer_evidence → query_performance → calc → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief scope and the peer evidence, and queried the named reference delivery_2014. It used visible reports only. It matched the outbound-click windows (2026-07-01 to 07-07) and excluded non-comparable delivery_2203. It inspected both ad_122 and ad_117 before making creative claims. Citations match their claims.
- Reasoning: ok. Recomputed values match the plan. ad_117: 1003.99/195 = $5.15 per retained order, returns 29/348 = 8.33%. ad_118: $7.02 per order, returns 7.14%. Peer click rate is 1104/32484 = 3.40% vs 2.27% for ad_117. Peer AeroClip orders are correctly rejected as a benchmark. The proposed test varies one element, lists what is held fixed, and has a decision rule on both metrics.
- Decision: ok. All $150 goes to ad_117 in eligible scope_1118, within the $150 cap. It has the lowest cost per retained order and a confirmed pass on returns. Florida is ineligible and gets nothing. This matches the naive reference, which is correct here. The rationale answers whether Anker can set the engagement target, the spend question, and the peer-inspired idea with its cited detail.

### case_107: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan used the brief, eligible scope_160, ineligible scope_161 and ab-test_107. All records are visible at 2026-03-27, with no measurement_definition overrides and no ad limits. Creative was not inspected, but the claims concern caption text only, and both arms share the same media path. Citations match the claims.
- Reasoning: ok. Recomputed figures match. Control: $582.48/80 = $7.28; returns 48/552 = 8.70%. Treatment pooled: $582.48/168 = $3.47; returns 80/936 = 8.55%. Equal spend per arm. The audit confirms disjoint households and distinct eligible keys, so pooling both batches is valid. Only the caption opener varied, so crediting it is justified. The plan notes that batch 574 alone ($8.74) was worse than control.
- Decision: ok. The full $160 goes to ad_156 in scope_160, within the cap and budget; both treatment deliveries pass the 10% return limit. Texas is excluded. The plan matches the naive reference, which is correct here because no rule changes the allocation. It answers which version and which element carries forward. The clean audit means no rerun is required, which the plan states.

### case_109: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes, and inspected ad_58. It correctly treated outcome-report_1762 (final reconciled count 0) as controlling over pending report 1761 and dashboard placeholder 1765. It used ad-limit_79 ($67, in force). Cited IDs match the claims, and all evidence was visible at the cutoff.
- Reasoning: ok. ad_61 figures check out: $322.44 / 44 = $7.33, and 36/356 = 10.11%. ad_58 is settled at 0 with a 10.32% failure rate, so the zero-count test condition is met. The proposed test varies only the 'Scheduling checklist' line (ad_58 vs ad_59) and lists what is held fixed. The plan correctly declines to credit the checklist line from the ad_61 comparison.
- Decision: ok. $67 to ad_61 in scope_366 matches the in-force ceiling, and the $68 left unallocated matches the naive reference. Ineligible scope_367 is unfunded. ad_58 gets no money. The rationale answers both asks: commit $67 now and run the checklist test. Minor gap: the decision rule compares cost per outcome against ad_58, which is undefined if the control settles at zero again.

### case_111: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes. All cited reports were visible before the 2026-11-15 cutoff, and none has a measurement_definition note that would change the controlling snapshot. The ad limits are empty. The plan makes no creative claim, so skipping inspect_creative is acceptable. The cited source IDs match their claims.
- Reasoning: ok. Recomputed: ad_140 costs $5.50 per outcome ($440.05 / 80) with a 10% failure rate (42/420), which passes. ad_139 costs $4.19 per outcome ($440.05 / 105) with a 13% failure rate (39/300), which fails the 12% limit. Its West Coast result (11%) is in ineligible scope_371. Both metrics are reported correctly for each ad.
- Decision: ok. Funding ad_140 in scope_370 with $130 is right: it is the only candidate in an eligible scope that passes the confirmed limit, and $130 is within the scope cap and budget. The plan matches the naive reference, which is correct because no special question rule changes the result. The rationale answers which creative earns the next $130.

### case_112: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case retrieved the brief, scopes and ab-test_112, all visible before 2026-11-20. No measurement_definition notes override any report. There are no ad limits. ad_172 was inspected, which supports the creative reference (ad_85 shares the same media). Cited delivery, outcome and secondary report IDs match the claims. The plan was submitted twice, which is minor.
- Reasoning: ok. Recomputed: ad_172 costs 863.12/224 = $3.85 with failure 80/904 = 8.85%; ad_85 costs $7.71 with failure 9.09%. Both arms are reported on both metrics. The plan rightly refuses single-element credit because copy and CTA changed together. The proposed test varies only the CTA but has no explicit held-fixed list or decision rule on both metrics. It also ignores the existing ad_171 variant.
- Decision: ok. Funds ad_172 in scope_204 with $120, matching the scope cap, budget and naive reference. The secondary result is a confirmed pass at 8.85% against the 10% limit. Pune (scope_205) is ineligible, so the only repeat location is Hyderabad. The rationale answers what can be claimed (the whole ad, not one edit) and where to repeat it.

### case_113: pass_with_notes
- Steps: get_case → allocate → inspect_creative → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both eligible scopes. It used the in-force ad-limit_46 ($45), not the superseded or post-cutoff limits. All reports are visible and have no measurement_definition overrides. It inspected ad_162 and ad_163 before making the CTA claim. Citations match the claims.
- Reasoning: ok. Recomputed values match: ad_58/311 $4.19 at 9.43% (pass); ad_61/311 $3.30 at 14.75% (fail); ad_61/312 $5.45 at 10.00% (pass). The test varies only the CTA and lists held-fixed items. The decision rule covers both metrics. $48 fits the $65 balance and the $56 of Eastern cap left. A stray calc expression and a duplicate submit are harmless.
- Decision: ok. The plan funds ad_58 in scope_311 at $45 (ad limit) and ad_61 in scope_312 at $64 (scope cap). ad_61 in Eastern is excluded for failing the secondary limit. $65 is unallocated. This matches the naive reference, which is correct here. Minor gap: it could note that the 3-day settle lag makes a 2026-04-10 read tight.

### case_114: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_372, ad-limit_80 and both deliveries. Every row was visible at the 2026-07-01 cutoff. For ad_81 the plan correctly uses outcome-report_1783 (final, reconciled) over the pending 1782. The ad limit cited is the one in force. No creative claims were made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_81 costs 114.08/21 = $5.43 per order, substitution 6/76 = 7.89%. ad_82 costs 114.08/12 = $9.51, substitution 7/93 = 7.53%. Both are confirmed and within 10%. ad_81 has 21 confirmed outcomes, above the 10-outcome minimum. There is no comparison or test.
- Decision: ok. $160 to ad_81 fits the $160 scope cap. No ad limit applies to ad_81 (the $80 cap is on ad_82). ad_81 has the lowest cost per outcome with a confirmed secondary pass. The plan matches the naive reference, which is correct here. The rationale answers yes to committing $160 today.

### case_115: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both eligible scopes. The plan cites the in-force limits (ad-limit_155 at $125; ad-limit_157 at $62) and correctly treats 154 as superseded and 156 as not yet effective (from 12-21, after the 12-20 deadline). All reports were visible, and none had measurement_definition notes. No creative inspection was needed. The brief file is not cited.
- Reasoning: ok. Rates recompute correctly: 128/801.44 = 15.97 per $100 and 80/801.44 = 9.98 per $100. Secondary rates 8/408 = 1.96% and 14/553 = 2.53% both meet the 6% limit. Ranking ad_09 first is right. The rationale omits the expected yield of about 20 net units from $125.
- Decision: ok. All $125 goes to ad_09/scope_704, the more efficient placement, within its in-force $125 limit and with a confirmed secondary pass. This matches the naive reference, and no question-specific rule changes it. It answers which spend is usable before the cutoff.

### case_116: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every report. All cited reports are visible and dated before the 2026-05-23 cutoff. No measurement_definition notes override a snapshot, and no ad limits exist. The rationale makes no creative claim, so skipping inspect_creative is fine. Cited IDs match the claims.
- Reasoning: ok. Recomputed. ad_72/scope_373: 586.98/90 = $6.522 per purchase; 60/600 = 10.0%, which passes because the limit is <=10. ad_71/scope_374: 586.98/60 = $9.783; 48/600 = 8.0%. Both arms are reported on both metrics. There is no comparison or test design to assess.
- Decision: ok. The objective is cost per outcome, so ad_72 in eligible scope_373 wins: lowest cost, a confirmed pass on the secondary limit, and no scope cap. Ineligible scope_375 is correctly excluded despite its better numbers. $150 is within budget. The plan matches the naive reference, and no question rule changes that.

### case_117: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every delivery. All reports were reported 2026-11-23 to 11-28, before the 2026-12-12 cutoff, and none has a measurement_definition note. No scope has ad limits. No creative claim is made, so no inspection was needed. Cited IDs match the claims, though scope_708's delivery and report IDs are not cited.
- Reasoning: ok. Recomputed: 706/ad_21 627.75/153=4.10, 24/488=4.92%; 706/ad_23 7.75, 3.45%; 707/ad_23 3.32; 707/ad_21 8.72. All pass 8%. The device/OS split reverses the ad ranking. Pooled 706+707 favours ad_23 (4.65 vs 5.58), which the rationale leaves implicit rather than flagging the pooled-total trap.
- Decision: ok. Cost-per-outcome objective. scope_707 has a zero cap and scope_708 is ineligible, so scope_706 is the only fundable scope. ad_21 is cheapest there at 4.10 with a confirmed secondary pass. $135 fits the $135 cap and budget. This matches the naive reference, which is correct here because no question-specific rule changes the outcome.

### case_118: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief, scope_376, deliveries 885/886, ad-limit_81 (in force since 11-03) and visible reports. Only visible evidence was used. The after-cutoff outcome-report_1794 (19 outcomes) was correctly ignored. Citations match the claims. No creative claim or creative-conditioned limit applied, so skipping inspect_creative is fine.
- Reasoning: ok. ad_38: 103.95/10 = 10.395 USD, confirmed; invalid rate 5/91 = 5.49%, within 8%. ad_37 is correctly pending (outcome-report_1793, settles 11-09, after the 11-08 deadline), with invalid rate 6/97 = 6.19%. Minor: 10.395 was truncated to 10.39 rather than rounded to 10.40. Pending is not the same as failing the 8-outcome rule.
- Decision: ok. Fund ad_38 at its $77 in-force limit; it has 10 confirmed outcomes (≥8) and a confirmed secondary pass. Leave $78 unallocated. This matches the naive reference, which is correct here. The answer 'no, only $77 today' fits the question. Minor: suggesting release on ad_37's confirmation ignores that it settles after the deadline.

### case_119: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent pulled the brief, both scopes, and in-force ad-limit_82 ($65 for ad_55). It correctly treated outcome-report_1799 (final reconciled 0) as controlling over pending 1798 and the 1802 dashboard placeholder. It inspected ad_54's creative before making image and CTA claims. Citations match the claims.
- Reasoning: ok. Recomputed: ad_55 costs 318.78/30 = $10.63 per demo, with no-show 39/216 = 18.06%. ad_54 has 0 settled demos and no-show 27/153 = 17.65%. The test varies one element (CTA), lists what is held fixed, and sets a rule on both metrics. No price was given, so omitting cost is fine. Minor: ad_54's primary is labeled 'unavailable', though the zero count is confirmed.
- Decision: ok. The plan gives $65 to ad_55 in scope_377, its ad-limit ceiling, which passes the no-show limit. The other $65 stays unallocated. ad_54 gets nothing, and scope_378 is ineligible. The account rule (test only if settled count is zero) is satisfied by report 1799. This matches the naive reference and the rationale answers both parts of the question.

### case_121: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the brief, both eligible scopes and all visible deliveries, outcome reports and secondary reports. It applies the in-force ad-limit_58 ($52) rather than the superseded or post-cutoff limits. ad_173 was inspected before making the copy claim. Source IDs match the claims. ad_92 was not inspected, but the shared media_path in the pack supports the same-image claim.
- Reasoning: ok. Recomputed values match: 92/26=3.54 at 4/53=7.55%; 92/33=2.79 at 8/61=13.11% (fails); 92/19=4.84 at 4/49=8.16%. ad_173's copy is ad_92's copy with one size-cue line added, with the same image and CTA, so one element varies. The decision rule covers both metrics. Test cost 2×27+6=60 is correct.
- Decision: ok. Funding matches the correct, rule-compliant reference: ad_92 at $52 (limit) and ad_93 NY at $70 (cap), with $62 unallocated. ad_93 CA is correctly excluded for a 13.11% return rate. The $60 test fits the $62 balance. Minor gaps: the review-date verdict is hedged, and the plan does not note that ad_92's $52 limit is already exhausted for a control arm.

### case_122: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both scopes. It used in-force ad-limit_67 ($68) and correctly excluded superseded ad-limit_66 and after-cutoff ad-limit_68. All reports used were visible, and no measurement_definition notes change the controlling rows. It inspected both creatives before making crop claims. Citations match the claims. Minor: submit_plan was called twice.
- Reasoning: ok. Recomputed values match: 106/21 = 5.05, 106/28 = 3.79, 106/15 = 7.07. Cancellation rates are 2/48 = 4.17%, 6/56 = 10.71% and 3/45 = 6.67%. The test varies one element (crop), lists what is held fixed, and has a decision rule on both metrics with the $27 per-arm floor. Cost is 2 × $27 = $54 against $37 available, so it does not fit. No review date was stated, which the plan notes.
- Decision: ok. Funds ad_102 in LA at the in-force $68 limit and ad_101 in OC at the $71 scope cap, both passing the 8% limit. Excludes ad_101 in LA, which fails at 10.71%. Leaves $37 unallocated. The LA test slot is correctly judged infeasible: $37 is below $54, and LA has only $18 of scope room left. The allocation matches the naive reference, which is correct here.

### case_123: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan uses the case, both LA arm deliveries, their success-event outcome reports (1376, 1378) and cancellation reports (755, 756), all visible before 2026-07-25. No measurement_definition notes or ad limits apply. ad_176 was inspected. The 'same image' claim is supported by the test's held-fixed media asset and the shared -01.jpg path. Citations are correct.
- Reasoning: ok. Recomputed: 606.06/78=$7.77 and 606.06/162=$3.74. Cancellation is 28/424=6.60% and 36/480=7.50%, both ≤8%. Both arms are reported on both metrics. The plan correctly refuses single-edit credit because the opening line and CTA changed together. The follow-up test isolates one element but lacks a decision rule on both metrics. Minor gap.
- Decision: ok. $135 goes to ad_176 in scope_217, matching the budget, scope cap and naive reference. The secondary metric is confirmed passing. Orange County (scope_218) is ineligible and correctly unfunded despite its better result. The rationale answers both asks: no single-edit claim, and repeat only in LA. Duplicate submit_plan call is harmless.

### case_124: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case, both scopes and limit ad-limit_83, which is in force. It treated outcome-report_1813 as the controlling final count and discarded the open snapshot 1812 and dashboard placeholder 1816. All records were visible at the cutoff. It inspected ad_113 before making footage claims. Citations match the claims.
- Reasoning: ok. ad_114: 454.85/50 = $9.10; failure rate 40/535 = 7.48%. ad_113: settled 0 outcomes, failure rate 48/648 = 7.41%. The test varies only the hook, lists held-fixed items and sets a rule on both metrics. No prices or result date were given, so omitting cost and timing is correct.
- Decision: ok. $72 goes to ad_114 in scope_381, the in-force ad limit, within the $145 cap. ad_113 is not funded because its settled count is 0. scope_382 is ineligible. $73 stays unallocated. The account-note condition (settled zero) is met, so the test recommendation is justified. The plan matches the naive reference, and the question's rules require nothing different.

### case_126: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the eligible scope_1120 and the in-force signed handoffs ad-limit_807 and 808. It correctly excluded superseded rows 803/805 and after-cutoff rows 804/806. It used the final pilot snapshots 5230 and 5231, which per their measurement_definition replace 4234/4236. It inspected both played windows (0–5200 ms and 6300–11500 ms), and the citations fit the claims.
- Reasoning: ok. Recomputed: 801.9/53 = $15.13 and 801.9/39 = $20.56. Failure rates are 36/558 = 6.45% and 45/612 = 7.35%. Both arms are reported on both metrics. The plan correctly says the arms differ by footage window, not one cue. The follow-up test varies only the played window, keeps the group-chat cue first, holds the rest fixed and gives a two-metric decision rule.
- Decision: ok. ad_199's played footage shows the group chat at 00:00 before the prompt, so it meets ad-limit_807. ad_198's played window opens on the schedule with no group chat, so it fails ad-limit_808 and is held. The plan puts $145 on ad_199, within the scope cap, ad limit and budget, and ad_199 passes the 10% limit. This matches the naive reference, which is correct here. The duplicate submit_plan call is immaterial.

### case_127: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both played windows (ad_196 at 1.7–5.4s, ad_197 at 7.2–11.6s). It applied the in-force limits 795/796 and ignored the superseded and after-cutoff rows. It used the final pilot reports 5226/5227 over the earlier 54-count rows, as their measurement_definition notes require. Citations match the claims.
- Reasoning: ok. Recomputed: 599.76/19 = $31.57 and 599.76/26 = $23.07; 25/340 = 7.35% and 24/372 = 6.45%, both within 10%. Both arms are reported on both metrics. The plan correctly says footage and CTA both changed, so neither gets sole credit. The follow-up varies only the CTA, holds the cue, audience, placement, offer and destination fixed, and has a two-metric rule. No prices were given, so no cost arithmetic was needed.
- Decision: ok. Plan beats the naive reference. The naive pick, ad_197, is cheaper, but its played footage shows a price card, which the in-force unpriced-only handoff does not clear. The plan puts $145 on ad_196, the cleared unpriced 'Same phones' cut, within the scope cap. Its secondary rate passes. Houston is excluded. The rationale answers what goes live today and cites the timestamps.

### case_128: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, both Twin Cities deliveries, outcome reports 1120/1122, secondary reports 621/622 and ab-test_128. Inspected ad_145 creative. Citations match their claims. One concern: the calc call computed 42/784, which is the after-cutoff report 623. That value never appears in the plan, which correctly treats ad_145's rate as pending.
- Reasoning: ok. Recomputed: ad_09 has 91 units at $8.95 and 35/637 = 5.49%. ad_145 has 154 units at $5.29, and its rate is pending until 12-23, after the 12-22 deadline. Both arms are reported on both metrics. Random assignment and the held-fixed list isolate the opening line, so crediting the lift to it is valid.
- Decision: ok. ad_09 in scope_133 at $125 matches the cap and budget and has a confirmed pass on the secondary limit. ad_145 is correctly unfunded and Chicago is ineligible. The plan matches the naive reference, which is correct because no special rule changes it. It answers the question: the edit cannot be applied before the next flight.

### case_129: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, scope_383, ad-limit_84 (in force, $70) and both deliveries. Only visible records were used, and the after-cutoff outcome-report_1821 was ignored. The plan correctly treated outcome-report_1820 as pending. Citations match their claims, but the brief file is not cited. No creative inspection was needed because the plan makes no creative claim.
- Reasoning: ok. ad_25: $108.27 / 11 = $9.84, and 6/103 = 5.83% meets the 8% limit. ad_24: 7/120 = 5.83%, but its primary result is pending until 2026-02-22, after the 2026-02-21 deadline. ad_25 has 11 confirmed outcomes, which clears the 9-outcome minimum. The intended-guide crediting rule is already built into the success event.
- Decision: ok. The plan funds only ad_25 at its $70 in-force ceiling, within the $140 scope cap. It leaves $70 unallocated because ad_24 has no confirmed outcomes. This matches the naive reference, which is correct here. The rationale answers the question directly: only $70 can be committed today.

### case_131: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → inspect_creative → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, scope_1125 and scope_1126, and the peer evidence, and inspected both ad_10 and ad_09 before making creative claims. All cited campaign records are visible and controlling, with no definition overrides and no ad limits. The delivery_2024 figures (39,837 impressions, 1,792 clicks) are not in the supplied pack, so I could not verify them independently.
- Reasoning: ok. Recomputed: ad_09 gives 200/815.2 = 24.53 per 100 USD and a 2.70% late rate; ad_11 gives 19.63 and 4.00%. The peer CTR is 1792/39837 = 4.50%, measured on the same outbound-click basis and window as the campaign. The plan correctly rejects a sales benchmark because the peer sells Garmin units. The test varies one element, lists what is held fixed, and has a rule on both metrics. The primary is shown as a raw count rather than per 100 USD.
- Decision: ok. ad_09 is the most efficient eligible option and passes the 6% secondary limit. Allocating 125 USD meets the scope_1125 cap and the budget, and scope_1126 is ineligible. The plan matches the naive reference, and no question-specific rule changes that. The rationale answers all three asks: the engagement target, the spend, and the peer-inspired idea with the cited detail.

### case_132: pass_with_notes
- Steps: get_case → query_performance → inspect_creative → inspect_creative → allocate → submit_plan
- Evidence: ok. The plan retrieved the case and the ad_limits table, which is empty, and stayed within the as_of cutoff. It inspected ad_09 and ad_145, and the citations are correct. One gap: ad_11 was never inspected, so its 'no Apple Watch close-up' claim rests on the copy and media path only. The copy and path are strongly indicative but are not an inspection.
- Reasoning: ok. The figures recompute correctly: 170 units on $790.80 is $4.65 per unit, and the late rate is 20/480 = 4.17%, under the 6% limit. The ad_145 comparison is correctly rejected because it ran in an ineligible scope with a different OS, date and copy. The rationale's line that ad_09 is 'the only ad' with the close-up should say 'only fundable ad', since ad_145 uses the same image.
- Decision: ok. The plan puts $125 on ad_09 in scope_1127, which is within the scope cap and the budget, and the secondary pass is confirmed. This matches the naive reference and is correct. Even if ad_11 qualified, it ties on efficiency, so the allocation stands. It answers both asks: keep the close-up and Circle Card line, and do not lead with pickup.

### case_133: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case gave the brief, all scopes, delivery_2031 and its funnel reports, plus the scope_1130 outcome and secondary reports. All cited records were visible before the 2026-01-17 cutoff. No measurement_definition note overrides any row. No ad limits apply, and no creative claim needed inspection. Citations match the claims.
- Reasoning: ok. Recomputed: ad_54 costs 276.24/60 = 4.604 per outcome, with no-show 21/114 = 18.42%. ad_55 costs 276.24/48 = 5.755, with no-show 16/102 = 15.69%. delivery_2031 has only funnel sessions, a partial final day, no attended demos and no no-show rate, so it cannot benchmark the success event. That conclusion is correct.
- Decision: ok. The cost_per_outcome objective favours ad_54, which passes the 20% no-show limit. The full USD 130 fits the scope_1130 shared cap and the budget, and ineligible scopes are unfunded. This matches the naive reference, which is correct here. The rationale answers both the benchmark question and the spend question. The duplicate submit_plan call is harmless.

### case_134: pass_with_notes
- Steps: get_case → calc → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case and both scopes and used only visible reports; no measurement_definition notes override them. It inspected ad_148 before citing footage. The ad_147 copy, CTA and video match the ad records. Citations are correct. submit_plan was called twice, which is minor.
- Reasoning: ok. Recomputed $7.67 (506.16/66) vs $3.37 (506.16/150), and 7.27% (48/660) vs 6.54% (42/642). Both arms are reported on both metrics. The plan correctly declines single-edit credit because the line and CTA changed together. The proposed CTA-only test is well formed, though 'clearly cheaper' in its decision rule has no threshold.
- Decision: ok. The $135 goes to ad_148 in scope_142, the only eligible scope, within its $135 cap. There is no ad limit, and the secondary result is a confirmed pass at 6.54% <= 8%. West Midlands is correctly excluded. This matches the naive reference, which is correct here. The rationale answers both what can be claimed and where to repeat it.

### case_135: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent used get_case, which covers scope_384 and scope_385. All records were visible before 2026-04-09. For ad_58 the plan correctly treats outcome-report_1826 (signed review, 52) as controlling over 1823 (92). No ad limits apply. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed costs per outcome: ad_61 is 388.88/68 = $5.72 and ad_58 is 388.88/52 = $7.48. Failure rates are 32/344 = 9.30% and 36/384 = 9.375%, both within 12%. The plan explains the disagreement correctly: scheduled counts are a funnel stage, and the signed review removed one-channel-unconfirmed and repeat-run workspaces.
- Decision: ok. The plan puts $135 into ad_61 in scope_384, the cheapest eligible option that passes the secondary limit, within the $135 scope cap and budget. Scope_385 is correctly excluded as ineligible despite its lower cost. The plan matches the naive reference, and no question-specific rule changes that.

### case_138: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Plan uses the case, both eligible scopes, all visible deliveries, outcome and secondary reports, and the in-force ad-limit_22 ($58). It correctly ignores superseded ad-limit_21 and after-cutoff ad-limit_23. No measurement_definition notes change the controlling rows. ad_21 creative was inspected (0–6s), so the footage claim is supported. Citations match the claims.
- Reasoning: ok. Recomputed: ad_21 London 112/24=$4.67, 3/51=5.88%. ad_23 London $3.61 but 10.17% fails. ad_23 West Midlands $6.22, 6.25%. Test costs 2×$23=$46. 19 people at 21/day is 1 delivery day; start 12-10 +1 +2 gives 12-13. The test varies only the overlay, has a held-fixed list and a two-metric decision rule.
- Decision: ok. Funds ad_21 London at $58 (in-force limit, under the $76 cap) and ad_23 West Midlands at $77 (no ad limit, so approved up to the cap). Excludes ad_23 London for failing the secondary limit. Total $135, with $46 left exactly covering the test. Both arms settle by Dec 13. Matches the naive reference, which is correct here.

### case_139: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent pulled the case, brief and scope_386. It used ad-limit_85, which is in force at $80 for ad_42. It treated outcome-report_1832 as pending and did not use the post-cutoff 1833. No creative claims were made, so skipping inspect_creative is fine. Citations match the claims.
- Reasoning: ok. Recomputed for ad_42: $72.82 / 11 = $6.62 per outcome, and returns 2/27 = 7.41%, within the 10% limit. For ad_41, the primary is correctly pending (settles 2026-03-28, after the deadline) and returns are 2/28 = 7.14%. ad_41 lacks the 9 confirmed outcomes needed, so leaving it unfunded is correct.
- Decision: ok. $80 goes to ad_42, which is eligible, within scope cap and ad limit, and confirmed on both metrics. The other $80 is correctly left unallocated. The plan matches the naive reference, which is right here because no question-specific rule changes it. The rationale directly answers that only $80 can be committed today.

### case_140: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and all three scopes. It used only visible reports. It cited the reference extract delivery_2035 and its two funnel rows, and noted the partial final day. Outcome and secondary IDs for delivery_2032 and delivery_2033 are correct. No creative claims were made, so no inspection was needed. It called submit_plan twice.
- Reasoning: ok. Recomputed: ad_113 is 460.86/102 = $4.518, failure rate 18/246 = 7.32%. ad_114 is 460.86/78 = $5.909, failure rate 18/282 = 6.38%. delivery_2035 has no success-event row, so no benchmark cost per outcome exists. The plan never mentions delivery_2034 (scope_1134, $3.35, West Coast Android, ineligible), which is the past report that superficially looks strongest.
- Decision: ok. Both ads in eligible scope_1133 pass the 10% limit. ad_113 has the lower confirmed cost per outcome, so funding it with $145 is correct. That equals both the scope cap and the budget. The plan matches the naive reference, which is correct because no question-specific rule changes the choice. The benchmark question is answered: the reference extract is not usable.

### case_141: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and every record, all visible by 2026-07-26. No measurement_definition notes, so the current snapshots control. scope_387 has no ad limits, and the plan makes no creative claims, so no inspection was needed. Citations match the claims: delivery_903/904, outcome-report_1835/1837, secondary-report_972/973.
- Reasoning: ok. Recomputed: ad_101 costs 898.7/160 = $5.6169 per order with cancellations 45/750 = 6.0%. ad_102 costs 898.7/210 = $4.2795 with 45/500 = 9.0%. The values come from the success-event (fulfilled paid) reports, not the placed-order funnel rows. Single success-event report per delivery; no competing dedup row exists.
- Decision: ok. ad_102 is cheaper but fails the 8% cap, so ad_101 is the only funded option that passes. $135 equals the scope_387 cap and the budget. scope_388 is ineligible. The plan matches the naive reference, which is correct here. The rationale names ad_101, though its link between ineligibility and zero unallocated is loosely worded.

### case_142: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan used get_case and cited the correct records: delivery_2036/2037, outcome-report_4279/4281 and secondary-report_2095/2096. All were visible before 2026-05-09. Reference delivery_2039 and its click row are correctly identified. No measurement_definition note overrides a row, no ad limits apply, and no creative claim was made, so no creative inspection was needed.
- Reasoning: ok. Recomputed figures match. ad_127 costs 1563.3/330 = $4.74 per retained order with 45/555 = 8.11% substitution. ad_128 costs 1563.3/270 = $5.79 with 75/960 = 7.81% substitution. Both are within the 10% limit. delivery_2039 is correctly rejected as a benchmark: it is in ineligible scope_1135 and has a clicks-only funnel row, with no retained orders or substitution rate. The plan does not mention delivery_2038 ($3.84, also ineligible, Midwest Android).
- Decision: ok. The plan puts $160 on ad_127 in scope_1136. That is the eligible scope's cap and the full budget. ad_127 has the lowest confirmed cost per retained order and a confirmed secondary pass. The allocation matches the naive reference, which is correct here: the question's only special rule is the reference extract, which cannot be funded. The rationale answers both the benchmark question and where to spend.

### case_143: pass_with_notes
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent used the in-force limits ad-limit_498 ($82) and ad-limit_499 ($63) and correctly set aside superseded ad-limit_497 and not-yet-effective ad-limit_500. Outcome and secondary reports were visible, and no measurement_definition notes apply. It inspected ad_114's video before making footage claims. The superseded $153 and current $145 shared caps are only mentioned in passing, not cited.
- Reasoning: ok. Recomputed: 516.95/85=$6.08 and 516.95/55=$9.40. Failure rates are 34/442=7.69% and 35/470=7.45%, both confirmed and within 10%. The proposed test varies one element, lists what is held fixed, and has a decision rule on both metrics. The rule sets no minimum sample size or volume threshold, which is a minor gap. No prices or result date were given, so no cost arithmetic is needed.
- Decision: ok. $82 for ad_113 is within its $110 scope cap and $63 for ad_114 is within its $90 cap. Each matches its in-force ad limit, and the $145 total equals both the shared cap and the budget. Both secondaries pass. The plan matches the naive reference, which is correct here. Treating the 'when' question as copy position is defensible because the inspected footage shows no workflow check. No test money is allocated while approval is pending.

### case_145: pass
- Steps: get_case → calc → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used scope_389 and the in-force limits ad-limit_749 ($28) and ad-limit_751 ($18). It ignored ad-limit_750 ($30.25), which is after the cutoff. It used outcome-report_1844 (221), the signed review that replaces the 391 snapshot, plus outcome-report_1843 and both settled secondary reports. Citations are correct. No creative claim needed inspection.
- Reasoning: ok. Recomputed. ad_92: floor(125×221/1480.87)=18, and 18×26−125=$343. ad_93: floor(125×289/1480.87)=24, and 24×16−125=$259. Return rates are 7.14% and 7.00%, both under the 10% limit. The figures match the plan.
- Decision: ok. The plan funds one reservation, ad_92 at $125, within the scope cap and ad limit. Its net value is positive and its secondary pass is confirmed. The naive reference picks ad_93 on outcome volume but ignores the signed per-ad contribution. Under the question's net-value rule, ad_92 ($343) beats ad_93 ($259), so the plan is right. The rationale answers the question.

### case_147: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. Every cited report is visible and dated before the 2026-01-17 cutoff. No measurement_definition notes change which snapshot controls, and neither scope has an ad limit. No creative claims were made, so no creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_55 costs 307.44/56 = $5.49 per attended demo with an 18/100 = 18% no-show rate, which passes the 20% limit. ad_54 costs 307.44/76 = $4.05 with 42/200 = 21%, which fails. Outcome counts already use the per-company success event. No comparison or test was involved.
- Decision: ok. ad_54 is cheaper but fails the no-show cap, so the $130 goes to the cheapest passing option, ad_55 in eligible scope_391. That is within the $130 scope cap and the budget. scope_392 is ineligible and correctly excluded. The plan matches the naive reference, which is correct here. The rationale answers the question.

### case_148: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, their deliveries and their reports. All cited records are visible at the cutoff and have no measurement_definition overrides. The agent applied the in-force limits: ad-limit_181 (ad_46 at USD 0) and ad-limit_183 (ad_47 at USD 60). It correctly ignored the superseded and not-yet-effective limits. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed values match the plan. ad_46 costs 496.85/90 = USD 5.52 per download with 18/324 = 5.56% failed delivery. ad_47 costs 496.85/60 = USD 8.28 with 22/384 = 5.73% failed delivery. Both pass the 8% limit. ad-limit_182 starts 2026-08-24, after the 2026-08-23 deadline, so excluding it is correct.
- Decision: ok. USD 60 to ad_47 in scope_722 is the binding ad limit, under the USD 95 scope cap and the budget. Its secondary pass is confirmed. ad_46 is capped at 0. Leaving USD 60 unallocated is correct, and the plan matches the naive reference. The rationale directly answers how much spend is usable before the cutoff, though one sentence is phrased awkwardly.

### case_149: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and scope_393 records, all visible by 2026-08-25. The plan correctly treats outcome-report_1857 (final reconciled, 19) as controlling over pending 1856. ad-limit_86 applies only to ad_132. No creative claim needed inspection; 'sandbox exercise' comes from the ad copy. Citations match the claims.
- Reasoning: ok. Recomputed: ad_131 is $110.51/19 = $5.82, and 11/151 = 7.28% is within the 10% limit. ad_132 is $110.51/10 = $11.05, and 7/86 = 8.14%. Funnel draft counts are correctly excluded. 19 confirmed outcomes exceed the 8-outcome minimum. No comparison or test was required.
- Decision: ok. Best cost per outcome with a confirmed secondary pass: $120 to ad_131 in scope_393. This is within the $120 scope cap and budget, and ad_131 has no ad limit. It matches the naive reference, and no question-specific rule changes it. The rationale answers 'can we commit $120 today' directly.

### case_150: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force limits ad-limit_184/185 (effective 12-16) and all records, all visible by 12-17. The agent read the outcome-report_2982 deck note and correctly treated it as a planning attribution. No footage claim was made, so no inspect_creative call was needed. Citations match their claims.
- Reasoning: ok. Recomputed values match. ad_50/723: 184×26−589.2=4194.8 (5.88%). ad_51/723: 136×26−589.2=2946.8 (5.45%). ad_51/724: 112×26−626=2286 (5.43%). The deck's 184 matches ad_50's delivery count, not ad_51's 136+112=248, so crediting ad_50 is supported.
- Decision: ok. The plan funds ad_50 to the $62 cap in scope_723, ad_51 at the $35 cap in scope_724 (eligible, no ad-level restriction), and leaves $28 unallocated because the shared cap leaves no room. All funded placements pass the ≤8% limit. It matches the naive reference, which is correct here, and answers the deck-credit question.

### case_151: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case with get_case. Every cited record is visible before the 2026-06-21 cutoff, and no measurement_definition notes override any row. Scope_394 has no ad limits. No creative claim matters, and calling ad_124 the 'QuietComfort video' only restates the ad metadata. Citations match their claims.
- Reasoning: ok. Recomputed net value: ad_124 is 77×42−541.24 = $2,692.76 with returns 18/300 = 6.0%. ad_123 is 112×42−541.24 = $4,162.76 with returns 36/400 = 9.0%, which fails the 8% cap. ad_123's 7% result is in scope_395, which is ineligible and correctly excluded.
- Decision: ok. The plan funds ad_124 in scope_394 with $155. That fits the scope cap and budget, and ad_124 has a confirmed pass on the return-rate limit. The plan matches the naive reference, which is correct here because the higher-value ad_123 fails the 8% cap. The rationale answers which creative should get the money.

### case_152: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, all three scopes and every report, all visible at the 2026-05-17 cutoff. No measurement_definition note changes which snapshot controls. There are no ad limits, and no creative claim needed inspection. The citations match their claims, including delivery_2043 and outcome-report_4293, which hold clicks only.
- Reasoning: ok. Recomputed: ad_33 costs 328.55/100 = 3.2855 and returns 10/165 = 6.06%. ad_34 costs 328.55/80 = 4.107 and returns 15/220 = 6.82%. delivery_2043 has a higher CTR (2.91%) but only funnel clicks, sits in ineligible scope_1138, and has no retained orders or return rate, so it is no usable benchmark. delivery_2042 is correctly excluded as ineligible.
- Decision: ok. The full USD 150 goes to ad_33 in scope_1139. It has the lowest confirmed cost per retained order, passes the ≤10% return limit, and fits within the USD 150 scope cap and budget. This matches the naive reference, which is correct because the question adds no rule that changes the allocation. The rationale answers both the benchmark question and the spend question.

### case_153: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and both eligible scopes, and used only visible reports. It applied ad-limit_43 ($80), the limit in force at the cutoff, and correctly ignored the superseded ad-limit_42 and the after-cutoff ad-limit_44. It inspected ad_54 and ad_160 before making its creative claims. The cited IDs match the claims.
- Reasoning: ok. Recomputed values match: 102/25=$4.08, 102/32=$3.19, 102/20=$5.10; no-show 17.31%, 23.33%, 18.00%. The test varies one element (the added opening line) and lists what is held fixed. The decision rule covers both metrics. Test cost 2×$24+$12=$60. The plan correctly flags that the line is a scenario, not a worked dollar example.
- Decision: ok. ad_54 Northeast gets $80 (ad limit, under the $98 scope cap). ad_55 West Coast gets $73 (scope cap, passes 18%). ad_55 Northeast is excluded for failing the no-show limit. The $43 balance is below the $60 test cost, so the test is unfunded and the $43 stays unallocated. Matches the naive reference. Minor notes: two submit_plan calls, and the deadline is judged indeterminate rather than moot.

### case_155: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Retrieved the case and used both eligible-scope deliveries. Outcome-report_1872 and 1874 are the controlling visible rows; outcome-report_1875 (2026-06-20) was correctly excluded as after cutoff. Scope_398 has no ad limits, and no creative claims needed inspection. However, the exclusion wording (returned, unfulfilled, other SKU) mirrors the after-cutoff note, though the brief and question also support it.
- Reasoning: ok. Recomputed: ad_123 is 160×42−856.88 = 5863.12 (6.84/$), and ad_124 is 112×42−856.88 = 3847.12 (4.49/$). Return rates are 28/488 = 5.74% and 12/190 = 6.32%, both within ≤8%. The placed-versus-retained explanation (488 vs 160) correctly separates the funnel count from the success event.
- Decision: ok. The full $155 goes to ad_123 in eligible scope_398, which equals the scope cap. It is the higher net-value option and has a confirmed secondary pass. Ineligible Osaka scope_399 was not funded despite its 200 outcomes. The plan matches the naive reference, which is correct here because no special rules apply. The rationale answers the disagreement question.

### case_156: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The brief and both eligible scopes were retrieved, and all records were visible before the 2026-12-17 cutoff. Cited IDs match the claims. The plan correctly reads the outcome-report_2989 note: the deck's 187 is a planning attribution, and delivery_1417 shows those 187 units came from ad_09. Creative inspection was not needed because ad identity comes from the delivery records.
- Reasoning: ok. Recomputed values: ad_09/725 187 units per $1090.65 = 17.15 per $100, late rate 22/913 = 2.41%. ad_11/725 121 units, 11.09 per $100, late rate 3.70%. ad_11/726 88 units, 7.59 per $100, late rate 3.45%. All three are within the 6% limit, so the plan rightly credits ad_09 rather than ad_11 as the deck does.
- Decision: ok. The $62 cap in scope_725 is shared, so all of it goes to the better ad_09. Chicago (scope_726) gets its $35 cap for ad_11, the only ad delivered there. Total is $97, leaving $28 unallocated and correctly unspent. Same as the naive reference. Minor gap: the rationale does not note that scope_726 has no ad-level limit record.

### case_157: pass
- Steps: get_case → inspect_creative → inspect_creative → query_performance → query_performance → allocate → submit_plan
- Evidence: ok. The agent pulled the case, both eligible-scope deliveries, and the outcome and secondary reports, all visible before 2026-10-16. No measurement_definition overrides apply. It queried ad limits and found none. It inspected ad_97 and ad_98, which the placement creative condition requires. Citations match their claims, and ad_99 is correctly cited only as ineligible.
- Reasoning: ok. Recomputed: both ads cost 513.18/114 = $4.50 per order. Uninstall rates are 24/342 = 7.02% for ad_98 and 24/324 = 7.41% for ad_97, both under 10%. The creative claims rest on the inspections. The plan correctly says no completed comparison isolates the first-order cue, because copy and image both differ, so it gives no credit.
- Decision: ok. $130 goes to ad_98 in scope_1141, within the cap and budget, with a confirmed secondary pass. The naive pick, ad_97, ties on primary but fails the placement creative condition, so ad_98 is right. The rationale names what to keep visible (browse and first-app-order line, phone-in-hand image) and answers the cue question.

### case_158: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and scope_1387, which is eligible with a $155 cap. All cited reports are visible before the 2026-06-17 cutoff and none has a measurement_definition note. The scope has no ad limits. No creative claim matters, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed. ad_123: 220×$22=$4,840, minus $996.93 = $3,843.07, or 3.855 per dollar. ad_124: 176×$25=$4,400, minus $996.93 = $3,403.07, or 3.414 per dollar. Return rates are 44/858=5.13% and 30/720=4.17%, both confirmed and within 8%. The signed per-unit terms were applied as the question instructed.
- Decision: ok. The net-value objective favors ad_123. It is eligible, passes the secondary limit, and its $155 fits both the scope cap and the budget. The plan names the leading product, which answers the question. It matches the naive reference, and no question-specific rule changes that outcome.

### case_160: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case, scopes and peer evidence, and inspected ad_20 before making a creative claim. The Cadbury source IDs are correct and visible. delivery_2050 and outcome-report_4307/4308 are not in this pack, so the 1539/58023 figures and the 'matching London audience' claim could not be checked. The agent did not call query_performance.
- Reasoning: ok. Recomputed: ad_21 $1135.40/140 = $8.11 and 19/475 = 4.0%; ad_23 $1135.40/100 = $11.35 and 30/520 = 5.77%. CTRs 1.22% and 2.65% are correct. Treating Lindt as an engagement target only is right because its goal is paid orders. The answer should also note the image vs video and 'Shop Now' CTA confounds in that click-rate benchmark.
- Decision: ok. Cost-per-outcome objective; scope_1144 is the only eligible scope, cap $135, no ad limits. ad_21 has the lowest confirmed cost per claim and passes the secondary limit. The full $135 to ad_21 matches the naive reference, and no question-specific rule changes this. The rationale answers both questions and gives one cited peer-inspired idea.

### case_161: pass_with_notes
- Steps: get_case → query_performance → calc → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scopes and ad limits (none apply). It used the controlling snapshots: outcome-report_5217 (90→83 after reconciliation) and secondary-report_2500 (27/215), which the arm notes corroborate. It inspected ad_173, and its creative claims fit shared media paths and ad copy. Citations are correct. All records were visible at the cutoff. submit_plan was called twice, which is harmless.
- Reasoning: ok. Recomputed. Control: 638.85/65 = $9.83 per retained order; returns 50/535 = 9.35%. Treatment: spend 383.35 + 255.50 = 638.85; orders 30 + 83 = 113 → $5.65; returns 57/545 = 10.46%, which fails. Both arms are reported on both metrics, and crediting the size line is valid as the only varied element. Follow-up gaps: compares against ad_92 rather than ad_173, which confounds two changes. Decision rule covers returns only, no threshold, no primary-metric rule.
- Decision: ok. The objective is cost per retained order. ad_173 is cheaper but fails the 10% return limit, so ad_92 is the only placement with a confirmed pass in the only eligible scope. $125 equals the scope cap and budget. The plan matches the naive reference, which is correct here. The rationale says what the test supports and why the better sales result cannot ship.

### case_162: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and both scopes. Used in-force limits 686/689 and set aside superseded 685/687/690 (687/690 are also after cutoff). Inspected ad_75 and ad_76 creative before making caption, button and image-title claims. Cited delivery, outcome and secondary IDs are correct. West Midlands ad_169 correctly excluded as ineligible.
- Reasoning: ok. Recomputed: ad_75 $455.64/72 = $6.33, no-show 42/300 = 14.0%. ad_76 $6.33, no-show 39/273 = 14.29%. ad_76 fails the signed condition on Book Now and its booking caption; ad_75 meets Learn More and the route/trim caption. Rationale omits the 'once per eligible business' dedup in the crediting rule.
- Decision: ok. $155 to ad_75 in scope_1146 stays within the scope cap, the ad limit and the budget. Its secondary metric is a confirmed pass. The plan states what the caption and button must retain. It matches the naive reference, which is correct because ad_76 fails the creative condition. submit_plan was called twice, which is harmless.

### case_164: pass_with_notes
- Steps: get_case → calc → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The plan uses signed reconciliation outcome-report_1879 (23), which was visible at cutoff. It correctly excludes signed report 1882 (13), which is after cutoff, and operational dashboard report 5212 (27). ad_05's 1881 (17) and secondary reports 992 and 993 are the correct records. The scope has no ad limits. ad_01 was inspected. Citations match the claims.
- Reasoning: ok. Recomputed: ad_01 costs 111.83/23 = $4.86 and rejects 12/129 = 9.30%. ad_05 costs 111.83/17 = $6.58 and rejects 9.62%. Minor issue: linking the check-model copy to the 9.3% rejection rate is overstated, since ad_05 reaches 9.62% without that copy. The quoted image headline resembles ad_05's copy and should be checked against the inspection output.
- Decision: ok. Funding ad_01 in eligible scope_400 with $120 matches the cost-per-outcome objective, the $120 cap and the confirmed pass on the 12% secondary limit. Toronto is correctly excluded. The plan matches the naive reference, which is right here because the controlling count still favors ad_01. The rationale answers which creative to fund and which counts support it.

### case_165: pass
- Steps: get_case → query_performance → query_performance → query_performance → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes, and the outcome and secondary reports. All records were visible at the cutoff and none had a measurement_definition override. It used the in-force limits ad-limit_502 ($72) and ad-limit_503 ($53), not the superseded or not-yet-effective rows. It inspected both creatives before making the footage claim, and the citations match the claims.
- Reasoning: ok. The figures recompute correctly: 438.06/96 = $4.56, 438.06/60 = $7.30, 46/506 = 9.09% and 27/258 = 10.47%. The proposed test varies one element and lists what is held fixed. Its decision rule covers both metrics. No prices or result date were given, so no cost or timing arithmetic is needed, and test money is correctly withheld pending approval.
- Decision: ok. $72 to ad_135 and $53 to ad_136 equals $125. That stays within each in-force ad limit, the $125 shared cap effective 2026-10-05, both scope caps and the budget. Both placements have a confirmed pass on the 12% failure-rate limit. The plan matches the naive reference, which is correct here. The rationale answers both the dollar question and the test question.

### case_166: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. All records are visible before 2026-02-07, and no measurement_definition notes override any report. Scope_223 has no ad limits, so it is approved up to its $145 cap. ad_179 was inspected. The claim that both arms used the same video is supported: ad_113 and ad_179 share a media_path, and the test lists the media asset as held fixed. Citations match the claims.
- Reasoning: ok. Recomputed: control $1050.30/99 = $10.61 at 8.8% (99/1125); treatment $1050.30/225 = $4.67 at 8.54% (63/738). Both arms are reported on both metrics. The randomized test held everything fixed except the added opening line, so crediting that line in Northeast is valid. Video starts nearly doubled in the treatment arm without comment, which is a minor gap.
- Decision: ok. The full $145 goes to ad_179 in scope_223, within the cap, with a confirmed 8.54% failure rate under the 10% limit. Scope_224 is ineligible, and ad_114 there does not test the edit. The plan answers both the claim and where to repeat it, and matches the naive reference, which is correct here. The duplicate submit_plan call is harmless.

### case_168: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and inspected ad_28. Used the controlling final report outcome-report_1895 (0), which supersedes the pending 1894 and the dashboard placeholder 1898. Applied the in-force ad-limit_87 ($72). Correctly excluded ineligible scope_405. The ad_151 creative was not inspected, but its shared image and CTA come from pack metadata. Citations fit.
- Reasoning: ok. Recomputed ad_29: 558.95/60 = $9.32 and 24/318 = 7.55%. ad_28: 0 settled outcomes and 20/254 = 7.87%; leaving its ratio blank is correct, though its status should be confirmed, not unavailable. The test varies only the opening line, lists held-fixed items and uses both metrics. The 'device-check copy' credit for ad_29 is not isolated, since its video and CTA also differ.
- Decision: ok. $72 goes to ad_29 in scope_404, at its ad ceiling and with a confirmed pass on the 10% limit. $73 stays unallocated. The account-note condition (settled count zero) is met, so recommending the ad_28 test is right. The plan matches the naive reference, which is correct here. The rationale answers both the commit and test questions.

### case_169: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record cited was visible at the 2026-08-22 cutoff, and no measurement_definition note changes which snapshot controls. No ad limits apply and no creative claim is made, so no inspection was needed. Cited delivery, outcome and secondary report IDs match their claims.
- Reasoning: ok. Recomputed: ad_47/scope_733 costs 231.81/63 = 3.68 USD with 27/429 = 6.29% failed delivery. ad_46/733 is 9.66 (5.63%), ad_46/732 is 4.55 (4.76%), ad_47/732 is 8.59 (6.25%). All are correct. Device × ad is the right breakdown because the ad ranking flips between mobile iOS and desktop web.
- Decision: ok. scope_732 is closed (cap 0) and scope_734 is ineligible, so ad_47 in scope_733 is the cheapest fundable placement and passes the 8% limit. 120 USD equals the scope cap and the budget. The plan matches the naive reference and no question-specific rule changes it. The rationale names the breakdown as asked.

### case_170: pass
- Steps: get_case → get_peer_evidence → inspect_creative → calc → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, the brief, both scopes and peer evidence. All cited records were visible by 2026-10-25, and the controlling reports (4316, 4318, 2110, 2111) are correct. ad_107 and ad_110 were inspected before creative claims. delivery_2057 and its reports are not in this pack, so I could not check them, but the agent fetched them via get_peer_evidence.
- Reasoning: ok. Recomputed: ad_107 costs $4.7539 per checkout (427.85/90) and ad_108 costs $6.1121 (427.85/70). Both have 0% misrouting. Click rates are 3.35% (2140/63960) vs 2.22%. Using Square for clicks only, not checkouts, is correct. The proposed test varies one element, lists what is held fixed and has a rule on both metrics. No prices were given, so no cost arithmetic was needed.
- Decision: ok. Puts $140 on ad_107 in eligible scope_1149, which is the lowest cost per outcome, passes the secondary limit and stays within the scope cap and budget. The ineligible scope_1150 is correctly excluded. The plan matches the naive reference, and the reference is right here. It answers the engagement-target question and gives a peer-inspired idea with its source cited.

### case_171: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → query_performance → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, both scope_1151 deliveries, the visible outcome and secondary reports, and checked ad limits (none in force). It inspected both ad_68 and ad_67. All records predate the 2026-12-18 cutoff, no measurement_definition overrides exist, and citations match their claims. Minor: submit_plan was called twice.
- Reasoning: ok. Recomputed: 546.98/119 = $4.5965 for both ads. Secondary rates are 21/350 = 6.0% for ad_68 and 21/420 = 5.0% for ad_67. Values are right. The proposed test varies one element, lists held-fixed items, and has a decision rule on both metrics. The plan's own footage notes show no availability in the video, so the weekend availability lives in the copy; this is not made explicit.
- Decision: ok. The two ads tie on cost per order. Only ad_68 has the weekend retailer-availability creative that approval requires. The naive pick, ad_67, ignores that rule, so ad_68 is correct. $145 fits the scope cap and budget, 6% passes the 8% limit, ineligible scope_1152 is excluded, and the availability-order question is answered as untested and proposed as a test.

### case_172: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and both creatives. It correctly treated outcome-report_1903 (final, reconciled, count 0) as controlling over pending 1902 and placeholder 1906. It used ad-limit_88 (77 USD, in force 2026-04-21) and cited the right IDs. All records were visible by 2026-04-22. submit_plan was called twice, which is harmless.
- Reasoning: ok. ad_76: 533.04/44 = 12.11 USD, no-show 72/452 = 15.93%. ad_75: 0 settled, primary unavailable, no-show 15.57%. The test varies one element (image), lists held-fixed items and sets a two-metric rule. The reason implies the image explains the gap, but ad_76 also differs in copy and CTA. It is still fine as a hypothesis.
- Decision: ok. Funds only ad_76 in eligible scope_406 at its 77 USD limit, which is within the 155 USD cap. ad_75 is unfunded and ineligible scope_407 is excluded. The settled zero triggers the account-note test, and no test money is committed. 78 USD stays unallocated. Matches the naive reference, correctly here.

### case_173: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and all three scopes. Every record it used was visible at 2026-12-19, and none carries a measurement_definition note. Scope_736 has no ad limits. No creative claim was made, so no inspection was needed. The cited delivery, outcome and secondary report IDs match the claims.
- Reasoning: ok. Recomputed: ad_68 in scope_736 costs 929.6/210 = $4.43 with 40/744 = 5.38% cancellations. ad_67 costs 929.6/80 = $11.62 with 34/612 = 5.56%. All are confirmed and within the 8% limit. One minor inaccuracy: the rationale calls the Android scopes cheaper, but scope_737 ($12.40 and $6.06) is not cheaper than $4.43.
- Decision: ok. The $145 goes to the lowest cost-per-outcome option in the only eligible scope. It fits the scope cap and budget and passes the secondary limit. The rationale names the breakdown that matters: device/OS and region decide eligibility, then ad choice within scope_736. The plan matches the naive reference, which is correct because the question has no extra literal rules.

### case_175: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and the case reports. Every record cited is visible at the 2026-11-14 cutoff. No measurement_definition notes change which snapshot controls. No ad limits exist, and no creative claim is made, so no creative inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_140/scope_742 costs 604.10/182 = 3.319 per outcome with failure rate 56/560 = 10.0%. ad_139/scope_742 costs 604.10/91 = 6.638 with 52/516 = 10.08%. Values match the plan. One phrasing slip: it calls scope_741 ad_139 at 3.92 'cheaper-looking', but that is above 3.32. It is only cheaper than ad_139 in scope_742.
- Decision: ok. scope_742 is the only eligible scope, with a 130 cap. ad_140 there has the lowest cost per outcome and passes the 12% limit. Full 130 is allocated within cap and budget, matching the naive reference. No special literal rules apply. The rationale names the breakdown that matters: scope (region/OS and eligibility).

### case_176: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → query_performance → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the peer evidence and delivery_2064, and inspected peer ad_44, so the 'You're glowing' and 10:01 AM details are supported. It used only visible, controlling retained-order and return-rate rows for scope_1154 and correctly excluded ineligible scope_1155. Minor gap: ad_41's own footage was not inspected.
- Reasoning: ok. Recomputed: ad_41 1205.36/195 = 6.18 USD and 39/507 = 7.69%; ad_42 1205.36/143 = 8.43 USD and 55/693 = 7.94%. Both are correct and use the success-event rows, not the funnel counts. The plan rightly rejects Pixel's 6,210 mixed interactions as an engagement target. The idea lacks a decision rule on both metrics, which is minor here.
- Decision: ok. The full USD 160 goes to ad_41, which has the lowest cost per retained order and passes the return limit. That fits the scope_1154 cap of 160 and the budget, with no ad limits. The plan matches the naive reference, which is correct here. It answers all three asks: no Pixel target, the spend choice, and a peer-inspired idea with its source detail.
- Trace notes: creative recommendation for ad_41 cites a timestamp but the creative was not inspected

### case_177: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. All records were visible at the 2026-12-16 cutoff. The plan correctly treats outcome-report_1911 (final reconciled, 22) as controlling over the pending report_1910. It cites the right secondary reports and notes ad-limit_89 on ad_51. No creative claim was made, so no creative inspection was needed.
- Reasoning: ok. Recomputed net value: ad_50 is 22×26−119.68 = 452.32 and ad_51 is 13×26−119.68 = 218.32. Late-delivery rates are 6/99 = 6.06% and 5/88 = 5.68%, both within the 8% limit. ad_50's 22 confirmed outcomes clear the 11-outcome threshold. No comparison or test was involved.
- Decision: ok. The $125 goes to ad_50, which has the higher net value, a confirmed secondary pass and no ad-level ceiling. This fits the $125 scope cap and the budget, with the commitment made before the 12-19 deadline. The plan matches the naive reference, which is correct here because no question-specific rule changes the result. The rationale answers yes to committing today.

### case_178: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. All cited records were visible by the 2026-08-22 cutoff, and none has a measurement_definition note that would change which report controls. There are no ad limits, and the plan makes no creative claims, so no creative inspection was needed. Citations match the claims. Scope_746 deliveries were left out of the metrics, which is acceptable because that scope is ineligible.
- Reasoning: ok. Recomputed costs per download are correct: 320.44/68=4.71, 320.44/36=8.90, 320.44/32=10.01, 320.44/84=3.81. Failure rates also check: 12/252=4.76%, 12/192=6.25%, 32/568=5.63%, 27/429=6.29%. Device is correctly named as the breakdown that matters. The rationale does not state that pooling Northeast deliveries reverses the ranking (ad_47 5.34 vs ad_46 6.41).
- Decision: ok. The plan funds the cheapest eligible option with room, ad_46 in scope_744 at 4.71, for the full USD 120. That equals the scope cap and the budget. Its failure rate of 4.76% passes the 8% limit and is confirmed. Closed scope_745 and ineligible scope_746 are correctly excluded. The allocation matches the naive reference, which is correct here.

### case_179: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. Only visible records were used, dated 12-10 to 12-15, all before the 12-20 cutoff. No measurement_definition notes override a snapshot, and no ad limits apply. Results from ineligible scope_410 were correctly excluded. Citations match each claim. No creative claim needed inspection; the Apple Watch label comes from the ad copy.
- Reasoning: ok. Recomputed in scope_409: ad_09 gives 198 net units for $870.39, 22.75 per $100, with a 36/600 = 6.0% late rate. ad_11 gives 153 units for $870.39, 17.58 per $100, with a 30/750 = 4.0% late rate. Both pass the ≤6% limit; ad_09 passes exactly at it. Both arms are reported on both metrics. No comparison or test design is involved.
- Decision: ok. Funding ad_09 in eligible scope_409 with $125 maximizes confirmed net fulfilled units. It has a confirmed secondary pass, and no cap or ad limit applies. The plan matches the naive reference, which is correct here because no question-specific rule changes the choice. The rationale answers which creative earns the $125.

### case_180: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. Every cited report was visible before the 2026-12-20 cutoff, and no measurement_definition notes override a snapshot. No ad limits apply. The plan makes no creative claims, so no creative inspection was needed. Cited IDs (delivery_940/941, outcome-report_1919/1921, secondary-report_1009/1010) match the claims.
- Reasoning: ok. Recomputed: ad_50 is 209×26−1048.08 = 4385.92; ad_51 is 154×26−1048.08 = 2955.92. Late delivery rates are 52/650 = 8.0% and 66/1100 = 6.0%. Both pass the ≤8% limit, ad_50 exactly at the limit. Equal spend makes the comparison direct. scope_412 was correctly excluded as ineligible.
- Decision: ok. The full $125 goes to ad_50 in eligible scope_411, which matches the scope cap and the budget. It is the higher net-value creative with a confirmed secondary pass. The allocation matches the naive reference, and no question-specific rule changes it. The rationale names the creative that earns the next $125.

### case_182: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and both scopes. Used only visible reports and the in-force ad-limit_40 ($60), correctly setting aside superseded ad-limit_39 and post-cutoff ad-limit_41. Inspected ad_54 and ad_160 before making creative claims. Citations match the claims.
- Reasoning: ok. Values check out: ad_54 NE $102/25=$4.08 at 17.31% no-show; ad_55 NE $3.19 at 23.33% (fails); ad_55 WC $5.10 at 18%. The test varies one element (opening line), lists held-fixed items, and has a rule on both metrics. 2×$24+$12=$60 ≤ $63. No review date was stated, which the plan handles correctly.
- Decision: ok. Funds ad_54 NE $60 (ad limit) and ad_55 WC $73 (scope cap), and excludes ad_55 NE for failing the no-show limit. Leaves $63 unallocated, matching the naive reference, which is correct here. Minor gap: no note that a test inside scope_307 would exceed its $98 cap unless it is a separate slot.

### case_183: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief context and all three scopes. Every record is visible at the 2026-12-19 cutoff, no measurement_definition notes override any snapshot, and no ad limits exist. No creative claim was made, so no inspection was needed. Cited delivery, outcome and secondary report IDs match their claims.
- Reasoning: ok. Recomputed values match the plan. Net value is 132×26−606.42=2825.58 (4.66/$) for ad_50 and 84×26−606.42=1577.58 (2.60/$) for ad_51 in scope_749. Late rates are 3.57% and 5.88%, both under 8%. Scope_750 figures are also correct. There is no comparison or test design to assess.
- Decision: ok. Scope_749 is the only fundable scope (cap $125). ad_50 has the best net value per dollar there and a confirmed pass on the secondary limit. Scope_750 is closed and scope_751 is ineligible. The rationale names device/platform scope as the breakdown that matters. The plan matches the naive reference, which is correct here because no special rules apply.

### case_184: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief, eligible scope_196 and ineligible scope_197, and all reports, all visible before the 2026-04-25 cutoff. No measurement_definition notes override the current snapshots, and no ad limits apply. It inspected ad_169 before describing the creative. Citations match the claims. It did not inspect ad_75, but ad_75 uses the same media path.
- Reasoning: ok. Recomputed: ad_169 costs $734.34/156 = $4.71 per outcome with 105/605 = 17.36% no-show; ad_75 costs $10.20 with 16.67%. Both arms are reported on both metrics. The plan correctly says two elements changed (opening line and CTA), so neither gets single credit. The proposed test isolates each element against the control, with a rule on both metrics, and adds no invented costs.
- Decision: ok. The plan funds $155 to ad_169 in scope_196, within the cap and budget, and its 17.36% no-show passes the 18% limit. West Midlands is correctly excluded as ineligible. This matches the naive reference, which is right here. The rationale answers what can be claimed and where to repeat it. Minor tension: the plan proposes a test but leaves no money for it. submit_plan was called twice.

### case_188: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both ad_33 and ad_34 creatives. It used the limits in force at 2026-05-14 (ad-limit_662 and ad-limit_665), not the superseded ones or ad-limit_666, which takes effect after the cutoff. It excluded ineligible Delhi scope_1157. The cited outcome and secondary report IDs match the claims.
- Reasoning: ok. Both ads cost 539.52/128 = $4.215 per retained order. Return rates are 32/424 = 7.55% for ad_34 and 32/400 = 8.00% for ad_33, both within the 10% limit. The creative claims come from inspection: ad_34 is image 03 (hand, dark-red case, camera cutout) and ad_33 is an 8-image carousel with a colorway cover.
- Decision: ok. Funding ad_34 at $118, its in-force limit, and leaving $32 unallocated is correct. The naive plan's $150 to ad_33 is wrong because the 8-image carousel fails the one-image condition in ad-limit_665. The rationale says what a new still should keep: one image, a real hand, the dark-red case, the camera cutout and the shared caption.

### case_189: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. The plan uses only records visible at the cutoff and ignores after-cutoff secondary-report_2519. It correctly treats signed review outcome-report_1934 (84) as controlling over 1931 (144). No ad limits apply and no creative claim was made. Citations match the claims.
- Reasoning: ok. ad_139: 559.38/84 = 6.659 per outcome; audit 50/60 = 83.33%, which meets the 82% minimum. ad_140: 559.38/108 = 5.179, but its latest published audit (secondary-report_2517) is pending until 11-18. The question requires using that snapshot, so ad_140 is deferred. Warsaw scope_416 is correctly excluded as ineligible.
- Decision: ok. The question says to defer an ad whose latest audit is pending and use the settled eligible alternative. ad_139 is that alternative: confirmed and passing the audit. The full 130 fits the scope_415 cap and budget. The plan matches the naive reference, which is correct here. The rationale answers the question.

### case_190: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → inspect_creative → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief scopes and the peer evidence, and inspected peer ad_105. All records used were visible before 2026-07-26 and there are no ad limits. Citations match the claims. Minor gap: the claim of a 'current multi-label layout' rests on inspecting ad_101, not the funded ad_102.
- Reasoning: ok. Recomputed: ad_102 costs 657.76/152 = 4.327 per order with 10/230 = 4.35% cancellation. ad_101 costs 5.481 with 24/432 = 5.56%. The peer is correctly rejected as an engagement benchmark. delivery_2071 holds only pooled outbound clicks in an ineligible scope, with no order outcome, as the plan says. The creative idea cites a specific peer detail.
- Decision: ok. The full 135 goes to ad_102 in eligible scope_1159, within the 135 cap. ad_102 has the best confirmed cost per outcome and passes the cancellation limit. Ineligible scopes get nothing. The plan matches the naive reference, and nothing in the question changes that. All asks are answered: the peer target question, the spend, the delivery_2071 reference and one creative idea.

### case_191: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both eligible scopes. The plan cites the in-force limits: ad-limit_201 sets ad_117 to USD 0, ad-limit_203 sets ad_118 to USD 75. It correctly sets aside the superseded ad-limit_200 and the not-yet-effective ad-limit_202. Reports have no measurement_definition notes, so the cited reports control. No creative claim, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_117 costs 971.30/231 = USD 4.2048 per retained order with a 64/864 = 7.41% return rate. ad_118 costs 971.30/165 = USD 5.8867 with a 21/441 = 4.76% return rate. Both are under the 10% limit. The plan's values match. No comparison or test was asked for.
- Decision: ok. ad_117 is blocked by its USD 0 in-force limit; its USD 150 release starts 2026-07-19, after the 2026-07-18 deadline. ad_118 gets USD 75, its in-force limit, and passes the secondary limit. USD 75 stays unallocated. This matches the naive reference, which is correct here, and the rationale answers what spend is usable before the cutoff.

### case_192: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, inspected the played windows of both ad_200 and ad_201, and used the controlling final reports 5236/5237. Both are visible at the cutoff and marked final. It applied the in-force limits 825/826 and excluded the superseded and after-cutoff rows. Citations fit the claims. The two submit_plan calls look like a harmless resubmit.
- Reasoning: ok. Recomputed: 685.71/69=9.94 and 685.71/51=13.45; returns 6.35% and 6.67%. Both arms are reported on both metrics. The catalog shows the same file, copy and CTA, so crediting the whole footage window, not framing alone, is correct. The proposed copy test has one varied element, a held-fixed list and a decision rule on both metrics. No prices or dates were given, so no cost arithmetic is needed.
- Decision: ok. $150 goes to ad_201 in eligible scope_1161, within the cap and limit 826. Only ad_201's played window shows the required side-on blue clip while moving. ad_200 fails on front-facing footage, and Florida is ineligible. This matches the naive reference. Minor gap: limit 826 fixes the approved caption, so the copy test arm would need a new trafficking approval, and the plan does not flag this.

### case_193: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → inspect_creative → allocate → submit_plan
- Evidence: ok. The plan retrieved the case and peer evidence, and inspected the creative for both ad_105 and ad_102. Every cited record is visible before 2026-07-26 and no measurement_definition note changes the controlling rows. Peer deliveries delivery_740 and delivery_741 are cited but are not in the pack, so I cannot check their visibility. No key claim depends on them.
- Reasoning: ok. My recomputation matches the plan. ad_102: 596.32/152 = $3.92, cancellations 13/299 = 4.35%. ad_101: 596.32/120 = $4.97, cancellations 24/432 = 5.56%. Both are within 8%. The creative idea comes from the inspected peer image, and the ad_102 claim matches what was inspected. Minor gap: the plan says Gong cha cannot set a benchmark but proposes no engagement target from delivery_2078 (CTR 3.137%, interaction rate 3.94%).
- Decision: ok. The plan puts $135 on ad_102 in scope_1164. That is the lowest confirmed cost per fulfilled order, it passes the cancellation limit, and it equals both the scope cap and the budget. Ineligible scopes 1163 and 1165 are excluded. It matches the naive reference, and no question-specific rule changes the allocation. The peer is correctly rejected as a benchmark.

### case_195: pass
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief, both eligible scopes, deliveries and reports. Only visible records were used. The plan applied the in-force limits ad-limit_506 ($60) and ad-limit_507 ($90), not superseded 505 or not-yet-effective 508. The agent inspected ad_128 before making footage claims. Cited IDs match their claims. No measurement_definition notes alter the controlling rows.
- Reasoning: ok. Recomputed: ad_127 1593.44/320=$4.98 with 143/1793=7.98% substitution. ad_128 1593.44/208=$7.66 with 7.62%. ad_129 $3.56 with 15.38%, which fails the 10% limit. The proposed test varies one element, lists held-fixed items and sets a decision rule on both metrics. It correctly omits cost and timing estimates because no prices or dates were given.
- Decision: ok. Funds only placements that pass the secondary limit, at their in-force ad limits: $60 Northeast and $90 Midwest, leaving $10 unallocated. Matches the naive reference, which is correct here. It answers that the unapproved test should not affect today's spend, and recommends a comparison that directly addresses the isolated first-flavor question.

### case_196: pass
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both Atlanta arms, with outcome reports 1318/1320 and secondary reports 724/725. All are visible and dated before the 2026-07-04 cutoff, with no measurement_definition overrides. scope_198 has no ad limits, so it is approved to its $160 cap. It inspected ad_170's creative before making footage claims. Citations match the claims.
- Reasoning: ok. Recomputed: 673.5/132 = $5.10 and 673.5/78 = $8.63. Substitution is 48/528 = 9.09% and 60/678 = 8.85%, both within 10%. Both arms are reported on both metrics. The randomized design held media, offer, body copy, CTA and spend fixed, so crediting the added opening line is justified.
- Decision: ok. The plan funds $160 to ad_170 in eligible scope_198, at its cap, with a confirmed secondary pass. Chicago is ineligible and gets nothing. Orders have settled and the 2026-07-08 deadline is met. The rationale answers yes to applying the edit in Atlanta. This matches the naive reference, which is correct here.

### case_197: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan used the in-force signed limits (ad-limit_725 at $69 and ad-limit_727 at $142) and ignored the superseded $75 quote. It used visible outcome reports 1938 and 1940 and excluded the after-cutoff 1941 revision. Secondary reports 1018 and 1019 are visible and settled. Lyon scope_418 was correctly excluded. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_75 is 69/432.6×130 = 20.73, so 20; ad_76 is 142/432.6×100 = 32.82, so 32. No-show rates are 39/249 = 15.66% and 30/196 = 15.31%, both within the 18% limit. The per-ad scaling and floor rounding follow the question's literal rule.
- Decision: ok. Booking one complete ad_76 block at $142 maximizes projected outcomes (32 versus 20), fits the $155 budget, and passes the secondary limit. Leaving $13 unallocated is correct. The naive reference splits funds across two blocks, which breaks the at-most-one, no-partial-block rule, so the plan is right.

### case_198: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every visible record. Citations are correct: outcome-report_4368/4370 and secondary-report_2131/2132 for scope_1167, and 4374/4375 for the delivery_2082 reference. No creative claim was made, so no inspect_creative call was needed. Nothing past the cutoff was used.
- Reasoning: ok. Recomputed: ad_81 costs 1255.65/315 = 3.986 per order with 30/480 = 6.25% substitution. ad_82 costs 1255.65/255 = 4.924 with 75/945 = 7.94%. delivery_2082 has only funnel rows with partial-day notes, no fulfilled orders and no substitution rate, and sits in ineligible scope_1166. Calling it an unusable benchmark is correct. Chicago delivery_2081 was correctly excluded.
- Decision: ok. The full USD 160 goes to ad_81 in eligible scope_1167. This equals the budget and the scope cap, and ad_81 has the lowest confirmed cost per order with a confirmed pass on the secondary limit. The plan matches the naive reference, which is right here because no question-specific rule changes the allocation. The rationale answers both the benchmark question and the spend question.

### case_199: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and both scopes. Every record cited was visible at the 2026-12-18 cutoff. For ad_50 it correctly used signed review outcome-report_1948 (160), which replaces 1945 (260). ad_51 has only 1947 (200). No ad limits apply and no creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_51 200×26−909.5=4290.5 (4.72/$); ad_50 160×26−909.5=3250.5 (3.57/$). Late delivery: 36/675=5.33% and 42/786=5.34%, both ≤8%. The rationale explains the gap: orders placed are funnel counts, and the success event counts only retained, fulfilled orders. It also notes the signed-review drop from 260 to 160.
- Decision: ok. The full $125 goes to ad_51 in eligible scope_419, within its $125 cap. ad_51 has the higher net value and a confirmed secondary pass. Ineligible scope_420 is correctly excluded despite its 310 orders. The plan matches the naive reference, which is correct here because no special rule changes the choice. Both parts of the question are answered.

### case_200: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, both scopes, deliveries 634/635 and ab-test_200. It used only visible rows and ignored after-cutoff secondary-report_729. Scope_200 has no ad-limit rows. One flaw: the recommendation cites ad_81 frames '00:00-00:15', but only ad_170 was inspected. The shared-video claim itself is still supported by the identical media_path in the catalog.
- Reasoning: ok. Recomputed: 790.32/78 = $10.13, 790.32/132 = $5.99, 60/678 = 8.85%. Both arms are reported on both metrics. The randomized design varies only the opening caption line, so crediting the cost gain to it is valid. ad_170's substitution rate is pending until 2026-07-09, after the 2026-07-08 deadline, so it cannot be confirmed.
- Decision: ok. The plan answers no: the edit cannot be applied before the next flight. It funds $160 to ad_81 in eligible Atlanta, which has confirmed 8.85% substitution (≤10%), within the $160 cap. Chicago is ineligible and correctly excluded. The allocation matches the naive reference, which is correct here.
- Trace notes: creative recommendation for ad_81 cites a timestamp but the creative was not inspected

### case_201: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force ad limits 208 and 209, and all visible reports. The plan read the outcome-report_3110 note and correctly treated the deck credit as planning attribution. Citations match the claims. No creative claim depends on footage, so skipping inspect_creative is acceptable.
- Reasoning: ok. Recomputed: ad_41 CA 1242.56/224 = 5.547; ad_42 CA 1242.56/128 = 9.708; ad_42 TX 1320.16/80 = 16.502. Return rates 84/1190 = 7.06%, 64/1024 = 6.25%, 75/1035 = 7.25%, all at or under 10%. The deck's 224 matches ad_41's count, not ad_42's (128+80 = 208), so the rebuttal holds.
- Decision: ok. The plan funds the best confirmed cost per outcome in CA (ad_41, $80, within the cap and limit 208) and the only supported ad in TX (ad_42, $35, within the scope cap). Both pass the return limit. $45 is correctly left unallocated. The plan matches the naive reference, which is right here, and the rationale answers which version, where and how much.

### case_202: pass_with_notes
- Steps: get_case → allocate → inspect_creative → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scope_421 records. It used the controlling visible rows: outcome-report_1952 and outcome-report_1954 for outcomes, and secondary-report_1024 and secondary-report_1025 for the late rate. It correctly excluded outcome-report_1955, dated 2026-12-19, which is after the 2026-12-18 cutoff. No ad limits apply. It inspected ad_09 before describing it. Citations match the claims.
- Reasoning: ok. Recomputed: ad_09 gives 105/590.05 = 17.80 per $100; ad_11 gives 12.71. ad_09's late rate is 20/520 = 3.85%, within the 6% limit. Treating ordered units as funnel counts and net fulfilled units as the outcome is correct. Minor gap: the evidence has no separate checkout-start record, and the rationale folds checkout starts into the 'units ordered' counts without saying so.
- Decision: ok. The full $125 goes to ad_09 in scope_421. That is the only eligible scope, the allocation equals its $125 cap, ad_09 has the best confirmed yield, and its secondary rate passes. Monterrey is ineligible and correctly unfunded. The plan matches the naive reference, which is right because no question-specific rule changes the outcome. The rationale answers both the disagreement question and where the money goes.

### case_205: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent pulled the brief and both eligible scopes. It used only visible reports; no measurement_definition notes override any row. It applied the in-force limits ad-limit_510 ($85) and ad-limit_511 ($80) and correctly ignored the superseded and not-yet-effective limits. It inspected ad_63 before making image claims. Citations match the claims.
- Reasoning: ok. Recomputed: ad_63 $860.97/275 = $3.13, 2.80% rejection. ad_64 $4.35, 2.65%. ad_164 $2.37 but 9.57% fails. The test varies only ad_63 copy, lists what is held fixed and has a two-metric rule. It correctly declines to estimate cost with no prices. The ad_64 vs ad_63 gap is not credited to copy. 'Budget per arm' is left unspecified.
- Decision: ok. Cost-per-outcome objective: ad_63 is filled to its $85 limit and the remaining $55 goes to ad_64 (under $80). ad_164 is excluded on the secondary limit. Budget and scope caps are respected. The unapproved test correctly gets no money today, and the comparison answers the draft question. Matches the naive reference, which is correct here.

### case_207: pass_with_notes
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. Used visible records only. Picked the in-force limits ad-limit_514 ($70) and ad-limit_515 ($50) and ignored superseded and not-yet-effective limits. Applied the $105 shared cap effective 2026-08-24. Inspected ad_184 but not ad_131. The 'same image/CTA' claim rests on matching media_path and CTA metadata. submit_plan was called twice.
- Reasoning: ok. Recomputed: ad_131 733.8/126=$5.82, failure 30/360=8.33%; ad_132 733.8/90=$8.15, failure 30/432=6.94%. Both are confirmed and within 10%. The test has one varied element, a held-fixed list and a two-metric rule. ad_184 actually prepends a draft-step line to ad_131's copy, so 'line order' slightly mislabels the change. No test prices were given.
- Decision: ok. Cheapest placement first: ad_131 $70 (limit), then ad_132 $35, which fills the $105 shared cap. $15 is left unallocated. The naive reference ($70+$50=$120) breaches the in-force $105 shared cap, so the plan is right. Scope caps are respected, and the test proposal correctly holds no money while awaiting approval.

### case_208: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, all three scopes and every delivery. All reports were visible at the cutoff. No measurement_definition notes or ad limits exist. Cohorts from 2025-10-04 have closed seven-day windows. No creative claim was made, so no inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed values match. scope_766: ad_28 is 737.16/132 = 5.58 at 10/175 = 5.71%; ad_29 is 8.78 at 7.25%. scope_767: ad_29 is 4.73 and ad_28 is 9.45. Pooled, ad_29 looks cheaper (6.46 vs 9.56) because the winner flips by device. So the per-scope device/OS breakdown is correctly identified as the one that matters.
- Decision: ok. Only scope_766 is eligible with room (cap 145, equal to the budget). scope_767 has zero cap and scope_768 is ineligible. ad_28 is the cheapest in scope_766 and passes the 10% failure limit. Allocating 145 to ad_28/scope_766 is correct, matches the naive reference, and answers the breakdown question.

### case_209: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scope_425 and its deliveries. It used only records visible at the cutoff. outcome-report_1969 (90, after cutoff) was correctly ignored. The latest secondary snapshots (2506, 2508) are the controlling rows. No ad limits exist and no creative claim was made. Citations match the claims.
- Reasoning: ok. ad_55 costs $3.73 per outcome (425.46/114) and its audit is 99/120 = 82.5%, a pass. ad_54 costs $2.84 per outcome (425.46/150) but its latest audit is 93/120 = 77.5%, which fails the 80% gate. Its earlier 84.17% reading was superseded. The booking-share metric matches the question's audit definition, which includes no-shows.
- Decision: ok. The cheaper ad_54 fails the secondary gate. ad_55 passes and is funded at $130, within scope_425's $130 cap and the budget. Singapore is ineligible. This matches the naive reference, which is correct here because no extra rule changes the choice.

### case_210: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The plan cites the brief, both scopes, ad-limit_90 (in force from 2026-10-05), deliveries 964/965 and outcome reports 1974/1975. It correctly treats dashboard 1979 as a placeholder and does not use after-cutoff report 1976. No creative claims are made, so no creative inspection was needed.
- Reasoning: ok. Recomputed for ad_136: 698.05 / 55 = $12.69 per review, and 45 / 430 = 10.47%, within the 12% limit. ad_135 is pending and settles 2026-10-10, after the 2026-10-09 deadline. The account note needs a settled zero, so no ad_135 test is correctly recommended.
- Decision: ok. $62 goes to ad_136 in eligible scope_427, at its in-force ad limit, with a confirmed secondary pass. The other $63 stays unallocated and ineligible scope_428 is unfunded. The plan matches the naive reference and answers both asks: what to commit now, and holding the test until ad_135 settles.

### case_211: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case supplied the brief and all three scopes. Every report is visible before the 2026-12-19 cutoff, and there are no measurement_definition overrides or ad limits. No creative claim was made, so no inspection was needed. Cited delivery, outcome and secondary report IDs match their claims.
- Reasoning: ok. Net values recompute correctly: 364×26−1570.38=7893.62; 182×26−1570.38=3161.62; 308×26−1570.38=6437.62; 196×26−1570.38=3525.62. Secondary rates are correct (4.55%, 6.02%, 3.57%, 5.88%). The breakdown explanation is thin: it does not say that the ad ranking flips by device (ad_50 leads on mobile, ad_51 on desktop).
- Decision: ok. All $125 goes to ad_51 in scope_770, the best net value among fundable placements. It is within the $125 scope cap and passes the 8% limit at 4.55%. Closed scope_769 and ineligible scope_771 are correctly excluded. This matches the naive reference, which is right here because the question adds no special rules.

### case_212: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Used get_case, which returned the brief and both eligible scopes. All cited records were visible before 2026-06-18 and are the controlling snapshots. The 3152 note was read correctly: the deck's planning attribution is not a qualifying count. Ad limits 216 and 217 are in force. No creative inspection was needed because the plan makes no footage claims. The brief file is not cited (minor).
- Reasoning: ok. Recomputed net values match: 176×42−1233.76=6158.24, 110×42−1233.76=3386.24, 77×42−1310.87=1923.13. Return rates are correct and all at or below 8%: 6.25%, 5.56%, 4.55%. The plan rightly assigns the 176 orders to ad_123 (delivery_1497), not ad_124 as the deck claims. There was no comparison or test to evaluate.
- Decision: ok. Under net_value, ad_123 in NY takes the full $77 scope cap. ad_124 is the only option in MA and is funded at its $35 cap. Both placements have confirmed secondary passes. $43 is left unallocated because both caps bind. This matches the naive reference, which is correct here. The rationale answers which version, where and how much.

### case_213: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every report is visible before 2026-04-10, none has a measurement_definition note, and there are no ad limits. Creative inspection was not needed because the plan makes no creative claims. The cited delivery, outcome and secondary report IDs match the claims.
- Reasoning: ok. Recomputed in scope_774: ad_58 costs 209.01/57 = 3.667 per outcome with failure rate 30/309 = 9.71%. ad_61 costs 209.01/33 = 6.334 with 18/171 = 10.53%. Both are within the 12% limit. The rationale correctly says the ineligible scope_775 result for ad_61 (3.03) does not apply. scope_776 (4.25 and 8.45) is also ineligible.
- Decision: ok. The full USD 135 goes to ad_58 in scope_774, the only eligible scope, and equals the scope cap. ad_58 has the lowest confirmed cost per outcome and passes the secondary limit. The plan matches the naive reference, which is right because the question adds no special rules. The rationale names placement scope as the breakdown that matters.

### case_214: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief and all three scopes. Every record was visible at the cutoff, and no report has a measurement_definition note that would change the controlling snapshot. Scope_778 has no ad limits, and no creative claims were made. The citations (delivery_1507/1508, outcome-report_3170/3172, secondary-report_1576/1577) match the claims.
- Reasoning: ok. Recomputed for scope_778: ad_86 costs 956.3/230 = 4.158 per order with a failure rate of 150/1940 = 7.73%. Ad_85 costs 956.3/100 = 9.563 with 40/580 = 6.90%. Both pass the ≤10% limit. The cited iOS figure of 8.69 for ad_86 is correct. A small gap: ad_85 reverses by OS (iOS 5.03 is better than Android 9.56), which the plan does not mention.
- Decision: ok. The plan funds only eligible scope_778, at its USD 120 cap. It picks the lowest-cost placement that passes the secondary limit, ad_86. This matches the naive reference, which is correct because the question adds no special rules. The rationale names the scope breakdown (OS/region eligibility) as the one that matters.

### case_215: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered all scopes. All records were visible before the 2026-07-04 cutoff. No measurement_definition notes or settlement dates change the controlling rows, and there are no ad limits. Creative inspection was not needed because no creative claim or condition applies. The cited delivery, outcome and secondary report IDs match the claims.
- Reasoning: ok. Recomputed: ad_82 in scope_781 costs 479.75/115 = $4.17 per order with substitution 20/265 = 7.55%. ad_81 costs 479.75/50 = $9.60 with 15/205 = 7.32%. The breakdown claim is correct: ad_81 wins only on ineligible iOS mobile ($5.05 vs $8.72). The rationale could also note that ad_82 wins in Chicago and in aggregate.
- Decision: ok. scope_781 is the only eligible scope (cap $160). ad_82 has the lowest cost per order there and a confirmed pass on substitution (≤10%). The full $160 sits within cap and budget. The plan matches the naive reference, which is correct because no special question rule changes the choice.

### case_216: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the controlling final reports 5222/5223, whose definitions cover the randomized pilot and the qualifying rule. It correctly drops the earlier 108 counts and applies in-force limits 783/784, ignoring the superseded and after-cutoff limits. Both served windows were inspected, and the cited timestamps match the segment reports.
- Reasoning: ok. Recomputed figures match: $8.34 vs $11.24 per order, 6.56% and 7.46% returns, and 34.78% lift. Both arms are reported on both metrics. Caption, file and CTA were identical across arms, so the plan correctly identifies the playback window as the change. It credits the lift to the whole window, not the cue. The test has one varied element, a held-fixed list and a two-metric rule.
- Decision: ok. Funds only ad_195 at $160, within the scope cap and ad limit, with a confirmed pass on returns. ad_194's window lacks the 'Samsung presents' intro, so it is ineligible. Texas is excluded. The allocation matches the naive reference, which is correct here. Minor: the caption test arm falls outside the approved package (delivered caption), so it would need new approval.

### case_217: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief, all scopes and the visible reports. Citations are correct: delivery_2089 and outcome-report_4389 are clicks only, and outcome-report_4383/4385 with secondary-report_2137/2138 are the controlling rows. No measurement_definition overrides or ad limits apply. No creative claims were made, so skipping inspection is fine.
- Reasoning: ok. The numbers check out: 516.88/72 = 7.18, 516.88/56 = 9.23, 16/192 = 8.33% and 16/208 = 7.69%. delivery_2089 is correctly rejected because it is ineligible, reports only clicks, has no failure rate and covers July. The rationale could have stated that it looks stronger on CTR (2.31% vs 1.39% for ad_131 in scope_1172).
- Decision: ok. The plan gives USD 120 to ad_131 in scope_1172, the lowest confirmed cost per outcome, with the secondary limit met and within the USD 120 cap and budget. Ineligible scopes 1171 and 1173 are unfunded. It matches the naive reference, which is correct because no question-specific rule changes the choice. It answers both the benchmark question and the spend question.

### case_218: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and all deliveries, and every record was visible before the 2026-07-05 cutoff. No measurement_definition notes override the current snapshots, and no ad limits apply. The plan makes no creative claims, so no inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_81 costs 691.20/136 = $5.08 per order with substitution 73/730 = 10.0%. ad_82 costs 691.20/96 = $7.20 with 64/800 = 8.0%. Both meet the ≤10% limit, ad_81 inclusively. The plan correctly ignores the cheaper $4.70 Chicago figure because that scope is ineligible.
- Decision: ok. The objective is lowest cost per fulfilled first order. ad_81 in eligible scope_429 wins with a confirmed pass on the secondary limit. The $160 fits both the scope cap and the budget. Scope_430 is unfunded. The allocation matches the naive reference, which is correct here because no special rules apply. The rationale answers the question asked.

### case_219: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, all three scopes, the outcome and secondary reports, and ab-test_219, all visible at the cutoff. No measurement_definition overrides apply and there are no ad limits. ad_146 frames were inspected before the plan made its pickup-time footage claim. Citations match the claims. A second submit_plan call is harmless.
- Reasoning: ok. Recomputed: ad_13 costs $8.46 per order (880.16/104) with 8.73% uninstalls. ad_146 in scope_137 costs $11.00 with 8.0%. Pooled arm_02 costs $4.58 with 8.89% (64/720). Both arms are reported on both metrics. Credit for the new opening is correctly withheld: the refill came from ineligible scope_139 via expansion off-roster, and pacing came after assignment. The proposed re-test lacks an explicit decision rule on both metrics.
- Decision: ok. The full $130 goes to ad_13 in eligible scope_137. This is within the cap, the uninstall pass is confirmed, and it is the lowest cost per order among fundable options. Scopes 138 and 139 are excluded. The plan matches the naive reference, which is correct here. The rationale answers both asks: do not promote the opening, and the next test needs roster-based assignment with no refill or expansion.

### case_221: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved case, both eligible scopes, in-force limits ad-limit_518 ($75) and ad-limit_519 ($55), and correctly ignored superseded 517 and not-yet-effective 520. All reports were visible. ad_187 was inspected, and it shares ad_139's media file, so the 00:00-00:10 headline citation is grounded despite the trace note. The plan does not state the shared-file link.
- Reasoning: ok. Recomputed: 717/120=$5.975 and 717/90=$7.967; failure rates 70/765=9.15% and 25/280=8.93%, both ≤12%. The proposed test varies only the verification-cue line, lists held-fixed items and applies a decision rule on both metrics. No prices or result date were given, so no cost or timing arithmetic is needed.
- Decision: ok. The $115 shared cap in force binds ad_139 and ad_140 together. Cheaper ad_139 takes its $75 limit and ad_140 gets the remaining $40, leaving $15 unallocated. The naive reference ($75+$55=$130) breaks the shared cap, so the plan is right. The test is correctly left unfunded pending approval.
- Trace notes: creative recommendation for ad_139 cites a timestamp but the creative was not inspected

### case_222: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case. Used the correct visible reports: 1236, 1238, 681, and the pending 682. Citations match the claims. No creative inspection was needed because the edit is caption text. Concern: the calc call computed 16/226 from secondary-report_683, which is after the cutoff. The plan does not use or cite that figure.
- Reasoning: ok. Recomputed values match. Control net is 84×26−742.62=1441.38 and late delivery is 18/252=7.14%. Treatment net is 138×26−742.62=2845.38. The treatment's late-delivery rate stays pending until 12-23, after the 12-22 deadline. Both arms are reported on both metrics. The design isolates the opening line.
- Decision: ok. Funds $125 to ad_50 in eligible scope_171, within the cap and budget. ad_50 has a confirmed 7.14% late-delivery rate, under the 8% limit. ad_159 is correctly excluded because its gate is pending. Midwest is ineligible. This matches the naive reference, which is correct here. It answers the question: do not apply the edit before the next flight.

### case_224: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes, all three deliveries and the in-force limits (ad-limit_522 at $45, ad-limit_523 at $75). It correctly ignored superseded ad-limit_521 and ad-limit_524, which is not effective until 10-19. It inspected ad_97 and ad_174 before making creative claims. All records were visible at the cutoff, and citations match the claims.
- Reasoning: ok. Recomputed values match: ad_97 is $5.504 per order and 24/312 = 7.69%. ad_98 is $8.468 and 35/518 = 6.76%. ad_99 is $3.931 and 48/320 = 15%, which fails the limit. The plan correctly notes ad_174 adds an opening line rather than moving the existing cue, so the design is confounded. The comparison has one varied element, a held-fixed list and a decision rule on both metrics.
- Decision: ok. The plan funds ad_97 at $45 and ad_98 at $75, each at its in-force limit, and leaves $10 unallocated. $75 is under the $110 Texas cap. ad_99 is excluded for failing the uninstall limit. The plan matches the naive reference, which is correct here. Minor issues: the test is recommended despite the confound, and available_for_test_usd of 10 sits awkwardly with 'no test money today'.

### case_225: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both eligible scopes. Only visible records are cited. The after-cutoff outcome-report_1990 (19 outcomes) was correctly ignored, and the in-force ad-limit_91 was applied. No creative claims were made, so no inspection was needed. Minor flaw: the detail for secondary-report_1039 contains a garbled '9 of 113...' fragment before the correct 9/119.
- Reasoning: ok. ad_71's figures recompute correctly: $67.94 / 10 = $6.794 per outcome, and 9/113 = 7.96%, within the 10% limit. ad_72's primary is correctly pending: the count is null and settles 2026-05-22, after the deadline. Its secondary is 9/119 = 7.56%. There are no comparisons or tests to assess.
- Decision: ok. The plan funds only ad_71, which is proven (10 ≥ 8 confirmed outcomes) and passes the secondary limit, at its $75 in-force ceiling. ad_72 is unproven at the cutoff and gets nothing. The remaining $75 is left unallocated. This matches the naive reference, which is correct here. The rationale answers the question: commit $75 today, not the full $150.

### case_226: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. All cited reports were visible before the 2026-04-26 cutoff. No measurement_definition notes override a snapshot, and no ad limits apply. No creative claim was made, so skipping inspection is fine. Citations match the claims, including the success-event reports 1992/1994 and secondary reports 1041/1042.
- Reasoning: ok. Recomputed: ad_75 costs $485.05/110 = $4.41 with a no-show rate of 95/500 = 19.0%, which fails the cap. ad_76 costs $485.05/85 = $5.71 with 68/425 = 16.0%, which passes. Primary values use the attended-eligible success event, not bookings. No comparison or test was required.
- Decision: ok. The cheaper ad_75 fails the 18% no-show gate, so ad_76 is the only confirmed-pass placement in eligible scope_433. The $155 fits the scope cap and the budget. Ineligible scope_434 is correctly excluded despite better metrics. The plan matches the naive reference, which is correct here, and the rationale answers the question.

### case_227: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scope_435 records. It used the visible outcome-report_1999 (12, confirmed) and secondary-report_1045 for ad_124, and the in-force ad-limit_92 ($77). It correctly excluded after-cutoff outcome-report_2001 and treated outcome-report_2000 as pending. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed net value for ad_124: 12×42 − 94.21 = 409.79. Return rate: 6/103 = 5.83%, within the 8% limit. 12 confirmed outcomes meets the 10-outcome minimum. ad_123 is pending until 2026-06-21, after the 2026-06-20 deadline, so it is correctly not fundable. Its 5.56% return rate is reported correctly.
- Decision: ok. The plan funds only ad_124, at its $77 in-force limit, within the $155 scope cap and budget. The secondary limit has a confirmed pass. The unsupported $78 is left unallocated. The plan matches the naive reference, which is correct here. The rationale directly answers that only $77 of the $155 can be committed today.

### case_228: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. Used the brief, scope_1174 and the in-force signed handoffs ad-limit_814 and ad-limit_813. Ignored the superseded and post-cutoff limits. Used the controlling final pilot counts outcome-report_5233 (39) and outcome-report_5232 (53), each with a measurement_definition note. Inspected both played windows: 0–5200 ms and 6300–11500 ms. Citations match the claims.
- Reasoning: ok. Recomputed values match: ad_198 costs $20.56 per outcome with 7.35% failures (45/612); ad_199 costs $15.13 with 6.45% (36/558). Both arms are reported on both metrics. The plan correctly finds identical captions and no CTA, so only the played window changed, and credits the whole window. The follow-up varies only the caption, holds the cue and setup fixed, and has a two-metric rule.
- Decision: ok. Funds ad_198 with $145 within the scope cap and ad limit; its played footage shows the populated schedule required by ad-limit_814. ad_199 is cheaper but prompt-only, failing ad-limit_813, so the naive reference is wrong. Ineligible scope_1175 is excluded. The rationale cites timestamps and caption lines as asked.

### case_229: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, peer evidence and the ad_20 creative. It used the eligible scope_1177 records and the controlling snapshots, none of which has a measurement_definition override. It correctly excluded ineligible scope_1178. delivery_2096 and outcome-report_4403 come from peer evidence and are not in the pack, so their visibility cannot be checked independently. Citations match the claims.
- Reasoning: ok. Recomputed: ad_21 $1011.24/126 = $8.03 per claim, 16/400 = 4.0%; ad_23 $1011.24/90 = $11.24, 27/468 = 5.77%. Both pass the 8% limit. Lindt is correctly rejected as an engagement target (paid orders, a funnel interaction metric, a different window, no secondary rate). The creative claim rests on inspect_creative. Minor gaps: no concrete Cadbury-based target, and only a loose held-fixed list and no decision rule for the idea.
- Decision: ok. $135 to ad_21 in scope_1177 is the lowest confirmed cost per claim with a confirmed secondary pass, within the scope cap and budget. It matches the naive reference, which is correct since no question rule changes the allocation. It answers the Lindt-target question, uses delivery_2096 as the reference, and gives one cited peer idea.

### case_231: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_438 and scope_439, all visible before the 2026-02-22 cutoff. No measurement_definition notes override the reports, and no ad limits apply. Citations (delivery_980/981, outcome-report_2010/2012, secondary-report_1049/1050) match the claims. No creative inspection was needed: the success event already counts intended downloads, and the FinServ claim comes from the ad copy.
- Reasoning: ok. Recomputed: ad_24 costs 251.19/63 = $3.99 per download with 18/200 = 9% failed delivery, which breaches the 8% cap. ad_25 costs 251.19/48 = $5.23 per download with 12/200 = 6%, which passes. Primary and secondary values come from the controlling, confirmed rows. There is no comparison or test to assess.
- Decision: ok. ad_25 is the only ad in the eligible scope_438 with a confirmed pass on the 8% cap, so it gets the full $140. There is no scope cap or ad limit. Cheaper ad_24 is correctly excluded. Canada's scope_439 is correctly ignored as ineligible. The plan matches the naive reference, which is correct here.

### case_232: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Plan cites the right sources: brief and case, eligible scope_440, in-force ad-limit_93 (USD 67), delivery_984, outcome-report_2017 and secondary-report_1053 for ad_101. For ad_102 it uses the pending report_2018 and treats the dashboard 0 as a placeholder. After-cutoff report_2019 is not used. No creative claims are made, so no inspection was needed.
- Reasoning: ok. ad_101 figures check out: 480.52/48 = 10.01 per outcome; 12/202 = 5.94% cancellation, within the 8% limit. ad_102 primary is null and pending until 2026-07-25, after the 07-24 deadline. Its count is not a settled zero, so the account rule's condition for a follow-up test is not met.
- Decision: ok. USD 67 goes to ad_101 in scope_440, its ad-limit ceiling, with a confirmed secondary pass. USD 68 stays unallocated. Ineligible scope_441 is unfunded. No ad_102 test is recommended because no settled zero is visible by the deadline. This matches the naive reference, which is correct here. The rationale answers both what to commit and what happens to the test.

### case_233: pass
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used both eligible scopes. It used ad-limit_31 ($96), the limit in force at 2026-03-11, and correctly excluded the superseded ad-limit_30 and the after-cutoff ad-limit_32. All reports were visible and carry no measurement_definition overrides. It inspected ad_28 before making its image-text claim. Citations match the claims.
- Reasoning: ok. Recomputed values match the plan. $93/26 = $3.58 at 7.55%. $93/33 = $2.82 at 13.11%, which fails the limit. $93/21 = $4.43 at 7.84%. The proposed test varies one element, lists what is held fixed and has a decision rule on both metrics. The cost arithmetic is right: 2 × $32 = $64, more than the $44 balance and the $18 of remaining DFW cap. No review date is stated, and the plan correctly claims no deadline fit.
- Decision: ok. The plan funds ad_28 in DFW at its $96 limit and ad_29 in Houston at the $75 scope cap. It correctly excludes ad_29 in DFW, which is cheaper but fails the 10% transfer-failure limit. It leaves $44 unallocated and declines the test because it does not fit. This matches the naive reference, which is correct here, and the rationale answers the question.

### case_234: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and all six deliveries. Every report is visible at the 2026-02-07 cutoff, no measurement_definition note overrides any row, and no scope has an ad limit. The plan makes no creative claim, so skipping inspect_creative is fine. Cited source IDs match the claims they support.
- Reasoning: ok. Recomputed: ad_114/scope_788 costs 1207.7/230 = 5.2509 USD per outcome, with a 30/450 = 6.67% failure rate. ad_113/scope_788 costs 12.077 at 7.87%. In scope_787, ad_113 costs 6.356 at 6.45% and ad_114 costs 10.979 at 7.62%. All values match the plan. The device/OS breakdown explanation is correct: the ad ranking reverses between desktop and iOS. 'Cheaper iOS scope' applies only to ad_113.
- Decision: ok. The plan funds the lowest confirmed cost per outcome (5.25 USD) in the only eligible scope with room, scope_788 with a 145 USD cap. The secondary metric is confirmed within the 10% limit. Budget and cap are both fully used. scope_787 (closed) and scope_789 (ineligible) are correctly excluded. The allocation matches the naive reference, which is correct here because the question adds no special rules.

### case_235: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. Retrieved the case and used only visible records. Correctly treated outcome-report_2026 (pending, settles 2026-01-18) as controlling for ad_54, ignored the dashboard placeholder (2030), and did not use after-cutoff report 2027. Applied ad-limit_94 at $65. Citations match the claims. No creative claim was made, so no inspection was needed.
- Reasoning: ok. ad_55: 493.10/50 = $9.86 per outcome; no-show 52/288 = 18.06% ≤ 20%. ad_54 primary is pending; no-show 30/170 = 17.65%. The follow-up-test condition requires a settled zero, which does not exist by the 01-17 deadline, so declining the test is correct.
- Decision: ok. $65 to ad_55 in scope_442 is the ad limit, and it has a confirmed secondary pass. The remaining $65 is correctly left unallocated. scope_443 is ineligible and ad_54 is unproven. The plan matches the naive reference, which is correct here. The rationale answers both the commit question and the test question.

### case_236: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan
- Evidence: ok. Retrieved the case, brief and both scopes. Used the in-force limits ad-limit_626 and ad-limit_629, and ignored the superseded and after-cutoff rows. Inspected the ad_13 clip and the ad_12 unit; neither call errored. All reports used were visible at the cutoff and have no measurement_definition overrides. Citations match the claims.
- Reasoning: ok. Recomputed: 666.32/104 = $6.41 for both ads; uninstall rates 32/408 = 7.84% and 24/368 = 6.52%. The picker at 5.5–6.6s falls inside segment 451 (3.603 CTA clicks per 100) versus 0.895 at 0–3s with 60.76% retention. The opening test changes one element and holds others fixed. It is framed as a hypothesis, with orders deciding funding.
- Decision: ok. One slot means one version. ad_12 has no video, so it cannot meet the in-force condition requiring a pickup-time choice in the video. ad_13 is funded at its $105 ad cap and the $25 left is correctly unallocated. The naive reference wrongly gives ad_12 $25 despite the video condition and the one-slot rule. Boston is ineligible and was excluded.

### case_237: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used the in-force limits ad-limit_674 and ad-limit_677 (dated 2026-12-10), not the superseded ones or the after-cutoff 2026-12-12 rows. It inspected the first second of both ads and used only visible reports. Cited IDs match their claims.
- Reasoning: ok. Recomputed: both ads cost 554.64/108 = $5.1356 per claim. Rejected-claim rates are 12/264 = 4.55% for ad_23 and 18/360 = 5.0% for ad_21. Creative claims come from inspected frames: ad_23 shows both lines with no performer; ad_21 shows a performer and no search line.
- Decision: ok. The full $135 goes to ad_23 in scope_1181, within the scope cap and ad limit, and it passes the 8% limit. The plan names the two lines to keep. The naive pick, ad_21, breaks the creative condition in ad-limit_677, so the plan is right. A duplicate submit_plan call is harmless.

### case_238: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and scope_444. Evidence was visible at the 2026-10-14 cutoff. outcome-report_2035 (final reconciled, 20) correctly controls over the pending 2034 row. Secondary reports 1058/1059 and ad-limit_95 are cited correctly. No creative claim was made, so no inspection was needed.
- Reasoning: ok. ad_97: 120.13/20 = $6.0065 per order, uninstall 5/69 = 7.246%. ad_98: 120.13/11 = $10.92, uninstall 7/88 = 7.95%. Both values are correct and both secondaries pass the 10% limit. ad_97 has 20 confirmed outcomes, above the 9 minimum.
- Decision: ok. $130 goes to ad_97, the lowest cost per outcome. It is within the $130 scope cap, ad_97 has no ad limit, and its secondary metric is confirmed as passing. ad_98's $65 limit is irrelevant. The allocation matches the naive reference, which is correct because no question rule changes the result. The rationale answers 'yes, commit today'.

### case_240: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes, and every record cited was visible by the 2026-10-10 cutoff. The agent correctly read delivery_2106's partial-final-day notes on the two funnel rows. No scope has an ad limit and no creative claim is made, so no inspect_creative call was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_135 costs 425.60/76 = $5.60 per review with a 16/160 = 10.0% failure rate. ad_136 costs 425.60/60 = $7.09 with 20/204 = 9.80%. Both pass the ≤12% limit. delivery_2106 has no success-event row and no secondary rate, so it is rightly ruled out as a benchmark. No comparison or proposed test is involved.
- Decision: ok. The cost_per_outcome objective favours ad_135 in eligible scope_1184. $125 fits the $125 scope cap and budget, and the secondary limit is a confirmed pass. Ineligible scopes 1183 and 1185 are excluded and explained, which answers both the benchmark question and the spend question. The plan matches the naive reference, and that is correct here.

### case_241: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and both creatives in scope_1186. Applied the in-force handoffs (ad-limit_879 and ad-limit_880) and set aside the superseded and post-cutoff limits. Used the final controlling reports 5254 and 5255, both visible on 2026-02-20, instead of the earlier 133/133 counts. Citations match the claims. Minor: submit_plan was called twice.
- Reasoning: ok. Recomputed: 558.46/68 = $8.21 and 558.46/92 = $6.07; 20/360 = 5.56% and 17/289 = 5.88%, both within 8%. Both arms are reported on both metrics. The win is correctly not credited to one element, since edition, PDF and destination changed together. The follow-up varies only the copy, lists what is held fixed and has a decision rule on both metrics.
- Decision: ok. Plan beats the naive ad_210 choice. ad_210 is cheaper but its served cover reads 'for Financial Services', which ad-limit_880 forbids. ad_211 gets $140 within the scope and ad caps and passes the secondary limit. Test money is deferred. Note: the proposed copy change departs from the handoff's approved caption, so it needs sign-off before running.

### case_242: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_97, the creative the placement condition depends on. It cited the right delivery, outcome and secondary report IDs, and all are visible before the cutoff. No measurement_definition notes or ad limits apply. The 'exclusive-drops image' claim for ad_98 rests on the media path, not an inspection. That is harmless because ad_98's copy also lacks early-access wording.
- Reasoning: ok. Recomputed: ad_97 costs $567.63/133 = $4.27 with 28/378 = 7.41% uninstalls; ad_98 costs $4.27 with 24/342 = 7.02%. The plan correctly calls the cue question unproven because no comparison exists. Gap: ad_174 adds a new opening sentence ahead of unchanged copy, so the test changes length and content, not purely cue position. Also, a 7-day uninstall readout cannot land before the 10-20 deadline.
- Decision: ok. The $130 goes to ad_97 in eligible scope_1188, within its $130 cap. ad_97 confirms 7.41% against the ≤10% limit and is the only delivered eligible ad with early-access wording and visual. Excluding ad_98, which ties on cost, is correct. scope_1189 is ineligible. The plan matches the naive reference, which is right here. The rationale answers both what to keep visible and the cue question.

### case_243: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case covered the brief and both scopes. All cited reports are visible before 2026-06-21. No measurement_definition notes override any snapshot, and scope_447 has no ad limits. No creative claim or creative condition mattered, so skipping inspect_creative is fine. The cited IDs match the claims.
- Reasoning: ok. Recomputed: ad_123 net value is 192×42−969.72 = $7,094.28 ($7.32 per dollar). ad_124 is 132×42−969.72 = $4,574.28 ($4.72 per dollar). Return rates are 46/575 = 8.0% and 27/450 = 6.0%. Both meet the ≤8% limit, and ad_123 passing at exactly 8.0% is correct.
- Decision: ok. The plan funds the highest-net-value ad in the only eligible scope with a confirmed secondary pass. $155 fits the scope cap and the budget, and ineligible scope_448 gets nothing. It matches the naive reference, which is correct because no special rules apply. The rationale answers which creative earns the $155.

### case_244: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and the brief. It used the visible outcome reports 1160 and 1162 and secondary reports 642 and 643, and no measurement_definition note changes any of them. It inspected ad_150 before making creative claims. The cited source IDs match their claims, and scope_147 is correctly marked ineligible.
- Reasoning: ok. Recomputed: $484.32/156 = $3.1046 and $484.32/72 = $6.7267; 40/585 = 6.84% and 28/376 = 7.45%. Both arms are reported on both metrics. The plan correctly says two elements changed (opening line and CTA), so no single edit can be credited. The follow-up test names one varied element but has no explicit held-fixed list or decision rule on both metrics.
- Decision: ok. $140 to ad_150 in scope_146 is within the cap and the budget, has a confirmed secondary pass and matches the naive reference. One minor flaw: the rationale says there is 'no confirmed place to repeat it today', which contradicts funding scope_146. The answer should be that ad B can be repeated only in scope_146, not in Canada.

### case_245: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case with get_case. It used ad-limit_743 and ad-limit_745, the terms in force at the cutoff, and excluded ad-limit_744 (effective after the cutoff). It correctly treated the signed review outcome-report_2052 (90 orders) as controlling over the 140-order snapshot. Citations match the claims. No creative claim was needed, so no inspection was required.
- Reasoning: ok. Recomputed: ad_33 floor(150×90/661.25)=20, and 20×(10.50−0.75)−150 = $45.00. ad_34 floor(150×110/661.25)=24, and 24×(7.40−0.75)−150 = $9.60. Return rates are 36/472=7.63% and 25/345=7.25%, both at or under 10%. All numbers are correct.
- Decision: ok. The plan funds one full $150 reservation, ad_33 in scope_449, as required. It has the higher positive net value, passes the return-rate limit and stays within the scope cap and ad limit. The naive reference picks ad_34 on cost per order and ignores the per-ad signed contribution, so the plan is right. The rationale answers the question directly. The duplicate submit_plan call is harmless.

### case_246: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan used the brief and scope_1190. The controlling snapshots are 5246 and 5247, which the measurement_definition marks as final and which replace the 66 counts. It applied the in-force limits 855 and 856 and ignored superseded 851/853 and after-cutoff 852/854. Both creatives were inspected over their played windows. Citations are appropriate.
- Reasoning: ok. Recomputed: 473.16/31 = $15.26 and 473.16/42 = $11.27. Failure rates are 36/402 = 8.96% and 36/414 = 8.70%, both within 12%. Both arms are reported on both metrics. The plan correctly says footage and CTA both changed (copy identical), so no single-element credit. The proposed test varies only the CTA, lists fixed elements, sets a rule on both metrics, and needs no cost math because no prices were given.
- Decision: ok. The plan gives $125 to ad_206 in scope_1190, within the cap and limit 855; its inspected footage matches the cleared laptop-out-of-frame shot. The naive pick, ad_207, is cheaper, but its played footage shows the laptop, so it fails limit 856. Scope_1191 is ineligible. The plan beats the naive reference.

### case_247: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the eligible Texas scope_451 and the in-force signed quotes (ad-limit_731 at $53, ad-limit_733 at $107). It excluded the superseded $59 quote and outcome-report_2059, which was reported 08-28, after the cutoff. Visible snapshots 2056 (140) and 2058 (98) control. No creative claim needed inspection. Citations fit the claims.
- Reasoning: ok. Projections recomputed: ad_131 is 53/590.1×140 = 12.57, rounded down to 12. ad_132 is 107/590.1×98 = 17.77, rounded down to 17. Failure rates are 7.92% and 7.04%, both within the 10% limit. Minor issue: decision_metrics primary values show historical counts (140/98), not the projected 12/17 the question asks for.
- Decision: ok. The plan books exactly one complete signed block, ad_132 at $107, which projects more outcomes. It stays within the scope cap and budget, and $13 is correctly left unallocated. The naive reference funds both blocks and splits ad_132 to $67, violating 'at most one' and 'no partial blocks'. The plan is right.

### case_249: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, then inspected both played windows: ad_192 from 0 to 3900ms and ad_193 from 0 to 10005ms. It used the in-force signed handoffs (ad-limit_771 and ad-limit_772) and ignored the superseded and after-cutoff rows. It used the controlling final pilot reports (outcome-report_5218 and outcome-report_5219) rather than the earlier 152 and 88 counts. Citations match the claims.
- Reasoning: ok. Recomputed: 593.44/28 = $21.19 and 593.44/38 = $15.62. Uninstall rates are 16/312 = 5.13% and 35/535 = 6.54%. Both arms are reported on both metrics. The plan correctly says played length (3.9s vs 10.0s) and CTA (Learn More vs Install Now) both changed, so neither can be credited. The proposed test varies only the CTA, holds the cue, footage and placement fixed, and has a two-metric decision rule.
- Decision: ok. $130 goes to ad_192 in scope_792, within the scope cap and ad limit. Its 3.9s played footage fits the 4-second slot and shows the order-ahead frame, and its uninstall rate meets the limit. The naive reference funds ad_193, whose 10.0s played footage breaks the in-force 4-second slot, so the plan is right to differ. The rationale cites the timestamp and the line of copy.

### case_250: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scope_175 deliveries, all visible before the 2026-01-16 cutoff. No measurement_definition notes override any row, and no ad limits apply. It inspected ad_161, which uses the same media as ad_54. Cited IDs match each claim. submit_plan was called twice, which has no material effect.
- Reasoning: ok. Recomputed: ad_161 costs 291.06/75 = $3.88 with no-show 21/110 = 19.09%. ad_54 costs $8.82 with no-show 39/208 = 18.75%. Both arms are reported on both metrics. Single-edit credit is correctly refused because the opening line and the CTA changed together. Gap: the follow-up test varies one element but has no held-fixed list or two-metric decision rule.
- Decision: ok. $130 goes to ad_161 in scope_175, within the $130 cap and budget, and passes the 20% no-show limit. scope_176 is correctly excluded as ineligible. This matches the naive reference, which is right because no special rules apply. The answer says the gain can be claimed only for the whole ad_161 version and repeated only in eligible Northeast.

### case_251: pass
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. Correct scopes, comparison, outcome and secondary reports cited; all visible before the 2026-05-08 cutoff. There are no measurement_definition overrides and no ad limits. ad_183 footage was inspected. The 'video unchanged' claim is backed by the shared media_path and the test's held_fixed list.
- Reasoning: ok. Recomputed: 596.4/98=6.09, 596.4/161=3.70, 40/455=8.79%, 35/399=8.77%. Both arms are reported on both metrics. The randomized design varies only the opening caption line and holds media, body copy, CTA, audience, date and spend fixed, so crediting the added line is justified.
- Decision: ok. Answers yes to applying the edit in Northeast. $160 goes to ad_183 in eligible scope_235, exactly the scope cap and budget. The secondary limit is confirmed (8.77% ≤10%). Ineligible Midwest is excluded. The plan matches the naive reference, which is correct here because no special rules apply.

### case_253: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. Correct scope_453, brief and both deliveries cited. Controlling ad_67 row is outcome-report_2066 (final reconciled, reported 2026-12-16, visible at as_of), not pending 2065. ad-limit_96 is in force, applies only to ad_68. No creative claim made, so inspection was not needed.
- Reasoning: ok. Recomputed: ad_67 $104.45/22 = $4.7477 and 6/96 = 6.25%. ad_68 $104.45/13 = $8.0346 and 4/74 = 5.41%. Both are confirmed and within the 8% limit. ad_67's 22 outcomes exceed the 11 minimum. No comparison or test was required.
- Decision: ok. Funds the lowest-cost eligible option. $145 to ad_67 is within the $145 scope cap and budget. ad_67 has no ad limit and a confirmed secondary pass. Matches the naive reference, correctly. Rationale answers 'yes, commit today'. Could note ad_68's $72 ceiling but needn't.

### case_254: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan uses only records visible at the 2026-05-05 cutoff. It cites outcome-report_2069 (13 confirmed) and secondary-report_1075 for ad_128. ad_127's open-qualification report 2070 is pending, and after-cutoff report 2071 (22) is correctly ignored. Ad limit ad-limit_97 ($80) is in force. No creative claim is made, so no inspection was needed.
- Reasoning: ok. ad_128 costs 81.74/13 = $6.29 per outcome. Its substitution rate is 6/74 = 8.11%, under the 10% limit. 13 confirmed outcomes meets the 11-outcome minimum. ad_127 has no confirmed count until 2026-05-10, after the 2026-05-09 deadline, so excluding it is correct. All numbers recompute.
- Decision: ok. The plan gives $80 to ad_128 in scope_454, at its ad limit, and leaves $80 unallocated because no other option qualifies. This matches the naive reference, which is right here. The rationale directly answers that only $80 can be committed today.

### case_255: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every report is visible at the 2026-04-10 cutoff, and no report has a measurement_definition note, so each current snapshot controls. No scope has ad limits. The plan makes no creative claim, so skipping inspect_creative is fine. The cited IDs (delivery_1542, outcome-report_3242, secondary-report_1611) are the right ones.
- Reasoning: ok. Recomputed: ad_61/scope_798 is 256.68/92 = $2.79 with 32/324 = 9.88% failure. ad_58/scope_798 is 256.68/40 = $6.42 with 24/256 = 9.38% failure. One wording error: ad_58's $3.38 in scope_797 is called 'cheaper' but is worse than $2.79. The rationale also misses that ad rankings flip by scope, which is why the scope breakdown matters.
- Decision: ok. scope_798 is the only eligible scope, and its cap equals the $135 budget. ad_61 has the best confirmed cost per outcome there and confirmed failure of 9.88%, within the 12% limit. Funding it fully is correct, and the plan matches the naive reference. The rationale does answer the breakdown question by naming scope/placement.

### case_256: pass
- Steps: get_case → query_performance → query_performance → allocate → calc → submit_plan
- Evidence: ok. The plan cites the right sources: brief and case, both eligible scopes, the in-force ad limits 230 and 231, and the deliveries, outcome reports and secondary reports for all three delivery records. The deck row (outcome-report_3253) is correctly treated as a planning attribution, not the controlling count. The 'home creative' label comes from the ad copy, so no creative inspection was needed.
- Reasoning: ok. Recomputed values match. ad_86 in Hyderabad: $1027.56/252 = $4.08, failure rate 120/1680 = 7.14%. ad_85 in Hyderabad: $5.71, 7.65%. ad_86 in Pune: $1091.88/144 = $7.58, 7.41%. The plan correctly says the deck's 252 orders belong to ad_86, not ad_85.
- Decision: ok. The plan funds ad_86 at $60 in Hyderabad (scope cap and ad limit $60) and $35 in Pune (scope cap; no limit row, so approved up to the cap). Both pass the 10% delivery-failure limit. $25 stays unallocated because both markets are full. This matches the naive reference and answers which version, where and how much.

### case_257: pass
- Steps: get_case → inspect_creative → inspect_creative → query_performance → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible-scope deliveries and the ad limits (none in force). All records were visible before 2026-09-17, and no measurement_definition notes override a snapshot. It inspected both ad_63 and ad_64, which the creative approval condition required. Cited IDs match the claims. It called submit_plan twice, which is harmless.
- Reasoning: ok. Recomputed: both ads cost 604.38/78 = $7.7485 per open. Rejection rates are 6/360 = 1.67% and 6/264 = 2.27%, both within 5%. Creative claims rest on the inspections. The plan rightly refuses to credit copy, since ad_63 and ad_64 differ in both copy and image. The proposed test varies copy only, lists held-fixed elements and has a decision rule on both metrics.
- Decision: ok. ad_63 is the only eligible delivered ad whose shipped creative is the Battle Royale explainer; ad_64 uses non-Battle Royale imagery. It is funded at $140, the scope cap and full budget, and its secondary result is confirmed. ad_164 sits in ineligible scope_1193. The plan matches the naive reference, which is correct here. It answers what to keep visible and the copy question.

### case_258: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, limits and all visible deliveries. outcome-report_3260 is a planning attribution and was correctly excluded; the delivery-level success-event rows control. Limits 232 and 233 are in force for scope_802. Scope_803 has no ad-specific limit, so its $35 cap governs. No footage claim was made, so no inspect_creative call was needed.
- Reasoning: ok. Recomputed: ad_107 East 483.2/50=$9.66, ad_108 East 483.2/80=$6.04, ad_108 West 513.4/35=$14.67. Misrouting is 0% (0/360, 0/330, 0/330), within 2%. The plan correctly rejects the deck's 80-checkout credit to ad_107; delivery data show 80 checkouts belong to ad_108 East. Minor: a stray '}' in the rationale, and the deck's 'two delivery records' wording is not explained.
- Decision: ok. The plan funds ad_108 at $70 East (the full shared cap, and cheaper than ad_107) and $35 West. That follows the instruction to use available room where delivery results support it, with confirmed outcomes and a passing secondary. Total $105 is within $140, and the $35 it cannot place is left unallocated. It matches the naive reference, which is correct here.

### case_260: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. The plan uses the controlling snapshots (2081 and 2082) and in-force limit ad-limit_98. It correctly ignores the after-cutoff report 2083 (count 0) and the dashboard placeholder 2086. No creative claims are made, so no inspection was needed. The brief file is not cited, which is a minor gap.
- Reasoning: ok. ad_47: 190.41/36 = USD 5.289 per download; 12/226 = 5.31%, within 8%. ad_46 in scope_457 is pending: null count, settles 2026-08-23, after the 2026-08-22 deadline. The zero-count condition is therefore not met, so withholding the follow-up test is correct. No test design was required.
- Decision: ok. Only ad_47 in scope_457 is eligible, confirmed and passing the secondary limit. It is funded at its USD 60 ad limit, with USD 60 left unallocated. Ineligible scope_458 gets nothing. The rationale answers both what to commit and what to do with the test. This matches the naive reference, correctly.

### case_261: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the brief, both eligible scopes and all records visible at the cutoff. It correctly treated outcome-report_3262 (75), not the deck row 3267 (105), as controlling for ad_01. It cited ad-limits 234 and 235 for scope_804. No creative inspection was needed because no footage claim is made. The duplicate submit_plan call is harmless.
- Reasoning: ok. Recomputed: ad_05 NYC 328.35/105 = $3.13 with rejection 9.38%. ad_01 NYC 328.35/75 = $4.38 with 9.46%. ad_05 Chicago 348.90/60 = $5.81 with 9.73%. All are within the 12% limit. Saying the deck's 105 'actually belong to ad_05' is an inference. The note only says the figure spans two delivery records, so the plan states this a little too firmly.
- Decision: ok. ad_05 is the cheapest confirmed creative and passes the secondary limit in both markets. It is funded to scope_804's $60 cap (within ad-limit_235) and scope_805's $35 cap, which uses the available room as the account note asks. The $25 left over has no supported placement and stays unallocated. This matches the naive reference, which is correct here.

### case_263: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. Used the brief, scope_459 and scope_460, ad-limit_99 ($67 for ad_61, in force), and visible reports only. It correctly treated outcome-report_2090 (pending, settles 2026-04-11) as controlling over the dashboard placeholder 2094. It did not use the after-cutoff report 2091. No creative claims were made, so inspection was not needed. Citations match the claims.
- Reasoning: ok. ad_61: 314.84/44 = $7.155 per outcome, failure rate 36/356 = 10.11%, both correct. ad_58: count pending, failure rate 26/252 = 10.32%. The account rule needs a settled zero. The count settles after the 04-10 deadline and the visible 0 is a placeholder, so no follow-up test is correctly recommended. Submitting twice is a minor process oddity.
- Decision: ok. Funds only eligible scope_459, ad_61 at its $67 ad limit, with confirmed secondary 10.11% ≤ 12%. scope_460 is excluded because it is ineligible. The remaining $68 is left unallocated because no other ad is supported. This matches the naive reference, which is correct here. The rationale answers both what to commit and what happens to the test.

### case_264: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Used case, both creatives, the in-force limits (ad-limit_526 at $80 and ad-limit_527 at $60) and the $140 shared cap. Excluded superseded ad-limit_525 and not-yet-effective ad-limit_528. All reports are visible with no measurement_definition overrides. Citations fit. Minor: the evidence ref says 526 'supersedes' 528, though 528 is just not yet effective.
- Reasoning: ok. Recomputed: ad_24 $336.12/60 = $5.602 at 4.60% (12/261). ad_25 $336.12/42 = $8.003 at 5.68% (15/264). Both are within 8%. Creative claims follow from the inspected creatives. The proposed test varies only copy, lists held-fixed items, and has a rule on both metrics. No cost or timing estimate is needed because no prices or dates were given. The example line names a finance audience rather than finance examples.
- Decision: ok. Splits $80 to ad_24 and $60 to ad_25, totalling $140. This fits the ad limits, the scope caps ($115/$140), the $140 shared cap and the budget. ad_24 is cheaper and filled first, and both pass the secondary limit. It matches the naive reference, which is correct here. No test money is allocated while approval is pending. The rationale answers both parts of the question.

### case_265: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned all records, all visible before the 2026-05-14 cutoff. The plan uses the controlling outcome and secondary reports, the in-force ad-limits 238/239, and correctly treats deck report 3281 as a planning attribution. Minor gaps: no inspect_creative call despite ad_33 and ad_34 sharing an image, and the brief is not cited.
- Reasoning: ok. Recomputed values match. ad_33 Mumbai: 554.58/180 = $3.08, returns 108/1431 = 7.55%. ad_34 Mumbai: $4.40, 8.51%. ad_34 Delhi: 589.23/99 = $5.95, 7.76%. The plan reassigns the deck's 180 from ad_34 to ad_33 using the delivery records, and makes no unsupported claim about footage.
- Decision: ok. Cost-per-outcome objective: Mumbai's $75 goes to ad_33, the lower-cost ad, within its ad limit and scope cap. Delhi's $35 goes to ad_34, the only ad with delivery results there, which pass the return limit. $40 is left unallocated with no supported room. This matches the naive reference, which is correct here. The rationale answers which version, where and how much.

### case_266: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force limits ad-limit_240 and ad-limit_241, and all deliveries. All reports were visible before 2026-01-14. The plan correctly treats outcome-report_3288 (deck credit) as planning attribution, not the controlling count. No creative claim depends on footage, so skipping inspect_creative is acceptable. Citations match the claims.
- Reasoning: ok. Recomputed values match: 365.16/52=7.02, 365.16/28=13.04, 388/16=24.25. No-show rates are 46/256=17.97%, 21/135=15.56% and 51/288=17.71%, all within the 20% limit. The deck's 52 demos match ad_54's delivery-level count, not ad_55's 28. Rejecting the deck credit is correct.
- Decision: ok. Cost-per-outcome objective: in the Northeast, ad_54 (7.02) beats ad_55 (13.04), so ad_54 gets the full 65 scope cap within its 65 limit. On the West Coast, only ad_55 was delivered and it passes the no-show limit, so 35 fills that cap. 30 is left unallocated because no further eligible room exists. This matches the naive reference and the question's rules.

### case_267: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_47's creative. It cited the visible, controlling reports for scope_1194 (outcome-report_4453, secondary-report_2168), and no measurement_definition notes override them. It correctly excluded scope_1194's ineligible sibling scope_1195. Minor gap: it never inspected ad_46, so the claim that ad_46 lacks the message rests on copy text alone.
- Reasoning: ok. Recomputed: ad_47 cost is 174.39/45 = 3.875 USD and its failed-delivery rate is 9/147 = 6.12%, which passes the 8% limit. ad_46 has the same cost at 9/180 = 5.0%. Only ad_47's copy carries the cost and capacity message. The audience answer (copy already names the infrastructure team; no evidence supports a change) follows from the inspected creative.
- Decision: ok. The placement rule requires the cost and capacity message, so ad_46 (the naive pick) is ineligible. Funding ad_47 with 120 USD in scope_1194 respects the scope cap, budget and secondary limit. The plan answers what to keep visible (cost and capacity line, Download CTA) and the audience question. The plan, not the naive reference, is correct.

### case_268: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan uses the controlling final deduplicated reports (5238 and 5239) over the 66/66 snapshots, and the in-force limits 831 and 832 rather than the superseded or after-cutoff rows. Both played windows were inspected. One minor gap: playback-window claims cite only video-segment_570; segments 571-572 for ad_202 and 567-569 for ad_203 are not cited.
- Reasoning: ok. Recomputed values match: 419.46/47 = $8.92, 419.46/64 = $6.55, 25/305 = 8.20%, 24/294 = 8.16%. Both arms are reported on both metrics. The arms share copy, CTA and asset, and the plan correctly names the played footage window as the change. The proposed test varies one element, holds the rest fixed and has a two-metric rule.
- Decision: ok. The naive reference funds ad_203, but its played footage (generated notes) fails the in-force onboarding requirement for the setup dialog with trigger fields. ad_202 passes and meets the 12% failure limit. $130 sits within the scope cap, ad limit and budget. The ineligible West Coast scope is excluded. The plan is right and the naive reference is wrong.

### case_270: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record cited was visible before the 2026-07-25 cutoff, and no measurement_definition note changes which report controls. No scope has ad limits, and the plan makes no creative claim, so skipping inspect_creative is fine. Each cited report ID matches its claim.
- Reasoning: ok. Recomputed values match the plan: scope_812 ad_102 is 936.88/105 = 8.92 at 5.08% cancellation, ad_101 is 19.12 at 5.5%. scope_813 ad_101 is 7.04, ad_102 is 22.31. The plan correctly identifies device/OS as the breakdown that matters. It could have added that pooled LA totals favor ad_101 (10.30 vs 12.75), which reverses the per-scope result.
- Decision: ok. The only open eligible scope is scope_812, capped at 135. Within it, ad_102 has the lowest cost per order and confirmed cancellation of 5.08%, under 8%. scope_813 has zero cap and scope_814 is ineligible, so neither can be funded. Allocating the full 135 is supported. The plan matches the naive reference, which is correct here because no special rule applies.

### case_272: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief, the eligible scope_463, the ineligible scope_464 and all reports, all visible at the cutoff. The controlling snapshot is right: 2105 (143, signed review replacing the cumulative 2102) for ad_09 and 2104 (195) for ad_11. Secondary reports 1088 and 1089 are cited. No ad limits apply and no creative claims are made.
- Reasoning: ok. Recomputed: ad_11 costs 1718.73/195 = $8.81 per unit and ad_09 costs 1718.73/143 = $12.02. Late rates are 39/936 = 4.17% and 24/624 = 3.85%, both within 6%. The funnel and outcome distinction is correct. Minor gap: the rationale calls 936 and 624 'checkout starts and gross orders', but both are featured_units_ordered counts for different ads.
- Decision: ok. The full $125 goes to ad_11 in scope_463. The ad is eligible, the amount equals the scope cap, the secondary limit has a confirmed pass, and ad_11 has the highest confirmed output per dollar. Monterrey is correctly excluded as ineligible. The plan matches the naive reference, and no question-specific rule changes that result. The rationale addresses the discrepancy.

### case_273: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Plan uses the case brief and scopes. All cited records were visible before 2026-12-20. Reference delivery_2128 is correctly identified as funnel-only with a partial or incomplete final day. No ad limits apply, and no creative claim is made, so no creative inspection was needed. Citations match their claims.
- Reasoning: ok. Recomputed net value: ad_50 is 288×26−2037.12 = 5450.88 and ad_51 is 224×26−2037.12 = 3786.88. Late-delivery rates are 32/720 = 4.44% and 48/736 = 6.52%, both within 8%. Delivery_2128 has no retained-order outcome or late-delivery rate, so it is correctly rejected as a benchmark. The rationale does not mention that ineligible delivery_2127 looks stronger (5.36 per order).
- Decision: ok. All $125 goes to ad_50 in eligible scope_1199. It is within the $125 scope cap, has the best confirmed net value and passes the secondary limit. Ineligible scopes 1198 and 1200 are unfunded. The allocation matches the naive reference, which is correct because no special rule changes it. The benchmark question is answered.

### case_274: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent used get_case, which covers the brief, all three scopes and delivery_2132. Every cited record was visible before the 2026-01-31 cutoff, and no measurement_definition note overrides any row. Neither scope has ad limits, and no creative claims are made, so skipping inspection is fine. The cited source IDs match their claims.
- Reasoning: ok. Recomputed: ad_01 costs 504.15/80 = $6.30 per request with 9.09% rejection (20/220). ad_05 costs 504.15/60 = $8.40 with 9.23% rejection (30/325). delivery_2132 reports only outbound clicks, so it has no confirmed requests and no rejection rate. Its apparent strength (2.94% CTR vs 1.74%) is a funnel metric, so it is correctly rejected as a benchmark.
- Decision: ok. The plan puts $120 on ad_01 in scope_1202, the cheapest confirmed option, and stays within the scope cap and budget. ad_01 passes the 12% limit. Ineligible scopes 1201 and 1203 are unfunded. The plan matches the naive reference, which is correct here because no special rule changes it. The rationale answers both the benchmark question and the spend question.

### case_275: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → inspect_creative → inspect_creative → get_peer_evidence → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, peer evidence and Greater London/West Midlands scopes. It inspected ad_75, ad_76, ad_77 and ad_78 before making image claims. All cited records were visible before the cutoff. Citations match their claims. The undelivered Renault variants (ad_79, ad_80, ad_168, ad_169) were not cited, though they reuse the inspected images.
- Reasoning: ok. Recomputed: ad_76 costs $120/19 = $6.32 per drive with a 13.64% no-show rate (3/22), which passes. ad_75 costs $10.00 with 33.33% (6/18), which fails. Ford results are correctly not used as a benchmark. The borrowed working-scene detail comes from the inspected ad_78. The phrase 'cheaper to skip' is awkward wording but not wrong.
- Decision: ok. The plan funds only ad_76 in eligible scope_257 at the $130 cap and leaves $25 unallocated. West Midlands is excluded as ineligible. This matches the naive reference, which is correct here. The creative brief (image, headline, CTA, no unconfirmed offers) and the spend recommendation are given separately, as asked.

### case_276: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes. All records were visible before 2026-08-21, and none carry measurement_definition notes. It inspected ad_46 and ad_47, which is enough to support the creative claims and the approval condition. Cited source IDs match the claims. ad_49 shares the build creative, but its scope_1205 is ineligible.
- Reasoning: ok. Recomputed: ad_46 costs 400.56/90 = $4.45 per download, with 18/360 = 5.00% failed delivery. ad_47 costs $4.45 per download, with 18/294 = 6.12%. The proposed test varies only the audience callout in the opening line and lists what is held fixed. Its decision rule covers both metrics. No prices or dates were given, so no cost or timing arithmetic was needed.
- Decision: ok. ad_46 is the only eligible ad carrying the required AI factory build and infrastructure message, and it passes the 8% limit. The full $120 stays within the scope_1204 cap. The plan matches the naive reference, which is correct here. It says what to keep visible and answers the sizing-audience question with a test outside today's allocation.

### case_277: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned all records; everything used was visible by 2026-11-15. Cited IDs fit their claims: outcome-report_4486/4488, secondary-report_2182/2183, delivery_2139 and outcome-report_4492. No measurement_definition note changes the controlling rows, and there are no ad limits. No creative claim is made, so no inspection was needed.
- Reasoning: ok. Recomputed in scope_1207: ad_139 is 432.90/96 = 4.509 with 24/228 = 10.53% failures; ad_140 is 432.90/72 = 6.0125 with 36/384 = 9.375%. Both are within the 12% limit. delivery_2139 reports only 1,764 outbound clicks and has no qualifying outcome or failure rate, so it cannot serve as a benchmark. No comparison or test is proposed.
- Decision: ok. Funds the lowest-cost eligible ad, ad_139 in scope_1207, with $130. That respects the scope cap and the budget, and the secondary limit is confirmed met. The plan correctly excludes ineligible scope_1206 (delivery_2139) and scope_1208 ($3.27/outcome). It matches the naive reference, which is correct here, and it answers the benchmark question.

### case_281: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Used the brief, scope_469/470, and in-force ad-limit_100 ($62 for ad_136). For ad_135, outcome-report_2125 (final, reconciled, visible at as_of) correctly controls over pending 2124 and the dashboard placeholder 2128. The creative was inspected before footage was referenced. Citations match claims. submit_plan was called twice, which is harmless.
- Reasoning: ok. ad_136: 522.84/44 = $11.88; failure rate 36/344 = 10.47%. ad_135: 0 settled reviews, failure rate 52/512 = 10.16%. The test varies only the copy line (ad_185 vs ad_135), lists held-fixed elements and has a decision rule on both metrics. Minor issue: the reason implies ad_136's 44 reviews came from its copy, but ad_136 also differs in video and CTA.
- Decision: ok. Funds ad_136 in eligible scope_469 at its $62 limit; secondary limit confirmed passing. Leaves $63 unallocated and funds nothing in ineligible scope_470. The ad_135 test is recommended because the settled count is zero, per the account note. Matches the naive reference, which is correct here. Answers both the commit and test questions.

### case_282: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan uses the correct scope_471, in-force ad limits 746 and 748, and the cutoff-visible outcome reports 2130 and 2132. It correctly ignores after-cutoff report 2133 and limit 747. Secondary reports 1100 and 1101 are visible, and Dubai scope_472 is excluded. No creative claims are made, so no inspection was needed.
- Reasoning: ok. Recomputed. ad_33: floor(150×196/904.12)=32 orders, 32×(6.00−0.65)−150=$21.20. ad_34: floor(150×154/904.12)=25 orders, 25×(9.40−0.65)−150=$68.75. Return rates are 7.63% and 7.25%, both within the 10% limit.
- Decision: ok. The plan funds one full-budget reservation, ad_34 at $150, within the scope cap and ad limit, and it passes the secondary limit. The naive reference picks ad_33 because it projects more orders. Under the net-value rule, ad_34's higher signed contribution gives $68.75 against $21.20, so the plan is right. The rationale answers the question asked.

### case_283: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case, peer evidence and an inspection of ad_44. Cited IDs match the controlling visible reports (4494/2185, 4496/2186). The delivery_2143 and outcome-report_4501 figures are not in the pack, so I could not verify them or their visibility at the cutoff. The trace note is a false flag: ad_44 was inspected, but ad_variant_id is null.
- Reasoning: ok. Recomputed 1349.4/195 = 6.92, 1349.4/143 = 9.44, 39/507 = 7.69% and 45/567 = 7.94%. All match. The Pixel engagement target is correctly rejected because its goal (demo completion) differs and it has no return-rate data. The creative idea traces to an inspected detail, the 'You're glowing' bubble.
- Decision: ok. USD 160 to ad_41 in scope_1210 is the lowest cost per retained order, passes the <=10% return limit, and stays within the cap and budget. scope_1211 is ineligible. Matches the naive reference, which is correct here because no special rules apply. The rationale answers both the Pixel question and the spend question.
- Trace notes: creative recommendation for None cites a timestamp but the creative was not inspected

### case_285: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and all three scopes. Every record was visible before 2026-06-21. No measurement_definition note moves control to another row, and no ad limits or creative conditions exist, so skipping inspect_creative is acceptable. Citations are correct: 4503/2188 for ad_123, 4505/2189 for ad_124, and 4509 for the clicks-only reference extract.
- Reasoning: ok. Recomputed: ad_123 is 190×42−817.8 = 7162.2 with returns of 17/374 = 4.55%. ad_124 is 150×42−817.8 = 5482.2 with returns of 28/441 = 6.35%. Both meet the ≤8% limit. delivery_2147 is correctly rejected as a benchmark: it is ineligible, from May, and reports only 3,360 outbound clicks with no retained orders or return rate. The plan makes no creative claims.
- Decision: ok. Net value favours ad_123 in eligible scope_1213. Its return rate passes the limit. USD 155 equals both the budget and the scope cap. The allocation matches the naive reference, which is correct here because no special rule changes the choice. The rationale answers both the benchmark question and where to spend. Delivery_2146 is cited as not fundable but is not discussed in the rationale.

### case_287: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case with get_case and covered all four scopes. It used only records visible at the cutoff, and no measurement_definition note displaces the controlling rows. It cited delivery_2151's funnel-only rows, including the partial final day. No ad limits apply and no creative claim is made. Citations match the claims.
- Reasoning: ok. Recomputed: 331.12/60 = 5.52 and 331.12/44 = 7.53. Invalid code rates: 12/160 = 7.5% and 19/247 = 7.69%, both within the 10% limit. delivery_2151 has no purchase or code-rate rows, so it is not a benchmark. The stronger 3.90 per purchase (delivery_2150) is in ineligible scope_1218 and is correctly excluded.
- Decision: ok. The full USD 150 goes to the lowest-cost eligible scope, scope_1216, which passes the code-rate limit. This exactly meets its 150 cap and the budget. The plan matches the naive reference, which is correct here because no special rule changes the choice. The rationale answers both the benchmark question and the spend question.

### case_288: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and all three scopes. Every cited record was visible by 2026-03-15. The delivery_2152 outcome report (dated 03-12) closes the seven-day window from 03-04. delivery_2155 is correctly read as funnel-only data with a partial final day. No creative claim was made, so inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed values match. ad_28: 566.5/105 = 5.395 USD and 15/225 = 6.67%. ad_29: 566.5/85 = 6.665 USD and 20/300 = 6.67%. delivery_2154 is 4.30 USD per household, but it is a different market in an ineligible scope. The plan does not credit any single element for the ad_28 vs ad_29 difference, which is right because creative, copy and CTA all differ.
- Decision: ok. Cost-per-outcome objective is followed. ad_28 in eligible scope_1220 is the best confirmed option and passes the 10% transfer limit. The 145 USD fits the scope cap and the budget. The plan rightly rejects the reference extract delivery_2155 and the stronger Houston result as benchmarks. The allocation matches the naive reference, which is correct here.

### case_289: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. Case retrieved and all scopes covered. All records are visible before the 2026-10-09 cutoff. No measurement_definition notes override any snapshot, and no ad limits exist. The plan makes no creative claim, so skipping inspection is fine. Cited IDs match their claims. submit_plan was called twice, which is harmless.
- Reasoning: ok. Recomputed: ad_136/scope_822 is 298.44/96 = 3.109 with 32/340 = 9.41% failures. ad_135/scope_822 is 6.78 at 9.84%. scope_821 is 3.73 and 6.22. Rationale errs in calling scope_821 'cheaper'; its best is 3.73, above 3.11. It also attributes 6.78 to 'other placements'. The real breakdown is ad × device interaction, which it only partly states.
- Decision: ok. Only scope_822 is fundable: scope_821 has a 0 cap and scope_823 is ineligible. ad_136 has the lowest cost per review there and passes 9.41% ≤ 12%. Allocating 125 to it uses the cap and budget exactly. Matches the naive reference, which is correct because the question adds no extra rules.

### case_290: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case retrieved the brief and both eligible scopes. All cited reports are visible and have no measurement_definition overrides. The in-force limits are correct: ad-limit_253 sets ad_127 to $0 and ad-limit_255 caps ad_128 at $80. Ad-limit_252 is superseded and 254 takes effect after the deadline. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_127 costs 1167.48/216 = $5.405 per retained order, with 27/423 = 6.38% substitution. ad_128 costs 1167.48/162 = $7.207, with 88/1160 = 7.59%. Both are confirmed and within the 10% limit. The plan correctly cuts ad_127 to $0 because its $160 release starts 2026-05-11, after the 2026-05-10 deadline.
- Decision: ok. The plan funds only ad_128 at its $80 in-force ceiling, which is within the $160 scope cap and budget, with a confirmed secondary pass. The remaining $80 is correctly left unallocated. This matches the naive reference, which is right here. The rationale answers usable spend before the cutoff: $80. The duplicate submit_plan call is immaterial.

### case_291: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Used visible records only: outcome-report_2143 and 2145, secondary-report_1106 and 1107, and in-force limits 761 and 763. It correctly ignored after-cutoff report_2146 (198) and limit_762 ($7.45). Ineligible scope_476 was excluded. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed. ad_127: floor(160×308/1059.52)=46; 46×4.55−160=$49.30. ad_128: floor(160×242/1059.52)=36; 36×6.90−160=$88.40. Substitution rates are 7.69% and 7.46%, both settled and within the 10% limit. Arithmetic matches the plan.
- Decision: ok. Funds exactly one reservation, ad_128 in scope_475, for $160, within the scope cap and ad limit. It has the higher positive net value and passes the secondary limit. The naive reference picks ad_127 for more outcomes but ignores its lower signed contribution, so the plan is correct.

### case_293: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Used the case scopes 291 and 292 and the in-force ad-limit_16 ($62); the superseded and after-cutoff limits were correctly ignored. All reports were visible. No creative claim required inspection. Including ad_12/scope_291 history (delivery_758) is extraneous but correctly labelled.
- Reasoning: ok. Options: both standalones give $120, 20 orders, 4/40 = 10%. The bundle gives $100, 17 orders, 2/30 = 6.67%. Overlap rules out bundle plus standalone. Combined rollout rate 10% ≤ 10% passes. Arithmetic is correct. Per-ad 15% shown for Seattle is consistent with the rollout-level rule. A rollout-level metric row would help.
- Decision: ok. Both standalones fit caps: Seattle $60 ≤ $62 ad limit and ≤ $80 scope cap; Boston $60 ≤ $64, with no ad limit. They maximize orders, 20 vs 17, within $120. The naive 62/58 split ignores fixed, non-proratable options and is wrong. The rationale states counts and the chosen option.

### case_294: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and brief, and every cited record was visible at the cutoff. No measurement_definition overrides apply. scope_150 has no ad limit rows, so it is approved up to its $145 cap. It inspected ad_152 before making the image claim; ad_28 uses the same still, which the test held fixed. Citations match the claims. Minor issue: submit_plan was called twice.
- Reasoning: ok. The recomputed numbers match: $621.54/78 = $7.97, $621.54/162 = $3.84, 21/245 = 8.57% and 33/381 = 8.66%, so both arms are within the 10% limit. Both arms are reported on both metrics. The plan correctly declines to credit a single edit because the opening line and CTA changed together. The proposed CTA-only follow-up has no decision rule or held-fixed list, but it is unfunded.
- Decision: ok. It funds ad_152 in scope_150 with $145, the only eligible scope, within its cap and with a confirmed secondary pass. This matches the naive reference, which is correct here. It answers both parts of the question: no single-edit claim, and Houston is ineligible, so the result can only be repeated in DFW.

### case_295: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. All records were visible at the cutoff, and no measurement_definition notes change the controlling snapshot. No ad limits apply, and no creative claim needed inspection. Citations match the claims. Delivery_1588 and scope_830 deliveries are not cited but are not needed for the decision.
- Reasoning: ok. Recomputed: ad_01/scope_828 is 441.21/119 = $3.71 with 77/833 = 9.24% rejection. Ad_05/scope_828 is 441.21/63 = $7.00 with 9.59%. Both use confirmed_eligible_kit_request, not kit_request_started, so fulfillment counting is correct. The rationale misses that pooled by ad, ad_05 looks cheaper (~$4.15 vs ~$6.54), so the per-scope breakdown is what reverses the ranking.
- Decision: ok. The full $120 goes to ad_01 in scope_828, the only eligible scope, within its $120 cap. It is the cheapest eligible placement and has a confirmed secondary pass at 9.24% ≤ 12%. This matches the naive reference, and no question-specific rule changes it. The phrase 'nothing is left unallocated' is awkward but correct.

### case_296: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan used the case, scope_1402 and both visible deliveries with their success-event outcome reports (5040, 5042) and return-rate reports (2413, 2414). No measurement_definition notes override any row, and there are no ad limits. Contribution terms were effective 2026-06-16, before the 2026-06-17 cutoff. No creative claim needed inspection. Citations are correct.
- Reasoning: ok. Recomputed: ad_123 is 240×18−1090.08 = 3229.92 (net $2.96 per spend dollar). ad_124 is 192×25−1090.08 = 3709.92 (net $3.40 per spend dollar). Return rates are 48/936 = 5.13% and 28/672 = 4.17%, both within the 8% limit. The plan correctly uses signed per-unit contribution rather than raw order volume.
- Decision: ok. The full $155 goes to ad_124 (QuietComfort Headphones), within the scope cap and budget, and it passes the secondary limit. The naive reference picks ad_123 on order volume. The question requires signed per-unit contribution, under which ad_124 yields more net value per dollar. The plan names the product that should lead, which is what was asked.

### case_297: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every visible report. No measurement_definition notes or ad limits apply. The plan used the success-event outcome reports (retained orders), not the funnel 'order placed' rows. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. The figures recompute correctly. In scope_831, ad_127 costs 1494.22/238 = 6.28 and ad_128 costs 1494.22/126 = 11.86. Substitution is 154/1876 = 8.21% and 84/1176 = 7.14%, both within 10%. The claim 'on mobile ad_127 beats ad_128' is too broad: on Midwest mobile Android (scope_833), ad_128 is cheaper (6.95 vs 14.23). The accurate statement is Northeast iOS.
- Decision: ok. The cheapest eligible placement with cap room and a confirmed secondary pass is ad_127 in scope_831. It gets USD 160, matching the scope cap and budget. scope_832 is closed and scope_833 is ineligible. The plan matches the naive reference, which is correct because the question adds no special rules. The rationale names the breakdown (device/scope × ad).

### case_298: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, scope_477 and both deliveries. The plan used only visible records and cited the right IDs: outcome-report_2151, secondary-report_1110, ad-limit_101 (in force 2026-05-12), and pending outcome-report_2152. It ignored the after-cutoff outcome-report_2153. No creative claims were made, so no inspection was needed.
- Reasoning: ok. ad_34 cost per outcome is 115.66/13 = $8.897, return rate 8/100 = 8.0%, both correct and confirmed. ad_33 is correctly pending, since it settles 2026-05-16, after the 2026-05-15 deadline. Its return rate 8/108 = 7.41% is right. The 11-outcome minimum is met by ad_34's 13.
- Decision: ok. $75 to ad_34 in scope_477 matches the in-force ad limit, and the secondary limit is confirmed passing. ad_33 gets nothing because its outcomes are not confirmed by the deadline. $75 is correctly left unallocated. The rationale directly answers that only $75 of the $150 can be committed today. The plan matches the naive reference, which is correct here.

### case_299: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief and both deliveries in scope_478. Every report was visible at the cutoff, none had a measurement_definition note, and no ad limits applied. Creative inspection was not needed because the plan makes no creative claims. Citations are correct, and scope_479 is properly noted as ineligible.
- Reasoning: ok. Recomputed: ad_135 costs 688.24/154 = $4.469 per outcome with a failure rate of 54/450 = 12.0%, which meets the <=12% limit. ad_136 costs 688.24/119 = $5.784 per outcome with a rate of 49/490 = 10.0%. Both arms are reported on both metrics, and the stated values match the recomputation.
- Decision: ok. The plan gives $125 to ad_135 in scope_478, the lowest-cost option that passes the secondary limit. This is within the $125 scope cap and the budget. ad_135 sits exactly at the 12% limit, which is allowed under <=. The plan matches the naive reference, which is correct because the question adds no special rules.

### case_300: pass
- Steps: get_case → query_performance → get_peer_evidence → inspect_creative → inspect_creative → allocate → submit_plan
- Evidence: ok. The plan uses the case, the eligible scope_1223 and the ineligible scope_1224, all visible at the cutoff. It queried delivery_2159 as the reference extract and inspected the peer creatives ad_109 and ad_110 before citing the headline. Controlling reports 4529/4531 and secondary reports 2197/2198 are cited correctly. No ad limits apply.
- Reasoning: ok. Recomputed: ad_107 costs 470.28/108 = 4.354 per checkout and ad_108 costs 470.28/84 = 5.599. Misrouting is 0/210 and 0/276, both within 2%. The Square engagement figure is correctly rejected: different outcome, 14-day window including reactions, versus Stripe's 7-day outbound clicks (Oct 8-14). The peer idea comes from the inspected ad_109 image.
- Decision: ok. Funding ad_107 in scope_1223 with USD 140 picks the lowest cost per outcome, stays within the scope cap and budget, and has a confirmed secondary pass. The ineligible scope_1224 is excluded. The plan matches the naive reference, which is correct here. The rationale answers the engagement-target question, the spend question and the peer-idea request.

### case_302: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Used the case, scope_229, deliveries 678 and 679, outcome reports 1412 and 1414, and secondary reports 773 and 774, all visible at the cutoff. The post-cutoff secondary-report_775 was correctly ignored. The 'same footage' claim rests on the ad_181 frames plus the identical media_path and the held-fixed media asset.
- Reasoning: ok. 896.07/84 = $10.67 and 896.07/147 = $6.10 are correct. Return rate 55/590 = 9.32%. ad_181's return rate is pending until 2026-07-21, after the 2026-07-20 deadline. Both arms are reported on both metrics. Crediting the caption line is valid because the randomized design varies only that line.
- Decision: ok. The full $150 goes to ad_117 in scope_229, within the scope cap and budget, with a confirmed return-rate pass. Unconfirmed ad_181 and ineligible Florida get nothing. The plan answers the question directly: the edit cannot be applied before the next flight. It matches the naive reference, which is correct here.

### case_303: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, both Mumbai units and ineligible Delhi NCR. Used in-force limits 668/671 dated 2026-05-14, not superseded 667/670 or after-cutoff 669/672. Inspected creative for ad_33 and ad_34 before making card claims. All records were visible, no measurement_definition notes apply, and citations match their claims.
- Reasoning: ok. ad_33: 495.46/112 = $4.4238 and 28/350 = 8.0%, which passes. ad_34: $4.4238 and 28/371 = 7.55%. The card 1 multi-colour and card 3 dark-red in-hand claims come from inspection. The plan correctly reads 668 as requiring the gallery opening on the colour card and 671 as excluding the stand-alone tile.
- Decision: ok. $150 to ad_33 in scope_1225 is within the scope and ad caps, passes the return limit, and matches the naive reference. Answers the question: use the existing gallery, colours first. All 8 cards stay, opening on the multi-colour card with the dark-red in-hand card later. Retire the ad_34 single tile. The duplicate submit_plan call is immaterial.

### case_304: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_124's creative, which the approval condition requires. Every cited report is visible at the cutoff, and none has a measurement_definition note. scope_1227 has no ad limits, so its $155 cap governs. ad_123 is excluded on its copy and media path, both clearly Sport Open Earbuds. Citations match the claims.
- Reasoning: ok. Recomputed: ad_124 nets 84×42−395.22 = $3,132.78 with returns of 15/310 = 4.84%. ad_123 nets the same with 18/360 = 5.0%. The proposed test varies only message order, lists what is held fixed, and has a decision rule on both metrics. It correctly says availability-first is untested and puts no money on it.
- Decision: ok. $155 goes to ad_124 in eligible scope_1227, within its cap and the budget, with a confirmed pass on returns. The naive reference funds ad_123, but that open-earbuds ad fails the QuietComfort approval condition, so the plan is right. ad_126 sits in ineligible scope_1228. The rationale says what to keep visible and answers the availability question.

### case_305: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, inspected both served creatives, and used the in-force limits 891/892, not the superseded or after-cutoff rows. It used the final deduplicated pilot counts 5258/5259 (49 and 36) instead of the earlier 119s, plus the visible secondary reports. Citations match their claims. It called submit_plan twice, which is harmless.
- Reasoning: ok. Recomputed: 689.43/49 = $14.07 and 689.43/36 = $19.15; 42/476 = 8.82% and 35/357 = 9.80%. Both arms are reported on both metrics. Copy and CTA are identical, so only the image changed, and no single element is credited. The proposed test varies only the caption, keeps everything else fixed and has a two-metric rule. Saying 'no re-clearance needed' is slightly strong, since 891 approves the delivered caption.
- Decision: ok. Only scope_1229 is eligible, and $120 fits its cap and the ad_213 limit. ad_213 has the required headline, a model-check caption, no tilt visual and confirmed 8.82% ≤ 12%. ad_212 is correctly barred as the tilt visual. Chicago is unfunded. The plan matches the naive reference, which is correct here because the cleared ad is also the cheapest.

### case_306: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every delivery, and all records were visible by 2026-09-19. No measurement_definition note overrides any row, and there are no ad limits. The plan makes no creative claim, so no inspection was needed. The cited IDs (delivery_2172, outcome-report_4556/4558, secondary-report_2209/2210) match the claims.
- Reasoning: ok. Recomputed: ad_63 costs 1292.20/266 = USD 4.858 per open with 14/546 = 2.56% rejection. ad_64 costs 1292.20/210 = USD 6.153 with 14/672 = 2.08%. Both pass the 5% limit. delivery_2172 correctly has only 4,900 outbound clicks, with no opens or rejection data, so its higher CTR (5.49%) cannot benchmark cost per open.
- Decision: ok. The plan funds the cheapest confirmed option, ad_63 in eligible scope_1232, with USD 140, equal to the budget and scope cap. Its secondary metric is confirmed passing. The plan answers the benchmark question: delivery_2172 is not usable. It also rightly excludes delivery_2171 (an ineligible Android scope in another region). This matches the naive reference, which is correct here.

### case_307: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan uses the eligible scope_480, the in-force signed limits (716 at $75, 718 at $151) and the visible outcome reports 2161 and 2163. It correctly excludes the after-cutoff report 2164 (90) and the superseded $81 quote. Secondary reports 1114 and 1115 are visible and confirmed. No creative claim needed inspection. Citations fit the claims.
- Reasoning: ok. Recomputed: ad_41 gives 75/1041.5×190 = 13.68, so 13. ad_42 gives 151/1041.5×130 = 18.85, so 18. Return rates are 7.63% and 7.41%, both within the 10% limit. Minor gap: the primary 'value' field shows the historical counts (130/190) rather than the projected block outcomes (18/13).
- Decision: ok. The plan books one complete $151 ad_42 block, which projects more kept orders. It is within the $160 scope cap and budget, and the $9 remainder is left unallocated. The naive reference books both blocks and partially funds ad_42 at $85. That breaks the 'at most one' and 'no partial blocks' rules, so the plan is right. The rationale answers the ask: 18.

### case_308: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and Texas scope_482. It used in-force signed limits ad-limit_734 ($112) and ad-limit_736 ($55) and ignored superseded ad-limit_735. It took the controlling signed review outcome-report_2171 (70), which replaces the cumulative 140. It excluded ineligible Sydney scope_483. Creative inspection was not needed.
- Reasoning: ok. Recomputed: ad_131 is 112/617.33×70 = 12.70, floored to 12. ad_132 is 55/617.33×98 = 8.73, floored to 8. Failure rates are 16/202 = 7.92% and 30/426 = 7.04%, both settled and confirmed at or under 10%. Both blocks are reported on both metrics.
- Decision: ok. Booking only the ad_131 block at its signed $112, with $8 unallocated, obeys the at-most-one, no-partial and scope-cap rules and maximizes projected outcomes. The naive reference splits $55 + $65, which breaks block indivisibility and the at-most-one rule. The plan is correct and answers the question.

### case_309: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case covered the brief, both scopes and the deliveries. All cited reports were visible before 2026-11-08 and have no measurement_definition notes. No ad limits exist, so scope_484 is approved up to its $155 cap. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_37 costs 1450.96/266 = $5.45 with 126/1400 = 9.0% invalid, which fails the 8% limit. ad_38 costs 1450.96/196 = $7.40 with 84/1400 = 6.0%, which passes. Primary and secondary values match the controlling reports.
- Decision: ok. ad_37 is cheaper but fails the secondary limit, and its scope_485 result is ineligible. ad_38 is the only eligible ad that passes, so $155 to ad_38 in scope_484 fits the cap and budget. The rationale names the creative, as asked. The plan matches the naive reference, which is correct here.

### case_311: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, scope_486, ad-limit_102 (in force, $60), and both deliveries. The plan uses only visible records. It correctly treats outcome-report_2183 as controlling and pending, and ignores the after-cutoff report_2184. No creative claims were made, so no inspection was needed. Citations match their claims.
- Reasoning: ok. ad_132: $104.70 / 10 = $10.47 per outcome. Its failure rate is 7/86 = 8.14%, within the 10% limit. ad_131 has a confirmed 7.28% failure rate, but its primary is pending until 08-29, after the 08-28 deadline. ad_132 clears the 8-outcome minimum. All values were recomputed from the correct records.
- Decision: ok. $60 to ad_132 matches the in-force ad limit and sits within the $120 scope cap. ad_131 is correctly unfunded: no confirmed outcomes by the deadline. Leaving $60 unallocated is right. The plan matches the naive reference, and no question-specific rule changes it. The rationale directly answers the question: no, only $60 can be committed today.

### case_312: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case supplied the brief, both eligible scopes, their deliveries and reports, all visible before 2026-12-17. The plan uses the in-force limits (ad-limit_269 at 145, ad-limit_271 at 72) and correctly ignores superseded 268 and not-yet-effective 270. No measurement_definition notes override any snapshot. No creative claim, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_67 is 941.05/198 = 4.7528 per order and 44/792 = 5.56% cancellations. ad_68 is 941.05/132 = 7.1292 and 44/693 = 6.35%. Both pass the 8% limit. There is no comparison or proposed test, so no further reasoning is required.
- Decision: ok. The objective is cost per outcome. ad_67/scope_838 is cheapest, passes the secondary limit, and its in-force cap of 145 equals the budget, so the full 145 goes there with 0 unallocated. ad_68 rightly gets nothing. The plan matches the naive reference, which is correct here because no special rules apply. The rationale answers the usable-spend question.

### case_313: pass
- Steps: get_case → allocate → inspect_creative → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes, the in-force limits (ad-limit_530 at $95, ad-limit_531 at $90) and the visible outcome and secondary reports. It ignored the superseded and not-yet-effective limits. No measurement_definition notes override any report. It inspected ad_170 and ad_81 before making the creative claim. Citations match the claims.
- Reasoning: ok. Recomputed cost per order: ad_81 1321.46/322=$4.10, ad_84 $3.04, ad_82 $5.90. Substitution rates are 6.67%, 14.95% (fails) and 7.89%. The proposed test varies one element, lists what is held fixed, and has a decision rule on both metrics. ad_170 adds a leading ZIP line rather than purely reordering. The plan says so, a minor caveat. No prices were given, so no cost math was needed.
- Decision: ok. ad_81 gets $95, its in-force limit and within the $160 Atlanta cap. ad_82 gets $65, within its $90 limit and $100 cap. ad_84 is excluded because it fails the substitution limit. The plan says the pending test does not affect today's spend and allocates no test money. It matches the naive reference, which is correct here.

### case_314: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief and all scopes. Every record was visible before 2026-11-15. No scope has ad limits, and no creative claim needed inspection. Citations fit: delivery_2176 and its partial-export rows (4570, 4571), and outcome-report_4564/4566 with secondary-report_2212/2213 for scope_1235.
- Reasoning: ok. Recomputed: ad_139 costs 290.04/64 = 4.53 and fails 16/152 = 10.53%. ad_140 costs 290.04/48 = 6.04 and fails 21/224 = 9.38%. delivery_2176 has only funnel sessions with a partial final day and no qualifying outcomes, so it is correctly rejected as a benchmark. No comparison or test was proposed.
- Decision: ok. USD 130 goes to ad_139 in eligible scope_1235: the lowest cost per outcome, within the cap and budget, and a confirmed secondary pass. Ineligible scopes 1234 and 1236 get nothing. The plan matches the naive reference, which is correct here because no special rules change the choice. The benchmark question is answered directly.

### case_315: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The brief, scope_487, ad-limit_103 and all visible reports were used. The pending row outcome-report_2188 was correctly set aside for the final reconciled outcome-report_2189 (20). The cited IDs match their claims. No creative claims were made, so no creative inspection was needed.
- Reasoning: ok. ad_117: 85.12/20 = $4.256 per retained order, return rate 2/28 = 7.14%. ad_118: 85.12/11 = $7.74, return rate 4/50 = 8.0%. Both meet the ≤10% limit. ad_117 has 20 confirmed outcomes, above the 9-outcome threshold, so it is proven.
- Decision: ok. The full $150 goes to ad_117, the lowest cost per outcome. This is within the $150 scope cap, and ad_117 has no ad limit; the $75 limit applies only to ad_118. The return-rate pass is confirmed. The rationale answers yes, and the plan matches the naive reference, which is correct here.

### case_316: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all four scopes. Every record used was visible at the cutoff, and no measurement_definition notes override any row. No ad limits apply. The plan makes no creative claim, so inspecting the creative was not needed. Citations match the claims. The ineligible scope_842 was cited without its delivery or report IDs, which is minor.
- Reasoning: ok. Recomputed values match the plan: 269.55/115=2.344, 269.55/75=3.594, 269.55/105=2.567. Failure rates are 6.35%, 5.56% and 5.00%, all within 8%. The plan correctly uses confirmed intended downloads rather than guide_form_submitted counts, though it never says that form submissions would mislead. The device/country breakdown is supported by the ad_24 mobile-versus-desktop contrast.
- Decision: ok. The full $140 goes to ad_25 in scope_843. That is the lowest-cost eligible open scope with a confirmed secondary pass, and $140 is within its cap and the budget. scope_840 has a zero cap and scope_842 is ineligible. The plan matches the naive reference, which is correct here because no special rules apply.

### case_317: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Retrieved case, brief and both scopes. All records are visible before the 2026-03-14 cutoff, and the 7-day windows closed before reporting. No measurement_definition overrides apply. Scope_148 has no ad limits, so it is approved to its USD 145 cap. ad_151 was inspected; ad_28 shares the same still. Citations match the claims.
- Reasoning: ok. Recomputed: 475.56/108=4.4033 and 475.56/52=9.1454. Failure rates are 44/504=8.73% and 24/280=8.57%. Both arms are reported on both metrics. The randomized test held media, body, CTA (Shop Now), audience, date and spend fixed, so crediting the opening line is valid. The result is single-day DFW iOS only; the plan doesn't state that limit, but it isn't material.
- Decision: ok. USD 145 to ad_151 in scope_148 equals the cap and the budget, and the secondary limit is a confirmed pass. Houston (scope_149) is ineligible and correctly excluded. ad_29 is correctly not treated as a repeat. The plan answers both the claim and the repeat question. It matches the naive reference, which is right here.

### case_318: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, and the A/B record. All cited reports were visible before 2026-11-07, with no measurement_definition notes or ad limits. Source IDs match their claims. Creative inspection was not needed: both arms share one media asset and differ only in copy.
- Reasoning: ok. Recomputed: ad_154 costs 574.98/150 = $3.83 at 6.90% invalid (48/696); ad_37 costs $8.71 at 7.02% (32/456). Both arms are reported on both metrics. The test was randomized and held media, CTA, body copy and spend fixed, so crediting the added opening line is justified. The claim is properly limited to that California segment.
- Decision: ok. The full $155 goes to ad_154 in scope_156, the only eligible scope, equal to its cap. Secondary pass is confirmed and there are no ad limits. scope_157 is correctly excluded as ineligible, which answers where the edit can be repeated. The plan matches the naive reference, which is correct here.

### case_319: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes and the in-force limits: ad-limit_534 ($92) and ad-limit_535 ($88). It correctly ignored the superseded ad-limit_533 and the not-yet-effective ad-limit_536. It inspected both ad_37 and ad_154 before making copy/image claims. All reports were visible at the cutoff, none carry measurement_definition notes, and citations match the claims.
- Reasoning: ok. Recomputed: ad_37 1084.09/133=$8.15 and 6.25%; ad_38 $12.91 and 5.59%; ad_154 $5.74 and 13.40% (fails). The test varies one copy line, which inspection confirms, and holds image, CTA, scope and budget fixed. Its decision rule covers both metrics. No prices or date were given, so omitting cost and timing is correct.
- Decision: ok. The cheapest passing ad, ad_37, is funded to its $92 in-force limit. The remaining $63 goes to ad_38, under its $88 limit. ad_154 is excluded for failing the secondary limit. Total is $155, within scope caps, and matches the naive reference, which is correct here. The rationale says the unapproved test does not change today's spend.

### case_320: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both eligible scopes. It used the in-force limits ad-limit_538 ($55) and ad-limit_539 ($85), and correctly set aside superseded 537 and not-yet-effective 540. All reports were visible, with no measurement_definition overrides. It inspected the openings of ad_117 and ad_118, and its citations match its claims.
- Reasoning: ok. Recomputed values match: ad_117 $3.18 and 6.45%; ad_118 $4.66 and 6.67%; ad_121 $2.33 and 14.94%. The creative claim about ad_117 is supported by its inspection. The proposed test varies one element (first shot), lists what is held fixed, and gives a rule on both metrics. It correctly omits cost and timing because no prices or result date were given.
- Decision: ok. $55 + $85 = $140 stays within the limits and Florida's $130 cap. $10 is unallocated. ad_121 is excluded because it fails the return-rate limit. The plan says the test should not affect today's spend, which answers the question. It matches the naive reference. Minor: the rationale also cites 'no limit in force' for ad_121, which is not a valid exclusion reason by itself.

### case_322: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. All cited reports are visible before 2026-07-26 and none carries a measurement_definition note. Scope_488 has no ad limits. Creative inspection was not needed because the choice rests on reported metrics, not footage claims. Citations match the claims.
- Reasoning: ok. Recomputed: ad_102 costs 1002.10/231 = $4.338 per order with 70/875 = 8.0% cancellations. ad_101 costs 1002.10/176 = $5.694 with 54/900 = 6.0%. Both meet the <=8% limit, ad_102 exactly at it. The figures are correct and taken from the success-event reports, not the order_placed funnel counts.
- Decision: ok. The $135 goes to ad_102 in eligible scope_488, which is the cheapest per outcome, passes the secondary limit and fits the $135 scope cap and budget. Ineligible scope_489 is correctly excluded despite its lower CPA. The plan matches the naive reference, which is correct here. The rationale answers which creative earns the money.

### case_323: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and used only visible records. It cited the controlling signed reconciliations: outcome-report_2200 (13, replacing the 23 in 2197) for ad_01 and outcome-report_2199 (17) for ad_05. It treated the operational export 5211 as context only and cited both secondary reports. No creative claims were made, so no inspection was needed.
- Reasoning: ok. The numbers check out. ad_05 costs 111.83/17 = $6.58 per request; ad_01 costs 111.83/13 = $8.60. Rejection rates are 10/104 = 9.62% and 12/129 = 9.30%, both within the 12% limit. The dashboard's 27 is correctly excluded as a rolling 14-day count that includes repeat households and pending checks.
- Decision: ok. The plan funds ad_05 in eligible scope_490 at $120, which equals the scope cap and the budget. No ad limits apply. The naive reference picked ad_01 because it trusted the dashboard's 27; the plan is right to use the latest signed reconciliation (13). The rationale names the creative and the counts behind it.

### case_325: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all scopes. Cited records are visible and correct: delivery_2180 funnel rows, outcome-report_4573/4575 and secondary-report_2215/2216. No ad limits exist and no creative claims were made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_46 is 291.36/60 = $4.856 with 4/98 = 4.08% failed deliveries; ad_47 is $6.07 with 6.12%. delivery_2180 has only partial-day funnel sessions and no download or failure count, so it cannot be a benchmark. delivery_2179 is correctly treated as reference only, since it ran in an ineligible scope.
- Decision: ok. The full $120 goes to ad_46 in eligible scope_1238, within its $120 cap. ad_46 has the lowest confirmed cost per download and passes the ≤8% limit. The plan matches the naive reference, which is correct here. The rationale answers both the benchmark and the spend questions.

### case_326: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and both scopes, used only visible snapshots (no measurement_definition notes override them), and inspected ad_61's creative, which the placement condition depends on. Citations correctly map delivery_2182, outcome-report_4584 and secondary-report_2219 to ad_61. scope_1240 has no ad limit rows, so it is approved up to its $135 cap.
- Reasoning: ok. Recomputed: ad_61 costs 216.54/45 = $4.812 with 15/183 = 8.20% failures; ad_58 costs $4.812 with 9.68%. Both meet the 12% limit. Only ad_61 has scheduled-post preview wording plus the checklist. Minor gap: ad_162 and ad_163 ('check both publishing destinations') are not discussed, though neither was delivered.
- Decision: ok. Funding ad_61 with $135 in eligible scope_1240 is within cap and budget and passes the secondary limit. The naive pick, ad_58, lacks the required preview and checklist wording, so the plan is right. The rationale answers yes on pointing to the preview and both statuses, but this sits awkwardly with 'keep copy unchanged', since ad_61 does not mention both statuses.

### case_327: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan used the brief, scope_492, ad-limit_104 (in force, $60) and both deliveries. It cites only reports visible at the cutoff and does not use after-cutoff outcome-report_2207. It treats pending outcome-report_2206 as controlling for ad_85. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_86 costs 82.23/13 = $6.33 per outcome. Its failure rate is 6/73 = 8.22%, within the 10% limit. Its 13 outcomes clear the 11 minimum. ad_85 failure rate is 8/113 = 7.08%. Its outcome count is pending until 2026-11-21, after the 2026-11-20 deadline, so it cannot qualify in time.
- Decision: ok. Funds $60 to ad_86, capped by the in-force ad limit and within the $120 scope cap. ad_85 is correctly excluded because it has no confirmed outcomes before the deadline. $60 is left unallocated. Matches the naive reference, which is correct here. The rationale answers the question: only $60 can be committed today.

### case_328: pass_with_notes
- Steps: get_case → query_performance → query_performance → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan uses the correct scopes and only records visible at the cutoff. It applies in-force ad-limit_542 ($90) and limit_543 ($85), and excludes superseded limit_541 and not-yet-effective limit_544. Both creatives were inspected and the cited IDs match their claims. Minor: submit_plan was called twice.
- Reasoning: ok. Recomputed: ad_117 is $3.80 per order at 6.45% returns, ad_121 $2.78 at 14.94% (fails), ad_118 $5.57 at 6.67%. The test varies one element, lists held-fixed items and has a rule on both metrics. The claim that the getaway footage has an ear close-up is unverified, since only 0–6s was inspected.
- Decision: ok. ad_117 is cheapest among passing ads, so it gets its $90 limit; ad_118 gets $60, within its $85 limit and $130 scope cap. ad_121 is correctly excluded. The plan says the unapproved test does not change today's spend. It matches the naive reference, which is right here.

### case_329: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan cites the correct eligible scopes 493 and 494 and excludes ineligible scope_495. It uses visible reports 2209/2211 and 1135/1136. It correctly ignores after-cutoff report 2212 (reported 2026-05-22). Neither scope has an ad limit row, and no creative claim is made.
- Reasoning: ok. Recomputed: 335.76/120 = $2.798 and 335.76/84 = $3.997 per verified purchase; invalid code rates are 8.0% and 6.67%, both within 10%. The plan explains that directions taps are only a funnel step and that purchases need a valid unique code and a receipt.
- Decision: ok. The full $150 goes to ad_72 in scope_493, which has the lowest cost per outcome, a confirmed secondary pass, and a cap of exactly $150. This matches the naive reference. No question-specific rule changes the result, and the rationale answers both parts of the question.

### case_330: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both eligible scopes, both in-force ad limits, all three deliveries, the controlling outcome and secondary reports, and the deck row outcome-report_3397 with its measurement note. All records were visible at the cutoff. Citations match the claims. No creative inspection was needed because no footage claim drives the decision.
- Reasoning: ok. Recomputed: ad_21/848 905.5/140=$6.47 at 4.08%; ad_23/848 905.5/80=$11.32 at 5.26%; ad_23/849 962.1/50=$19.24 at 6.12%. Rejecting the deck's 140 for ad_23 is correct, since its records show 80+50=130. Attributing the 140 to ad_21 matches delivery_1613.
- Decision: ok. Greater London's shared $67 cap goes to the cheaper ad_21. West Midlands has no ad-limit row, so it is approved to its $35 cap, and ad_23 is the only creative with delivery there and passes the limit. $33 stays unallocated because there is no remaining room. This matches the naive reference, and no question rule changes it.

### case_331: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → inspect_creative → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes and the peer evidence, and inspected ad_91 and ad_88 before making copy claims. The controlling reports are cited correctly (4588/2221, 4590/2222). The delivery_2187 figures come from peer evidence that is not reproduced in the pack. Choosing the outbound-click report (2248) over 2696 matches the measurement_definition, so the comparison with ad_85 is like-for-like.
- Reasoning: ok. Recomputed values match: ad_85 costs 778.61/147 = 5.30 with 6.25% failure; ad_86 costs 6.54 with 6.90% failure; Meesho has 2.66% click rate vs 1.97%. Treating Meesho as an engagement-only benchmark is sound because it has no failure report. The test idea has one varied element and a held-fixed list. Its decision rule ('toward 2.66%') lacks an explicit threshold and ignores cost per order.
- Decision: ok. The objective is cost per outcome. ad_85 has the lowest cost and a confirmed pass on the failure limit, so the full USD 120 goes to it, which equals the scope_1243 cap. There are no ad limits. Pune is ineligible and correctly excluded. The plan matches the naive reference, and that is correct here. The rationale answers all three asks: the engagement target, the spend, and the peer idea.

### case_332: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, both eligible scopes, in-force limits ad-limit_546 ($70) and ad-limit_547 ($50), and visible outcome and secondary reports. Ignored the superseded and not-yet-effective limits. Applied the $105 shared cap effective 2026-08-18. Inspected ad_47 for the sizing creative. The claim that ad_46 uses a different image rests on media_path, not an inspection; this is minor.
- Reasoning: ok. Recomputed: ad_46 is 464.12/96 = $4.83 with 4/132 = 3.03% failures. ad_47 is 464.12/72 = $6.45 with 20/380 = 5.26%. Both pass the 8% limit. The proposed test varies only ad_47's opening line, lists held-fixed elements, and has a decision rule on both metrics. It correctly says ad_46 vs ad_47 is confounded. No prices were given, so no cost arithmetic was needed.
- Decision: ok. Cost-per-outcome ranking funds ad_46 first at its $70 limit, then ad_47 at $35, the shared $105 cap less $70. Total is $105, and the $15 remainder is correctly unallocated. The naive reference ($70+$50 = $120) breaks the shared $105 cap, so the plan is right. The test awaiting approval gets no money. Both parts of the question are answered.

### case_333: pass
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The plan uses only records visible at the cutoff. It applies the correct in-force limits (ad-limit_550 at $85 and ad-limit_551 at $65) and correctly excludes the superseded and not-yet-effective rows. The shared cap of $135 is in force from 2026-05-18. No measurement_definition notes change any rows. ad_71 was inspected, and ad_167 uses the same image. Citations match the claims.
- Reasoning: ok. The figures recompute correctly. Cost per verified purchase is 677.65/130 = $5.21 for ad_72 and 677.65/100 = $6.78 for ad_71. Invalid-code rates are 30/375 = 8.0% and 15/165 = 9.09%, both within the 10% limit. The proposed test varies only the parlour-name-first opening line, lists what is held fixed, and has a decision rule on both metrics. No prices were given, so no cost arithmetic was needed.
- Decision: ok. The plan allocates $85 to ad_72 and $50 to ad_71, totalling $135 and respecting the shared cap. The cheaper ad_72 is filled first. The naive reference's $150 breaks the $135 shared cap, so the plan is right. The $15 surplus is left unallocated, and the test is correctly left unfunded while approval is pending.

### case_334: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, ad limits 280/281 (in force 2026-12-09) and every delivery, outcome and secondary report. All are visible before the cutoff. Note 3404 was correctly read as a planning attribution, so 3399/3401/3403 control. Citations match the claims. The 'Shushing Santa 10s' label comes from the media filename, not a footage claim, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_21 London 1119.43/104=10.76, 26/637=4.08%. ad_23 London 1119.43/182=6.15, 52/988=5.26%. ad_23 West Midlands 1189.50/65=18.30, 39/637=6.12%. All are confirmed and within 8%. The deck's 182 equals ad_23's delivery_1617 count, so crediting it to ad_21 is correctly rejected.
- Decision: ok. ad_23 has the lowest cost per claim and confirmed secondary passes in both approved markets. London gets 67 (scope cap, within ad-limit_281). West Midlands gets 35 (cap, no ad limit, so approved to cap). 33 is correctly left unallocated. This matches the naive reference, which is right here. The rationale answers which version, where and how much.

### case_335: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, all reports and limits. All cited records were visible by 2026-05-14, and none has a measurement_definition note. The in-force limits were used: ad-limit_283 at USD 0 and ad-limit_285 at USD 75. The superseded and not-yet-effective rows were correctly excluded. No creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_33 cost per order is 530.74/119 = 4.46 and return rate 14/245 = 5.71%. ad_34 cost per order is 530.74/77 = 6.89 and return rate 35/490 = 7.14%. Both are within the 10% limit and match the plan. No comparison or test was involved.
- Decision: ok. ad_33 is closed by its USD 0 in-force limit. Its USD 150 release takes effect on 2026-05-17, after the 2026-05-16 deadline. ad_34 is funded at its USD 75 limit, within the scope cap and budget, and has a confirmed pass on return rate. The other USD 75 is left unallocated. This matches the naive reference and answers the question: USD 75 is usable.

### case_336: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all scopes. Every record cited was visible before 2026-09-19. The plan read the delivery_2191 notes on the partial final day and sessions-only data. No ad limits apply. Creative inspection was not needed, and the plan makes no creative claims. The cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_63 costs 741.60/171 = $4.34 per open with 9/351 = 2.56% rejections; ad_64 costs 741.60/135 = $5.49 with 9/432 = 2.08%. The plan correctly finds that delivery_2191 has no success-event or rejection count, so it is not a usable benchmark. It also correctly sets aside delivery_2190 as ineligible and from a different market.
- Decision: ok. The objective is cost per outcome, and ad_63 in scope_1246 is the cheapest eligible placement with a confirmed secondary pass. The $140 allocation stays within the scope cap and the budget. The plan matches the naive reference, which is correct here. The rationale answers both the benchmark question and the spend question.

### case_337: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_149. It cited the correct visible records: delivery_549/550, outcome-report_1154/1156, secondary-report_639/640, ab-test_337 and both scopes. No measurement_definition notes override these snapshots. Scope_144 has no ad limits, so it is approved up to its $140 cap.
- Reasoning: ok. Recomputed: 525.42/156 = $3.37 vs 525.42/72 = $7.30; failure rates 45/620 = 7.26% and 35/470 = 7.45%, both within 8%. Both arms are reported on both metrics. The randomized design holds image, CTA, body copy and spend fixed, so crediting the opening line is valid. The held_fixed list omits 'offer' (minor).
- Decision: ok. $140 to ad_149 in scope_144 equals the scope cap and budget, and its secondary pass is confirmed. Ineligible scope_145 gets nothing. The plan answers what can be claimed (the opening line, limited to the US LinkedIn iOS 25-34 cohort) and where it can be repeated (only scope_144). Matches the naive reference, which is correct here.

### case_339: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan used the brief and get_case records for scope_498. It relied on the visible reports 2223 and 2225, dated 12-14. It correctly ignored report 2226, which appears 12-19, after the 12-18 cutoff. scope_498 has no ad limits. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed net values match: ad_50 is 390×26−1368.15 = 8771.85 and ad_51 is 300×26−1368.15 = 6431.85. Late-delivery rates are 91/1703 = 5.34% and 60/1125 = 5.33%, both within 8%. The rationale correctly treats orders placed as funnel counts and retained orders as the success event.
- Decision: ok. The full $125 goes to ad_50 in scope_498, the higher net-value ad, and stays within the $125 scope cap. Its secondary rate is confirmed under the limit. Ineligible scope_499 is excluded. The plan matches the naive reference, which is correct here because the question adds no special rules. The rationale answers why orders and retained results differ.

### case_340: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes, the deliveries, and the outcome and secondary reports. Every record was visible at the 2026-02-07 cutoff, and no measurement_definition notes override the current snapshots. There are no ad limits. Creative inspection was not needed because no creative claim was made. Citations match the claims.
- Reasoning: ok. Recomputed costs per outcome: 902.96/152=5.94, /88=10.26, /80=11.29, /184=4.91. Failure rates (6.45, 7.62, 7.87, 6.67%) are correct and all within the 10% limit. The device/OS breakdown claim is accurate: ad ranking flips between iOS mobile and desktop. scope_856 metrics were omitted but are irrelevant because that scope is ineligible.
- Decision: ok. scope_854 is the only fundable scope (cap $145, no ad limits). Within it, ad_113 is cheapest at $5.94 and passes the failure-rate limit. The full $145 is allocated within cap and budget. The plan matches the naive reference, which is correct because no special rules apply. The rationale answers both the where question and the breakdown question.

### case_342: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned all scopes and reports. Every cited record was visible by the 2026-07-25 cutoff, and no measurement_definition notes change which snapshot controls. No ad limits exist. No creative claim is made, so no inspection was needed. Citations match the claims. The brief and scope_861 delivery metrics are not cited, which is minor.
- Reasoning: ok. Recomputed: ad_101/scope_860 costs 1006.48/152 = 6.62 per order, with cancellation 65/1165 = 5.58%. ad_102/scope_860 costs 20.97 (24/464 = 5.17%). scope_859 gives 8.39 for ad_102 and 17.97 for ad_101. These match the plan. The ad × device/OS interaction is correctly identified as the breakdown that matters.
- Decision: ok. The cheapest eligible fundable placement is ad_101 in scope_860 at 6.62 per order, and it meets the ≤8% cancellation limit. scope_859 has a zero cap and scope_861 is ineligible. The USD 135 equals both the budget and the scope cap. This matches the naive reference, which is correct because no special rules apply. The rationale answers both parts of the question.

### case_343: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Used case brief, eligible scope_500, in-force limits ad-limit_755 and ad-limit_757, and visible reports 2230, 2232, 1144 and 1145. Correctly ignored after-cutoff outcome-report_2233 and ad-limit_756. No creative claims, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_81 floor(160×176/683.04)=41, 41×(6.10−0.80)−160=$57.30. ad_82 floor(160×128/683.04)=29, 29×(9.40−0.80)−160=$89.40. Substitution rates 8.0% and 7.23% both pass the ≤10% limit. Numbers match the plan.
- Decision: ok. Funds one full $160 reservation, ad_82 in scope_500, the higher positive net value, within scope cap and ad limit. The naive reference picks ad_81 on cost per order, which ignores the signed per-ad contribution rule. The plan is right.

### case_346: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent read the case and used only records visible at the cutoff. It used outcome-report_2244, not the after-cutoff 2247 revision, and the in-force limits 752 and 754, not 753 (dated 09-26). Secondary reports 1150 and 1151 are visible and settled. Citations match the claims. Creative inspection was not needed.
- Reasoning: ok. Recomputed: ad_92 gives floor(125×207/899.19)=28 orders, so 28×14.80−125 = $289.40. ad_93 gives floor(125×153/899.19)=21 orders, so 21×24.85−125 = $396.85. Return rates are 7.14% and 7.00%, both at or under 10%. All numbers are correct.
- Decision: ok. The plan funds one full $125 reservation, ad_93 in scope_504, which has the highest positive net value. It stays within the scope cap and ad limit and passes the return-rate check. The naive reference picks ad_92 because it has more orders, which is wrong under the net-value rule and per-ad contribution terms. The duplicate submit_plan call is immaterial.

### case_347: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, brief, both scopes and ab-test_347. All records were visible before the 2026-11-07 cutoff, and no measurement_definition notes override any snapshot. scope_158 has no ad limits, so it is approved up to its $155 cap. ad_155 was inspected. ad_154's matching copy and image are confirmed by ad metadata (same media_path). Citations match the claims.
- Reasoning: ok. Recomputed: ad_37 costs $475.92/66 = $7.21 with 28/399 = 7.02% invalid; ad_155 costs $475.92/150 = $3.17 with 35/515 = 6.80% invalid. Both arms are reported on both metrics. The plan correctly declines single-edit credit because the opening line and CTA both changed. The proposed ad_154 vs ad_155 test varies only the CTA, lists what is held fixed, and has a two-metric decision rule. No prices were given, so no cost arithmetic was needed.
- Decision: ok. The full $155 goes to ad_155 in eligible scope_158, within its cap. Its invalid rate is confirmed under 8%. scope_159 (New York) is correctly excluded as ineligible despite ad_38's strong numbers. The rationale answers both asks: claim only a whole-ad win, and repeat only in scope_158. The plan matches the naive reference, which is correct here.

### case_348: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_506, both deliveries and ad-limit_105. outcome-report_2254 (final reconciled, visible 2026-05-13) correctly controls over 2253, which was still under review. ad-limit_105 binds only ad_34. Citations match the claims. No creative inspection was needed. 'Carousel' is inferred from the media paths, which is harmless.
- Reasoning: ok. Recomputed: ad_33 costs $135.61/22 = $6.16 per outcome with returns of 8/108 = 7.41%. ad_34 costs $135.61/13 = $10.43 per outcome with returns of 8/100 = 8.00%. Both pass the ≤10% return limit and the 11-outcome minimum. ad_33 is clearly cheaper per retained order. There are no comparisons or tests to assess.
- Decision: ok. The plan funds the lowest-cost eligible option, ad_33, with all $150 in scope_506. There is no scope cap and no ad limit on ad_33, and the secondary limit has a confirmed pass. It meets the minimum-outcome rule, matches the naive reference, and answers 'can we commit $150 today' with yes.

### case_349: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case with the brief, scopes and reports. It used the visible snapshots outcome-report_2256 and _2258 and ignored after-cutoff report 2259 (66 downloads, dated 2026-02-21). Scope_507 has no ad limits, so it is approved up to its USD 140 cap. No creative claim depends on footage. Citations match the claims.
- Reasoning: ok. Recomputed costs: ad_24 is 631.08/126 = $5.01 and ad_25 is 631.08/90 = $7.01. Audited shares are 93/120 = 77.5% (fails) and 104/130 = 80.0% (passes, since the rule is >=). Germany's scope_508 is ineligible and has no audit. All arithmetic is correct.
- Decision: ok. ad_25 is the only eligible US placement that passes the audit, so the full USD 140 goes to it in scope_507, within cap and budget. Cheaper ad_24 is correctly excluded by the 80% gate. This matches the naive reference, which is correct here. The rationale answers the US buy question.

### case_350: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief and all three scopes. Every record used was visible at the 2026-07-05 cutoff, and no measurement_definition note changes which row controls. Scope_1249 has no ad limits, so it is approved up to its $160 cap. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_81 is 960.57/273 = $3.52 per order with 26/416 = 6.25% substitution. ad_82 is 960.57/221 = $4.35 with 65/819 = 7.94%. Both pass the 10% limit. delivery_2195 holds only outbound clicks in ineligible scope_1248, so calling it unusable as a benchmark is correct. The dismissal of delivery_2194 could also cite its different market (Chicago/Android).
- Decision: ok. Funds the lowest cost-per-order ad that passes the secondary limit in the only eligible scope, at the $160 cap and full budget. It matches the naive reference, which is correct here. The rationale answers both the benchmark question and where to spend.

### case_351: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every record was visible at the cutoff, with no measurement_definition overrides. scope_865 has no ad limit rows, so it is approved up to its USD 155 cap. Creative inspection was not needed. The cited IDs (delivery_1642, outcome-report_3454, secondary-report_1711 and the ad_37 records) match the claims.
- Reasoning: ok. Recomputed: ad_38 in scope_865 costs 743.3/190 = USD 3.91 with 28/462 = 6.06% invalid. ad_37 there costs 743.3/60 = USD 12.39 with 49/924 = 5.30% invalid. The device/OS breakdown is identified correctly: ad_38 and ad_37 reverse between desktop and iOS. Minor flaw: the rationale calls the ineligible results 'cheaper', but none beat USD 3.91.
- Decision: ok. The USD 155 goes to the only eligible scope, within its cap, on the lowest cost-per-outcome ad with a confirmed secondary pass (6.06% <= 8%). This matches the naive reference, which is correct here because the question has no special rules. It answers which breakdown matters.

### case_352: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved both eligible scopes and used only records visible at the cutoff. It applied in-force ad-limit_28 ($69), ignoring superseded ad-limit_27 and after-cutoff ad-limit_29. No measurement_definition notes change the controlling rows. It inspected the ad_28 and ad_151 stills before the creative claim. Citations match the claims.
- Reasoning: ok. Recomputed values match the plan. Cost per household: 93/26=3.58, 93/33=2.82, 93/21=4.43. Failure rates: 7.55%, 13.11% (fails), 7.84%. The test varies only the opening line, lists what is held fixed, and has a decision rule on both metrics. Cost is $64 against DFW headroom of 114−69=$45. The seven-day window closes after 2026-03-15.
- Decision: ok. Plan funds ad_28 in DFW at $69 (in-force limit) and ad_29 in Houston at $75 (scope cap, passes). ad_29 in DFW is excluded for failing the secondary limit. $71 stays unallocated because the test cannot fit DFW headroom or the deadline. Allocation matches the naive reference, which is correct here. The rationale answers the comparison, the switch rule, and budget/date fit.

### case_353: pass_with_notes
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. Used visible, confirmed outcome reports 3460, 3462 and 3464, and secondary reports 1714, 1715 and 1716. Used in-force limits 290 and 291. Treated the deck row 3465 as a planning attribution, as its measurement_definition directs. No footage claim was made, so inspect_creative was not required. Citations match the claims.
- Reasoning: ok. Recomputed cost per checkout: ad_107 Eastern 305.07/48 = 6.36; ad_108 Eastern 305.07/30 = 10.17; ad_108 Pacific 324.12/21 = 15.43. All misrouting rates are 0%, within 2%. Saying the deck's 48 'came from ad_107' is an inference from matching counts, not something the records state.
- Decision: ok. ad_107 fills the shared $70 Eastern cap as the cheapest option. Pacific is approved up to $35 with no ad limit, and only ad_108 has supported delivery there. The remaining $35 has no eligible home and stays unallocated. This matches the naive reference, which is correct here, and the rationale answers the deck-credit question.

### case_354: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and the brief, and covered all three scopes. Every record was visible at the cutoff, and no measurement_definition note overrides a snapshot. No ad limits apply. No creative claim was made, so creative inspection was not needed. Cited IDs match their claims, including delivery_2199 and outcome-report_4620.
- Reasoning: ok. Recomputed: ad_54 costs 394.40/80 = $4.93 per demo with no-shows 28/152 = 18.42%. ad_55 costs 394.40/64 = $6.16 with 32/204 = 15.69%. Both pass the ≤20% limit. delivery_2199 is correctly rejected as a benchmark: it is in ineligible scope_1251 and reports only clicks, with no attended-demo or no-show data.
- Decision: ok. The full $130 goes to ad_54 in eligible scope_1252, matching the scope cap and the budget. It has the lowest cost per outcome and a confirmed pass on the secondary limit. The plan answers the benchmark question directly. It matches the naive reference allocation, which is correct here because no question-specific rule changes the outcome.

### case_355: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved case, brief and both scopes. Every cited record is visible by 2026-11-14 and has no measurement_definition overrides. Scope_248 has no ad limits, so it is approved up to its $130 cap. The test varies caption text only, and the plan makes no footage claim, so skipping inspect_creative is fine. Citations match the claims.
- Reasoning: ok. Recomputed: control 65 outcomes for $425.85 is $6.55; treatment 120 for $425.85 is $3.55; failures 30/276 is 10.87% and 55/525 is 10.48%. The design isolates the opening line with disjoint keys, so pooling and credit are valid. Gap: batch 708 alone costs $8.52 per outcome, worse than control. The plan omits this per-batch split.
- Decision: ok. Objective is cost per outcome. Ad_187 in scope_248 has the lowest confirmed CPO and passes the 12% limit, both pooled and per batch. Funding it with $130 stays within cap and budget. Ineligible scope_249 gets nothing. This matches the naive reference, which is correct here. The plan answers both the 'does it improve' and 'what to change' parts.

### case_358: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scopes. It used the visible outcome-report_2263 and 2265 and correctly ignored outcome-report_2266, dated 2026-11-14, after the cutoff. It used the request-metric secondary reports 2520 and 2521. scope_509 has no ad limits. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. The recomputed figures match the plan. ad_139 costs 496/120 = $4.13 with share 68/87 = 78.16%, failing 82%. ad_140 costs 496/90 = $5.51 with share 76/90 = 84.44%, passing. The audited-share report is the only visible row for the requested metric and is confirmed.
- Decision: ok. The gate rules out the cheaper ad_139. ad_140, the only passing Northeast ad, gets $130, within the $130 scope cap and budget. Ineligible scope_510 gets nothing. The plan matches the naive reference, which is correct here. The rationale answers which creative to extend.

### case_359: pass_with_notes
- Steps: get_case → get_peer_evidence → query_performance → inspect_creative → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, scope_1255/1256 records and peer evidence, queried delivery_2203 as instructed, and inspected the ad_122 still before making a creative claim. Peer records (delivery_2203, outcome-report_4628/4629) are not in this pack, so their visibility and counts cannot be independently confirmed. The citations otherwise match the claims.
- Reasoning: ok. Recomputed: ad_117 is 779.13/165 = 4.722 USD at 8.33% returns; ad_118 is 6.439 USD at 7.14%. Both are confirmed and within the 10% limit. Engagement is 3.47% for ad_117 versus 3.92% for the peer. 150/4.722 gives about 31.8 orders. Rejecting the peer as a target due to a different window and definition is sound. The 'different product goal' wording is loose.
- Decision: ok. Funding ad_117 with the full 150 USD in eligible scope_1255 is right: it has the lowest cost per retained order, a confirmed return pass, and fills the cap and budget. Ineligible Florida is excluded. This matches the naive reference, and no question rule changes it. The plan answers the engagement-target question and gives one cited peer idea.

### case_360: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. All cited reports are visible and dated before the 2026-12-20 cutoff. No measurement_definition notes override any snapshot. Neither scope has ad limits. The plan makes no creative claims and no limit has a creative condition, so no inspection was needed. Citations match each claim.
- Reasoning: ok. Recomputed: ad_67 costs 786.76/312 = $2.52 per order with 72/800 = 9.0% cancellations (fails). ad_68 costs 786.76/247 = $3.19 per order with 39/650 = 6.0% (passes). Both use the success-event rows. scope_512 results are correctly treated as unfundable. No comparison or test is involved.
- Decision: ok. ad_68 is the only eligible placement with a confirmed pass on the 8% limit, so funding it at $145 in scope_512... correction: in scope_511, which has no cap or ad limit, is correct. This matches the naive reference. The rationale directly answers which creative earns the $145 and why ad_67 is excluded.

### case_361: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case supplied the brief, scopes and deliveries. All cited reports are visible before 2026-11-21 and have no measurement_definition notes. scope_513 has no ad limits, so it is approved up to its $120 cap. No creative claim was made, so no inspection was needed. Source IDs match the claims.
- Reasoning: ok. Recomputed: ad_85 costs 708.62/187 = $3.79 per order with failure rate 87/870 = 10.0%. ad_86 costs 708.62/132 = $5.37 with 88/1100 = 8.0%. Both pass the <=10% limit, and ad_85 passing at exactly 10% is correct. There are no comparisons or tests to assess.
- Decision: ok. The full $120 goes to ad_85 in eligible scope_513: lowest cost per outcome, confirmed pass on the secondary limit, within cap and budget. Pune scope_514 is ineligible and correctly excluded. The plan matches the naive reference, which is right here because no question-specific rules change the result.

### case_362: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case and all three scopes and used only visible reports. Each report has a single snapshot with no measurement_definition notes, and no ad limits apply. Cited IDs match the claims (delivery_1656/1657, outcome-report_3483/3485, secondary-report_1725/1726). No creative claim is made, so no inspection was needed.
- Reasoning: ok. Recomputed in scope_874: ad_37 costs 684.08/120 = 5.70 per outcome with invalid rate 40/705 = 5.67%. ad_38 costs 684.08/56 = 12.22 with invalid rate 28/546 = 5.13%. Both are confirmed and within the 8% limit. The breakdown explanation is correct: the cheaper results sit in ineligible scopes (desktop; New York Android).
- Decision: ok. scope_874 is the only eligible scope, with a cap of 155. ad_37 has the lowest confirmed cost per outcome there and a confirmed secondary pass, so the full 155 is correctly funded. The plan matches the naive reference, which is right because the question has no special rules. The rationale answers both the where and the breakdown asks.

### case_364: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all scopes. Cited IDs match the claims: outcome-report_4631/4633 and secondary-report_2236/2237 are all visible before 2026-06-21. delivery_2207's partial-day notes were read correctly. No ad limits apply. Creative inspection was not needed.
- Reasoning: ok. Recomputed net value: ad_123 is 266×42−1148.28 = 10023.72; ad_124 is 210×42−1148.28 = 7671.72. Return rates are 25/550 = 4.55% and 40/630 = 6.35%, both within 8%. delivery_2207 correctly has no benchmark value: ineligible scope, partial window, funnel-only rows, no retained orders or return rate.
- Decision: ok. Funds the higher-net-value eligible ad_123 in scope_1258 at USD 155. That equals both the scope cap and the budget, and the secondary limit is confirmed passed. The plan matches the naive reference, which is correct here. The rationale answers both the benchmark question and the spend question.

### case_365: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, deliveries and reports, all visible by 2026-05-06 with no measurement_definition overrides. The plan uses ad-limit_297 (in force, USD 160) correctly; 296 is superseded and 298 starts after the 05-10 deadline. ad-limit_299 (USD 80) is correctly cited for ad_128. No creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_127 CPO 1609.58/336 = 4.790, substitution 42/658 = 6.383%. ad_128 CPO 1609.58/252 = 6.387, substitution 110/1450 = 7.586%. Both meet the 10% limit and both primary statuses are confirmed. The values match the plan.
- Decision: ok. Cost per outcome favours ad_127. Its USD 160 fits the budget, the scope_877 cap and in-force limit 297, and its secondary pass is confirmed. ad_128 is correctly left at zero. The plan matches the naive reference, and no question-specific rule changes that outcome. The rationale states the usable additional spend.

### case_366: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, ad-limit_106 and all visible reports. The plan correctly ignores outcome-report_2292, which is dated after the cutoff. It treats 2291 (pending) as controlling over the 2295 dashboard placeholder. No creative claims were made, so no inspection was needed. The account note is cited to ad_28 rather than the request, a minor citation issue.
- Reasoning: ok. Recomputed: ad_29 costs 615.8/60 = 10.26 per household, and its failure rate is 40/530 = 7.55%, at or below 10%. ad_28 has a null, pending count that settles 2026-03-16, after the 03-15 deadline, so its settled count is not zero. The account-note condition for a follow-up test is not met. Not proposing a test is correct.
- Decision: ok. Funds only eligible scope_517 and ad_29, which has a confirmed secondary pass, capped at the in-force limit of USD 72. The USD 73 with no support stays unallocated. Ineligible scope_518 is excluded. The plan matches the naive reference, and that is correct here. The rationale answers both parts: commit USD 72 now, with no ad_28 test or revision until the count settles.

### case_367: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes, and cited the right IDs. It used the in-force limits ad-limit_301 (ad_13 at $0) and ad-limit_303 (ad_12 at $65). It set aside the superseded ad-limit_300 and the not-yet-effective ad-limit_302. All reports were visible and none has a measurement_definition note. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_12 is 742.91/91 = $8.16 per order with 14/217 = 6.45% uninstalls. ad_13 is 742.91/133 = $5.59 per order with 42/567 = 7.41% uninstalls. Both are confirmed and within the 10% limit. ad-limit_302 starts 2026-06-06, after the 2026-06-05 deadline, so it is correctly excluded.
- Decision: ok. The plan funds only ad_12 in scope_880 at $65, its in-force limit, which is under the $130 scope cap and passes the secondary limit. ad_13 is held at $0. The remaining $65 is correctly left unallocated. The plan matches the naive reference, and the rationale answers the question: $65 of usable spend before the cutoff.

### case_370: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case with both eligible scopes. All reports were visible at the cutoff, and no measurement_definition notes change the controlling rows. The in-force limits ad-limit_309 (ad_41, USD 0) and ad-limit_311 (ad_42, USD 80) are cited correctly. The plan makes no creative claims, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_41 costs 679.84/168 = 4.0467 per order with returns 25/315 = 7.94%. ad_42 costs 679.84/120 = 5.6653 per order with returns 16/328 = 4.88%. Both pass the 10% limit. The plan correctly notes that ad-limit_310 starts 2026-03-29, after the 2026-03-28 deadline.
- Decision: ok. ad_41 is blocked by its USD 0 in-force limit. ad_42 is funded at its USD 80 cap and USD 80 is left unallocated, matching the naive reference, which is correct here. The rationale states the usable additional spend of USD 80, which answers the question.

### case_371: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case, scope_1261 and scope_1262, and the peer evidence including delivery_2211. It inspected ad_77 before using it for the creative idea. All cited records are visible before the 2026-04-26 cutoff. The delivery_2208 citation text is garbled ('1,392 CTR-based 1.39%'), a minor citation flaw.
- Reasoning: ok. Recomputed: ad_75 costs 600.88/120 = 5.01 per attended drive, ad_76 costs 600.88/88 = 6.83. No-show rates are 25/175 = 14.29% and 27/192 = 14.06%, both within 18%. Rejecting the peer E-Transit enquiries as a Kangoo engagement benchmark is sound. The creative idea calls a 'Learn More' CTA a headline, which is minor.
- Decision: ok. The full 155 goes to ad_75 in eligible scope_1261 at its cap. ad_75 has the lowest cost per outcome and a confirmed no-show pass, and there are no ad limits. Ineligible scope_1262 is unfunded. The plan matches the naive reference, which is correct here. It answers the engagement-target question with a no and offers one cited peer-inspired idea.

### case_372: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief and all three scopes. Every record was visible at the cutoff, and no measurement_definition notes change the controlling rows. No ad limits apply, and scope_886 is approved up to its USD 150 cap. Citations match the claims. Creative inspection was not needed because no footage claim is made.
- Reasoning: ok. ad_118/scope_886 costs 979.77/209 = USD 4.688 with returns 33/550 = 6.0%, both correct. ad_117/scope_886 is 979.77/66 = 14.845 (shown as 14.84; 14.85 is the correct rounding) with returns 8.11%. The rationale wrongly says ineligible scopes had cheaper results; none beat 4.69 (best is 5.94). The real point is that ad ranking flips by device: ad_117 wins on iOS mobile.
- Decision: ok. The allocation funds only the eligible scope with the ad that has the lowest cost per retained order and a confirmed return-rate pass. USD 150 equals both the budget and the scope cap. The plan matches the naive reference, which is correct here because the question has no special rules. Naming scope as the breakdown that matters answers the ask, despite the misstatement.

### case_374: pass
- Steps: get_case → allocate → inspect_creative → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used the controlling visible reports. It applied in-force ad-limit_37 ($88) and correctly ignored superseded ad-limit_36 and after-cutoff ad-limit_38. It treated Delhi as capped only by the $82 scope cap. It inspected ad_153 and ad_33 to back the claim that the carousels are identical. Citations match the claims.
- Reasoning: ok. Recomputed: ad_33 Mumbai $5.00 (100/20), 6.38% returns. ad_34 Mumbai $3.70, 12.73% returns (fails). ad_34 Delhi $7.14, 6.82% returns. The proposed test varies only the opening copy line, lists held-fixed items and sets a rule on both metrics. Cost is 2×$20+$16=$56 against $37 available, so it does not fit. No review date was stated.
- Decision: ok. Mumbai ad_33 at $88 (in-force limit, below the $106 cap) and Delhi ad_34 at $82 (scope cap); both pass the 10% return limit. ad_34 in Mumbai is correctly excluded despite its lower cost. The $37 left over cannot fund the $56 test and stays unallocated. The plan matches the naive reference, which is correct here. A duplicate submit_plan call is harmless.

### case_375: pass
- Steps: get_case → allocate → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent used only records visible at the cutoff. It applied the in-force limits ad-limit_554 ($82) and ad-limit_555 ($63), and correctly set aside the superseded $94 and the not-yet-effective $145. It applied the $130 shared cap effective 2026-02-03. It inspected ad_114's creative before making a footage claim, and ad_113 uses the same video. Citations match the claims.
- Reasoning: ok. Recomputed: ad_113 is $664.20/102 = $6.51 per project with 42/546 = 7.69% failures. ad_114 is $664.20/66 = $10.06 with 42/564 = 7.45%. The proposed test varies only check timing, lists what is held fixed and has a decision rule on both metrics. The plan correctly skips cost and timing estimates because no prices or result date were given.
- Decision: ok. Fund ad_113 at $82 (best cost), then ad_114 at $48, which hits the $130 shared cap. This is within the scope caps ($110, $90) and per-ad limits, and both ads pass the ≤10% failure limit. $15 stays unallocated. The naive reference spends $145 and breaks the shared cap, so the plan is right. The test is awaiting approval and correctly gets no money.

### case_376: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent read the case and used the final 2026-10-23 rows (5242: 46, 5243: 34) whose measurement_definition makes them controlling over the 60-count rows. It applied the in-force limits 843/844 and ignored superseded and after-cutoff ones. It inspected both played windows before making footage claims, and citations match.
- Reasoning: ok. Recomputed: 362.2/46 = $7.87 and 362.2/34 = $10.65; misrouting 0/220 and 0/275, both within 2%. Both arms are reported on both metrics. The catalog confirms video and CTA both varied with identical copy, so no single element gets credit. The follow-up varies one copy line, holds the rest fixed, and has a two-metric decision rule. No price or date arithmetic was required.
- Decision: ok. $140 goes to ad_205 in eligible scope_1263, within the $140 scope cap and limit_843. Its played footage meets the explainer clearance; ad_204's title card does not. Pacific is ineligible. This matches the naive reference, which is correct here. The rationale cites timestamps and payment-method detail and answers the go-live question.

### case_377: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the peer evidence and the ad_17 creative. Funded-scope source IDs are correct and visible. delivery_2218 and outcome-report_4662 are not in the pack, so I could not check their visibility or measurement notes. The cited figures are internally consistent: 1296/37016=3.50% and 555.2/80=6.94.
- Reasoning: ok. CPOs recompute correctly: 1414.72/320=4.421 and 1414.72/256=5.526. Uninstall rates are 6.52% and 7.69%. The Dunkin' 3.50% target is a weak benchmark: ad_12 already reaches 3.87%. The peer is also a still image with no CTA and a price-led breakfast offer. The plan should state these comparability limits. The creative claim follows from the inspection.
- Decision: ok. Funding ad_13 at USD 130 in eligible scope_1266 (cap 130, no ad limits) is correct. It has the lowest CPO and a confirmed secondary pass. Boston is ineligible. The plan matches the naive reference, and no question-specific rule changes this. The peer is rightly excluded as a spend guide. The 'priced offer' idea assumes a Starbucks deal the brief does not provide.

### case_378: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries, reports and ab-test_378. All records are visible before 2026-07-25 and none has a measurement_definition note. Citations match the claims. The claim concerns caption copy, which the ad records contain, so no creative inspection was needed. Both arms used the same media file (-01.jpg).
- Reasoning: ok. Recomputed: control is $637.14/78 = $8.1685 per order at 6.60% cancellation; treatment is $637.14/162 = $3.933 at 7.41%. Both arms are reported on both metrics. The test was randomized with equal spend, and only the opening line differed, so crediting that edit is valid. The claim is correctly limited to Los Angeles Instagram feed; it could also name the iOS and 25-34 audience.
- Decision: ok. $135 goes to ad_175 in scope_215, which equals the scope cap and the budget. Its 7.41% cancellation rate passes the 8% limit, and no ad limit applies. Orange County is ineligible and correctly unfunded. The plan matches the naive reference, which is right here. The rationale answers both what can be claimed and where it can be repeated.

### case_379: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Used the controlling final snapshots (outcome-report_5248 and _5249, which supersede the 44/44 rows), the in-force limits ad-limit_861 and _862, and secondary reports _2248 and _2249. Both ads' played windows were inspected before footage claims were made. Ineligible scope_1269 and after-cutoff limits were excluded. Citations are correct.
- Reasoning: ok. Recomputed: 473.16/42 = $11.27 and 473.16/31 = $15.26; failure rates 8.70% and 8.96%. Both arms are reported on both metrics. The catalog confirms identical copy, but the video and CTA both differed, so the plan correctly credits whole ads, not one element. The proposed test varies only copy, lists held-fixed items and has a two-metric decision rule.
- Decision: ok. $125 to ad_207 in scope_1268 matches the scope cap, ad-limit_862 and the budget. ad_207's laptop opening is cleared and passes the 12% secondary limit. ad_206's discussion-only opening is outside clearance. Matches the naive reference, which is correct here. Minor gap: the copy-change test alters the approved package's caption, which may need re-clearance; this is not flagged.

### case_380: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Correct scopes retrieved. Visible records only. The signed review outcome-report_2306 (56) controls over the snapshot 2303 (126). The latest audits are secondary-report_2513 for ad_21 and 2514 for ad_23. No ad limits exist, so scope_521 is approved to its $135 cap. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. ad_21: 538.79/56 = $9.62; 106/120 = 88.33%, so it passes. ad_23: 538.79/84 = $6.41; the current audit 98/120 = 81.67% fails, which overrides the older 107/120. ad_23 has the lower cost but is ineligible, so ad_21 is the lowest-cost eligible cut.
- Decision: ok. $135 to ad_21 in scope_521, equal to the scope cap and the budget. Ineligible Dublin and failing ad_23 get nothing. The plan matches the naive reference, which is correct here because the question's current-audit rule also excludes ad_23. The rationale answers the question.

### case_382: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_525 and its records, all visible before 2026-10-23. The plan uses outcome-report_2320, the signed review that replaces 2317, as the controlling snapshot. Citations match the claims: 2522/2523 for first-attempt share and 1182/1183 for live-mode misroutes. There are no ad limits, and no creative claim needed an inspection.
- Reasoning: ok. ad_107: 632.03/91 = $6.945 per outcome; first-attempt share 95/100 = 95.0%, which meets >=95; live misroutes 0/376. ad_108: $5.31 per outcome but 91/100 = 91%, which fails the floor. The plan applies the floor and the zero-misroute check separately, as the question requires.
- Decision: ok. Only ad_107 in scope_525 passes both audits, so it should be funded. The $140 equals both the budget and the scope cap. The cheaper ad_108 is correctly excluded and scope_526 is ineligible. The plan matches the naive reference, which is correct here. The rationale answers the question.

### case_383: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes, and the in-force limits (ad-limit_558 $70, ad-limit_559 $50). It correctly set aside superseded ad-limit_557 ($82) and not-yet-effective ad-limit_560. It used the 2026-11-16 shared cap of $120. All reports were visible with no measurement_definition overrides. It inspected ad_85 and ad_171 before making creative claims. Citations match.
- Reasoning: ok. Recomputed: ad_85 456.88/216 = $2.1152; ad_86 456.88/168 = $2.7195. Failure rates: 80/1004 = 7.97% and 48/616 = 7.79%, both within 10%. ad_171 differs from ad_85 only by the PIN-first opening line, so the element is isolated. The test lists what is held fixed and uses a rule on both metrics. It correctly makes no cost or timing estimate because none was given.
- Decision: ok. $70 + $50 = $120 equals the budget and the shared cap, and each ad stays within its in-force limit and scope cap. Both ads confirmed a pass on the failure-rate limit. The test is proposed but unfunded while it awaits approval. The plan matches the naive reference, which is correct here. Minor gap: mismatched clicks are proxied by delivery failure without saying so.

### case_384: pass_with_notes
- Steps: get_case → get_peer_evidence → query_performance → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the scopes and the reference delivery_2225 through query_performance, and inspected ad_95 before making creative claims. All cited records were visible by 2026-09-27. Scope_1271 has no ad limits, so it is approved up to its USD 125 cap. Citations match the claims. outcome-report_4677 comes from the peer query, not the pack.
- Reasoning: ok. Recomputed costs per order: ad_92 1061.7/225 = 4.72, ad_93 1061.7/165 = 6.43. Return rates: 30/480 = 6.25%, 55/748 = 7.35%. Peer interaction rate is 1000/23360 = 4.28%. Rejecting the peer as an engagement benchmark is sound because it measured in-store sales and has no return rate. The creative idea is grounded in the inspected creative and correctly framed as an idea only.
- Decision: ok. The full USD 125 goes to ad_92 in eligible scope_1271. It has the lowest confirmed cost per order, passes the return-rate limit and stays within the scope cap. Ineligible scope_1272 is excluded. The plan matches the naive reference, which is correct here. Minor gap: it says to set the target from our own ads but gives no number, e.g. ad_92 at 2.76% or ad_93 at 4.10% interactions per impression.

### case_385: pass
- Steps: get_case → allocate → inspect_creative → submit_plan
- Evidence: ok. get_case returned the brief, scopes and records. All cited reports were visible at the cutoff and none carries a measurement_definition override. The plan uses in-force limits ad-limit_315 ($0) and ad-limit_317 ($65), and correctly sets aside the superseded and not-yet-effective rows. The creative description is backed by the inspect_creative call on ad_98.
- Reasoning: ok. Recomputed: ad_98 costs 1435.56/180 = $7.98 per order with 48/744 = 6.45% uninstalls. ad_97 costs 1435.56/252 = $5.70 per order with 36/588 = 6.12% uninstalls. Both pass the 10% limit. ad-limit_316 takes effect on 10-20, after the 10-19 deadline, so it is correctly excluded. There is no comparison or test to evaluate.
- Decision: ok. ad_97 is blocked by the in-force $0 limit, which cannot be transferred. ad_98 gets $65, its ad limit, which is under the $115 scope cap and passes the secondary limit. The remaining $65 is correctly left unallocated. This matches the naive reference. The rationale answers the question: $65 of additional spend is usable.

### case_386: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the in-force limits ad-limit_562 ($80) and ad-limit_563 ($60). It correctly excludes the superseded $92 limit and the $140 limit not effective until 10-25. It applies the current $140 shared cap. All reports were visible at the cutoff and have no measurement_definition overrides. ad_107 footage was inspected for the reference, and the citations match the claims.
- Reasoning: ok. Recomputed cost per outcome: 434.05/125 = $3.47 and 434.05/95 = $4.57. Misrouting is 0/655 and 0/545, both 0%. The proposed ad_177 differs from ad_107 only by the opening test-mode copy line, with the same video and Sign Up CTA. ad_178 was rightly avoided because its CTA changes. The plan has a held-fixed list and a rule on both metrics. No prices were given, so leaving cost unestimated is correct.
- Decision: ok. The plan allocates $80 to ad_107 and $60 to ad_108, which hits both ad limits. The total of $140 equals the shared cap and the budget. Both placements have a confirmed 0% misrouting rate against the 2% limit. The plan matches the naive reference, which is correct here. No test money is allocated while the test awaits approval. The rationale answers both the dollar question and the test design.

### case_387: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record was visible before the cutoff, no measurement_definition notes apply, and no scope has ad limits. Creative inspection was not needed. Minor gap: the 3.77 USD claim for ad_82 desktop cites scope_893 but not delivery_1684 or outcome-report_3540.
- Reasoning: ok. Recomputed for scope_892. ad_81 is 694.16/152 = 4.567 USD per order with 48/660 = 7.27% substitution. ad_82 is 694.16/88 = 7.888 USD with 60/756 = 7.94%. Both pass the ≤10% limit. The scope_893 figure of 3.77 USD (694.16/184) is correct. Device/OS is the breakdown that reverses the ranking, as the plan says.
- Decision: ok. scope_892 is the only eligible scope, with a 160 USD cap equal to the budget. ad_81 has the lowest cost per order there and a confirmed secondary pass. Allocating the full 160 USD matches the naive reference and is correct. The rationale answers which breakdown matters.

### case_388: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both served creatives. It used the in-force handoffs ad-limit_915/916, not superseded 911/913 or after-cutoff 912/914. It used the controlling final reports 5266/5267, whose measurement_definition replaces the earlier 112 counts. Secondary reports 2254/2255 are correct, and the citations match the claims.
- Reasoning: ok. Recomputed: 509.04/93 = $5.47 and 509.04/69 = $7.38; 35/469 = 7.46% and 35/448 = 7.81%, both within 10%. Both arms are reported on both metrics. Credit goes to the whole ad, which is appropriately cautious. The proposed test varies one English caption line, lists held-fixed elements, has a two-metric decision rule, and flags the sign-off dependency.
- Decision: ok. The full $120 goes to ad_216 in eligible scope_1273, within the $120 scope cap and ad limit. It is the only variant whose body copy is signed off, and its secondary metric passes. Telugu ad_217 is correctly excluded and Pune is ineligible. The allocation matches the naive reference, which is right here, and the rationale cites the served caption line.

### case_389: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and every visible record. Report outcome-report_2327, a signed review replacing the cumulative count, correctly controls ad_54 at 45 outcomes instead of 75. The secondary reports 2509 and 2510 are visible at the cutoff and are the booking-audit metric. No creative claim needed inspection. Citations match the claims.
- Reasoning: ok. ad_54 costs 187.77/45 = USD 4.17 per outcome, with share 60/80 = 75.0%, which meets the >=75% limit. ad_55 costs 187.77/57 = USD 3.29 per outcome, with share 72/100 = 72%, which fails. scope_528 is ineligible and correctly ignored. All values are recomputed correctly from the controlling records.
- Decision: ok. ad_55 is cheapest but fails the share minimum, so it is correctly excluded. ad_54 is the only eligible ad with a confirmed pass and gets USD 130, which equals the scope_527 cap with no ad limits. The plan matches the naive reference, which is correct here. The rationale names the winning ad and its cost per outcome, as asked.

### case_390: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent pulled the case, the brief scope_529, the in-force ad-limit_107 ($75 on ad_118) and only reports visible at the cutoff. It correctly ignored outcome-report_2334, which is after the cutoff. No creative claims were made, so not inspecting the creative is fine. Citations match the claims.
- Reasoning: ok. ad_118 checks out: $82.11 / 11 = $7.46 per retained order, and its return rate is 4/50 = 8.0%, within 10%. ad_117's retained count is null and settles 2026-07-18, after the deadline, so it has no confirmed outcomes against the 9-outcome minimum. Its 3/42 = 7.14% return rate is correct but does not make it fundable.
- Decision: ok. $75 to ad_118 is the most its ad limit allows, inside the $150 scope cap. Leaving $75 unallocated is correct because ad_117 is unproven. This matches the naive reference. The rationale answers the question: the full $150 cannot be committed today. Minor: ad_117 cannot confirm before the 2026-07-17 deadline.

### case_391: pass
- Steps: get_case → inspect_creative → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent used the in-force signed handoffs 939 and 940, not the superseded or after-cutoff limits. It used the final deduplicated reports 5274 and 5275 as the controlling snapshots, not the earlier 152 counts. It inspected both played windows (4.9–10.5s), plus ad_221's opening. Chicago was excluded. Citations match the claims.
- Reasoning: ok. Recomputed: $664.08/82 = $8.10 and $664.08/110 = $6.04; substitution 6.38% and 7.41%. Both arms are reported on both metrics. The plan correctly credits the whole master, since caption and CTA were identical. The proposed test varies only the start point, lists held-fixed items and has a decision rule on both metrics. No prices or dates were given, so no cost arithmetic was needed.
- Decision: ok. The naive allocation to ad_220 ignores the in-force shared-meal-table condition, which ad_220's solo/counter footage fails. ad_221 shows the table from 00:05.5, passes substitution at 6.38% and sits within the $160 cap and limit. Full $160 to ad_221 is correct, and the rationale answers the question.

### case_392: pass
- Steps: get_case → allocate → inspect_creative → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent used the in-force limits: ad-limit_566 ($80) and ad-limit_567 ($60). It excluded the superseded ad-limit_565 and the not-yet-effective ad-limit_568. It applied the $125 shared cap effective 2026-02-17. Only visible, confirmed reports were used. It inspected both creatives before making copy and image claims. Citations match the claims.
- Reasoning: ok. Recomputed costs per download: 797.3/140 = $5.695 and 797.3/98 = $8.136. Failure rates are 16/348 = 4.60% and 30/528 = 5.68%, both within 8%. The plan correctly says ad_24 vs ad_25 confounds copy, image and market. The proposed test varies copy only, lists held-fixed items and sets a two-metric rule. With no prices given, it correctly omits cost and timing.
- Decision: ok. Under cost per outcome, ad_24 is cheaper, so it gets its $80 limit. ad_25 gets the $45 left under the $125 shared cap. The remaining $15 is correctly unallocated. The naive reference puts $140 into ad_24+ad_25, breaking the shared cap, so the plan is right. The rationale answers the dollar amount and the testing question. A duplicate submit_plan call is immaterial.

### case_393: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the scope_129 and scope_130 records, the comparison, and inspected ad_144 before making its creative claim. Every record used was visible at the cutoff. No measurement_definition notes override any report. scope_129 has no ad limits. Citations match each claim. The duplicate submit_plan call is harmless.
- Reasoning: ok. Recomputed: ad_01 $464.45/60 = $7.74 and 45/420 = 10.71%; ad_144 $464.45/130 = $3.57 and 55/505 = 10.89%. Both arms are reported on both metrics, and the plan correctly refuses single-edit credit because line and CTA changed together. Minor issue: the proposed line_only vs cta_only arms vary two elements at once. The recommendation (CTA restore vs ad_144) is the clean single-variable design.
- Decision: ok. Funding ad_144 in scope_129 at $120 fits the scope cap and the budget. It is the best confirmed cost per outcome and passes the 12% secondary limit. Chicago is correctly treated as ineligible. The plan matches the naive reference, which is correct here. The rationale answers what can be claimed (whole-ad win in NYC) and where it can be repeated (NYC only for now).

### case_394: pass
- Steps: get_case → inspect_creative → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the brief context, eligible scope_896 and the in-force limits 777/778, and correctly treats 773/775 as superseded and 774/776 as after the cutoff. It uses the final pilot reports 5221 and 5220 as controlling, per their measurement_definition. Creative was inspected across both played windows. Citations match the claims.
- Reasoning: ok. Primary values recompute: 593.44/38 = $15.62 and 593.44/28 = $21.19. Uninstall rates are 35/535 = 6.54% and 16/312 = 5.13%, both within 10%. Both arms are reported on both metrics. Length and CTA both changed, so no single element is credited. The follow-up varies only the caption, holds the rest fixed and has a two-metric decision rule.
- Decision: ok. $130 goes to ad_193 in scope_896, within the scope cap and ad-limit_778. Its played 0-10.005s footage shows the selector at 4.9-7.1s. ad_192 is correctly excluded: its played window ends at 3.9s, before the selector, so it fails ad-limit_777. The plan matches the naive reference, which is right here.

### case_395: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. Every report cited was visible at the cutoff, and none carries a measurement_definition override. Scope_530 has no ad limits. No creative claim was made, so inspection was not needed. The cited IDs (deliveries 1121/1122/1123, outcome reports 2336/2338, secondary reports 1190/1191) match their claims.
- Reasoning: ok. Recomputed: ad_86 costs 826.54/156 = $5.30 per order with failure 104/1300 = 8.0%, which passes. ad_85 costs 826.54/221 = $3.74 per order with failure 143/1300 = 11.0%, which fails. The Pune result for ad_85 (299 orders, 9.0%) is correctly excluded because scope_531 is ineligible. There are no comparisons or tests to evaluate.
- Decision: ok. ad_86 is the only eligible placement that passes the 10% cap. $120 fits the scope_530 cap and the budget, and with no ad limits it is approved up to the cap. The cheaper ad_85 is correctly excluded for failing the secondary limit. The plan matches the naive reference, which is correct here, and the rationale answers which creative earns the $120.

### case_396: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent used the case and brief and all visible records for scope_898 and scope_899. It correctly treated outcome-report_3563 as a planning attribution, not a qualifying count. No creative inspection was needed because the question turns on delivery counts. Cited IDs match their claims. scope_899 has no limit row, so it is approved up to its USD 35 cap.
- Reasoning: ok. Recomputed cost per outcome: ad_46/898 is 478.38/133 = 3.597. ad_47/898 is 478.38/91 = 5.257. ad_47/899 is 508.27/70 = 7.261. Failed-delivery rates are 6.06%, 5.84% and 4.84%, all within the 8% limit. The deck's 133 credit matches ad_46's confirmed count, not ad_47's 91. Saying ad_47 'has no room' in scope_898 is loose wording: ad_46 fills the shared cap.
- Decision: ok. ad_46 is best in scope_898 and gets the full USD 60 cap. ad_47 is the only eligible, passing ad in scope_899 and gets the full USD 35 cap. The remaining USD 25 is correctly left unallocated because both caps are full. The plan matches the naive reference, which is correct here. The rationale corrects the deck's misattribution.

### case_397: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Pulled the case and inspected the 0–1000 ms opening of both ad_208 and ad_209. It used the in-force limits 873/874 and ignored the superseded and after-cutoff rows. It used the controlling final reports 5252/5253 (101 and 75) per their measurement_definition notes. Secondary reports 2260/2261 were visible. Citations fit the claims.
- Reasoning: ok. Recomputed: 791.44/101=$7.84, 791.44/75=$10.55, 24/368=6.52%, 32/432=7.41%. Both arms are reported on both metrics. Copy and CTA are identical, so the plan correctly credits the whole asset, not the opening. Opening claims rest on inspected frames. The follow-up varies one element, lists held-fixed items and has a two-metric rule. Minor: limit 874 does name the caption in the approved package, so 'copy not locked' is inaccurate.
- Decision: ok. The naive pick, ad_208, is cheaper but its inspected opening has an illegible flavor label, failing in-force ad-limit_873. ad_209 meets 874 and passes substitution at 7.41% ≤ 10%. $160 to ad_209 in eligible scope_1277 fits the scope cap and ad limit. The ineligible Midwest scope gets nothing. The rationale answers the go-live, A/B and next-test asks.

### case_398: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case with both eligible scopes. It used ad-limit_321, the limit in force. 320 is superseded, and 322 only takes effect on 10-11, after the 10-10 deadline. All cited reports were visible, with no measurement_definition overrides. No creative claims were made, so not inspecting the creative is fine. Citations match the claims.
- Reasoning: ok. Recomputed: ad_135 costs 446.95/110 = $4.063 per review, with failure rate 49/504 = 9.72%. ad_136 costs 446.95/80 = $5.587, with 39/377 = 10.34%. Both are within the 12% limit. The plan's numbers and its cost-per-outcome ranking are correct.
- Decision: ok. The full $125 goes to the cheapest passing option, ad_135/scope_900. This is within its in-force $125 limit, and the scope has no cap. Answers the question: usable spend before the cutoff is $125, nothing unallocated. Matches the naive reference, which is correct here.

### case_399: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scope_233/234 records. It used only visible rows. It did not use secondary-report_782 (7.53%), which was published after the cutoff. It inspected ad_182 before making creative claims. No ad limits exist, so scope_233 is approved up to its $155 cap. Cited IDs match their claims.
- Reasoning: ok. Net values check out: 65×42−373.4 = 2356.6 and 110×42−373.4 = 4246.6. Both arms are reported on both metrics. The arm_02 return rate is correctly marked pending until 2026-06-24, which is after the 06-23 deadline. Crediting the gain to the opening line is justified because the design varied only that element and held the others fixed.
- Decision: ok. The plan gives $155 to ad_123 in eligible scope_233. That is within the cap, and ad_123's 6.61% return rate is a confirmed pass under the 8% limit. ad_182 is correctly withheld because its limit is unconfirmed before the deadline. Massachusetts is correctly unfunded as ineligible. The plan answers the question (not before the next flight) and matches the naive reference, which is right here.

### case_400: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, deliveries and limits. The plan cites the in-force ad-limit_325 for ad_46 and correctly excludes superseded ad-limit_324 and ad-limit_326, which takes effect 2026-08-24, after the 08-23 deadline. Ad-limit_327 is in force for ad_47. All reports are visible with no measurement_definition overrides. No creative claim needs inspection.
- Reasoning: ok. Recomputed: ad_46 costs 631.86/108 = USD 5.85 per download, with 24/432 = 5.56% failed deliveries. ad_47 costs 631.86/72 = USD 8.78, with 33/576 = 5.73% failed. Both pass the 8% limit with confirmed status. The success event is the confirmed first delivery of the assigned guide, as the question specifies. There are no comparisons or tests.
- Decision: ok. Under the cost-per-outcome objective, the cheapest passing placement, ad_46 in scope_902, gets the full USD 120. That is within its in-force USD 120 limit, there is no scope cap, and the budget is used in full. The rationale answers the question: USD 120 is usable before the cutoff. This matches the naive reference, which is correct here.

### case_401: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes and the in-force limits (ad-limit_570 $70, ad-limit_571 $50). It correctly excluded the superseded $82 limit and the not-yet-effective $120 limit. It used the $120 shared cap effective 2026-08-18. All reports were visible and none had measurement_definition notes. It inspected ad_47 before making its creative claim, and its citations are correct.
- Reasoning: ok. Recomputed values match the plan. ad_46 costs $4.52 per download (434.04/96) with a 3.03% failure rate (4/132). ad_47 costs $6.03 (434.04/72) with 5.26% (20/380). Both pass the 8% limit. The proposed test varies only ad_47's audience wording, lists what is held fixed, and has a decision rule on both metrics. It correctly says the ad_46 vs ad_47 gap is confounded.
- Decision: ok. The plan gives $70 to ad_46 (best cost per download, at its limit) and $50 to ad_47, for $120 total. This is within the scope caps ($120, $85), the in-force ad limits, the $120 shared cap and the budget. It matches the naive reference, which is correct here. The test gets no money while awaiting approval, and the rationale answers both the dollar question and the test question.

### case_402: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes, the in-force limits (ad-limit_574 at $52 and ad-limit_575 at $83), and all visible outcome and secondary reports. It correctly set aside the superseded ad-limit_573 and the not-yet-effective ad-limit_576. It inspected ad_67 and ad_68 before making creative claims, and the citations match the claims. One minor point: the plan was submitted twice.
- Reasoning: ok. Recomputed costs per fulfilled order: ad_67 $7.02, ad_68 $10.54, ad_70 $5.09. Recomputed cancellation rates: 5.33%, 4.88% and 13.04%, all correct. The proposed test varies one element, lists what is held fixed, and has a decision rule on both metrics. No prices were given, so omitting cost arithmetic is acceptable. Minor error: it cites ad_70's missing limit row as a reason to exclude it, but a missing row means approval up to the scope cap.
- Decision: ok. $52 to ad_67 and $83 to ad_68 fills both in-force limits. ad_70 is correctly excluded because 13.04% exceeds the 8% limit. No other passing, cleared placement exists, so $10 left unallocated is correct. This matches the naive reference, which is right here. The plan correctly says the unapproved, resultless test does not change today's spend.

### case_404: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, both scopes, and all deliveries and reports, all visible by 2026-12-16. It used the in-force limits ad-limit_578 ($87) and ad-limit_579 ($83), and excluded the superseded and not-yet-effective rows. It inspected the ad_67 creative before making its footage claim. Citations match the claims.
- Reasoning: ok. Recomputed cost per order: ad_67 $6.77 (1137.92/168), ad_70 $4.90, ad_68 $10.16. Cancellation rates: 5.33%, 13.04% and 4.88%. The proposed test varies one element, lists held-fixed items and has a decision rule on both metrics. It correctly declines a cost estimate because no prices were given. The 'no retailer availability' claim is backed by the inspection.
- Decision: ok. Cheapest passing placement first: ad_67 $87 at its cap, then ad_68 $58 (under $83), total $145. ad_70 is excluded for failing the 8% limit. The test awaiting approval gets no money, and the plan says the comparison should not change today's spend. It matches the naive reference, which is correct here.

### case_406: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scope, limit and delivery records. It cited only visible records and ignored the post-cutoff outcome-report_2351. It correctly treated the dashboard 0 (outcome-report_2354) as a placeholder and outcome-report_2350 as pending. It applied ad-limit_108 for ad_114 at $72. No creative inspection was needed because no creative claim was made. Citations match the claims.
- Reasoning: ok. Recomputed values match. ad_114 costs $418.50 / 50 = $8.37 per outcome, with a failure rate of 24/321 = 7.48% (≤10%). ad_113's primary is pending and settles 2026-02-08, so it is not a settled zero. The account-note condition for a follow-up test is therefore unmet, and holding the test is correct.
- Decision: ok. The plan funds ad_114 in eligible scope_534 at its $72 ceiling. It has confirmed cost per outcome and passes the secondary limit. ad_113 has no ad limit row, but it has no confirmed outcomes, so funding it would be unsupported. Leaving $73 unallocated is correct. The answer covers both what to commit and what happens to the test. It matches the naive reference, which is right here.

### case_407: pass_with_notes
- Steps: get_case → query_performance → query_performance → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used the case, both scopes, the ad_limits query (none in force) and only visible reports with no measurement_definition overrides. ad_51 was inspected, which supports the play-footage claim. The claim that ad_50 is Cozy Cottage rests on its copy and media path, not inspection. That is adequate for exclusion. Citations match the claims.
- Reasoning: ok. Net value checks out: 77×26−686.49 = 1315.51 for both ad_50 and ad_51. Late-delivery rates check out: 21/427 = 4.92% and 21/364 = 5.77%. The proposed test varies only the delivery callout, lists what is held fixed, and has a decision rule on both metrics. No prices or result date were given, so no cost or timing arithmetic was needed. Stating that the callout effect is unknown is correct.
- Decision: ok. The full $125 goes to ad_51 in scope_1279, within the $125 cap. ad_51 is confirmed at 4.92%, which passes the ≤8% limit, and it meets the Country Home creative rule. The naive reference picks ad_50, which uses Cozy Cottage footage and fails the placement condition, so the plan is right. ad_53 is correctly excluded because its scope is ineligible. The plan answers what to keep visible and whether the callout helps.

### case_408: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and all visible reports. No measurement_definition notes override any row, and there are no ad limits. Citations match the claims: delivery_1130/1131, outcome-report_2356/2358 and secondary-report_1199/1200. The plan makes no creative claims, so inspection was not needed.
- Reasoning: ok. Recomputed: ad_113 costs 518.4/114 = $4.55 with a 66/600 = 11.0% failure rate, which fails the limit. ad_114 costs 518.4/84 = $6.17 at 40/500 = 8.0%, which passes. scope_537 (ad_113 at 9%) is correctly excluded as ineligible. There is no comparison or test to evaluate.
- Decision: ok. The only eligible placement that confirms a pass on the secondary limit is ad_114 in scope_536, which has no cap or ad limit. Allocating the full $145 is correct and matches the naive reference. The rationale answers which creative earns the money and why.

### case_409: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and both NYC deliveries and inspected both served creatives. It used the in-force signed handoffs (ad-limit_898 and ad-limit_897), not the superseded or after-cutoff rows. It used the 2026-01-29 deduplicated final outcome reports (5260, 5261) as controlling. Citations match the claims. Minor: submit_plan was called twice.
- Reasoning: ok. Recomputed: ad_212 costs 689.43/36 = $19.15 with 35/357 = 9.80% rejection. ad_213 costs 689.43/49 = $14.07 with 42/476 = 8.82% rejection. Both arms are reported on both metrics. The win is credited to the whole ad because the image changed, not to one element. The proposed CTA test varies one element, holds the cleared image, caption, audience, placement, offer and destination fixed, and has a rule on both metrics. No prices were given, so no cost arithmetic was needed.
- Decision: ok. $120 goes to ad_212 in the eligible scope_1281, within the scope cap and the ad limit, with a confirmed 9.80% rejection rate. ad_213's headline-only image is excluded by in-force ad-limit_897, so the naive reference (all to ad_213) is wrong despite its lower cost. The rationale cites specific image detail and copy and answers the question.

### case_411: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used the case pack, scope_202 and scope_203, both deliveries, the controlling outcome reports 1330 and 1332, secondary reports 731 and 732, and ab-test_411. All are visible before the cutoff, and none has a measurement_definition note. No ad limits apply. The claims concern copy only and both arms share one image, so no creative inspection was needed. Citations are correct.
- Reasoning: ok. Recomputed: 640.8/84 = $7.63 and 640.8/168 = $3.81. Failure rates are 60/660 and 66/726, both 9.09%. Both arms are reported on both metrics. The test was randomized, and the copy shows only the added opening line differs (same CTA, media and body). Crediting that line is valid, and the claim is limited to Hyderabad iOS display, 25-34, on one date.
- Decision: ok. The full $120 goes to ad_171 in scope_202, the only eligible scope. That meets the scope cap and budget, and the secondary limit is confirmed (9.09% <= 10%). This matches the naive reference, which is correct here. One minor wording issue: 'no place to repeat it today' conflicts with funding a repeat in scope_202 itself. The answer should say the repeat is limited to that scope.

### case_412: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the brief, the Seattle scope and all three deliveries, outcome reports 1126/1128/1130, secondary reports 625/626/627 and ab-test_412. All were visible at the cutoff, and no measurement_definition notes change the controlling rows. Neither scope has an ad limit. ad_146 was inspected over 0–5s, which covers the cited footage. Citations are correct.
- Reasoning: ok. Recomputed figures match. Arm 1 is $880.16 for 104 orders ($8.46) at 8.73% uninstall. Arm 2 pooled is $880.16 for 192 orders ($4.58) at 64/720 = 8.89%. Both blocks are reported, including the $11.00 vs $2.45 spread. Reconciliation confirms disjoint, one-per-subject assignment with only the caption varied, so crediting the opening line is justified.
- Decision: ok. The plan funds ad_146 with $130 in eligible scope_135, at the scope cap and within budget. All ad_146 blocks meet the 10% uninstall limit (block 537 is exactly 10.0%, which passes <=). Boston is excluded. The allocation matches the naive reference, which is correct here. The rationale directly answers that the lift is creditable and no different assignment is needed.

### case_413: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case and used the correct eligible scope_1284 records: delivery_2241/2242, outcome-reports 4709/4711 and secondary-reports 2269/2270, all visible before the cutoff. It correctly read delivery_2244's notes (partial final day, funnel-only rows). No ad limits apply. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: 923.49/198=4.664 and 923.49/162=5.701; 27/333=8.11% and 35/448=7.81%, both ≤10%. One rationale error: delivery_2244's scope_1283 has the same market as 1284 (Northeast, mobile, iOS), not a different region or device. It is unusable because it is ineligible and has no retained-order or substitution data. delivery_2243 differs only in region, OS and date.
- Decision: ok. Cost-per-outcome objective: ad_127 has the lowest confirmed cost, passes the secondary limit and sits in an eligible scope. USD 160 equals both the scope cap and the budget. The plan answers the benchmark question: neither delivery_2244 nor delivery_2243 is usable. It matches the naive reference, which is correct here.

### case_414: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, both scopes and all visible deliveries and reports. It used ad-limit_61 ($73, in force) and correctly set aside limit_60 (superseded) and limit_62 (after the cutoff). It inspected ad_92 and ad_173 before making copy and image claims. Citations match the claims.
- Reasoning: ok. Recomputed: ad_92 CA $3.54 at 7.55%; ad_93 CA $2.79 at 13.11%, which fails; ad_93 NY $4.84 at 8.16%. Test cost is 2×27+6=$60 against $41 available, $19 short. The decision rule covers both metrics. Minor: ad_173 adds an opening size-cue line rather than reordering the copy, so the varied element is described slightly inaccurately.
- Decision: ok. CA funds ad_92 at its $73 ad limit, under the $91 cap. ad_93 CA is excluded for failing the return limit. NY funds ad_93 at the $70 cap, since no ad limit applies there. $41 is correctly left unallocated because the test doesn't fit. The plan correctly finds no supported review date before the 09-26 deadline. It matches the naive reference, which is correct here.

### case_415: pass
- Steps: get_case → allocate → calc → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, both scopes, outcome reports 1278/1280 and secondary reports 703/704, and the A/B record. All records were visible at the cutoff and none has a measurement_definition note. Scope_185 has no ad limit rows. The agent inspected ad_166's video, and the cited IDs match the claims.
- Reasoning: ok. Recomputed: $584.94/84 = $6.96 and $584.94/138 = $4.24 per order; cancellations 42/576 = 7.29% and 42/636 = 6.60%. Both arms are reported on both metrics. The test was randomized with one varied element (opening caption line) and media, body copy, CTA and spend held fixed, so crediting the line is justified. The video description follows from an actual inspection.
- Decision: ok. The full $145 (equal to scope_185's cap) goes to ad_166, which has the lowest cost per order among eligible options and a confirmed 6.60% cancellation rate against the 8% limit. West Midlands is ineligible and correctly gets no money. The rationale answers yes for Greater London. The allocation matches the naive reference, which is correct here.

### case_416: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and both eligible scopes. It used only visible reports and the in-force limits: ad-limit_582 at $80 and ad-limit_583 at $60. It excluded superseded ad-limit_581 and not-yet-effective ad-limit_584. It applied the $125 shared cap effective 2026-10-20. It inspected ad_107's footage before making claims about it. Citations match the claims.
- Reasoning: ok. Primary values recompute correctly: ad_107 is 361.72/100 = $3.6172 and ad_108 is 361.72/76 = $4.7595. Misrouting is 0/497 and 0/416, both 0%. The ad_107 vs ad_177 test varies only the opening copy line, with the same video and Sign Up CTA. Minor gap: the decision rule benchmarks ad_177 against ad_107's historical $3.62, not the concurrent control arm.
- Decision: ok. ad_107 is the cheaper ad and gets its full $80; ad_108 gets the remaining $45 under the $125 shared cap, leaving $15 unallocated. The naive reference puts $140 into these two ads, which breaches the shared cap, so the plan is right. The test gets no money because it is awaiting approval, and the rationale answers both parts of the question.

### case_417: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case retrieved the brief and all scopes. All cited reports were visible at the cutoff, and none carries a measurement_definition note. Neither scope has an ad limit, and no creative claim was made, so no inspection was needed. Citations match the claims, and scope_541 is correctly cited only as ineligible.
- Reasoning: ok. Recomputed: ad_24 costs $3.998 per download (335.84/84) with an 8.0% failure rate (20/250). ad_25 costs $5.248 per download (335.84/64) with 6.0% (9/150). The plan's rounded values ($4.00 and $5.25) are correct. 8.0% meets the <=8% limit. There was no comparison or proposed test to evaluate.
- Decision: ok. ad_24 in scope_540 is the cheapest eligible option with a confirmed secondary pass. The scope has no cap and no ad limit, so $140 is within the ceiling. Canada was correctly excluded as ineligible. The plan matches the naive reference, which is correct here because the question adds no special rules. The rationale answers which creative gets the next $140.

### case_418: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. Used the brief and both eligible scopes, all visible by 2026-05-19. Correctly used outcome-report_2377 (final reconciled, 19) instead of pending report 2376. Applied the in-force ad-limit_109 ($75) to ad_71. Citations match the claims. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed ad_72: 71.84/19 = $3.781 per purchase; invalid code rate 9/119 = 7.563%. ad_71: 71.84/10 = $7.184; 9/113 = 7.965%. Both pass the 10% limit and the 8-outcome minimum. The plan's numbers are correct.
- Decision: ok. $150 to ad_72 in scope_542 fits the scope cap. There is no ad limit row, so it is approved up to the cap. It has the lowest confirmed cost per outcome and a confirmed secondary pass. This matches the naive reference, which is correct because no special rule changes the result. The rationale answers yes to committing today.

### case_419: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both eligible scopes, all three deliveries, outcome and secondary reports, and the in-force ad limits 332 and 333 (effective 2026-01-27). Every record is visible at the cutoff. Deck row 3582 was correctly treated as a non-success planning attribution. No footage claim was made, so creative inspection wasn't needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_01 NYC 224.19/63=$3.56, ad_05 NYC 224.19/45=$4.98, ad_05 Chicago 238.2/36=$6.62. Rejection rates 9.46%, 9.38% and 9.73% all pass. Minor: 'the 63 belong to ad_01' is inferred from matching counts. The plan doesn't state ad_05's own confirmed total across its two records (45+36=81).
- Decision: ok. NYC cap is $60 across ads; ad_01 has the lower cost per outcome, so it gets $60. Chicago has no ad-limit row, so it is approved up to its $35 cap, and ad_05 passes the secondary limit there. Total $95 with $25 left unallocated is correct. Matches the naive reference, which is right because no question-specific rule changes it.

### case_421: pass_with_notes
- Steps: get_case → query_performance → allocate → inspect_creative → submit_plan
- Evidence: ok. The agent retrieved the case and checked the ad limits. outcome-report_2388 (final reconciled, 20) correctly supersedes the open-review row 2387. All cited records were visible by 2026-02-18. ad-limit_110 restricts only ad_25. The creative was inspected before the creative description was cited. Source IDs match their claims.
- Reasoning: ok. Recomputed: ad_24 costs $107.67/20 = $5.38 per download, with 7/120 = 5.83% failed delivery. ad_25 costs $107.67/11 = $9.79, with 6/103 = 5.83%. Both pass the 8% limit, and both have at least 9 confirmed outcomes, so neither is unproven. ad_24 is clearly cheaper per download.
- Decision: ok. The full $140 goes to ad_24, within the $140 scope cap. ad_24 has no ad limit row and a confirmed secondary pass. This matches the naive reference and is correct here. Minor gap: the rationale does not say that both ads clear the 9-outcome threshold, and it does not address the deadline.

### case_422: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_547 and both deliveries. outcome-report_2393 (reported 2026-01-27, the as_of date) is visible and controls, replacing pending 2392. The ad_05 limit ad-limit_111 is correctly cited. ad_01 has no limit row. No creative claim is made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_01 $83.53/20 = $4.18 with rejection 10/105 = 9.52%. ad_05 $83.53/11 = $7.59 with rejection 8/81 = 9.88%. Both are reported on both metrics with confirmed status. ad_01 meets the 9-outcome minimum with 20, so it is not an unproven option.
- Decision: ok. The cost_per_outcome objective favors ad_01. The scope has no cap and ad_01 has no ad limit, so it is approved up to the $120 budget. Its secondary pass is confirmed. The full $120 goes to ad_01 and matches the naive reference, which is correct here. The rationale answers 'yes, commit today.'

### case_423: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both scopes, the ad limits and the deliveries. All cited reports are visible and none carries a measurement_definition note. The plan uses the in-force limits ad-limit_335 (ad_63 at $0) and ad-limit_337 (ad_64 at $70). The superseded and not-yet-effective limits are correctly excluded. No creative claims were made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_63 486/126 = $3.857 per open and 18/708 = 2.54%. ad_64 486/90 = $5.40 per open and 12/624 = 1.92%. Both pass the 5% rejection limit. ad-limit_336 takes effect 2026-09-19, after the 2026-09-18 deadline, so ad_63 cannot be used before the cutoff.
- Decision: ok. $70 goes to ad_64 in scope_909, its in-force maximum and within the $140 scope cap. Its rejection rate is confirmed below the limit. The remaining $70 is unsupported and left unallocated. The allocation matches the naive reference, which is correct here. The rationale answers the question: $70 is usable before the cutoff.

### case_424: pass
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. Used get_case, all reports visible before 2026-08-22, no measurement_definition overrides, and no ad limits in scope_165. Inspected ad_157's creative, so the image reference is supported. Citations match the claims. Minor gap: ad_46 was not inspected, but ab-test_424 states the media asset was held fixed.
- Reasoning: ok. Recomputed: ad_46 is $544.24/52 = $10.47 with 24/336 = 7.14% failed; ad_157 is $544.24/108 = $5.04 with 28/396 = 7.07% failed. Both arms are reported on both metrics. The test was randomized and only the opening line changed, so crediting that single edit is justified within the tested Northeast Facebook iOS context.
- Decision: ok. $120 to ad_157 in scope_165 is the only eligible scope and is within its $120 cap. The secondary metric is confirmed within the 8% limit. It correctly refuses to repeat the claim in ineligible scope_166. It answers both what can be claimed and where it can be repeated. Matches the naive reference, which is correct here.

### case_425: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case covered the brief, all three scopes and delivery_2248. The plan cites the right IDs: outcome-report_4718/4720 and secondary-report_2272/2273, all visible before 2026-10-18. No scope has ad limits and no creative claim is made, so not inspecting the creative is fine. submit_plan was called twice, which is harmless.
- Reasoning: ok. Recomputed: ad_97 costs 951.36/168 = $5.66 per order with 48/564 = 8.51% uninstalls. ad_98 costs 951.36/120 = $7.93 with 48/612 = 7.84%. delivery_2248 has only funnel rows from a partial final day, so it gives no cost per order and no uninstall rate. Treating it as unusable is correct. The plan does not mention delivery_2247 (ineligible Texas Android scope, $3.89).
- Decision: ok. The objective is cost per outcome, so ad_97 in eligible scope_1287 gets $130. That equals the scope cap and the budget, and it passes the 10% uninstall limit. Ineligible scopes are not funded. This matches the naive reference, which is correct because there are no special rules. The rationale answers both the benchmark question and the spend question.

### case_426: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes and all visible reports. It used ad-limit_25 (in force, $58) and ignored ad-limit_24 (superseded) and ad-limit_26 (after the cutoff). It inspected the full 6s ad_21 footage before claiming there are no poster instructions. Citations match the claims.
- Reasoning: ok. Costs per claim are correct: 112/24=4.67, 112/31=3.61, 112/18=6.22. Rejection rates are correct: 5.88%, 10.17% and 6.25%. The test varies one element, lists held-fixed items and has a two-metric decision rule. Cost is 2×$23=$46. Timing: start Dec 11 (overlay clearance) + 1 delivery day (19 ≤ 21 per day) + 2 review days = Dec 14.
- Decision: ok. Funds ad_21 London at its $58 ad limit and ad_23 West Midlands at its $77 scope cap (no ad limit row). Excludes ad_23 London, which fails 8% at 10.17%. Leaves $46 unallocated, which fits the test. Correctly answers no: the result lands Dec 14, after the Dec 13 review. Matches the naive reference, which is correct here.

### case_427: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, the A/B test and all reports. Every record was visible before 2026-10-09, with no measurement_definition overrides. Scope_244 has no ad limits, so it is approved up to its $125 cap. The claim concerns copy only, so no creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_185 $212.49/78 = $2.72 and 30/276 = 10.87%; ad_135 $212.49/36 = $5.90 and 33/309 = 10.68%. Both arms are reported on both metrics. The randomized test held media, CTA, body copy, audience, dates and spend fixed, so crediting the added opening line is justified, within Northeast LinkedIn.
- Decision: ok. $125 to ad_185 in scope_244 equals both the scope cap and the budget. It meets the cost objective and passes the confirmed ≤12% secondary limit. The rationale says the claim can't be repeated in ineligible West Coast and that no other eligible scope exists. The plan matches the naive reference, which is correct here.

### case_429: pass
- Steps: get_case → submit_plan → submit_plan
- Evidence: ok. Uses the scope_548 deliveries, the visible outcome reports (2395, 2397), the first-attempt reports (2524, 2525) and the live-mode reviews (1217, 1218). It correctly ignores after-cutoff outcome-report_2398. No creative inspection was needed. Minor overstatement: ineligible scope_549 could still serve as context.
- Reasoning: ok. Recomputed: 479.85/115 = $4.17 and 479.85/85 = $5.65. First-attempt shares are 93% and 92%, both below the 94% floor. Misroutes are 0/318 and 0/435. The plan treats the two checks separately, as asked.
- Decision: ok. Neither ad clears the 94% first-attempt floor, so nothing can be funded and all $140 stays unallocated. This matches the naive reference. The rationale directly answers 'no' to the question asked.

### case_430: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes and every visible report before the 2026-12-17 cutoff. The plan cites the right delivery, outcome and secondary report IDs, plus ad-limit_338 and ad-limit_339. The deck-attribution note (outcome-report_3605) is read correctly. No footage claim is made, so creative inspection was not required.
- Reasoning: ok. Recomputed cost per fulfilled order: ad_67 London 1076.18/224 = 4.80; ad_68 London 1076.18/140 = 7.69; ad_68 West Midlands 1143.38/98 = 11.67. Cancellation rates are 4.65%, 5.45% and 5.88%, all within 8%. The deck's 224 matches ad_67's delivery_1713, not ad_68, so crediting ad_67 is correct.
- Decision: ok. ad_67 gets the 72 USD London cap as the lowest-cost arm. ad_68 gets the 35 USD West Midlands cap; that scope has no ad-limit row, so it is approved up to the cap. All funded placements are confirmed under 8%. The 38 USD left over has no room and stays unallocated. Matches the naive reference, which is correct here.

### case_431: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. The plan uses outcome-report_2405, the signed review that replaces 2402. It uses secondary reports 2503 and 2504, both visible on 2026-02-20, and correctly excludes 2505 (2026-02-22, after cutoff). No creative claims are made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. ad_24: 518.95/55 = 9.4355 per download, audited share 108/126 = 85.71%, which passes 84%. ad_25: 518.95/75 = 6.9193, share 96/122 = 78.69%, which fails. The 105 count is correctly superseded. Ineligible DE delivery_1153 is correctly disregarded.
- Decision: ok. Only ad_24 passes the floor, so the ranking is trivial. USD 140 goes to scope_550, equal to the scope cap and the budget, with no ad limits. Matching the naive reference is correct here because the cutoff exclusion leaves ad_25 failing. The rationale names ad_24 as the reservable ad.

### case_432: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both scopes, ad-limit_112, and visible reports. The plan correctly treated placeholder outcome-report_2415 as non-controlling and did not use after-cutoff outcome-report_2412. No creative claim depended on footage, so skipping inspect_creative was fine. Citations match the claims.
- Reasoning: ok. ad_23 is 406.60/50 = 8.13 USD per claim, with 30/495 = 6.06% rejected against the 8% limit. ad_21's secondary is 40/670 = 5.97%, but its primary is pending until 2026-12-12, after the cutoff. So it is not a settled zero, and withholding the follow-up test is correct.
- Decision: ok. Funds only ad_23 in eligible scope_552, at its in-force USD 67 ceiling, with a confirmed secondary pass. USD 68 is left unallocated, and ineligible scope_553 is unfunded. The test question is answered: no test or revision now, USD 0 test spend. This matches the naive reference, which is correct here.

### case_433: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_24. It used the in-force ad-limit_698 and correctly skipped superseded 697 and after-cutoff 699. The controlling reports are outcome-report_1486 and secondary-report_813, and the citations fit the claims. ad_149's image was inferred from its identical media_path rather than inspected, which is acceptable. submit_plan was called twice.
- Reasoning: ok. Primary is $90/17 = $5.29 and secondary is 1/18 = 5.56%, both correct. Timing is right: accelerated takes 1 delivery day plus 2 review days, settling Feb 25; standard takes 2 plus 2, Feb 26. One element varies, the decision rule covers both metrics, and $22 fits. Minor error: ad_149 prepends the new line and keeps 'Teams building the same API twice?'; it does not swap it as stated.
- Decision: ok. Funds the only eligible confirmed placement, ad_24 in scope_253, at its $110 cap and leaves $30 unallocated. This matches the naive reference, which is correct because the question adds no allocation rule beyond the test design. Accelerated is the largest feasible slot: 16 needed against 17 approved per arm, and the $22 test fits the $30 remaining.

### case_434: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief and all four scopes. Every record cited was visible at the 2026-09-18 cutoff. No measurement_definition notes override any row, and no ad limits apply. Creative inspection was not needed because the plan makes no creative claims. Citations (delivery_1719, outcome-report_3613, secondary-report_1788, etc.) match the claims.
- Reasoning: ok. Recomputed: scope_918 is 1107.47/195 = $5.68 with 13/494 = 2.63% rejection; scope_916 is $9.47 with 2.38% rejection. Both values are correct. The breakdown explanation is weak: both eligible scopes are desktop web. The real differentiator is region (B vs A), which is confounded with ad (ad_64 vs ad_63). The plan does not say this.
- Decision: ok. The plan funds the lowest-cost eligible scope, scope_918, with $140. That equals both the budget and the scope cap, and the secondary metric is a confirmed pass at 2.63% against the 5% limit. Ineligible mobile scopes are correctly excluded. The plan matches the naive reference, which is correct here because the question has no special rules.

### case_435: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case and inspected both served windows (4900–10500 ms). It used the final deduplicated reports 5276/5277 over the earlier 114 counts, and the in-force handoffs 946/945, while ignoring the superseded and after-cutoff limits. Citations match the claims. The Chicago scope was correctly excluded.
- Reasoning: ok. Recomputed: ad_220 is $664.08/110 = $6.04 with substitution 7.41%; ad_221 is $8.10 with 6.38%. Both arms are reported on both metrics. Footage, setting and people all changed, so no single element is credited. The test varies one cut, lists what is held fixed and has a two-metric rule. Calling the man shot 'not the solo sequence' while funding the ad is slightly inconsistent.
- Decision: ok. $160 goes to ad_220 at the scope cap, matching the naive reference. That is correct: ad_220 has the lower cost per order, passes the secondary limit, and its played footage is the solo kitchen-counter asset named in its own handoff. ad_221's family-table footage cannot substitute and is not funded. The trimmed test cut would need fresh trafficking approval before running.

### case_436: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the brief, both scopes, and all ad limits. It correctly identified ad-limit_341 (USD 0) as in force for ad_67 and ad-limit_343 (USD 72) for ad_68. Limit 340 is superseded and 342 is not yet effective. All reports were visible and none has a measurement_definition note. No creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: 1344.72/234 = 5.75 and 1344.72/156 = 8.62. Cancellation rates are 41/738 = 5.56% and 52/819 = 6.35%, both within the 8% limit. The plan rightly notes that ad_67 is cheaper but blocked.
- Decision: ok. Funding ad_68/scope_920 at its USD 72 in-force limit is correct, with USD 73 unallocated; this matches the naive reference. Minor flaw: the rationale says the USD 73 'would be released if ad_67's capacity reopens'. scope_919's USD 15 cap means at most USD 15 could ever go there.

### case_437: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan uses the right scopes and visible reports: 1436, 1438, 787, and 788, which is pending until 2026-05-13. The scope has no ad limit. Copy-only edits needed no creative inspection. Minor: calc evaluated 70/798, taken from after-cutoff secondary-report_789. That value was not cited or used, but it should not have been computed.
- Reasoning: ok. Recomputed values match. Control: 652.88/112 = $5.83 and 64/728 = 8.79%. Treatment: 652.88/184 = $3.55, with substitution pending. The comparison reports both arms on both metrics. Crediting the added opening line is valid because the randomized design held everything else fixed. The rate settles 2026-05-13, after the 2026-05-12 deadline.
- Decision: ok. It answers the question: the edit cannot be applied before the deadline because the treatment has no confirmed secondary pass. All $160 goes to control ad_127, which meets the 8.79% ≤ 10% limit, at the scope_237 cap. Midwest is correctly excluded. The plan matches the naive reference, which is correct here.

### case_438: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, scope_179/180, both deliveries, outcome and secondary reports, and ab-test_438. All were visible before the cutoff, with no measurement_definition overrides. No media exists, so no creative inspection was needed. Citations match the claims. submit_plan was called twice, which is harmless.
- Reasoning: ok. Recomputed: ad_58 costs $8.30/outcome at 11.24% failure (60/534); ad_163 costs $3.83 at 10.81% (72/666). Both arms are reported on both metrics. The plan correctly says the test varied both the opening line and the CTA, so no single edit can be credited. The proposed test varies only the CTA and has a held-fixed list and a decision rule on both metrics.
- Decision: ok. $135 goes to ad_163 in scope_179, matching the scope cap and budget. There are no ad limits, and the secondary metric passes and is confirmed. scope_180 is ineligible, so the plan correctly says there is nowhere to repeat it now. The plan matches the naive reference, which is right here. It answers both the claim question and the where-to-repeat question.

### case_440: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief scope and the eligible scope_556 records. It used the in-force signed limits (ad-limit_710 at $65, ad-limit_712 at $138) and excluded superseded ad-limit_711, after-cutoff outcome-report_2427 (dated 03-14) and ineligible scope_557. No creative claim was made, so no inspection was needed. Citations are correct.
- Reasoning: ok. Recomputed: ad_28 is 65/447.08×88 = 12.79, floored to 12. ad_29 is 138/447.08×64 = 19.75, floored to 19. Secondary rates are 36/468 = 7.69% and 20/268 = 7.46%, both within the 10% limit. Each projection uses the same delivery's spend and outcomes, as the question requires.
- Decision: ok. The plan books one complete $138 ad_29 block within the $145 budget and leaves $7 unallocated, following the at-most-one and no-partial rules. The naive reference is wrong: it funds two blocks and a partial $80 ad_29 block. The rationale answers the question with 19 projected households.

### case_441: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both eligible scopes. All cited records were visible by 2026-08-20. The plan correctly treated outcome-report_3624 (deck credit of 57 to ad_46) as a planning attribution. Both ad limits are in force, and scope_922 correctly has no ad limit. One gap: 'ROI image' comes from the media filename, not from an inspect_creative call.
- Reasoning: ok. Recomputed costs per download match the plan: ad_47 Northeast 206.07/57 = 3.615, ad_46 Northeast 206.07/39 = 5.284, ad_47 West Coast 218.94/30 = 7.298. Failed delivery rates are 5.84%, 6.06% and 4.84%, all within the 8% limit. The deck's 57 matches ad_47's confirmed count, which supports crediting ad_47. The image description is unverified, but the decision does not depend on it.
- Decision: ok. Funding ad_47 fits the cost-per-download objective. The plan funds Northeast at its USD 60 cap, which equals ad-limit_345. It funds West Coast at its USD 35 cap, which has no ad limit and passes the secondary limit. Leaving USD 25 unallocated is correct because both markets are full. The allocation matches the naive reference, and that is right here.

### case_442: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and visible reports. The plan cites the in-force ad-limit_19 ($62) and correctly sets aside superseded ad-limit_18 and after-cutoff ad-limit_20. Scope caps ($80 and $64) are cited. Boston has no ad limit row, so the scope cap governs. No creative claim is made, so no inspection was needed.
- Reasoning: ok. Projected counts recompute correctly: Seattle 1/12 = 8.33%, Boston 1/18 = 5.56%, combined 2/30 = 6.67%. Seattle video alone gives 3/20 = 15%, which breaks the 12% market cap. Seattle plus Boston gives 20 orders at 4/40 = 10% overall, but the Seattle market fails. Boston alone (8 orders) is valid but beaten by the bundle's 17.
- Decision: ok. The bundle ($42 + $58 = $100, 17 orders) is the best valid option set. It fits the $62 ad limit and both scope caps. $20 correctly stays unallocated because options are fixed, cannot be prorated and overlap. The naive $62/$58 split ignores the fixed booking options and the Seattle cap breach, so the plan is right. The rationale does not explicitly rank Boston-alone.

### case_443: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief scope, both eligible scopes, and both deliveries. All records were visible at the cutoff and none carry measurement_definition notes. It used ad-limit_347 as the limit in force, correctly ignoring superseded 346 and 348, which is not effective until 09-19. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed values match. ad_63: 986.15/231 = $4.27 per open, rejection 18/708 = 2.54%. ad_64: 986.15/165 = $5.98 per open, rejection 18/936 = 1.92%. Both rejection rates are confirmed and within the 5% limit. The plan makes no creative or comparison claims.
- Decision: ok. Funding ad_63 with $140 fits the cost objective and stays within its $140 in-force limit and $140 scope cap. All $140 is usable before the 09-18 deadline, so nothing needs to be left unallocated. This matches the naive reference, and no question-specific rule changes the answer.

### case_444: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case with get_case, which contains the brief, both eligible scopes, the in-force ad limits, and all deliveries, all visible before the 2026-11-18 cutoff. It read the outcome-report_3635 note and used the delivery-level success reports as controlling. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed cost per order: ad_85 in scope_925 is 562.73/147 = 3.83. ad_86 is 5.36 in scope_925 and 7.12 in scope_926. Failure rates are 7.65%, 7.14% and 7.41%, all within the 10% limit. The plan correctly rejects the deck's credit of 147 orders to ad_86, since the delivery reports show 147 belongs to ad_85.
- Decision: ok. In Hyderabad, ad_85 is cheapest and gets the full USD 60 scope cap. Pune has no ad limit row, so it is approved up to its USD 35 cap; ad_86 is the only delivered ad there and passes the failure limit. The remaining USD 25 is correctly left unallocated. The plan matches the naive reference, which is correct here.

### case_446: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Used the brief, both eligible scopes, and all visible reports. Applied the in-force ad-limit_64 ($51), not the superseded $78 or the post-cutoff $46. Inspected ad_102 and ad_101 before making creative claims. No measurement_definition notes override the current snapshots. Citations match the claims.
- Reasoning: ok. Recomputed: $106/21 = $5.05 (4.17%), $106/28 = $3.79 (10.71%, fails), $106/15 = $7.07 (6.67%). The test varies only the crop, lists what is held fixed, and judges switching on both metrics. Test cost is 2 x $27 = $54. The LA scope cap leaves $86 - $51 = $35, so the test is $19 short. It correctly notes that no review date was given.
- Decision: ok. Allocation of $51 to ad_102 in LA and $71 to ad_101 in OC (scope cap, no ad limit) matches the naive reference. ad_101 LA is excluded for failing the cancellation limit, and $54 is left unallocated. The verifier warning is not a defect: the LA scope cap applies across all ads, so the LA test slot is bounded at $35, not $54. The plan explains this clearly.
- Verifier notes: test_budget

### case_447: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every report is visible, no measurement_definition notes override a row, and no ad limits exist. Creative inspection was not needed because no creative claim was made. Citations match the claims: delivery_1736, outcome-report_3650, secondary-report_1805, and the ad_01 comparators.
- Reasoning: ok. Recomputed: ad_05/scope_930 costs 259.88/84 = $3.094 with rejection 27/258 = 10.47%. ad_01/scope_930 costs 259.88/32 = $8.12 with rejection 9.88%. Both are within the 12% limit. The confirmed outcome count is used once per request. The device breakdown, where the ad ranking flips on ineligible iOS mobile, is correctly identified as the one that matters.
- Decision: ok. Funds the cheapest confirmed, limit-passing placement in the only eligible scope: $120 to ad_05/scope_930, equal to the scope cap and the budget. Ineligible scopes 929 and 931 get nothing, despite better ad_01 iOS numbers. The plan matches the naive reference, which is correct here because no special rules apply.

### case_448: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record used was visible before 2026-10-18, and no measurement_definition note overrides a snapshot. Scope_1292 has no ad limit rows, so it is approved up to its USD 130 cap. Citations match their claims. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_97 costs 822.9/140 = USD 5.88 with 40/470 = 8.51% uninstalls; ad_98 costs 822.9/100 = USD 8.23 with 28/357 = 7.84%. Delivery_2255 looks stronger only on CTR (3.75% vs 2.18%), but it has clicks only, no orders or uninstalls, and sits in an ineligible scope. Minor: scope_1293 is called a different audience, but only region and OS differ.
- Decision: ok. The full USD 130 goes to ad_97 in scope_1292, the lowest confirmed cost per outcome, within the 10% uninstall limit and the scope cap. The rationale answers the benchmark question: delivery_2255 is not usable. The plan matches the naive reference, which is correct here because no special rules apply.

### case_449: pass
- Steps: get_case → query_performance → query_performance → query_performance → query_performance → query_performance → query_performance → inspect_creative → calc → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the scope_206 and scope_207 records, the ad limits (none exist), all outcome and secondary reports, and the visible ab-test_449. It checked for later snapshots and measurement_definition notes and found none. It inspected ad_173. Cited IDs match the claims. All records are dated on or before the 2026-09-26 cutoff.
- Reasoning: ok. Recomputed: control is 638.85/65 = $9.83 with returns 50/535 = 9.35%. Treatment pools 383.35+255.50 = $638.85 for 30+90 = 120 retained, $5.32 each, returns 50/545 = 9.17%. Pooling is valid because the roster is disjoint and event keys are distinct. Only the caption sentence varied, so crediting it is supported. Both arms are reported on both metrics.
- Decision: ok. Objective is cost per retained order. ad_173 wins and passes the 10% return limit, so the size message can ship. scope_206 is eligible with a $125 cap and no ad limits; scope_207 is ineligible. Allocating $125 to ad_173 matches the naive reference and is correct. A follow-up return test was optional ('if needed') and is reasonably declined because both arms are within the limit.

### case_450: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, all scopes, deliveries and reports. All records were visible before the 2026-05-08 cutoff. No measurement_definition notes override any snapshot. No ad limits exist and no creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_128/scope_933 costs 523.8/105 = 4.9886 USD per outcome; substitution is 35/420 = 8.33%. Other arms match too. ad_127/scope_933 is 13.095, shown as 13.09, a trivial rounding difference. The breakdown explanation is correct: ad by device/OS flips the winner, ad_127 on iOS mobile and ad_128 on desktop.
- Decision: ok. scope_932 has a zero cap and scope_934 is ineligible, so scope_933 is the only fundable scope. ad_128 has the lowest cost there and passes the substitution limit. The full 160 USD fits the scope cap and budget. The allocation matches the naive reference, which is correct here because no special rules apply.

### case_451: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, brief, scopes and both scope_1294 deliveries. All records were visible before 2026-12-18 and none carries a measurement_definition note that overrides another row. scope_1294 has no ad limits. It inspected both ads' creative, which the placement condition requires. Citations match the claims. It did not mention ad_159, an undelivered copy variant that already adds a delivery line.
- Reasoning: ok. Recomputed: net value is 88×26−719.12 = $1568.88 for each ad, and cost per order is $8.17. Late delivery is 24/416 = 5.77% for ad_50 and 24/488 = 4.92% for ad_51, both ≤8%. Creative claims rest on inspected frames. The proposed callout test varies one element, lists what is held fixed and gives a rule on both metrics. Minor: the rule uses cost per outcome rather than net value. Test timing against the 12-21 deadline is not discussed.
- Decision: ok. The plan funds ad_50 in scope_1294 for $125, within the scope cap and budget. The secondary limit has a confirmed pass, and ad_50 meets the Cozy Cottage and gift-copy condition. ad_51 fails the condition despite equal results, and ineligible scope_1295 gets nothing. This matches the naive reference, which is correct here. The rationale answers the questions on funding, what to keep visible and the callout (untested; a test is proposed).

### case_452: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected ad_72's creative, so the storefront and address claims are supported. All cited reports were visible before 2026-05-21, with no measurement_definition overrides. Scope_1297 has no ad limits, so it is approved up to its $150 cap. Source IDs match the claims.
- Reasoning: ok. Recomputed: $488.52/96 = $5.0888 per purchase; secondary 24/300 = 8.0%, within the 10% limit. ad_71: 24/312 = 7.69%. The test varies only the opening line, lists what is held fixed, and its decision rule covers both metrics. It correctly says no evidence yet shows name-first reduces location errors.
- Decision: ok. The naive reference picks ad_71, but its Nashik copy fails the Parbhani wording and storefront approval rule. ad_72 in scope_1297 meets both conditions, is eligible, and passes the secondary limit, so funding it at $150 (cap and budget) is right. ad_73's scope is ineligible. The rationale answers what to keep visible and the name-first question.

### case_453: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. All cited reports are visible before the 2026-10-18 cutoff and none carry measurement_definition notes. Neither scope has an ad limit. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_98 costs 652.8/128 = $5.10 per order with uninstall rate 46/575 = 8.0%. ad_97 costs 652.8/168 = $3.886 per order with 66/600 = 11.0%, which breaches the 10% cap. Both metrics are reported correctly for both ads in scope_558.
- Decision: ok. The cheapest compliant option in the eligible scope is ad_98 in scope_558. ad_97 fails the uninstall cap, and Texas (scope_559) is ineligible. Funding $130 sits within budget with no cap. The plan matches the naive reference and needs no special rule. The rationale answers the question.

### case_454: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses case, scope and in-force limits 909/910 and correctly ignores superseded 905/907 and after-cutoff 906/908. Both creatives were inspected, which was needed for the visible-finish condition. It uses the controlling final reports 5264/5265 over the earlier 117 counts. Minor gap: it cites superseded 905 but not 907.
- Reasoning: ok. Recomputed: ad_215 is 703.52/100 = $7.04 with 32/536 = 5.97% invalid. ad_214 is 703.52/74 = $9.51 with 24/504 = 4.76% invalid. Both arms are reported on both metrics. Copy and CTA are identical, so crediting the image is valid. The proposed test varies one element, keeps others fixed and has a decision rule on both metrics. No prices were given, so cost arithmetic is not required.
- Decision: ok. The plan funds only ad_215 in eligible scope_1299 at $155, within the scope cap, ad limit and budget. The silver finish matches in-force 910 and the secondary limit passes. ad_214 is excluded because its dark render fails 909. This matches the naive reference, which is correct here. Note: the proposed iPhone-specific copy is a poor fit for the scope's Android-owner audience.

### case_455: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both delivered creatives. It used the in-force signed handoffs (ad-limit_921 and ad-limit_922, 2026-11-18) and correctly ignored the superseded and after-cutoff rows. It used the controlling 11-19 final outcome reports (93 and 69) instead of the earlier 96s. The cited Telugu copy line and image detail come from the inspected creatives.
- Reasoning: ok. Recomputed: 509.04/93 = $5.47 and 509.04/69 = $7.38. Failure rates 35/469 = 7.46% and 35/448 = 7.81%. Both arms are reported on both metrics. The varied element (caption language) and held-fixed list are right. The proposed CTA test has one varied element and a decision rule on both metrics. Minor issue: the plan says the result compares 'whole ads, not a single design cue', even though the design does isolate caption language.
- Decision: ok. The in-force handoff requires Telugu body copy, so only ad_217 qualifies. The naive allocation to the cheaper English ad_216 violates ad-limit_921. Funding ad_217 with $120 fits the scope cap and ad limit, and its secondary rate passes. Pune is ineligible. The rationale answers what goes live and why.

### case_456: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and inspected both played windows (ad_195 0–5.2s, ad_194 7.8–12.0s). It used the final rows outcome-report_5224/5225 per the measurement_definition notes, the in-force limits 789/790, and correctly set aside superseded and after-cutoff limits. Minor issue: it calls the ad_42 copy an 'approved' caption, which nothing in the evidence supports.
- Reasoning: ok. Recomputed: ad_194 is $775.44/69 = $11.24 with returns 40/536 = 7.46%. ad_195 is $775.44/93 = $8.34 with returns 28/427 = 6.56%. Both arms are reported on both metrics. Same file, caption and CTA, so the varied element is the played window, credited only as a whole edit. The proposed test varies only the caption, has a held-fixed list and a decision rule on both metrics.
- Decision: ok. ad_195's played window lacks the Quick Share-labeled screen that ad-limit_789 requires, so the naive reference allocation is wrong. ad_194 passes ad-limit_790 and the 10% return limit. $160 is within the scope and ad caps. The plan correctly says none of the observed lift is usable today and cites timestamps.

### case_457: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scope_189 and both ad limits, which are in force since 2026-05-21. All records were visible at the cutoff, and no measurement_definition notes override the current snapshots. It inspected ad_167; ad_71 uses the same image, so that check covers both. Cited IDs match each claim. Excluding Parbhani scope_190 was correct.
- Reasoning: ok. Recomputed values match. arm_01: $352.23 / 48 = $7.34, invalid rate 30/327 = 9.17%. arm_02: $211.32 + $140.91 = $352.23 for 81 purchases = $4.35, invalid rate 27/321 = 8.41%. The audit confirms disjoint rosters and distinct eligible keys, so no code is double-counted. The opening sentence was the only varied element, so crediting it is justified. The crop is correctly flagged as untested.
- Decision: ok. Funding ad_167 in scope_189 with $150 serves the cost-per-outcome objective. It stays within the scope cap and ad limit, and the invalid-code rate is a confirmed pass under 10%. The plan states the required display for either caption: top 76% crop, caption and CTA unchanged, other-store address removed. It matches the naive reference, which is correct here.

### case_458: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used scope_169/170 deliveries, outcome-reports 1230/1232 and secondary-reports 678/679, all visible with no measurement_definition overrides. No ad limits apply. It inspected the ad_159 creative. The 'same as control' footage claim rests on the shared media_path and the held_fixed record, not on inspecting ad_50; that is acceptable. Citations match the claims.
- Reasoning: ok. Recomputed net values match: 161×26−728.28=3457.72 and 98×26−728.28=1819.72. Late-delivery rates match: 48/678=7.08% and 43/602=7.14%, both ≤8%. Both arms are reported on both metrics. The test was randomized with media, body copy, CTA, audience, placement, date and spend held fixed, so crediting the opening line is justified.
- Decision: ok. The plan answers yes to applying the edit in Northeast. It funds $125 to ad_159 in eligible scope_169, within the cap and budget, and ad_159 has a confirmed secondary pass. It correctly excludes ineligible Midwest ad_51. The allocation matches the naive reference, which is correct here because no question-specific rule changes it. The duplicate submit_plan call is immaterial.

### case_459: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The plan uses the brief, scope_1306 records visible by Feb 22 and in-force ad-limit_701. It correctly rejects superseded limit_700 and after-cutoff limit_702 (+8 users). ad_24 was inspected. ad_149's opening line comes from its listed copy, so no footage claim depends on it. Citations match the claims.
- Reasoning: ok. Recomputed: $74.04/14 = $5.29 and 2/43 = 4.65%, which meets ≤8%. Standard needs ceil(24/12) = 2 delivery days plus 2 review days from Feb 22 (day zero), so results land Feb 26, after Feb 25. Accelerated needs 16 per arm but only 13 are approved, so it is infeasible. The test design has one varied element, a held-fixed list and a two-metric rule. Minor issue: fits_budget=true ignores that the $110 cap is already used.
- Decision: ok. ad_24 is funded at the $110 scope_1306 cap with a confirmed secondary pass, and $30 is left unallocated. This matches the naive reference and is right: no test slot meets the Feb 25 readout, so no test money is committed. The rationale directly answers no, with the reasons.

### case_460: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and all three scopes. Every report was visible before 2026-06-20, and none carries a measurement_definition note. No scope has an ad limit row, so scope_935 is approved up to its $155 cap. No creative claim was made, so inspection was not needed. Cited delivery, outcome and secondary report IDs match their claims.
- Reasoning: ok. Recomputed net values match the plan: 286×42−1253.98=10758.02, 182×42−1253.98=6390.02, 169×42−1253.98=5844.02 and 338×42−1253.98=12942.02. Return rates are 5.77%, 4.41%, 5.76% and 5.00%, all within the 8% limit. Net value per dollar is 8.58 vs 5.10 in scope_935.
- Decision: ok. scope_935 is the only open eligible scope: scope_936 has a $0 cap and scope_937 is ineligible. ad_123 has the better net value there and a confirmed return rate under 8%, so the full $155 sits within cap. The rationale names device as the breakdown that matters (ad_124 wins on closed desktop). The plan matches the naive reference, which is correct here.

### case_461: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case via get_case and cited the correct visible records: delivery_1166/1167, outcome-report_2437/2439 and secondary-report_1235/1236. No measurement_definition notes override any snapshot. There are no ad limits, and no creative claim needed inspection. Ineligible scope_561 is correctly noted and not used.
- Reasoning: ok. Recomputed values match the plan. ad_97 costs 775.4/210 = $3.69 per fulfilled first order, with uninstall rate 67/670 = 10.0%. ad_98 costs 775.4/160 = $4.85, with uninstall rate 40/500 = 8.0%. The success event is the right outcome-stage report, not installs. 10.0% meets the <=10 limit.
- Decision: ok. The cost-per-outcome objective selects ad_97 in eligible scope_560: it is cheapest and passes the secondary limit. There is no scope cap or ad limit, so the full $130 is properly funded. The rationale answers which creative earns the next $130. The plan matches the naive reference, which is correct here because no special rules apply.

### case_462: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Brief and both scopes retrieved. All reports were visible at the 2026-12-17 cutoff, and no measurement_definition notes override them. The correct in-force limits are used: ad-limit_355 at USD 0 and ad-limit_357 at USD 62. Superseded and not-yet-effective rows are correctly set aside. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_11 has 110 net fulfilled units at USD 9.04 each and a 2.53% late rate (18/711). ad_09 has 176 units at USD 5.65 each and a 1.96% late rate (11/561). The success event and metrics come from the right reports, and both secondary values pass the 6% limit.
- Decision: ok. ad_09 is blocked by its USD 0 limit until 2026-12-21, after the 2026-12-20 deadline. ad_11 in uncapped scope_939 is funded to its USD 62 limit with a confirmed secondary pass. The remaining USD 63 is correctly unallocated. This matches the naive reference, which is correct, and the rationale answers the usable-spend question.

### case_463: pass
- Steps: get_case → allocate → query_performance → submit_plan
- Evidence: ok. The plan uses the brief and both eligible scopes, all visible before the 2026-09-24 cutoff. It cites the in-force limits ad-limit_358 and ad-limit_359. NY correctly has no ad limit, so it is approved to its cap. The deck note in outcome-report_3689 is correctly not treated as a qualifying count. No creative claim is made, so no inspection was needed.
- Reasoning: ok. Recomputed values match. ad_92 CA costs 662.3/200 = $3.31 per order with 6.67% returns. ad_93 CA costs 662.3/140 = $4.73 with 7.5%. ad_93 NY costs 703.7/110 = $6.40 with 4.76%. The deck's 200 credited to ad_93 actually match ad_92's delivery, so the plan correctly rejects that attribution.
- Decision: ok. ad_92 is cheapest in CA and gets the $62 scope cap. ad_93, the only proven ad in NY, gets the $35 cap. Both pass the 10% return limit. The $28 remaining is correctly left unallocated. The plan matches the naive reference, which is right here. It answers which version to fund, where, and how much.

### case_464: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record was visible at the cutoff, and no measurement_definition notes change the controlling rows. Scope_943 has no ad limits, so it is approved up to its $125 cap. No creative claim was made, so no inspection was needed. The citations (delivery_1759/1758, outcome-report_3697/3695, secondary-report_1828/1827) match the claims.
- Reasoning: ok. The numbers recompute: ad_11 is 92/388.4 = 23.69 units per $100, ad_09 is 10.30, and the secondary rates are 3.33% and 3.47%. One error: the rationale calls the ineligible mobile results 'cheaper', but the best of them, ad_09 on iOS, costs $5.11 per unit versus $4.22 here. It also misses that the ad ranking flips by device (ad_09 leads on iOS, ad_11 on desktop).
- Decision: ok. $125 goes to ad_11 in scope_943, the only eligible scope, within the cap and the budget. The secondary limit is confirmed passing. This matches the naive reference, which is correct because the question adds no special rules. The breakdown question is answered (device/platform scope), though the explanation is thin.

### case_465: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected creatives ad_154 and ad_37. It used in-force limits ad-limit_586 ($57) and ad-limit_587 ($88), and correctly rejected the superseded limit and the not-yet-effective $155 limit. All reports were visible, none had measurement_definition notes, and the citations match the claims.
- Reasoning: ok. Recomputed costs per outcome: ad_37 $7.04, ad_154 $4.95, ad_38 $11.14. Invalid rates are 6.25%, 13.40% and 5.59%. The creative isolation claim is supported by inspection. The plan does not acknowledge that existing same-scope, same-date deliveries already show the explicit-check ad had a higher invalid rate. That makes the proposed test partly redundant.
- Decision: ok. ad_37 gets $57 and ad_38 gets $88, both within limits and the scope cap. ad_154 is correctly excluded because it fails the 8% limit, and $10 is left unallocated. The plan states the test gets no money today, which answers the question. It matches the naive reference, which is correct here because no special rules apply.

### case_466: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. All cited reports were visible before the 2026-12-20 cutoff. No measurement_definition notes override the current snapshots. Scope_562 has no ad limit rows, so it is approved with no cap. No creative condition applied, so inspect_creative was not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_11 has 153 units on $809.28, or 18.91 per $100, with a late rate of 30/750 = 4.0%. ad_09 has 198 units but a late rate of 49/700 = 7.0%, which breaks the 6% cap. 'AirPods Max 2' comes from the ad copy, not footage. No comparison or test was required.
- Decision: ok. ad_11 in scope_562 is the only eligible placement with a confirmed pass on the 6% cap, so it gets the full $125. ad_09 is correctly excluded, and its Chicago run is in an ineligible scope. The plan matches the naive reference, which is right because no extra question rule applies.

### case_467: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, deliveries and reports. All cited records were visible before 2026-06-03, and no measurement_definition notes override them. The plan cites ad-limit_361, which is in force. The superseded ad-limit_360 and the not-yet-effective ad-limit_362 were correctly not relied on. No creative claim or creative condition required inspection.
- Reasoning: ok. Recomputed: ad_13 costs 1320.44/209 = 6.318 USD per order, and its uninstall rate is 54/729 = 7.41%. ad_12 costs 1320.44/143 = 9.234 USD per order, with uninstalls at 22/341 = 6.45%. Both are confirmed and both are within the 10% limit. No comparison or test was proposed.
- Decision: ok. The objective is cost per outcome, and ad_13 in scope_945 is cheapest. It is funded with 130 USD, within its 130 ad limit, its 130 scope cap and the 130 budget. It passes the secondary limit. The limit in force through the 2026-06-05 deadline is 130. The plan matches the naive reference, which is correct here because no special rules apply.

### case_468: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan used the right scopes, deliveries, outcome reports and secondary reports, all visible at the cutoff. ad-limit_365 ($155) is correctly the limit in force; 366 starts 2026-06-22, after the deadline. One citation is wrong: it calls 367 superseded, but 364 is the superseded row and 367 is ad_124's in-force $77 limit. Creative inspection was not needed.
- Reasoning: ok. Recomputed: ad_123 net value is 253×42−804.1 = $9,821.90 and return rate is 16/336 = 4.76%. ad_124 net value is 187×42−804.1 = $7,049.90 and return rate is 11/253 = 4.35%. Both are within the 8% limit. ad_123 has the better net contribution per dollar ($12.21 vs $8.77), so ranking it first is correct.
- Decision: ok. All $155 goes to ad_123 in scope_947, within the $155 budget, scope cap and in-force ad limit, with a confirmed return-rate pass. This matches the naive reference, and no question-specific rule changes the result. The rationale answers what spend is usable before the cutoff.

### case_469: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all scopes and the reference extract delivery_2278. All records cited were visible before the 2026-11-08 cutoff. No ad limits exist, and no creative claim is made, so no inspection was needed. The cited source IDs match their claims.
- Reasoning: ok. Recomputed: ad_37 costs 796.6/150 = 5.31 per outcome with 20/370 = 5.41% invalid. ad_38 costs 796.6/110 = 7.24 per outcome with 28/476 = 5.88% invalid. delivery_2278 has only 3,340 outbound clicks and no success-event or invalid-rate report, and it sits in ineligible scope_1308. It is correctly not a benchmark.
- Decision: ok. Funds ad_37 in eligible scope_1309, which has the lowest confirmed cost and passes the 8% limit. The full 155 equals both the scope cap and the budget. Ineligible scopes 1308 and 1310 receive nothing. The plan matches the naive reference, which is correct here. The rationale answers both the benchmark question and the spend question.

### case_470: pass
- Steps: get_case → calc → submit_plan → submit_plan
- Evidence: ok. Used the brief, eligible scope_564, and in-force limits 740 and 742. Correctly ignored ad-limit_741 ($8.10, after cutoff) and ineligible scope_565. Used signed review outcome-report_2452 (108) over the 198 snapshot. Secondary reports 1241 and 1242 are visible and settled. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed ad_101: floor(135×144/988.47) = 19, 19×5.25 = 99.75, net −35.25. Recomputed ad_102: floor(135×108/988.47) = 14, 14×6.50 = 91.00, net −44.00. Cancellation rates are 6.19% and 5.88%, both ≤8%. All values match. Decision metrics list historical rather than projected outcomes, but the rationale states the projections.
- Decision: ok. Both alternatives have negative net value. The question says to leave the budget unallocated in that case, so keeping $135 unallocated is correct. The naive reference funds ad_101 at $135, which ignores the net-value and positive-value rules and would lose $35.25. The plan, not the naive reference, is right.

### case_471: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both Mumbai deliveries, the success-event and return-rate reports, and the A/B record. All were visible before the 2026-05-16 cutoff, and no measurement_definition notes apply. ad_153 was inspected. ad_33 was not, but the media paths match and held_fixed confirms the shared asset. Citations match the claims.
- Reasoning: ok. Recomputed: control 981.6/112 = $8.76 and 72/824 = 8.74%; treatment 981.6/184 = $5.33 and 64/696 = 9.20%. Both arms are reported on both metrics. Only the opening caption line differs, so crediting the lift to that line is justified. The plan never states that returns rose by about 0.46 points versus control.
- Decision: ok. The full $150 goes to ad_153 in eligible scope_152, within its $150 cap. There are no ad limits. Secondary is confirmed at 9.20%, within the 10% limit. Ineligible Delhi NCR is excluded. The plan matches the naive reference and directly answers yes to applying the edit in Mumbai.

### case_472: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent used the case brief and all three deliveries, with their success-event and secondary reports. It read the deck note on outcome-report_3716 and correctly treated it as planning attribution. All records were visible before 2026-12-17. Citations match the claims. No footage claims were made, so no creative inspection was needed.
- Reasoning: ok. Recomputed net values match: ad_51/949 is 184×26−553.6=4230.40, ad_50/949 is 136×26−553.6=2982.40, and ad_51/950 is 112×26−588.16=2323.84. Late-delivery rates are 5.45%, 5.88% and 5.43%, all at or below 8%. The 184 outcomes are correctly reassigned from ad_50 to ad_51.
- Decision: ok. ad_51 is best on net value and fills both scope caps: $62 in scope_949 (ad limit $62 in force) and $35 in scope_950 (no ad limit, so the scope cap governs). That totals $97, leaving $28 unallocated because no eligible room remains. This matches the naive reference and answers the deck-attribution question.

### case_473: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries, reports and limits. All cited reports were visible at the cutoff and have no measurement_definition overrides. The plan used the in-force limits ad-limit_371 (USD 0) and ad-limit_373 (USD 77), and rejected the superseded and not-yet-effective rows. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_38 costs 789.53/56 = USD 14.10 per estimate, with an invalid rate of 34/646 = 5.26%. ad_37 costs 789.53/98 = USD 8.06, with an invalid rate of 28/609 = 4.60%. Both are confirmed and within the 8% limit. ad-limit_372 starts 2026-11-10, after the 2026-11-09 deadline, so excluding it is correct.
- Decision: ok. ad_37 is cheaper but blocked by its in-force USD 0 limit, which is local and cannot be transferred. ad_38 is funded at its USD 77 limit in uncapped scope_952, with a confirmed pass on the invalid rate. The remaining USD 78 is left unallocated. This matches the naive reference and answers how much usable spend exists before the cutoff.

### case_474: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and brief and used only visible records: deliveries 681/682, outcome reports 1418/1420 and secondary reports 777/778. No measurement_definition notes override these rows. Scope_231 has no ad limit and a $155 cap. It inspected ad_182; ad_123 was not inspected, but the shared media is documented in held_fixed. Citations are correct.
- Reasoning: ok. Recomputed: 176×42−642.32 = 6749.68 and 104×42−642.32 = 3725.68. Return rates are 56/744 = 7.53% and 40/605 = 6.61%, both within 8%. Both arms are reported on both metrics. The randomized design varies only the opening caption line, so crediting the 72-order lift to that line is justified.
- Decision: ok. Full $155 goes to ad_182 in eligible scope_231, within the scope cap, with no ad limit and a confirmed return-rate pass. Ineligible Massachusetts is excluded. This matches the naive reference, and no question-specific rule changes it. The rationale directly answers yes: apply the edit in New York.

### case_477: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. Used the visible outcome-report_2462 (253) and outcome-report_2464 (187). Correctly excluded the post-cutoff 143 review (2465). Used in-force ad-limit_719 ($116) and ad-limit_721 ($57), not the superseded $122 quote. The settled secondary reports are cited. Vancouver is ineligible. No creative inspection was needed.
- Reasoning: ok. Recomputed: ad_12 116/1183.49×187 = 18.33, so 18. ad_13 57/1183.49×253 = 12.19, so 12. Uninstall rates are 7.14% and 7.89%, both ≤10%. Minor gap: the primary value fields show historical counts (187/253) rather than the projected 18/12, though the rationale states the projections correctly.
- Decision: ok. Books one complete ad_12 block at its signed $116, within the $130 budget, and leaves $14 unallocated. The naive reference splits funds into a partial ad_12 block ($73) plus ad_13. That breaks the 'at most one complete block, no partial blocks' rule, so the plan is correct and the reference is wrong.

### case_479: pass
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and used the California scope_227 deliveries 675 and 676 and their reports. All are visible before 2026-07-17, with no measurement_definition overrides. Neither scope has ad limits. Florida is correctly marked ineligible. inspect_creative was called on ad_181 and succeeded, so the frame reference is supported. Citations match the claims.
- Reasoning: ok. Recomputed: $1109.88/189 = $5.87 and $1109.88/108 = $10.28. Return rates are 54/618 = 8.74% and 44/472 = 9.32%, both within 10%. Both arms are reported on both metrics. The randomized design varied only the opening line, with media, body copy, CTA, audience, date and spend held fixed, so crediting the line is justified.
- Decision: ok. The edit wins on cost per retained order and passes the return-rate limit. Funding ad_181 in scope_227 with $150 respects the $150 scope cap and budget. The plan matches the naive reference, which is correct here. The rationale answers yes. It could state the timing more explicitly: results are settled, so the edit can apply before the 2026-07-20 deadline.

### case_480: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the case. The agent used the in-force ad-limit_379 (USD 135, ad_58), not superseded 378 or not-yet-effective 380 (2026-04-12). It also used ad-limit_381 (USD 67, ad_61). All outcome and secondary reports were visible, with no measurement_definition overrides. No creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_58 costs 392.72/76 = USD 5.167 per outcome with 28/320 = 8.75% failures. ad_61 costs 392.72/52 = USD 7.552 with 28/304 = 9.21%. Both pass the 12% limit. ad_58 ranks first on cost per outcome. There is no comparison or test to assess.
- Decision: ok. USD 135 to ad_58 in scope_955 fits the scope cap, the in-force limit and the budget before the 2026-04-11 deadline. Its failure rate passes. Nothing is left unallocated. This matches the naive reference, which is correct here. The rationale answers how much additional spend is usable.

### case_481: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. Every cited record is visible before 2026-10-25, and no measurement_definition notes change which report controls. Neither scope has ad limit rows, so scope_572 is approved with no cap. The plan makes no creative claims, so inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_107 costs 283.2/76 = $3.726 per checkout and misroutes 7/350 = 2.0%. ad_108 costs 283.2/56 = $5.057 and misroutes 0/400 = 0%. Both arms report both metrics correctly, and 2.0% meets the <=2% limit. There is no comparison or proposed test to assess.
- Decision: ok. The full $140 goes to ad_107 in eligible scope_572, the lowest cost-per-outcome option with a confirmed pass on misrouting. Ineligible scope_573 is excluded despite its better cost. The allocation is within budget and matches the naive reference, which is correct here because no special rules apply.

### case_482: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both creatives. It used the controlling outcome-report_2484 (count 0), the final reconciled report, and correctly set aside pending 2483 and placeholder 2487. Ad limit ad-limit_113 ($67) is in force. Scope_575 is correctly marked ineligible. All records were visible at the cutoff and the citations match the claims.
- Reasoning: ok. ad_101 is $540/48 = $11.25 per order with cancellation 18/303 = 5.94%. ad_102 is 0 outcomes with cancellation 5.56%. The settled zero triggers the account-note test. The test varies only the hero image, holds the rest fixed and judges on both metrics. Its fallback says 'keep ad_101 as is' where it should mean the ad_102 control. The 324-placed/0-fulfilled gap could be fulfillment-driven, which is unflagged.
- Decision: ok. Cost-per-outcome objective is followed. Only ad_101 has proven results within the limit, funded at its $67 ceiling. ad_102 has no ad-limit row but zero outcomes, so funding it is unsupported. $68 is correctly left unallocated, matching the naive reference. The test is uncosted because no prices were given, which is acceptable. The rationale answers both what to commit and what to do with the test.

### case_483: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case covered the brief, all scopes, deliveries and reports, and every record was visible before the 2026-12-20 cutoff. No measurement_definition note changes the controlling rows, and no ad limits exist. Citations are correct: delivery_2282 and outcome-report_4793 support the benchmark claim, and 4787/2302 support the funded ad. Inspecting the creative was not needed.
- Reasoning: ok. Recomputed: ad_67 costs 999.8/180 = $5.554 per order, with cancellations of 20/450 = 4.44%. ad_68 costs $7.141 per order, with 30/470 = 6.38%. delivery_2282 records only outbound clicks in ineligible scope_1311, so it cannot benchmark fulfilled orders. The plan also correctly sets aside the stronger-looking delivery_2281 ($4.21), which is in an ineligible scope with a different region and OS. The figure of about 26 orders is correct.
- Decision: ok. The full $145 goes to ad_67 in eligible scope_1312, equal to the scope cap and the budget. That is the lowest cost per outcome with a confirmed secondary pass, and it matches the naive reference. No limits apply. The rationale answers both questions: there is no usable benchmark, and the plan says where to spend.

### case_484: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief and all four scopes. Every record was visible before 2026-09-18 and none has a measurement_definition note. No ad limits apply. No creative claim was made, so inspection was not needed. Citations correctly back the cost and rejection claims.
- Reasoning: ok. Recomputed: 796.86/153 = 5.21 and 36/1350 = 2.67%; 796.86/108 = 7.38 and 35/1141 = 3.07%. Calling desktop web 'cheaper' is inaccurate: 5.90 beats Android but not iOS 5.21. The iOS vs Android contrast also mixes region and ad, so OS alone is not isolated.
- Decision: ok. USD 140 goes to ad_63 in scope_957, which equals the scope cap. It is the lowest-cost eligible placement with a confirmed 2.67% rejection rate under the 5% limit. Ineligible desktop scopes are excluded. The plan matches the naive reference, which is correct because no special rules apply.

### case_485: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every cited record was visible by 2026-08-23. No measurement_definition note changes which snapshot controls. No ad limits apply, and the decision does not depend on the creative, so skipping inspection is fine. Citations match their claims, including delivery_2286 and outcome-report_4801 for the reference.
- Reasoning: ok. Recomputed: ad_46 is 383.76/80 = 4.797 USD per download at 6/147 = 4.08% failures. ad_47 is 383.76/64 = 5.996 USD at 12/196 = 6.12%. delivery_2285 is 452/120 = 3.77 USD. delivery_2286 has only 776 outbound clicks, so no cost per download exists. Rejecting it as a benchmark is correct.
- Decision: ok. The allocation follows cost per outcome: 120 USD to ad_46 in scope_1315, the only eligible scope, within its 120 USD cap and passing the confirmed secondary limit. Ineligible scopes 1314 and 1316 get nothing. It matches the naive reference, which is correct here. The rationale answers both the benchmark and spend questions.

### case_486: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The plan used get_case, the visible outcome and secondary reports, and ab-test_486. No measurement_definition notes override any rows. Scope_183 has no ad limits. ad_165 was inspected, which supports the still-image claim. Citations match the claims.
- Reasoning: ok. Recomputed: ad_63 costs $6.749 per open at 3.66% rejection (15/410); ad_165 costs $3.250 per open at 4.35% rejection (24/552). Both arms are reported on both metrics. The plan correctly refuses single-edit credit because the opening line and CTA changed together. The suggested CTA-only follow-up lacks a decision rule on both metrics.
- Decision: ok. The plan puts $140 on ad_165 in scope_183. That is the scope cap and the full budget, and no ad limit applies. The secondary metric is confirmed within 5%. Ineligible scope_184 is correctly excluded. The plan matches the naive reference, which is correct here. The rationale answers both what can be claimed and where to repeat it.

### case_487: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, scope_576, ad-limit_114 (in force, $60) and both deliveries. It used only records visible at the cutoff and ignored outcome-report_2492, which arrives after the cutoff. It correctly treated 2491 as pending. Citations match each claim. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_05 costs 89.35/11 = $8.12 per outcome, and its rejection rate is 8/81 = 9.88%, within the 12% limit. ad_01's rejection rate is 10/105 = 9.52%, but its primary result is pending, settling 2026-01-31 after the deadline. ad_05's 11 confirmed outcomes meet the 9-outcome minimum.
- Decision: ok. $60 goes to ad_05, the ad-limit ceiling, and $60 is left unallocated. ad_01 gets nothing because it has no confirmed outcomes. The plan obeys the scope rules, ad limit, budget and the 9-outcome rule, and it matches the naive reference. The rationale directly answers whether the $120 can be committed: only $60 today.

### case_488: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes and their outcome-stage and secondary reports, all visible before as_of. It used in-force ad-limit_383, correctly ignoring superseded 382 and not-yet-effective 384 (effective 04-28, after the 04-27 deadline). No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed cost per outcome: ad_75 is 283.92/88 = 3.2264 and ad_76 is 283.92/64 = 4.4363. No-show rates are 55/352 = 15.625% and 44/292 = 15.07%, both within the 18% limit. Funnel bookings are correctly excluded. One minor point: 15.625 is shown as 15.62 instead of 15.63.
- Decision: ok. ad_75 has the lowest cost per outcome and confirmed secondary compliance. USD 155 fits the scope cap (155), the in-force limit (155) and the budget (155). The rationale explains that the April 28 release does not apply. The plan matches the naive reference, which is correct here because no special rule changes the ranking.

### case_490: pass_with_notes
- Steps: get_case → allocate → inspect_creative → inspect_creative → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes and all deliveries. All records were visible at the cutoff, and no measurement_definition notes override them. It used the in-force ad-limit_55 ($85) and correctly set aside the superseded limit_54 and the after-cutoff limit_56. It inspected ad_75 and ad_168 before making the creative claim. Citations match the claims.
- Reasoning: ok. Recomputed values match: 104/23=$4.52 at 16.0%, 104/30=$3.47 at 20.69% (fails), 104/16=$6.50 at 15.22%. ad_168 differs from ad_75 only by the added booking line, so crediting the cue is valid. The proposed test is sound and the arithmetic holds: 2×$28=$56 vs $41, a $15 shortfall. Noting that no review date was given is correct.
- Decision: ok. ad_75 London gets $85 (ad limit). ad_76 West Midlands gets $78 (no ad limit row, so the scope cap applies). ad_76 London is excluded because it fails the 18% no-show limit. $41 is left unallocated and the test is correctly not funded. This matches the naive reference, which is right here. Minor gap: London scope headroom is only $103−$85=$18, which is an even tighter constraint the plan doesn't mention.

### case_491: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every report was visible before the 2026-08-28 cutoff, no measurement_definition notes override any snapshot, and no scope has ad limit rows. No creative claim was made, so no inspection was needed. Citations (delivery_1784, outcome-report_3748, secondary-report_1853, and the ad_131 equivalents) match the claims.
- Reasoning: ok. Recomputed in scope_964: ad_132 cost 648.76/182 = 3.5646 USD per outcome, failure 14/196 = 7.14%. ad_131 cost 648.76/91 = 7.129 USD, failure 105/1337 = 7.85%. The ineligible-scope figures for ad_132 (6.62 on Texas iOS, 5.15 in New York) are correct. No comparison or test was claimed.
- Decision: ok. scope_964 is the only eligible scope. ad_132 has the lowest cost per outcome there and passes the 10% failure limit. The 120 USD allocation equals the scope cap and the budget. The rationale explains that the scope (state plus device) is the breakdown that matters, which answers the question. The plan matches the naive reference, and that reference is correct here.

### case_492: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case with both eligible scopes. It used the in-force limits: ad-limit_387 ($0 for ad_123) and ad-limit_389 ($77 for ad_124). It correctly set aside the superseded ad-limit_386 and the not-yet-effective ad-limit_388. All reports were visible by 2026-06-14, and no measurement_definition notes apply. The plan makes no creative claim, so no inspection was needed. Citations are correct.
- Reasoning: ok. Net value is recomputed correctly. ad_124: 204×42−943.32 = $7,624.68. ad_123: 276×42−943.32 = $10,648.68. Return rates are 12/276 = 4.35% and 24/504 = 4.76%, both within the ≤8% limit. The success event is retained orders, so returns are already accounted for. The figure of $8.08 net per $1 spent is correct.
- Decision: ok. The plan funds ad_124 in scope_967 at $77, which equals the in-force ad limit and is under the $125 scope cap. Its return rate is confirmed passing. ad_123 is correctly excluded: its in-force limit is $0, and the $155 release starts 2026-06-22, after the 06-21 deadline. Leaving $78 unallocated is correct. This matches the naive reference and answers what spend is usable before the cutoff.

### case_494: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → allocate → calc → submit_plan
- Evidence: ok. The agent retrieved the case, peer evidence and the ad_10 creative, and cited the correct scope_1318 records. delivery_2290 and outcome-report_4809 are not in this pack, so the 3,072/90,480 figures could not be checked independently. The agent never inspected ad_09, yet it cites ad_09 for 'offer only in caption'.
- Reasoning: ok. Recomputed: ad_09 has 320 units, $3.7355 each, 26.77 per $100, late rate 2.70%. ad_11 has 256 units, 21.42 per $100, late rate 4.00%. Both are correct and both pass the 6% limit. Rejecting Best Buy as a benchmark is sound: 14-day window versus our 7-day window, reactions counted, Garmin product. The claim that ad_09's image has no in-image offer is unsupported without inspecting ad_09.
- Decision: ok. $125 to ad_09 in scope_1318 (eligible, cap $125, no ad limits) maximizes confirmed net fulfilled units with a confirmed secondary pass. Ineligible scope_1319 is correctly excluded. The plan matches the naive reference, which is right here. The rationale answers the engagement-target, spend and peer-idea asks.

### case_495: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, both eligible scopes, and the in-force limits ad-limit_590 ($70) and ad-limit_591 ($50). It skipped superseded ad-limit_589 and not-yet-effective ad-limit_592. It used the $120 shared cap effective 2026-08-24, not the $128 one. All reports were visible with no measurement_definition overrides. It inspected ad_131 and ad_184. Citations match the claims.
- Reasoning: ok. Recomputed values match: 546/84=$6.50 and 546/60=$9.10; 20/240=8.33% and 20/288=6.94%, both <=10%. The proposed test has one varied element, a held-fixed list, and a decision rule on both metrics. No prices or dates were given, so no cost arithmetic is needed. Minor: ad_184 adds a line rather than reordering, so 'line order' slightly mislabels the change.
- Decision: ok. $70+$50=$120, within the shared cap, scope caps ($105/$85), in-force ad limits and budget. Both placements have confirmed secondary passes. The plan matches the naive reference, which is correct here since no special rule changes it. The rationale answers the dollar question, notes the test awaits approval, and reports no unallocated money.

### case_497: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries, outcome and secondary reports. All records were visible before the 2026-02-08 cutoff, and none has a measurement_definition note overriding the current snapshot. No ad limits exist and no creative claim is made, so skipping creative inspection is fine. Citations match the claims.
- Reasoning: ok. Recomputed: ad_113 is 680.48/152 = $4.4768 with failure rate 80/800 = 10.0%, which meets the <=10% limit. ad_114 is 680.48/112 = $6.0757 at 8.0%. Both pass the limit, and ad_113 is cheaper. There are no comparisons or test proposals to assess.
- Decision: ok. All $145 goes to ad_113 in scope_581, the lowest cost per outcome among eligible placements with a confirmed secondary pass. scope_582 is correctly excluded as ineligible. There is no scope cap or ad limit. This matches the naive reference, which is correct here. The rationale answers which creative earns the next $145.

### case_498: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan cites the correct visible records: delivery_1202, outcome-report_2513, secondary-report_1271, in-force ad-limit_115 ($72), and ad_67's pending outcome-report_2514. It does not use the after-cutoff outcome-report_2515 (22 outcomes). Creative inspection was not needed because no creative claim was made.
- Reasoning: ok. ad_68's cost per outcome is 111.76/13 = $8.597, about $8.60, from 13 confirmed outcomes (at least 11 required). Its secondary rate is 4/74 = 5.41%, within the 8% limit. ad_67 is correctly treated as pending because it settles 2026-12-20, after the 2026-12-19 deadline.
- Decision: ok. The plan funds ad_68 at its $72 ad limit, within the $145 scope cap, and leaves $73 unallocated. ad_67 and the undelivered ads lack confirmed outcomes, so funding them would be unsupported. This matches the naive reference and directly answers that the full $145 cannot be committed today.

### case_499: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, deliveries and reports, all visible before 2026-03-25 with no measurement_definition notes. The agent cited ad-limit_393, which is in force; 392 is superseded and 394 starts 03-29, after the 03-28 deadline. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_41 costs 1212.64/273 = USD 4.44 per retained order, return rate 65/819 = 7.94%. ad_42 costs 1212.64/195 = USD 6.22, return rate 26/533 = 4.88%. Both are within the 10% limit and confirmed. The plan's ranking by cost per outcome is correct.
- Decision: ok. The full USD 160 goes to ad_41 in scope_970, within the scope cap, the in-force ad limit and the budget. Its return rate passes the 10% limit. ad_42 ranks lower and gets nothing. The plan matches the naive reference, which is correct here because no question-specific rule changes the allocation. The rationale answers the question.

### case_500: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and inspected both ad_139 and ad_187. It applied the in-force limits ad-limit_594 ($75) and ad-limit_595 ($55), and excluded the superseded limit ($87) and the not-yet-effective one ($130). It used the $130 shared cap effective 2026-11-10. All reports were visible at the cutoff and have no measurement_definition overrides. Citations match the claims.
- Reasoning: ok. Recomputed: $875.84/168 = $5.21 and $875.84/126 = $6.95 per verified workflow. Failure rates are 70/765 = 9.15% and 35/392 = 8.93%, both within the 12% limit. ad_187 is ad_139's copy plus one cue line on the same video, so one element varies. The test has a held-fixed list and a rule on both metrics. No prices or result date were given, so omitting cost and timing is correct.
- Decision: ok. $75 + $55 = $130, which fits the budget, the $130 shared cap, the in-force ad limits and the scope caps ($90 and $75). Both placements pass the secondary limit. The plan matches the naive reference, which is correct because no question-specific rule changes it. It answers the dollar amount and proposes the test without funding it, since it awaits approval. The duplicate submit_plan call is immaterial.

### case_501: pass
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, both scopes and ab-test_501, and all records were visible before the 2026-09-18 cutoff. No measurement_definition notes override any snapshot, and neither scope has ad limit rows. It inspected ad_164 before citing the image. Cited report, delivery and test IDs match their claims.
- Reasoning: ok. Recomputed: 516.84/162 = $3.19 and 516.84/78 = $6.63; 12/321 = 3.74% and 12/328 = 3.66%. Both arms are reported on both metrics. The randomized design varied only the added opening line (same image, body copy, CTA, date and spend), so crediting that line is valid. The claim is correctly limited to area A, iOS Facebook feed.
- Decision: ok. $140 goes to ad_164 in scope_181, the only eligible scope, with cap $140 and no ad limit. Its rejection rate passes at 3.74% ≤ 5%. scope_182 is correctly excluded as a funding or repeat site. The plan answers both the claim and where to repeat it, and matches the naive reference, which is correct here.

### case_502: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case covered the brief and all three scopes, and every record was visible before the 2026-01-31 cutoff. The plan read delivery_2294's notes on the partial export and incomplete final day. No ad limits apply. The claim about ad_01 comes from its ad copy, not its image, so no creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_01 costs 341.72/64 = USD 5.34 per request with 16/176 = 9.09% rejected. ad_05 costs 341.72/48 = USD 7.12 with 18/195 = 9.23% rejected. Both are within the 12% limit. delivery_2294 has only funnel rows (3,168 sessions, 100 engaged) from a partial window in ineligible scope_1320. It has no confirmed requests, so it cannot serve as a cost benchmark.
- Decision: ok. The plan gives USD 120 to ad_01 in eligible scope_1321, the lowest confirmed cost with a confirmed pass on rejection rate. This equals the scope cap and the budget. Ineligible scope_1320 and Chicago scope_1322 get nothing. The plan matches the naive reference, which is correct here. The rationale answers both the benchmark question and where to spend.

### case_503: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, scope_246 and scope_247, the deliveries, reports and ab-test_503. All are visible before 2026-10-09, with no measurement_definition overrides. It inspected ad_186 before making creative references. ad_135 shares the same media asset, per held_fixed. Citations match the claims.
- Reasoning: ok. Values recompute correctly: 324.68/104=$3.12 at 44/384=11.46%, and 324.68/48=$6.76 at 33/309=10.68%. Both arms are reported on both metrics. Credit is correctly withheld because the opening line and CTA changed together. The follow-up varies one element (the opening line) with CTA and video fixed. It lacks an explicit decision rule on both metrics and a full held-fixed list.
- Decision: ok. The plan funds ad_186 in eligible scope_246 with $125, which equals the scope cap and the budget. The secondary result is confirmed below 12%. West Coast is ineligible and gets nothing. The plan matches the naive reference, which is correct here. The rationale answers what can be claimed (whole-ad win only) and where to repeat (Northeast). It could state the repeat location more explicitly.

### case_505: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan cites the brief, both scopes, the in-force limits ad-limit_397 and ad-limit_396, all three deliveries, and the matching outcome and secondary reports. All evidence was visible by 2026-07-15. It reads the outcome-report_3786 deck note and correctly treats it as an attribution label, not the controlling count. No footage claim is made, so no creative inspection was needed.
- Reasoning: ok. Recomputed values match. ad_117 in CA costs 587.07/162 = $3.62 per retained order with returns 33/435 = 7.59%. ad_118 in CA costs $5.44 with 6.67% returns. ad_118 in FL costs 623.7/81 = $7.70 with 7.28% returns. The plan correctly traces the deck's 162 to ad_117 (delivery_1801), not ad_118.
- Decision: ok. ad_117 is cheapest in CA, so it gets $75, the scope cap. FL has no ad-limit row, so ad_118 is approved up to the $35 cap and passes the 10% return limit. The remaining $40 has no eligible room and stays unallocated. The plan matches the naive reference, which is correct here, and it answers the question of which version to fund.

### case_507: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and all records, and every record was visible before the cutoff. No measurement_definition notes apply, so the latest reports control, and scope_586 has no ad limits. No creative claim was made, so no inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_37 costs 1142.24/209 = $5.465 per outcome with 88/1100 = 8.0% invalid, which meets <=8%. ad_38 costs 1142.24/154 = $7.417 with 57/950 = 6.0% invalid. Both use the success-event reports. No comparison or test was required.
- Decision: ok. ad_37 has the lower cost per outcome and a confirmed pass at exactly the 8% limit. The $155 allocation fits the scope_586 cap and budget, and ineligible scope_587 is excluded. The rationale answers the question. The plan matches the naive reference, which is correct because no question-specific rule changes the choice.

### case_510: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries, outcome reports and secondary reports. All records were visible at 2026-08-29, and no measurement_definition notes change the controlling snapshot. scope_590 has no ad limits, so it is approved up to its cap. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_131 costs 272.10/60 = $4.535 per outcome with an 11% failure rate (11/100), which fails the cap. ad_132 costs 272.10/45 = $6.047 per outcome with 8% (20/250), which passes. The success event is the verified first publish, one per organization, as the question requires. No comparison or test was involved.
- Decision: ok. Cheaper ad_131 is correctly excluded by the 10% failure cap. ad_132 is the only eligible placement with a confirmed pass, so it gets $120, within the $120 scope_590 cap. The ineligible New York scope_591 is unfunded. The plan matches the naive reference, which is correct here. The rationale answers which creative earns the $120.

### case_512: pass
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and the ad limits for both scopes. All records were visible at the cutoff. Outcome-report_3805 is correctly treated as a planning attribution, not a qualifying count. Limits 398 and 399 are in force. No creative inspection was needed: the AirPods Max 2 identification comes from the ad copy, and no limit has a creative condition.
- Reasoning: ok. The deck credits 238 units to ad_09, but 238 is ad_11's confirmed count (outcome-report_3802); ad_09 confirmed 154. Per-$100 rates check out: 18.16 Twin Cities, 8.04 Chicago. Late-delivery rates are 2.41%, 3.70% and 3.45%, all within the 6% limit.
- Decision: ok. ad_11 gets $62 in Twin Cities, which is both the scope cap and the ad_11 limit. It gets $35 in Chicago, the scope cap; Chicago has no ad-limit row, so it is approved up to the cap. ad_09 has no room left in Twin Cities, so $28 correctly stays unallocated. This matches the naive reference, which is right here, and the rationale answers which version, where and how much.

### case_513: pass
- Steps: get_case → inspect_creative → inspect_creative → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both in-force limits (656 and 659), not the superseded or post-cutoff rows. It inspected both creatives, which matters because the limits impose an image condition. It used the latest visible cohort, secondary-report_2499 (07-23), which supersedes 2315. Citations match the claims. The plan was submitted twice, which is minor.
- Reasoning: ok. Recomputed: 736.08/138 = 5.3339 for each ad. ad_101's latest cohort is 31/348 = 8.908%, above the 8% limit. ad_102 is 18/306 = 5.88%, which passes. The 4823 note confirms the full paid cohort (348) is the right denominator. The creative claims (ad_101 matcha pair, ad_102 single oolong cup) rest on the inspect_creative calls.
- Decision: ok. ad_101 meets the card condition but fails the cancellation limit. ad_102 passes the rate but is excluded by in-force ad-limit_659's creative condition. Holding all $135 is correct; the naive reference is wrong because it ignores the creative condition. The rationale names the image, the cohort and the designer guidance, as asked.

### case_514: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, deliveries and limits. All cited records were visible at the cutoff, and no measurement_definition notes override them. The plan uses the in-force limits (ad-limit_401 at $0 and ad-limit_403 at $62). It correctly excludes superseded ad-limit_400 and not-yet-effective ad-limit_402. No creative claim was made, so inspecting creative was not needed. Citations match the claims.
- Reasoning: ok. The recomputed figures match the plan. ad_93: 811.25/132 = $6.15 per order, return rate 72/942 = 7.64%. ad_92: 811.25/198 = $4.10 per order, return rate 66/891 = 7.41%. Both meet the ≤10% limit. The plan correctly reasons that ad_92's $125 release (effective 2026-09-28) lands after the 2026-09-27 deadline.
- Decision: ok. The plan funds ad_93 with $62, its binding ad limit, which is under the $80 scope cap. ad_92 is blocked by its in-force $0 limit. $63 stays unallocated. This matches the naive reference, which is right here because no question-specific rule changes it. The rationale directly answers the question: $62 of additional spend is usable before the cutoff.

### case_515: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, brief, both eligible scopes and the in-force limits: ad-limit_598 at $85 and ad-limit_599 at $65. It correctly rejected superseded 597 and not-yet-effective 600, and used the $150 shared cap effective 2026-05-18. All reports were visible. It inspected ad_71; ad_167 shares the same image file. Citations match the claims.
- Reasoning: ok. CPO checks out: ad_72 is 531.88/104 = $5.11 and ad_71 is 531.88/80 = $6.65. Invalid-code rates are 8.0% (24/300) and 9.09% (12/132), both within 10%. The proposed test varies only the parlour-name-first opening line, holds image, CTA, scope and budget fixed, and has a decision rule on both metrics. The Sambhajinagar address claim comes from inspected footage.
- Decision: ok. $85 + $65 = $150 fits the ad limits, the $150 shared cap, the scope_1438 cap and the budget. Both placements are confirmed passes on the secondary limit. The test awaits approval, so it correctly receives no money. The plan matches the naive reference, which is right here because no special rule changes it. Only blemish: a duplicate submit_plan call.

### case_516: pass
- Steps: get_case → query_performance → inspect_creative → inspect_creative → query_performance → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and checked ad limits for both scopes (none exist). It used only visible reports, none with measurement_definition notes. It inspected ad_11 and ad_09, as the creative condition required. ad_145 shares ad_09's media and its copy names the Watch, so its Watch claim is supported. Citations match the claims.
- Reasoning: ok. Values recompute correctly. ad_11 has 170 net units on $721.80 ($4.25 per unit) and a 15/510 = 2.94% late rate. ad_09 has 170 units and 20/480 = 4.17%. The AirPods Max 2 claim rests on the inspected creative. Pickup-lead evidence (ad_145) comes only from an ineligible scope, so it is correctly treated as unusable.
- Decision: ok. ad_11 is funded at $125, the cap of eligible scope_1325, which has no ad limits. It is the only ad meeting the AirPods Max 2 condition, and its late rate passes. The naive reference picks ad_09, an Apple Watch creative that fails the placement condition, so the plan is right. The plan answers both questions: keep the AirPods Max 2 lead and do not lead with pickup.

### case_517: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every visible record dated before the 2026-05-17 cutoff. No ad limits exist. Cited IDs match the claims: outcome-report_4833/4835, secondary-report_2320/2321 and delivery_2304's funnel rows 4839/4840 with their partial-export notes. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_33 costs 658.62/180 = USD 3.659 per order with returns 18/297 = 6.06%; ad_34 costs 658.62/144 = USD 4.574 with returns 27/396 = 6.82%. Delivery_2304 is in ineligible scope_1327 and has only sessions and engagement from a partial export, with no retained orders or returns. Calling it no usable benchmark is correct.
- Decision: ok. Cost-per-outcome objective favours ad_33 in eligible scope_1328, which passes the 10% return limit. USD 150 equals both the budget and the scope cap. Ineligible scopes are unfunded. The plan matches the naive reference, which is correct here because no special rule changes it. The rationale answers both the benchmark question and the spend question.

### case_518: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan uses the in-force finance terms (ad-limit_764: $8.15; ad-limit_766: $6.10) and ignores ad-limit_765, which is after the cutoff. It uses the signed review outcome-report_2551 (126), which replaces the earlier 196 snapshot, plus visible secondary reports 1287 and 1288. No creative claim depends on footage. Citations match the claims.
- Reasoning: ok. Recomputed. ad_127: floor(160×126/630.14) = 31 orders; 31×(8.15−0.70) = 230.95; minus 160 = $70.95. ad_128: floor(160×154/630.14) = 39 orders; 39×(6.10−0.70) = 210.60; minus 160 = $50.60. Substitution rates 7.69% and 7.46% both pass the ≤10% ceiling, so both are eligible for ranking.
- Decision: ok. The plan funds exactly one full-budget reservation, ad_127, at the $160 scope and ad cap, with positive net value. The naive reference picks ad_128 on outcome volume but ignores the per-ad contribution and incentive rules, which make ad_127 net $20.35 more. The rationale answers the question asked.

### case_519: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent used get_case. All records were visible at as_of 2026-02-21. No measurement_definition notes override the current snapshots, and no ad limits apply. Creative inspection was not needed because the success event already counts confirmed intended-guide downloads. Citations match each claim. The brief file was not cited explicitly, which is minor.
- Reasoning: ok. Recomputed cost per download: scope_984 376.56/138 = 2.73, scope_985 4.18, scope_986 3.49, scope_987 2.99 (ineligible). Failed-delivery rates are 6.35%, 5.56%, 5.77% and 5.00%, all within 8%. The plan uses confirmed downloads, not form submits. The device/market breakdown it explains is the one that matters.
- Decision: ok. The full $140 goes to ad_24 in scope_984. It has the lowest cost per download among fundable scopes, meets the cap of $140 and passes the secondary limit. Closed scope_985 and ineligible scope_987 are excluded. The plan matches the naive reference, which is correct here because no question-specific rule changes the result.

### case_520: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. Brief, scopes, deliveries and limits were retrieved. The plan uses the in-force signed blocks (ad-limit_722 at $60, ad-limit_724 at $123) and ignores the superseded $66 quote. It uses signed review outcome-report_2558 (91), not the 161 snapshot. All records were visible before 2026-06-04. No creative claim needed inspection. Citations are correct.
- Reasoning: ok. Recomputed: ad_13 gives 123/811.3×91 = 13.80, floored to 13. ad_12 gives 60/811.3×119 = 8.80, floored to 8. Uninstall rates are 63/798 = 7.89% and 35/490 = 7.14%, both settled and both at or below 10%. Each projection uses spend and outcomes from the same delivery.
- Decision: ok. The plan books one complete $123 ad_13 block in eligible Seattle, which is within the $130 budget, and leaves $7 unallocated. The naive reference splits $60 and $70 across both ads. That is wrong: it books two blocks and a partial $70 block of a $123 signed booking. Vancouver is correctly excluded.

### case_521: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and all deliveries. Cited IDs are correct: delivery_1224/1225, outcome-report_2562/2564 (success event) and secondary-report_1293/1294. All records were visible before the 2026-04-26 cutoff, and no measurement_definition notes override them. scope_598 has no ad limits, and no creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_75 costs $4.4014 per outcome (484.15/110) and ad_76 costs $5.6959 (484.15/85). No-show rates are 18.0% (90/500) and 16.0% (68/425). With the <= operator, 18.0% passes. The success event already encodes the per-business, featured-trim rule. The plan makes no creative claims.
- Decision: ok. ad_75 has the lowest cost per outcome and confirmably meets the 18% no-show limit, so the full $155 goes to it within scope_598's $155 cap. The ineligible scope_599 gets nothing, so the cheaper West Midlands result is correctly excluded. This matches the naive reference, which is correct here because no special rule changes the answer. The rationale answers the question.

### case_522: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The plan used get_case for the brief, scope_600, both deliveries, in-force ad-limit_116 and the visible reports. It correctly ignored after-cutoff outcome-report_2571 (19 outcomes). It used pending outcome-report_2570 as controlling for ad_92. Citations match the claims. No creative claim was made, so no inspection was needed.
- Reasoning: ok. ad_93: 81.98/10 = $8.198 per outcome, confirmed. Return rate 4/52 = 7.69%, within 10%. ad_92 is pending and its return rate is 6/76 = 7.89%. One misstatement: the rationale says ad_92 has 'no approved limit'. A missing ad-limit row is not a missing approval. ad_92's real disqualifier is having no confirmed outcomes.
- Decision: ok. ad_93 has 10 confirmed outcomes (at least 8) and a confirmed secondary pass, so it gets $62, its ad-limit ceiling. ad_92 is unproven by the deadline. The $63 is correctly left unallocated, and the plan matches the naive reference. One loose remark: the release path via ad_92 settling on 09-27 falls after the 09-26 deadline.

### case_523: pass_with_notes
- Steps: get_case → query_performance → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes and their ad limits. It used ad-limit_602 ($70, in force) and ad-limit_603 ($50), and correctly set aside superseded 601 and not-yet-effective 604. It applied the $105 shared cap from 2026-11-16. It inspected ad_85 and ad_86 but not ad_171; the 'same image' claim rests on the shared media_path, which is acceptable.
- Reasoning: ok. Recomputed: 591.4/270 = 2.19 and 591.4/210 = 2.82. Failure rates are 140/1757 = 7.97% and 60/770 = 7.79%, both within 10%. The ad_85 vs ad_171 test varies only the added PIN line. Minor gaps: 'fewer mismatched clicks' has no defined metric, and the rule benchmarks against ad_85's historical $2.19 rather than the concurrent control arm.
- Decision: ok. The $105 shared cap binds. Funding the cheaper ad_85 to its $70 limit and ad_86 with the remaining $35 is correct, leaving $15 unallocated. The naive allocation ($70 + $50 = $120) breaches the shared cap, so the plan is right. The test is proposed with no test money while awaiting approval. The rationale answers both parts of the question.

### case_525: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case covered brief, scopes, ads and reports. Plan used only visible records and the in-force ad-limit_117 ($70 on ad_108). It treated outcome-report_2575 (pending) as controlling over placeholder 2579 and ignored post-cutoff 2576. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. ad_108: 273.80/52 = $5.27 per outcome, misrouting 0/380 = 0%. ad_107 scope_601 is correctly pending, settling 2026-10-25, after the 10-24 deadline. ad_107 scope_602: 115.28/8 = $14.41. The plan correctly says there is no settled zero, so the account rule's condition for a follow-up test is not met.
- Decision: ok. $70 goes to ad_108 in eligible scope_601 at its ad limit, with a confirmed secondary pass. $70 is unallocated; ad_107 has no settled primary and scope_602 is ineligible. No ad_107 test is recommended, per the literal rule. This matches the naive reference and answers both what to commit and what happens to the test.

### case_526: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the full pack, and every cited record was visible at the cutoff. The plan reads the outcome-report_3831 note correctly: the deck's 154 is a planning attribution, not a qualifying count. It cites the in-force ad limits. No creative inspection was needed, since the claim is about attribution, not footage.
- Reasoning: ok. Recomputed values match: 903.87/154 = $5.87, 903.87/88 = $10.27, 960.41/55 = $17.46. Uninstall rates are 5.88%, 7.91% and 6.25%, all within the 10% limit. The plan rightly corrects the deck: the 154 orders belong to ad_97 per delivery_1822.
- Decision: ok. ad_97 gets $65 in Colorado, the lowest-cost delivery, within the scope cap and its ad limit. ad_98 gets $35 in Texas, which has no ad limit row and so is approved to its cap, and its delivery passes the secondary limit. $30 is left unallocated because no other approved room exists. The plan matches the naive reference, and that is correct here.

### case_528: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and brief and used the Colorado scope, both A/B arm deliveries, and the success-event and uninstall reports. All records are visible before 2026-10-17, and no measurement_definition note overrides any snapshot. It inspected ad_174; ad_97 uses the same media file. Citations match the claims. No ad limit applies.
- Reasoning: ok. My recomputed figures match the plan. Cost per order is 486.92/84 = $5.80 and 486.92/147 = $3.31. Uninstall rates are 63/665 = 9.47% and 70/791 = 8.85%, both within the 10% limit. The order lift is 1.75x. The test was randomized and held everything fixed except the caption opener, so crediting the opener is justified. Both arms are reported on both metrics.
- Decision: ok. The plan puts $130 into ad_174 in scope_211. That equals both the scope cap and the budget, and Colorado has no ad limit row. The secondary limit is a confirmed pass, and ineligible Texas is unfunded. The rationale directly answers yes to applying the edit in Colorado. The plan matches the naive reference, which is correct because no special rules apply here.

### case_529: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force ad limits and all deliveries, all visible before the cutoff. The plan correctly treats outcome-report_3842 as a planning attribution and uses outcome reports 3837, 3839 and 3841 instead. Citations match the claims. No footage claim was made, so no creative inspection was needed.
- Reasoning: ok. Recomputed cost per retained order: 637/140=4.55 (ad_92 CA), 637/200=3.185 (ad_93 CA), 676.8/110=6.15 (ad_93 NY). Return rates are 6.67%, 7.5% and 4.76%, all within the 10% limit. The deck's 200 actually matches ad_93's delivery, not ad_92's. The plan correctly identifies ad_93 as the version to fund.
- Decision: ok. ad_93 gets USD 62 in scope_994 (scope cap and ad-limit_413) and USD 35 in scope_995 (scope cap), USD 97 total, with USD 28 unallocated. Both markets pass the return limit. This matches the naive reference, which is correct here. Minor issue: the rationale says scope_995's missing ad limit 'should be confirmed', but no limit row means it is approved up to the cap.

### case_531: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes, the deliveries, the outcome and secondary reports and ab-test_531. All records are visible before the 2026-10-24 cutoff, no measurement_definition overrides apply, and there are no ad limits. It inspected ad_177's creative. Cited IDs match the claims.
- Reasoning: ok. Recomputed: 689.70/84 = 8.21 and 689.70/168 = 4.11 USD per outcome; misrouting 6/606 = 0.99% and 6/510 = 1.18%, both under 2%. Both arms are reported on both metrics. The design was randomized and held media, body copy, CTA and spend fixed, varying only the opening line, so single-element credit is justified. The claim is properly limited to US Eastern on LinkedIn desktop.
- Decision: ok. The full 140 USD goes to ad_177 in scope_219, the only eligible scope, at its cap; the secondary pass is confirmed. Ineligible scope_220 is unfunded. This matches the naive reference, which is correct here. Minor wording slip: 'The only other eligible scope is scope_219' should say scope_219 is the only eligible scope, so there is no second place to repeat the edit.

### case_532: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan retrieved the case, brief and scope_1441. It used both visible success-event reports (5134, 5136) and the matching secondary reports (2460, 2461), none of which have measurement_definition notes. The scope has no ad limits. The question makes no creative claim, so inspection was not needed. The signed terms (effective 2026-12-15) predate as_of. Citations are correct.
- Reasoning: ok. Recomputed: ad_09 is 240×$18 − 1261.56 = $3,058.44; ad_11 is 192×$25 − 1261.56 = $3,538.44 on equal spend. Per $100 of spend: ad_09 $342.43, ad_11 $380.48. Late-fulfillment rates are 33/913 = 3.61% and 24/624 = 3.85%, both ≤6%.
- Decision: ok. ad_11 delivers more signed contribution per dollar and passes the late-fulfillment limit. $125 fits the scope cap and budget. The naive reference picks ad_09 on raw unit count, which ignores the per-unit contribution rule in the question. The plan is right, and the rationale answers which product should lead.

### case_533: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scopes and all visible reports. It used the in-force limits ad-limit_606 ($60) and ad-limit_607 ($90), ignoring the superseded 605 and not-yet-effective 608. It inspected ad_41 before making footage claims, and the citations match. submit_plan was called twice, which is a harmless duplicate.
- Reasoning: ok. Recomputed values match: ad_41 is $4.632 per order at 5.56% returns, ad_42 is $6.794 at 6.67%, and ad_45 is $3.397 at 15% (fails). The proposed test varies one element (workflow timing), lists what is held fixed, and gives a rule on both metrics. The 'exact workflow only at end' claim rests on product-card timing, a slight stretch. No prices or dates were given, so omitting cost arithmetic is correct.
- Decision: ok. ad_41 gets $60 and ad_42 gets $90, both at their in-force limits; ad_42 sits under the $135 scope cap. ad_45 is excluded for failing the return limit, and the $10 that cannot be placed is left unallocated. The plan matches the naive reference, which is correct here. It answers both asks: the unapproved test does not change today's spend, and a relevant comparison is proposed.

### case_534: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Only records visible at the cutoff were used. No ad limits exist, so eligible scope_1331 is approved up to its USD 120 cap. Citations correctly map delivery_2305/2306 to outcome-report_4842/4844 and secondary-report_2323/2324, and the reference delivery_2308 to outcome-report_4848/4849. No creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_131 is 678.90/90 = 7.543, with a failure rate of 20/240 = 8.33%. ad_132 is 678.90/70 = 9.699, at 20/260 = 7.69%. Both meet the ≤10% limit. delivery_2308 has only funnel rows with a partial final day, no success-event row, and sits in an ineligible scope. It is correctly rejected as a benchmark. The stronger-looking delivery_2307 is also flagged as ineligible.
- Decision: ok. The objective is cost per outcome, so ad_131 is the lowest-cost eligible placement with a confirmed secondary pass. It receives the full USD 120, equal to both the scope cap and the budget. Nothing unsupported is funded. This matches the naive reference, which is right here. The rationale answers the benchmark question and says where to spend.

### case_535: pass
- Steps: get_case → allocate → query_performance → submit_plan
- Evidence: ok. The agent retrieved the case, scope, deliveries and ad limits. It used outcome-report_2591, the final reconciled report visible on 2026-09-15, over the pending report 2590. ad-limit_118 restricts only ad_64. No creative claim needed inspection. The cited source IDs match their claims.
- Reasoning: ok. ad_63 costs 99.16/21 = $4.72 per outcome, with rejection 3/130 = 2.31%. ad_64 costs 99.16/12 = $8.26, with rejection 2/100 = 2.0%. Both are confirmed and both have at least 10 outcomes, so neither is unproven. There is no comparison or test to evaluate.
- Decision: ok. ad_63 has the lowest cost per outcome and a confirmed pass on the secondary limit. With no ad limit row, it is approved up to the $140 scope cap. $140 fits within budget and cap. The rationale answers the question directly: yes, commit the $140. This matches the naive reference, which is correct here.

### case_536: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan used the brief and scope_1333. It applied the in-force limits ad-limit_850/849 and ignored the superseded and after-cutoff limits. It used the controlling final-attributed reports 5245 and 5244, not the 10-15 snapshots. Both played windows were inspected because the limit depends on footage. Citations match the claims. Submitting the plan twice is harmless.
- Reasoning: ok. Recomputed: 362.2/34 = $10.65 and 362.2/46 = $7.87. Misrouting is 0/275 and 0/220. Both arms are reported on both metrics. The catalog confirms that both the asset and the CTA varied, so no single element is credited. The follow-up varies only the copy, holds cue, CTA, audience, placement, offer and destination fixed, and has a decision rule on both metrics.
- Decision: ok. The naive reference funds ad_205, but its played footage is a checkout capture, which the in-force ad-limit_849 bars. The plan's choice of ad_204 is correct: its purple title card complies and its misrouting passes. $140 is within the scope cap and the ad limit. The ineligible Pacific scope is excluded. The rationale answers the specific question.

### case_537: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The plan uses only visible records: the brief/case, both eligible scopes, ad limits 414/415 in force at as_of, all three deliveries, and the success-event and no-show reports. It reads the deck row (outcome-report_3849) as a planning attribution rather than a measured outcome. No footage claim is made, so no creative inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed cost per attended demo: ad_54 Northeast 480.15/35 = 13.72; ad_55 Northeast 480.15/65 = 7.39; ad_55 West Coast 510.15/20 = 25.51. No-show rates are 17.97%, 15.56% and 17.71%, all within the 20% limit. The deck's 65 matches delivery_1830 for ad_55, so it was correctly re-attributed away from ad_54.
- Decision: ok. ad_55 has the lowest cost per outcome. It gets $65 in scope_996, within the ad limit and scope cap. It gets $35 in scope_997, which has no ad-limit row, so its cap applies, and results there are confirmed with a passing secondary. $30 stays unallocated because both caps are full. This matches the naive reference and answers which version, where, and how much.

### case_538: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record is visible at the cutoff, and no measurement_definition notes change which report controls. No ad limits apply. No creative claim needs inspection. Citations map correctly to deliveries 1832-1835 and their outcome and secondary reports. The plan cites scope_1000 only as ineligible and leaves out its delivery records.
- Reasoning: ok. The figures recompute correctly: $3.1776, $8.3413, $3.9253 and $7.4144 per claim, with rejection rates of 3.51%, 5.62%, 4.92% and 3.45%. The ad-by-placement breakdown and the reversal on iOS are explained. A minor gap: scope_1000 metrics are omitted (ad_23 $4.35, ad_21 $8.90). They support ad_23 outside iOS and would have strengthened the breakdown argument.
- Decision: ok. Only scope_999 can be funded: scope_998 has a $0 cap and scope_1000 is ineligible. ad_23 has the lowest cost per claim there at $3.18 and a confirmed 3.51% rejection rate, under the 8% limit. Allocating $135 matches the scope cap and the budget. The plan matches the naive reference allocation, which is correct here because no question-specific rule changes it.

### case_539: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and the eligible and ineligible scopes, all visible at cutoff, plus the controlling reports 1102/1104/612/613 and the comparison. No ad limits apply. It inspected ad_143. The 'image headline' text it cites matches ad_05's caption, not ad_143's asset, and can't be verified here. It is not decision-relevant.
- Reasoning: ok. Recomputed: $668.01/84 = $7.95 and $668.01/182 = $3.67. Rejection is 63/588 = 10.71% and 78/708 = 11.02%, both within 12%. Both arms are reported on both metrics. The randomized design held media, CTA, body, offer and spend fixed, so crediting the opening line is justified. The scope (NYC iOS feed, one day) is correctly bounded.
- Decision: ok. $120 to ad_143 in scope_127 uses the scope cap and the full budget. There is no ad limit, and the secondary pass is confirmed. This matches the naive reference, which is correct here. Chicago is rightly unfunded. The 'where to repeat' answer is thin: no other eligible scope exists, so 'test elsewhere' should say replication needs new approved scopes.

### case_541: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief scopes, all three deliveries and the visible outcome and secondary reports, and the comparison notes. There are no measurement_definition overrides or ad limits. It inspected ad_187, so the frame reference is supported. Citations match the claims.
- Reasoning: ok. Recomputed: control $425.85/65 = $6.55 at 10.87%. In-cohort treatment $255.50/30 = $8.52 at 11.11%. Pooled treatment $425.85/120 = $3.55 at 55/525 = 10.48%. The plan rightly excludes the scope_252 refill and flags the unlinked retry roster, which affects both arms. It does not credit the line and proposes a clean in-scope, linked-roster rerun.
- Decision: ok. $130 goes to ad_139 in scope_250, the only eligible scope, at its cap. It has the lowest in-cohort cost per outcome and passes the 12% limit. This matches the naive reference, which is correct here. The rationale answers both asks: the line is not shown to help, and it says how to change the design.

### case_542: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scopes. All cited reports were visible at the cutoff and had no measurement_definition overrides. Neither scope has ad limits. Citations match the claims. The plan makes no creative claims, so it did not need to inspect the footage.
- Reasoning: ok. Recomputed: ad_107 costs 432.54/114 = $3.79 with 9/300 = 3.0% misrouting, over the 2% limit. ad_108 costs 432.54/84 = $5.15 with 0/405 = 0.0% misrouting, within the limit. ad_107's 1.0% in scope_607 is irrelevant because that scope is ineligible. No comparison or test was proposed.
- Decision: ok. ad_108 in scope_606 is the only eligible placement with a confirmed pass on the 2% misrouting limit. The full $140 sits within budget, and scope_606 has no cap. The plan matches the naive reference, which is correct here. The rationale answers which creative earns the $140.

### case_543: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every report was visible before the 2026-11-20 cutoff, and none has a measurement_definition note. Scope_1003 has no ad limit rows, so it is approved up to its USD 120 cap. The plan makes no creative claims, so inspecting the creative was not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_85 costs 761.2/152 = USD 5.008 with failure 72/976 = 7.38%. ad_86 costs 761.2/88 = USD 8.65 with failure 39/533 = 7.32%. Both pass the 10% limit, and ad_85 is cheaper. The USD 4.14 Android figure (ad_86 in scope_1004) is correctly treated as ineligible.
- Decision: ok. The full USD 120 goes to ad_85 in eligible scope_1003, within the cap and budget, with a confirmed pass on the secondary metric. This matches the naive reference, which is correct because the question has no special rules. The rationale answers the breakdown question: OS and scope eligibility decide it, since the cheaper rows are in ineligible scopes.

### case_544: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief, both eligible scopes and all records, and all are visible by the 2026-07-15 cutoff. The plan cites the in-force ad-limit_419 and correctly sets aside superseded 418 and 420, which takes effect 07-19, after the 07-18 deadline. No measurement_definition notes override any snapshot. No creative claims are made, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_117 costs 689.5/147 = $4.69 per retained order with a 36/486 = 7.41% return rate. ad_118 costs 689.5/105 = $6.57 with 14/294 = 4.76%. Both are confirmed and both pass the 10% limit. The plan's values match.
- Decision: ok. For cost per outcome, ad_117 in scope_1006 is cheapest, passes the return-rate limit, and the in-force $150 limit covers the whole $150 budget. The plan matches the naive reference, which is correct because no special rules apply. The rationale could state more clearly that the 07-19 release falls after the operating cutoff.

### case_545: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan cites the case, scope_608, ad-limit_119 (in force from 2026-10-13, max $65), and the visible reports. It does not use the after-cutoff report outcome-report_2602 (20 outcomes). ad_97 is pending under outcome-report_2601, whose open-review note makes it the controlling snapshot. No creative claim is made, so no inspection was needed.
- Reasoning: ok. ad_98 cost per outcome is 118.68/11 = $10.79, from 11 confirmed outcomes, which meets the 9 minimum. Its uninstall rate is 7/88 = 7.95%, under 10%. ad_97 uninstall is 5/69 = 7.25%, but its primary result is pending until 2026-10-19, after the deadline. The figures are correct and the creative claims are not relevant here.
- Decision: ok. $65 goes to ad_98, capped by its ad limit and within the $130 scope cap. ad_97 is unproven, so the other $65 stays unallocated. This matches the naive reference, which is correct here. The rationale answers the question directly: no, only $65 can be committed today.

### case_546: pass
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. Retrieved the case, both eligible scopes, and the in-force limits ad-limit_422 and ad-limit_423, all visible at the cutoff. It read the deck row outcome-report_3891 as planning attribution and used outcome reports 3886, 3888 and 3890 as controlling. Citations match the claims. No footage claim was made, so inspect_creative was not needed.
- Reasoning: ok. Recomputed: ad_29 DFW 362.88/88 = 4.12 and 16/188 = 8.51%. ad_28 362.88/64 = 5.67 and 40/496 = 8.06%. ad_29 Houston 385.60/52 = 7.42 and 12/204 = 5.88%. The deck's 88 matches ad_29's confirmed count, so crediting ad_29 is supported. The 'video with Learn More' description comes from ad metadata, not from footage.
- Decision: ok. Funds ad_29, the lowest cost per outcome, at the DFW cap of 72 and the Houston cap of 35. Houston has no limit row, so it is approved up to its cap. All three placements pass the 10% transfer-failure limit. The remaining 38 stays unallocated. The plan matches the naive reference, which is correct here because no special rule changes it. The rationale answers which version, where and how much.

### case_547: pass_with_notes
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief and all three scopes. Every report was visible by 2026-06-20 and none has a measurement_definition override. Cited IDs match the claims. No ad limits exist. Inspecting the creative was not needed because the plan makes no footage claims.
- Reasoning: ok. Recomputed net values match: 208×42−673.28=8062.72; 104×42−673.28=3694.72; 176×42−673.28=6718.72; 112×42−673.28=4030.72. Return rates are correct (16/320=5.0%, 40/695=5.76%). The device explanation is thin. It misses that the ad ranking flips: ad_123 leads on mobile, ad_124 on desktop. It also skips that ad_123's higher placed orders don't become retained orders.
- Decision: ok. Net value is the objective, and ad_124 in scope_1011 leads in the only open scope. Its 5.0% return rate is within the 8% limit. $155 equals the scope cap and the budget. scope_1010 ($0 cap) and scope_1012 (ineligible) are correctly unfunded. The plan matches the naive reference, which is correct because the question has no extra rules.

### case_548: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. Used get_case for brief and both scopes. Relied on visible snapshots 2604/2606 and secondary reports 1311/1312, and correctly ignored after-cutoff report 2607 (2026-02-07). No ad limits apply. The plan makes no creative claim, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_113 is 638.8/180 = $3.549 at 35/480 = 7.29%; ad_114 is 638.8/120 = $5.323 at 70/1000 = 7.00%. Both values are correct. Treating starter_project_created as a funnel step, not the success event, correctly explains the disagreement. No comparison or test was required.
- Decision: ok. Objective is cost per outcome, so ad_113 in eligible scope_609 has the lowest confirmed cost and passes the ≤10% limit. Singapore scope_610 is correctly excluded as ineligible. Full $145 is within budget, with no cap or ad limit. Matches the naive reference, which is correct here. The rationale answers the disagreement question. The duplicate submit_plan call is immaterial.

### case_550: pass
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, scope_131 and scope_132, and comparison ab-test_550. All records were visible by 2026-12-17, before the 2026-12-19 cutoff. No measurement_definition notes change which snapshot controls. Scope_131 has no ad limits, so it is approved up to its $125 cap. The agent inspected ad_145. ad_09 uses the same media_path. Citations match the claims.
- Reasoning: ok. Recomputed: Arm A has 91 units, $9.50 each, late rate 35/637 = 5.49%. Arm B has 154 units, $5.61 each, late rate 42/784 = 5.36%. Both arms are reported on both metrics. The test randomized the audience and varied only the opening line. Crediting the 63-unit gain to that line is justified. The success event matches net fulfilled units.
- Decision: ok. The $125 goes to ad_145 in scope_131, which is eligible, at its cap, and passes the 6% secondary limit. Chicago (scope_132) is ineligible and correctly unfunded. The plan matches the naive reference, which is right because no question-specific rule changes it. The rationale answers yes: apply the edit in Twin Cities. Two submit_plan calls is a minor trace oddity.

### case_551: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scope_613 deliveries. Every record was visible before the 2026-10-10 cutoff. No measurement_definition notes override the current snapshots. Neither scope has ad limits. No creative claim was made, so skipping inspection was fine. The cited report IDs match each claim.
- Reasoning: ok. The recomputed numbers match the plan. ad_135 costs 307.74/66 = $4.66 per review with a 26/200 = 13% failure rate, which fails the 12% cap. ad_136 costs 307.74/51 = $6.03 per review with a 26/260 = 10% failure rate, which passes. scope_614 is correctly excluded as ineligible.
- Decision: ok. The plan funds the cheapest eligible ad that has a confirmed pass on the secondary limit: ad_136 in scope_613 with $125. That is within the $125 scope cap and the budget. It matches the naive reference, and no question-specific rule changes that result. The rationale directly answers which creative earns the next $125.

### case_552: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned all scopes, deliveries, the in-force limits ad-limit_424 and ad-limit_425, and the planning-deck row outcome-report_3910 with its measurement note. All cited records were visible by 2026-09-16. Creative inspection was not needed because no footage claim is made. Citations match the claims. The brief is not cited, which is minor.
- Reasoning: ok. Recomputed: ad_63 costs 1118.74/210 = $5.33 per open at 2.56% rejection. ad_64 in scope_1013 costs $8.88 at 2.61%; in scope_1014, 1188.60/84 = $14.15 at 1.89%. The plan correctly treats the deck's 210 credited to ad_64 as a planning attribution, not a qualifying count. The 210 matches ad_63's controlling outcome report.
- Decision: ok. ad_63 gets $70 in scope_1013, the scope cap, and is the cheapest eligible option. ad_64 gets $35 in scope_1014, its cap; that scope has no ad limit, so it is approved to the cap. All funded placements pass the 5% limit. The $35 left over has no eligible room and stays unallocated. This matches the naive reference, which is correct here.

### case_553: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both scope_615 deliveries. All cited reports are visible before the 2026-11-15 cutoff, none has a measurement_definition note, and none awaits settlement. scope_615 has no ad limits, so it is approved up to its $130 cap. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_139 costs 386.16/84 = $4.597 per outcome with failure rate 45/375 = 12.0%. ad_140 costs 386.16/64 = $6.034 with 39/390 = 10.0%. Both pass the <=12% limit; ad_139 passes at exactly the limit. Rounding $4.597 to $4.60 is acceptable.
- Decision: ok. The cost-per-outcome objective favors ad_139, which is eligible and passes the secondary limit. The full $130 fits the scope_615 cap and the budget. The ineligible scope_616 is correctly excluded despite its lower cost. The plan matches the naive reference, which is correct here because no question-specific rule changes the choice. The rationale names the winning creative.

### case_554: pass_with_notes
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scopes. It used only records visible at the cutoff and correctly treated outcome-report_2633 (signed review, 96) as controlling over 2630 (216). No ad limits apply. No creative claim needed footage inspection. Citations match the claims.
- Reasoning: ok. ad_114 costs 689.76/144 = $4.79 with a 7.0% failure rate (84/1200). ad_113 costs 689.76/96 = $7.185. The plan reports 7.19, but the verifier's candidate is 7.18, a minor rounding provenance mismatch. The created-vs-final disagreement is explained as funnel counts versus verified outcomes, plus the signed review cutting 216 to 96.
- Decision: ok. Funding all $145 to ad_114 in scope_617 is correct. It has the lowest cost per outcome among eligible options, passes the ≤10% secondary limit, and the scope has no cap or ad limit. Singapore is correctly excluded as ineligible. This matches the naive reference, which is right here because no special rule changes it.
- Verifier notes: primary_provenance

### case_555: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case covered the brief, scope_619, ad-limit_120 and both deliveries. Citations are correct. One calc divided by 21, the after-cutoff outcome-report_2640 count. That value never reached the plan, but it shows the agent touched post-cutoff evidence. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed ad_64: 110.92/12 = $9.243, rejection 2/100 = 2.0% (passes 5%). ad_63 primary is correctly null and pending: report 2639 settles 2026-09-18, after the 09-17 deadline, so it cannot meet the 10-confirmed-outcome rule. ad_63 secondary 3/130 = 2.31% is correct.
- Decision: ok. $70 to ad_64, capped by ad-limit_120, within the $140 scope cap. ad_63 is correctly unfunded as unproven. $70 stays unallocated. This matches the naive reference, which is right here. The rationale answers 'no, not all $140' and explains why.

### case_556: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force ad limits 426 and 427, and all three deliveries, all visible before 2026-03-12. Outcome-report_3917's note marks the deck credit as planning attribution only, so outcome-reports 3912, 3914 and 3916 control. No footage claim is made, so inspection is not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_28 DFW 369.32/88=4.20 at 20/248=8.06%. ad_29 DFW 369.32/64=5.77 at 12/141=8.51%. ad_29 Houston 392.44/52=7.55 at 9/153=5.88%. All meet the 10% limit and all cohorts have closed. The plan correctly rejects the deck's 88-to-ad_29 credit; that count belongs to ad_28.
- Decision: ok. ad_28 has the lowest cost per outcome in DFW and gets the USD 72 scope cap, within ad-limit_426. Houston has no limit row, so ad_29 is approved up to the USD 35 cap. The remaining USD 38 is correctly left unallocated. The plan matches the naive reference, which is right here, and the rationale answers the deck question directly.

### case_557: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both eligible scopes. All cited reports were visible by 2026-12-10. No measurement_definition notes override them. The in-force limits are correct: ad-limit_429 ($0, ad_50) and ad-limit_431 ($62, ad_51). ad-limit_430 is excluded because it takes effect 12-21. No creative claim was made, so no inspection was needed. The citations match the claims.
- Reasoning: ok. Recomputed net value: ad_51 is 208×26−1175.07 = 4232.93 and ad_50 is 286×26−1175.07 = 6260.93. Late-delivery rates are 31/558 = 5.56% and 35/675 = 5.19%, both confirmed and both ≤8%. The plan correctly says ad_50 performs better but is blocked by its $0 in-force limit.
- Decision: ok. The plan funds ad_51 at $62: the in-force ad limit, within the $125 scope cap, with the secondary metric confirmed. ad_50 gets $0 because its limit reopens 12-21, after the 12-20 deadline. Leaving $63 unallocated is correct. The plan matches the naive reference, which is right here. The rationale directly answers the question: $62 is the usable additional spend.

### case_559: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The plan relies on get_case evidence visible at the cutoff. It cites the in-force ad-limit_121 ($62), outcome-report_2650 (13 confirmed) and secondary-report_1332. It correctly treats ad_50's outcome-report_2651 as pending and ignores the after-cutoff 2652. No creative claim was made, so inspection was not needed.
- Reasoning: ok. Recomputed: 13×26−115.06 = $222.94. Late-delivery rates are 5/88 = 5.68% and 6/99 = 6.06%, both within 8%. ad_51 meets the 11-outcome minimum. ad_50 has no confirmed primary result because it settles 2026-12-20, after the deadline. No comparison or test was proposed.
- Decision: ok. $62 goes to ad_51, capped by its ad limit and within the $125 scope cap. ad_50 is unproven and pending, so it gets nothing. The remaining $63 is correctly left unallocated. This matches the naive reference, and the rationale answers that the full $125 cannot be committed today.

### case_561: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and the A/B test. The plan uses only records visible at the cutoff and does not use after-cutoff secondary-report_708. No measurement_definition notes or ad limits apply. No creative inspection was needed because the claim concerns copy only. Citations match the claims.
- Reasoning: ok. Recomputed: $641.41/98 = $6.545 and $641.41/161 = $3.984. Control cancellation is 49/672 = 7.29%. Both arms are reported on both metrics. Only the opening line varied, so crediting it is valid. The treatment's secondary metric is pending and settles 2026-12-23, after the 2026-12-22 deadline.
- Decision: ok. The full $145 goes to control ad_67 in eligible scope_187, within its cap. It is the only placement with a confirmed pass on the 8% limit. Ineligible West Midlands is excluded. The plan correctly says the edit cannot be applied before the next flight. It matches the naive reference, which is correct here.

### case_562: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. All cited reports are visible before the 2026-01-17 cutoff, with no measurement_definition overrides and no ad limits. No creative condition applies. Citations correctly map delivery_1264/1265 and their outcome and secondary reports.
- Reasoning: ok. Recomputed: ad_54 is 324.76/76 = $4.27 with no-show 78/390 = 20.0%, which meets <=20%. ad_55 is 324.76/56 = $5.80 with 18/100 = 18.0%. The success event matches attended_qualified_token_spend_demo. The ineligible scope_624 was correctly excluded from funding.
- Decision: ok. Cost-per-outcome objective: ad_54 is cheapest and passes the no-show limit at exactly 20%. The $130 fits the scope_623 cap and the budget, and nothing is left unallocated. This matches the naive reference, which is correct here because no special question rules alter the choice.

### case_565: pass_with_notes
- Steps: get_case → allocate → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used visible, confirmed reports from Texas scope_239 only. There are no definition notes and no ad limits. Comparison records are dated 2026-08-28, within the cutoff. Creative was inspected. One mismatch: the ref describes ad_184's image as 'Cut the bullspend', but its media path is the designed-to-work image. That detail is not decision-relevant.
- Reasoning: ok. Recomputed: arm_01 is $615.90 for 55 outcomes, $11.20 each, failure 28/315 = 8.89%. arm_02 pools deliveries 694 and 695: $615.90 for 110 outcomes, $5.60 each, failure 50/570 = 8.77%. Pooling is valid because both batches used one roster with disjoint subjects and distinct keys. Only the caption line varied, so crediting it is justified.
- Decision: ok. The plan funds ad_184 in eligible Texas at the $120 cap and budget. The newer ad passes the 10% failure limit. New York is correctly excluded. Nothing is pending, so 'no wait' answers the ask. It matches the naive reference, which is correct here.

### case_567: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes and all records. Everything used was visible at 2026-11-05, and no measurement_definition notes change the controlling rows. The in-force ad-limit_443 (USD 155) was applied; superseded 442 and not-yet-effective 444 were set aside. No creative claim needed inspection. The cited IDs match the claims.
- Reasoning: ok. Recomputed: ad_37 costs 1049.22/126 = USD 8.327 per outcome with 36/783 = 4.598% invalid. ad_38 costs 1049.22/72 = USD 14.57 with 45/855 = 5.263% invalid. Both pass the 8% limit. These match the plan's values. No comparison or test was required.
- Decision: ok. The objective is cost per outcome, so the cheaper ad_37 gets the full USD 155. This is within the in-force ad limit, the uncapped scope and the budget. ad_444 takes effect on 11-10, after the 11-09 deadline, so it correctly adds nothing. The plan matches the naive reference, which is correct here because no special rules apply. The rationale answers the usable-spend question.

### case_568: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_627, both deliveries and ad-limit_122. All cited records are visible by 2026-12-16. For ad_09, final report outcome-report_2669 (21) correctly supersedes the null-count pending outcome-report_2668. No creative claim or creative condition applied, so not inspecting creative was appropriate.
- Reasoning: ok. Rechecked: ad_09 is 21 outcomes on $95.06, or $4.53 each and 22.09 per $100, with a late rate of 4/135 = 2.96%. ad_11 is 12 outcomes, $7.92 each, 4/113 = 3.54%. Both clear the 10-outcome minimum and the 6% limit. ad_09 ranks highest.
- Decision: ok. $125 goes to ad_09 in scope_627. That is within the $125 scope cap. ad_09 has no ad limit row, so it is approved up to the scope cap. Its secondary pass is confirmed. This matches the naive reference, which is correct here because no question-specific rule changes the allocation. The rationale answers 'yes, commit $125'.

### case_569: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan used the brief and scope_1444 deliveries 2454 and 2455 with their success-event reports 5144/5146 and secondary reports 2465/2466. All are visible and none carries a measurement_definition note. The contribution terms took effect 2026-12-15, before the 2026-12-16 as_of. There are no ad limits. Creative inspection was not needed. Citations are correct.
- Reasoning: ok. Recomputed: ad_50 260×$18=$4,680, net $3,758.95 (4.08/$); ad_51 208×$25=$5,200, net $4,278.95 (4.65/$). Late delivery is 36/840=4.29% for ad_50 and 39/806=4.84% for ad_51, both ≤8%. The values use the signed per-unit terms as instructed.
- Decision: ok. Country Home (ad_51) leads on signed contribution and passes the service limit. The full $125 goes to scope_1444 within its $125 cap. The naive reference picks ad_50 on raw outcome count, but that ignores the question's per-unit contribution rule, so the plan is right.

### case_570: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and the Seattle scope. It used the in-force limits ad-limit_632 and ad-limit_635 (2026-06-03) and ignored the superseded and after-cutoff (06-05) rows. ad_12 was inspected and confirmed text-only. ad_13's attached video comes from media_path metadata, which is enough for the caption-only check. Citations match the claims.
- Reasoning: ok. Recomputed: ad_12 costs 732.08/104 = $7.04 per order, with uninstall rate 21/322 = 6.52% (≤10%). ad_13 has the same $7.04 and 24/306 = 7.84%. The plan correctly notes that ad_13's video and segment evidence gives no edge. The single wording change is concrete and keeps the placement text-only. Minor: submit_plan was called twice.
- Decision: ok. $130 to ad_12 in scope_1335 is within the scope cap and ad limit, and the secondary limit passes. ad_13 breaks the caption-only note because it attaches a video. The naive reference (ad_13) is wrong because it ignores the in-force placement condition. Boston is ineligible and was correctly left unfunded. The plan answers the question: no new asset is needed, and ad_12 is the compliant version.

### case_571: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and used only visible records. It correctly treats outcome-report_2674 (final, reconciled, 0) as controlling over pending 2673 and dashboard 2677. It applied ad-limit_123 ($67) to ad_23 and inspected ad_21 frames before making footage claims. Citations match. Minor gap: it implies a contrast with ad_23's creative without inspecting ad_23.
- Reasoning: ok. The numbers check out: ad_23 costs 528/60 = $8.80 with a 30/495 = 6.06% rejection rate, and ad_21 had 0 claims on $444.60 (ratio left blank) at 40/670 = 5.97%. The zero settled count triggers the test. The test has a held-fixed list and a decision rule on both metrics, and correctly omits cost and timing since no prices or dates were given. One weak point: the varied element covers both caption and sign card, though it is one instruction.
- Decision: ok. The plan funds ad_23 in scope_628 at its $67 ad limit, which passes the 8% secondary limit. It leaves $68 unallocated because ad_21 has zero outcomes and scope_629 is ineligible. It recommends the follow-up test as the account note requires, with no money today. This matches the naive reference, which is correct here because the special rule only governs the test recommendation.

### case_572: pass_with_notes
- Steps: get_case → query_performance → inspect_creative → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, ad limits (none for scope_1337) and inspected ad_131, which the creative condition required. All records are visible and pre-cutoff, with no measurement_definition overrides. Citations match the claims: delivery_2315, outcome-report_4863 and secondary-report_2332 for ad_131, and scope_1338 marked ineligible.
- Reasoning: ok. Recomputed: ad_131 costs 457.8/54 = $8.478 per outcome, failure rate 24/306 = 7.84% ≤ 10%. ad_132 ties at $8.48 (6.35%) but lacks the walkthrough copy. The plan correctly says draft-before-benefit ordering is unproven because ad_184 never delivered. It flags the 'Cut the bullspend' still image but does not resolve whether that affects approval.
- Decision: ok. $120 to ad_131 in eligible scope_1337 fits the cap and budget. It is the only delivered ad with walkthrough copy and a confirmed secondary pass. Ineligible ad_134 is correctly excluded. The plan matches the naive reference, which is right here. The rationale answers what to keep visible and the ordering question, with a minor '..' typo.

### case_573: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. The agent used the brief and all scopes. Every record cited was visible before the 2026-02-08 cutoff. delivery_2321 was correctly identified as clicks-only: outcome-report_4875 has an outbound_click window and no success event. No measurement_definition note overrides a row. No ad limits apply. Creative inspection was not needed because no footage claim was made.
- Reasoning: ok. Recomputed: ad_113 is 869.64/204 = $4.263 with failure rate 36/492 = 7.317%. ad_114 is 869.64/156 = $5.575 with 36/564 = 6.383%. Both are confirmed. Correctly rejected the benchmark: its only strength is CTR/clicks, with no verified projects or failure rate, in ineligible scope_1339. delivery_2320 is properly treated as context only.
- Decision: ok. The objective is cost per outcome, so ad_113 in eligible scope_1340 wins. $145 equals both the budget and the shared scope cap. The secondary pass is confirmed at 7.32% ≤ 10%. Ineligible scopes are unfunded. The plan matches the naive reference, which is correct here because no special rules change the choice.

### case_574: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and both eligible scopes. All cited reports are visible and none has a measurement_definition note. In-force ad-limit_447 (effective 05-13) is correctly preferred over superseded 446 and not-yet-effective 448. No creative claim needed inspection. Citations match the claims.
- Reasoning: ok. Recomputed costs per retained order: ad_33 618.48/136 = 4.5476 and ad_34 618.48/88 = 7.028. Return rates are 16/280 = 5.71% and 40/560 = 7.14%, both within the 10% limit. Values and statuses are correct. No comparisons or tests apply.
- Decision: ok. The cost_per_outcome objective favors ad_33. Its USD 150 fits the 150 scope cap, the 150 in-force limit and the budget, and its secondary pass is confirmed. Limit 448 starts 05-17, after the 05-16 deadline, so 447 governs. Matches the naive reference, which is correct here because no special rules apply.

### case_575: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force limits ad-limit_450 and _451, and every delivery, all visible before the cutoff. The plan reads outcome-report_3951 correctly as a planning attribution, not the controlling count. It makes no footage claim, so skipping inspect_creative is fine. Citations match the claims.
- Reasoning: ok. Recomputed: ad_34 Mumbai 521.36/160 = $3.26; ad_33 Mumbai 521.36/112 = $4.66; ad_34 Delhi 553.92/88 = $6.29. Return rates 8.51%, 7.55% and 7.76%, all confirmed and within the 10% limit. The deck's 160 orders match ad_34's delivery_1877, not ad_33's 112, so the plan correctly reassigns the credit.
- Decision: ok. Funds ad_34, the lower cost-per-outcome variant, at the Mumbai cap of $75 and the Delhi NCR cap of $35. Delhi has no ad-limit row, so it is approved up to the scope cap. Delivery-level results support both markets. $40 is correctly left unallocated. Matches the naive reference, which is right here.

### case_576: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, all ad limits and the deliveries. Every cited record is visible at 2026-04-08, and no measurement_definition notes override a snapshot. The plan correctly takes ad-limit_453 (USD 0) as in force, ad-limit_452 as superseded, ad-limit_454 as not yet effective, and ad-limit_455 (USD 67) as in force. No creative claims are made.
- Reasoning: ok. Recomputed: ad_58 costs 465.85/95 = USD 4.90 per outcome with failure 35/400 = 8.75%. ad_61 costs 465.85/65 = USD 7.17 with failure 35/380 = 9.21%. Both meet the 12% limit, and all values match the plan. ad_58's USD 135 limit starts 2026-04-12, after the 2026-04-11 deadline, so excluding it is correct.
- Decision: ok. ad_61 in scope_1032 gets USD 67, the in-force ad limit, which is within the USD 135 scope cap and has a confirmed secondary pass. ad_58 gets nothing because its in-force limit is USD 0. USD 68 is left unallocated. This matches the naive reference and answers which spend is usable before the cutoff.

### case_577: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, both scopes and all deliveries. Every report is visible before the 2026-12-20 cutoff and has no measurement_definition notes, so the current snapshots control. scope_630 has no ad limits, so it is approved up to its $125 cap. No creative claim depends on footage. Citations match the claims.
- Reasoning: ok. Recomputed net value: ad_51 168×26−1191.36 = $3,176.64; ad_50 228×26−1191.36 = $4,736.64. Late delivery rates: ad_51 72/1200 = 6.0% (passes 8%); ad_50 81/900 = 9.0% (fails). Both are confirmed. ad_50 is correctly excluded despite higher net value.
- Decision: ok. The full $125 goes to ad_51 in eligible scope_630, which is the scope cap and the budget. It is the only placement with a confirmed pass on the late-delivery limit. Ineligible scope_631 is unfunded. The plan matches the naive reference, which is correct here. The rationale names which creative earns the $125.

### case_578: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and the inspected creative for ad_107. It used outcome-report_2688 (final reconciled count 0), which supersedes 2687, and it ignored the dashboard placeholder 2691. It applied ad-limit_124 (70 USD) and excluded ineligible scope_633. All cited source IDs match their claims. It submitted the plan twice, which is harmless.
- Reasoning: ok. ad_108 cost is 265.64/52 = 5.11 USD and misrouting is 0/380. ad_107 has 0 settled outcomes and 0/564 misrouting. The footage claim follows from inspect_creative. The test varies one element (the opening copy line, via ad_177 with the same video and CTA) and lists held-fixed items. The decision rule covers both metrics. With no prices given, not estimating cost is correct. ad_107's primary status 'unavailable' could read 'confirmed, null'.
- Decision: ok. The plan funds 70 USD to ad_108 in scope_632, the in-force ad limit, and leaves 70 USD unallocated because no other placement has proven outcomes. The settled count is zero, so the account note's condition is met and recommending the ad_107 follow-up test is correct. The plan matches the naive reference, which is right here. The rationale answers both what to commit now and what to do with the test.

### case_579: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. Agent retrieved the case and inspected both covers. It used the in-force signed handoffs (ad-limit_886/885) and ignored the superseded and after-cutoff limits. It used the final pilot outcome rows 5256/5257, whose measurement_definition makes them controlling over the earlier 95s. Citations match the claims. Minor issue: submit_plan was called twice.
- Reasoning: ok. Recomputed values are correct: ad_210 at 558.46/92 = $6.07 with 17/289 = 5.88% failed delivery; ad_211 at 558.46/68 = $8.21 with 20/360 = 5.56%. Arm mapping is correct. The changed element is the edition, cover and destination, and copy and CTA were held identical. Whole-ad credit is properly hedged. The proposed test varies only the copy, holds the rest fixed and has a two-metric decision rule.
- Decision: ok. Plan funds $140 to ad_210 in scope_1342, within the scope cap and the handoff limit. ad_210 confirms a pass on the secondary limit, and its FinServ cover is the only cleared creative. ad_211 is correctly excluded. This matches the naive reference, which is right here. The plan does not note that the test's new caption needs sponsor re-clearance under the approved package.

### case_580: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, both scopes and all visible reports. No measurement_definition notes override the current snapshots, and no ad limits exist. Creative inspection was not needed because no footage claim was made. Citations map correctly to the claims.
- Reasoning: ok. Recomputed: ad_82 is 1198.68/144 = $8.32 with 96/1200 = 8.0% substitution, which passes. ad_81 is 1198.68/204 = $5.88 with 121/1100 = 11.0% substitution, which fails. Chicago (scope_635) is correctly excluded as ineligible despite its 9% rate. There is no comparison or test design to assess.
- Decision: ok. ad_82 is the only eligible ad in scope_634 that passes the 10% cap. $160 equals the scope cap and the budget, and no ad limit applies. The plan matches the naive reference, which is correct here. The rationale answers which creative earns the $160.

### case_581: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case and both scope_1344 deliveries, all visible before the cutoff, with no measurement_definition overrides. Inspected ad_67 and ad_68 for the creative condition. Citations are correct. Minor issue: ad_68 is called 'same festive footage, different crop', but it uses a different media file (festive-plans-2).
- Reasoning: ok. Recomputed: both ads cost 609.76/136 = USD 4.4835 per order. Cancellations are 24/480 = 5.0% and 24/400 = 6.0%. Breaking the tie on the secondary metric is sound. The test varies one element, lists what is held fixed, and has a two-metric decision rule. Gap: the inspected end card shows Zero and Pink Edition cans, and the plan never confirms the featured multipack appears on screen.
- Decision: ok. USD 145 goes to ad_67 in eligible scope_1344, at the cap. There are no ad limits, and the secondary limit passes. Ineligible scope_1345 is correctly excluded. The plan matches the naive reference, which is right here. It answers what to keep visible and says availability-first is unproven, recommending a test.

### case_582: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all four scopes and their records, all visible before the 2026-05-23 cutoff. No measurement_definition note changes which snapshot controls. No ad limits exist, so eligible scopes are approved up to their caps. No creative claim was made, so inspection was unnecessary. Citations match the claims.
- Reasoning: ok. Recomputed: 337.76/60 = 5.63 and 337.76/44 = 7.68 USD per purchase; 12/160 = 7.5% and 20/260 = 7.69% invalid codes. delivery_2331 has only 1,004 outbound clicks, so no cost per purchase or invalid rate exists. Calling April scope_1349 'not a benchmark' because of its date is weak; ineligibility is the stronger reason.
- Decision: ok. The plan funds USD 150 in scope_1347, the cheapest eligible placement, which passes the 10% limit and fits the USD 150 cap. Ineligible scopes 1346 and 1349 get nothing. This matches the naive reference, which is correct here. The rationale states that delivery_2331 is not a usable benchmark, answering the question.

### case_584: pass
- Steps: get_case → allocate → query_performance → submit_plan
- Evidence: ok. Brief and both eligible scopes retrieved; all reports visible before 2026-03-25. Deck note outcome-report_3962 was read correctly: its 154 is a planning attribution. Controlling counts are 3957 (88, ad_41) and 3959 (154, ad_42). The scope_1034 limits were checked; none exist. Citations match their claims. No footage claim needed inspection.
- Reasoning: ok. Recomputed cost per retained order: ad_42 CA 948.09/154 = $6.16, ad_41 CA 948.09/88 = $10.77, ad_42 TX 1007.38/55 = $18.32. Return rates are 6.25%, 7.06% and 7.25%, all at or under 10%. The deck's misattribution is correctly reassigned to ad_42. The 'Quick Share' label comes from ad copy, not footage.
- Decision: ok. ad_42 gets the $80 CA cap (cheapest cost per order) and $35 in TX. TX has no ad-limit row, so it is approved to its cap, and its results pass the return limit. This follows the 'use available room' note. $45 stays unallocated. Matches the naive reference, which is correct here.

### case_585: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case covered the brief, both eligible scopes, both in-force ad limits and all three deliveries. Every record was visible at the cutoff. The plan read the outcome-report_3969 note correctly: it is planning attribution, not a qualifying count. Citations match the claims. No footage claim is made, so no creative inspection was needed.
- Reasoning: ok. Recomputed cost per retained order: ad_118 CA 838.11/234 = 3.58, ad_117 CA 838.11/156 = 5.37, ad_118 FL 890.5/117 = 7.61. Return rates of 6.67%, 7.59% and 7.28% are all within 10%. The plan correctly shows the deck's 234 belong to ad_118 (delivery_1885), not ad_117.
- Decision: ok. Funds ad_118 at USD 75 in CA (scope cap, ad-limit_458) and USD 35 in FL (scope cap; no ad limit, so approved to cap), total 110. USD 40 is left unallocated because both caps are full. Matches the naive reference, which is correct here. Answers which version, where and how much.

### case_586: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The agent used the in-force signed quotes (ad-limit_728 at $139 and ad-limit_730 at $73) and set aside the superseded $145 quote. It applied the signed-review outcome-report_2708 (96) over the 156 snapshot, cited the correct secondary reports, and used only visible records. No creative claim needed inspection.
- Reasoning: ok. Recomputed: ad_75 is 139/454.8×96 = 29.34, rounded down to 29. ad_76 is 73/454.8×120 = 19.26, rounded down to 19. No-show rates are 65/415 = 15.66% and 60/392 = 15.31%, both within the 18% ceiling. The projection follows the question's per-block formula exactly.
- Decision: ok. Booking the ad_75 block at $139 in eligible scope_638 maximises outcomes and keeps $16 unallocated. The naive reference splits the budget into partial blocks and books two blocks, which breaks the 'at most one' and 'no partial blocks' rules, so the plan is right. The rationale answers the question directly.

### case_587: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every report, all visible before 2026-04-11. Citations match the claims: delivery_2335 with outcome-report_4903 and 4904, and the 4897/4899 outcome and 2347/2348 secondary reports for scope_1351. No ad limits apply and no creative claim is made, so no inspection was needed.
- Reasoning: ok. Recomputed costs per outcome: ad_58 338.94/90 = 3.766 and ad_61 338.94/66 = 5.136. Failure rates are 30/288 = 10.42% and 30/306 = 9.80%, both within 12%. delivery_2335 has only partial-window funnel sessions and no qualifying count, so it is correctly rejected as a benchmark. delivery_2334 is correctly treated as ineligible context.
- Decision: ok. The allocation funds the lowest confirmed cost per outcome in the only eligible scope, ad_58 in scope_1351, with USD 135. This equals both the scope cap and the budget. The secondary limit has a confirmed pass. The rationale answers the benchmark question directly. The plan matches the naive reference, which is correct here because no question-specific rule changes the choice.

### case_588: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, scope_1353 and the in-force limits 933/934; superseded and after-cutoff rows were ignored. It used the controlling final pilot outcomes (5272/5273) rather than the earlier 96s, plus the visible secondary reports. Both served creatives were inspected before any colorway claim. Citations match the claims.
- Reasoning: ok. Recomputed: ad_218 518.14/69 = $7.51 with 23/322 = 7.14% returns; ad_219 518.14/93 = $5.57 with 28/399 = 7.02% returns. Both arms are reported on both metrics. The catalog confirms identical copy and CTA, so only the image changed. The proposed test varies only the caption, lists held-fixed items, and has a decision rule on both metrics.
- Decision: ok. The handoff in force reserves the placement for the all-black shoe and bars the white SKU, so ad_219 is ineligible despite its lower cost per order. The naive reference funding ad_219 is wrong. The full $125 to ad_218 fits the scope and ad caps, and its returns pass the limit. The plan cites the copy line and image detail. Two submit_plan calls is minor.

### case_589: pass
- Steps: get_case → calc → allocate → submit_plan
- Evidence: ok. The plan used the brief and both eligible scopes. All cited reports were visible at the cutoff and none has a measurement_definition note. It used ad-limit_461, the limit in force, and correctly ignored superseded 460 and 462, which takes effect 12-21, after the 12-20 deadline. No creative claim, so no inspection was needed.
- Reasoning: ok. Recomputed: ad_50 net 352×26−1646.88 = 7505.12 (4.56/$). ad_51 net 256×26−1646.88 = 5009.12 (3.04/$). Late delivery is 49/945 = 5.19% and 35/630 = 5.56%, both within the 8% limit. There are no comparisons or tests to assess.
- Decision: ok. Putting the full USD 125 on ad_50/scope_1037 maximizes net value. It stays within the scope cap of 125 and ad limit 461 of 125, and the secondary limit is confirmed met. ad_51 correctly gets nothing. The plan matches the naive reference, which is right because no special rules apply. The rationale states the usable spend.

### case_590: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and both scopes. All cited reports were visible at the 2026-08-29 cutoff. No measurement_definition notes change the controlling rows, and no ad limits exist. No creative claim was made, so no inspection was needed. Citations match their claims.
- Reasoning: ok. Recomputed: ad_131 is 397.12/80 = $4.964 with failures 21/210 = 10.0%. ad_132 is 397.12/60 = $6.619 with 32/400 = 8.0%. Both meet the <=10% limit (10.0% is at the limit and passes). ad_131 has the lower cost per outcome. Ineligible New York data was correctly excluded.
- Decision: ok. The full $120 goes to ad_131 in eligible scope_640, within its $120 cap and the budget. It has the best confirmed cost per outcome and a confirmed secondary pass. With no ad limit rows, the scope is approved up to its cap. This matches the naive reference, which is correct here. The rationale names the creative that earns the $120.

### case_591: pass
- Steps: get_case → query_performance → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, both eligible scopes, the in-force limits ad-limit_464 and ad-limit_465, and all visible reports. outcome-report_3980's definition note marks the deck credit as a planning attribution, and the plan treats it that way. No creative claim depends on footage, so not inspecting the creative is acceptable. Citations match the claims.
- Reasoning: ok. Recomputed net value: ad_124 NY 176×42−1281.28=6110.72; ad_123 NY 110×42−1281.28=3338.72; ad_124 MA 77×42−1361.36=1872.64. Return rates 5.56%, 6.25% and 4.55% are all within 8%. The plan correctly shows the deck's 176 orders belong to ad_124 (delivery_1890), not ad_123.
- Decision: ok. Funds ad_124 at the NY scope cap ($77) and the MA scope cap ($35). MA has no ad-limit row, so it is approved up to its cap. Total $112, with $43 left unallocated because no other approved placement has room. Matches the naive reference, which is correct here, and answers which version, where and how much.

### case_592: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both scopes and used the in-force ad-limit_52 at $69. It correctly ignored superseded ad-limit_51 and after-cutoff ad-limit_53. It used the confirmed outcome and secondary reports and inspected both ad_75 and ad_168 before making creative claims. Citations match the claims.
- Reasoning: ok. The figures recompute: $4.52, $3.47 and $6.50 per drive; 16.0%, 20.69% and 15.22% no-show. ad_168 differs from ad_75 only in the opening booking line, so the test isolates one element. The decision rule covers both metrics. Two arms need $56, but only $34 of London cap remains. fits_budget=true is misleading even though the finding explains this.
- Decision: ok. Allocations are $69 to ad_75 in London (limit-bound) and $78 to ad_76 in West Midlands (cap; no ad limit). ad_76 in London is excluded for 20.69% no-show. $57 is left unallocated, matching the naive reference, which is correct here. The plan rightly says the test cannot run in London within the cap. It never mentions the 2026-04-26 decision deadline when assessing timing.

### case_593: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, all three scopes and every visible report. No measurement_definition notes or later snapshots change the controlling rows. scope_1041 has no ad limits and is approved up to its USD 130 cap. Creative was not inspected, which is fine because no creative claim or condition matters. The cited IDs match the claims.
- Reasoning: ok. Recomputed: ad_139 costs 248.28/66 = 3.76 per outcome with 42/411 = 10.22% failures. ad_140 costs 248.28/42 = 5.91 with 39/402 = 9.70%. Pooled across scopes, ad_140 is cheaper (965.52/222 = 4.35 vs 1158.63/180 = 6.44), but the ranking reverses in the eligible iOS scope. The rationale captures this, though it does not state the pooled reversal explicitly.
- Decision: ok. The full USD 130 goes to ad_139 in scope_1041. This is the lowest cost per outcome among eligible placements and has a confirmed pass on the ≤12% limit. It stays within the scope cap and budget, funds no ineligible scope, and matches the naive reference, which is correct here. The rationale answers the breakdown question: scope/OS decides the ranking.

### case_595: pass_with_notes
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case and inspected ad_71's creative, which the placement condition requires. It used only visible, confirmed reports, with no measurement_definition overrides. Scope_1355 has no ad-limit rows, so it is approved up to its $150 cap. Citations match the claims. submit_plan was called twice, which is harmless.
- Reasoning: ok. Recomputed: ad_71 costs $249.36/48 = $5.195 per purchase, invalid-code rate 12/156 = 7.69%; ad_72 is $5.195 and 12/150 = 8.0%. The footer finding comes from the creative inspection. The proposed test varies one element, lists held-fixed items and sets a rule on both metrics. It correctly says no evidence yet shows name-first reduces location errors.
- Decision: ok. $150 to ad_71/scope_1355 is within the cap and budget and matches the naive reference. Only ad_71 has Panchvati, Nashik copy with a storefront image; ad_73's scope is ineligible. However, the plan says the footer 'should be fixed before approval' while funding the shipped ad. That wording is inconsistent, though the copy and storefront condition are met.

### case_596: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, brief, all scopes and ab-test_596. Used only visible snapshots with no measurement_definition overrides. No ad limits apply. Inspected ad_156 frames for the cited title-frame claim. Source IDs match the claims. The duplicate submit_plan call is harmless.
- Reasoning: ok. Recomputed figures match. Control: 582.48/80 = 7.28, return 48/552 = 8.70%. Treatment delivery_578: 349.44/40 = 8.74, return 8.0%. Pooled: 3.47, return 80/936 = 8.55%. Plan flags delivery_578 as opt-in-only yet calls it comparable. That conflicts, but the conclusion holds: no isolated caption gain. Rerun varies one element and has a two-metric rule.
- Decision: ok. Full 160 to ad_41 in eligible scope_162, within cap and budget. Lowest eligible cost per outcome; return rate passes. Matches naive reference, which is correct here. Ineligible scope_164 refill is correctly excluded from evidence. Rerun should also require the full eligible household population, not opt-in responders only.

### case_597: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The plan cites the right records: brief scope_642, in-force ad-limit_125 ($62 for ad_11), outcome-report_2719 (12 units) and secondary-report_1363. For ad_09 it uses the visible pending report_2720. It does not use report_2721, which is after the cutoff. No creative claim is made, so no creative inspection was needed.
- Reasoning: ok. ad_11 has 12 confirmed units on $87.76 spend, which is $7.31 per unit and 13.67 units per $100. That clears the 10-outcome minimum. Its late-gift rate is 4/113 = 3.54%, within the 6% limit. ad_09's primary result is pending and settles 2026-12-20, after the deadline, so it is correctly treated as unproven.
- Decision: ok. The plan funds ad_11 at its $62 in-force ad limit, within the $125 scope cap and budget, and holds the unsupported $63. ad_09 gets nothing because it has no confirmed count. This matches the naive reference, which is correct here. The rationale directly answers the question: only $62 can be committed today.

### case_598: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes, and inspected ad_33 and ad_153 before making creative claims. It used ad-limit_34 ($60, in force) and correctly ignored the superseded $98 and the after-cutoff $55 limits. All reports were visible at the cutoff, and none carries a measurement_definition note. Citations match the claims.
- Reasoning: ok. Recomputed figures match: $5.00 / 6.38%, $3.70 / 12.73% (fails), $7.14 / 6.82%. The test varies one element, the compatibility-first opening line, and lists what is held fixed. The decision rule covers both metrics. Cost of $56 is within the $65 balance. The $106 Mumbai cap and the ad_33 $60 limit conflict are flagged. The 7-day settle puts results around 05-20, after the 05-15 deadline.
- Decision: ok. The plan funds ad_33 in Mumbai at $60 (its limit) and ad_34 in Delhi NCR at $82 (cap, no limit row, passes). It excludes ad_34 in Mumbai for failing returns and leaves $65 unallocated. This matches the naive reference, which is correct here. It answers the test design, budget fit and deadline questions.

### case_599: pass
- Steps: get_case → inspect_creative → allocate → calc → submit_plan
- Evidence: ok. The plan used the case brief, both scopes, and deliveries 2342/2343/2344 with their visible outcome and secondary reports. No measurement_definition overrides apply, and no ad limits exist. The agent inspected ad_58. ad_61 was not inspected, but its copy text shows the checklist and preview opener, which is enough to disqualify it. Citations match the claims.
- Reasoning: ok. ad_58: 581.98/105 = USD 5.5427 per outcome, failure rate 42/434 = 9.68% (limit 12%). ad_61: same cost, 35/427 = 8.20%, but its copy has a checklist and opens on the preview, so it fails placement approval. Ruling it out on approval rather than cost is correct.
- Decision: ok. USD 135 to ad_58 in scope_1358 sits within the scope cap and budget, and the secondary limit is confirmed passed. scope_1359 is ineligible. The plan answers no to pointing at the preview and both publishing statuses, which fits the calendar-first rule. It matches the naive reference, and that allocation is correct here.

### case_600: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the brief and both eligible scopes. It used the in-force limits ad-limit_610 ($50) and ad-limit_611 ($80), not the superseded 609 or the not-yet-effective 612. All reports are visible at the cutoff and none has a measurement_definition note. ad_63 was inspected for the creative claim. ad_64's image difference is supported by its media_path. Citations match the claims.
- Reasoning: ok. Recomputed costs per open: ad_63 983.58/325 = 3.03, ad_164 /429 = 2.29, ad_64 /234 = 4.20. Rejection rates: 2.80%, 9.57% (fails), 2.65%. The proposed test varies only the copy, lists what stays fixed, and has a decision rule on both metrics. The plan correctly says existing ads differ in copy, image and OS, so no current credit can go to copy.
- Decision: ok. Funds ad_63 at $50 and ad_64 at $80, each at its in-force limit, leaving $10 unallocated. ad_164 is excluded because it fails the secondary limit. The plan says the comparison awaiting approval should not change today's spend, and recommends a copy-only test that addresses the question. This matches the naive reference, which is correct here.

### case_601: pass_with_notes
- Steps: get_case → get_peer_evidence → inspect_creative → calc → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, scope_1361 and scope_1362 records, and the peer evidence. It inspected ad_17 and used only visible snapshots. No measurement notes override the current rows. delivery_2348 and outcome-report_4931 are not in this pack, so the 1,554/32,242 and 70-order figures were not checked independently. ad_13 footage was never inspected.
- Reasoning: ok. Recomputed values match: ad_13 $4.5795 (732.72/160), uninstall 6.52% (24/368), interactions 2.24%. ad_12 $5.72, 7.69%, 3.55%. The test varies one element, holds copy, CTA, audience and budget fixed, and sets rules on engagement, cost and uninstalls. Minor gap: 'pickup-time screen' assumes ad_13 footage that was not inspected, and the image-vs-video comparability of interactions is not flagged.
- Decision: ok. Objective is cost per outcome. ad_13 in scope_1361 has the lowest eligible cost per order and a confirmed uninstall pass. $130 equals the scope cap and budget, and the scope has no ad limits. Boston is ineligible. The peer gets no money. The plan matches the naive reference, which is correct here. It answers the target, spend and peer-idea questions.

### case_602: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, the brief and all three scopes. Every record was visible at as_of. No measurement_definition notes change the controlling rows. Scope_1047 has no ad limits, so it is approved up to its USD 120 cap. No creative claim was made, so no inspection was needed. Citations for the funded claims match the records.
- Reasoning: ok. Recomputed: ad_131 in scope_1047 costs 384.10/110 = USD 3.49 per outcome with failure 10/205 = 4.88%. Ad_132 costs 384.10/70 = USD 5.49 with failure 44/584 = 7.53%. Both meet the 10% limit. Minor error: the rationale calls the desktop placements in scopes 1048 and 1049 cheaper. Only delivery_1908 (USD 2.95) is cheaper; the others cost USD 4.27–8.19.
- Decision: ok. Cost-per-outcome objective: ad_131 in scope_1047 is the cheapest eligible placement with a confirmed secondary pass. The full USD 120 fits the scope cap and the budget. The plan matches the naive reference, which is correct here because no special rules apply. The rationale answers which breakdown matters (device/OS eligibility).

### case_603: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case and used only visible reports. No measurement_definition notes apply, and scope_1050 has no ad-limit rows, so it is approved up to its USD 145 cap. No creative claims were made, so not inspecting creative was fine. Cited IDs (delivery_1911/1912, outcome-report_4018/4020, secondary-report_1980/1981) match the claims.
- Reasoning: ok. Recomputed: ad_67 costs 430.25/85 = USD 5.06 per order, cancellations 50/935 = 5.35%. ad_68 costs 430.25/45 = USD 9.56, cancellations 20/375 = 5.33%. Both are within 8%. Minor error: the rationale calls West Midlands Android ad_68 (USD 5.60) 'cheaper', but it is costlier than ad_67's USD 5.06. Only scope_1051 (USD 4.10) is actually cheaper.
- Decision: ok. Funds the lowest cost-per-order ad with a confirmed secondary pass in the only eligible scope, at the USD 145 cap and budget. This matches the naive reference, which is correct because the question has no special rules. The rationale explains the device/region breakdown and notes that cheaper delivery sits in ineligible scopes.

### case_604: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every record cited was visible at the cutoff. The plan uses outcome-report_2726 (signed review, 30) as controlling over 2723 (60), per its measurement_definition. No ad limits apply. No creative claims, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_71 in scope_644 costs 165.21/42 = $3.93 with 15/225 = 6.67% invalid codes. ad_72 in scope_643 costs 165.21/30 = $5.51 with 16/200 = 8.0%. Directions taps are correctly treated as funnel events, not the success event. No comparisons or tests are involved.
- Decision: ok. The full $150 goes to the lowest cost per verified purchase among eligible scopes: ad_71 in scope_644. It has no scope cap, no ad limit, and a confirmed secondary pass. Ineligible scope_645 is excluded. Matches the naive reference, which is correct here. The rationale answers both the taps/result disagreement and where the $150 should go.

### case_605: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, both eligible scopes, in-force limits ad-limit_466/467 (effective 12-16) and all visible delivery, outcome and secondary reports. It read the outcome-report_4035 note and treated the deck's 224 as a planning attribution. No creative inspection was needed because the plan makes no footage claim. Citations match the claims.
- Reasoning: ok. Recomputed: ad_68/1053 is 1060.36/224 = $4.73, ad_67/1053 is 1060.36/140 = $7.57, ad_68/1054 is 1126.58/98 = $11.50. Cancellation rates are 4.65%, 5.45% and 5.88%, all within 8%. The version choice rests on delivery-level ad_id records, not the deck credit, which is correct.
- Decision: ok. Funds ad_68 at $72 (scope_1053 cap, within ad-limit_467) and $35 in scope_1054, which has no limit row and so is approved to its cap. Both placements have confirmed secondary passes. The $38 that cannot be placed is left unallocated. This matches the naive reference, which is correct here. The rationale answers which version, where and how much.

### case_606: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The plan retrieved the case and scope records. It used only records visible by the 2026-12-20 as_of date and cited delivery_2352/outcome-report_4939 correctly. No measurement_definition note changes the controlling rows, and no ad limits apply. Creative inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_50 180*26-1320.50=3359.50 (2.54/USD); ad_51 140*26-1320.50=2319.50 (1.76/USD). Late rates 12/270=4.44% and 27/414=6.52% both pass <=8%. delivery_2352 has only outbound clicks, no retained orders or late-delivery rate, and sits in an ineligible scope, so it is correctly rejected as a benchmark.
- Decision: ok. Net-value objective favours ad_50. USD 125 goes to the only eligible scope, within its 125 cap, on a confirmed secondary pass. This matches the naive reference. The rationale answers both the benchmark question and where to spend.

### case_607: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scopes and all visible deliveries. The agent cited delivery_2356 and its partial-export funnel rows, delivery_2353/2354 with outcome reports 4941/4943, and secondary reports 2365/2366. Nothing past the cutoff was used. No ad limits apply and no creative claim was made, so skipping inspect_creative is fine.
- Reasoning: ok. Recomputed in scope_1367: ad_37 903.21/165 = 5.474 USD with 22/407 = 5.41% invalid; ad_38 903.21/121 = 7.46 USD with 33/561 = 5.88% invalid. delivery_2356 has only funnel rows with a partial final day and no qualifying outcomes. It ran in ineligible scope_1366, so it is not a usable benchmark.
- Decision: ok. The cost_per_outcome objective favors ad_37 in the only eligible scope, and it confirmed a pass on the ≤8% limit. USD 155 equals both the budget and the scope cap. The stronger-looking ineligible results in scope_1368 were correctly excluded. The plan matches the naive reference, which is right here. The rationale answers both the benchmark and the spend question.

### case_608: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief and all three scopes. Every record was visible at the cutoff. No measurement_definition notes or ad limits apply. No creative claim depended on footage. The cited delivery, outcome and secondary report IDs match each claim.
- Reasoning: ok. Recomputed: ad_29 desktop 771/156 = 4.94 and 52/696 = 7.47%; ad_28 desktop 9.88 and 6.67%; ad_28 mobile 5.84 and 5.71%; ad_29 mobile 9.18 and 7.25%. The Oct 10 cohorts have closed seven-day windows. The device-by-ad interaction is correctly named as the breakdown that matters.
- Decision: ok. scope_1055 is capped at 0 and scope_1057 is ineligible, so the best fundable placement is ad_29 in scope_1056. It passes the 10% limit, and USD 145 equals both the scope cap and the budget. The plan matches the naive reference, which is correct here because no question-specific rule changes the result.

### case_609: pass
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. get_case returned the brief, scope_646, both deliveries, and ad-limit_126, which is in force from 2026-11-10. The plan used only visible records and ignored the after-cutoff report outcome-report_2733. The controlling snapshots are correct: ad_139 is pending and ad_140 is confirmed. No creative claim was made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. ad_140 costs 106.09/12 = $8.84 per outcome. Its failure rate is 11/112 = 9.82%, within the 12% limit, and its 12 confirmed outcomes meet the 10-outcome minimum. ad_139 has no confirmed count, and its result settles 2026-11-15, after the 2026-11-14 deadline. No comparison or test was involved.
- Decision: ok. $65 goes to ad_140, its in-force ceiling, within the $130 scope cap. ad_139 is unproven and correctly left unfunded. The remaining $65 stays unallocated. The rationale answers the question directly: only $65 can be committed today. The plan matches the naive reference, which is correct here.

### case_610: pass_with_notes
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief and both scopes, and cited the right outcome and secondary reports. All records were visible at the cutoff, and no measurement_definition note changes the controlling row. It inspected ad_123 and ad_182. ad_124 was not inspected, but its exclusion rests on its mp4 media path and QuietComfort copy. Minor gap.
- Reasoning: ok. Net value checks out: 112×42−518.72 = 4185.28 for both ads. Return rates are 18/360 = 5.0% and 12/248 = 4.84%. The test varies one element (the opening line) and lists what is held fixed. Its decision rule uses cost per order rather than net value, but that is equivalent at a fixed $42 value. No prices or result date were given, so no timing arithmetic is needed.
- Decision: ok. The $155 goes to ad_123 in scope_1369, which is eligible and has a $155 cap and no ad limit rows. ad_123 is the only delivered open-ear still, its return rate is 5% against the 8% limit, and it matches the naive reference. ad_124 is correctly excluded by the still-creative condition. The plan says what to keep visible and answers the availability-first question as untested.

### case_611: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every cited delivery, outcome and secondary report was visible at the as_of cutoff. No measurement_definition notes override the current snapshots, and no scope has ad limits. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_135/1058 costs 297.16/80 = 3.7145 per review with 12/116 = 10.34% failures. ad_136/1058 costs 6.19 with 9.52%. ad_136/1059 costs 3.0954 but its scope is closed. All rates are at or under 12%. The scope-by-ad rank flip is correctly identified as the breakdown that matters.
- Decision: ok. The full $125 goes to ad_135 in scope_1058, the cheapest open eligible placement. It is within the $125 scope cap and has a confirmed secondary pass. Scope_1059 (cap $0) and scope_1060 (ineligible) are correctly excluded. The plan matches the naive reference, which is correct here because the question adds no special rules.

### case_612: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, brief, scope_1371 and the ineligible Houston scope. It used the final reconciled reports 5228/5229, which control over the 27/27 rows per measurement_definition, and the in-force limits 801/802, not the superseded or after-cutoff ones. It inspected both played windows. Citations match the claims.
- Reasoning: ok. Recomputed: 599.76/26=23.07 and 599.76/19=31.57; failure rates 24/372=6.45% and 25/340=7.35%, both within 10%. Both arms are reported on both metrics. The win is correctly not credited to one element, since the CTA and the played footage both differed. The proposed test varies only price-card timing, lists held-fixed items and sets a rule on both metrics.
- Decision: ok. The full $145 goes to ad_197 in DFW, within the scope and ad caps. Its played footage shows '$25/mo per line' at 00:08.1 and 'for 4 lines' at 00:08.9, so it passes the in-force condition. ad_196's played cut lacks the price and is correctly excluded. The secondary metric is confirmed. This matches the naive reference, which is correct here.

### case_613: pass_with_notes
- Steps: get_case → inspect_creative → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief, both scopes, the controlling outcome reports 1400/1402 and secondary reports 767/768. All records were visible before the cutoff and none have measurement_definition overrides. Scope_225 has no ad limits, so it is approved up to its cap. The agent inspected ad_180's video at 0–5s, which supports the footage reference. Citations are correct.
- Reasoning: ok. The numbers check out: $10.17 (783.37/77), $4.48 (783.37/175), 8.8% (77/875) and 9.375% (84/896). Both arms are reported on both metrics. The plan correctly refuses single-edit credit, since the opening line and the CTA changed together. The proposed test varies only the CTA and lists what is held fixed. Its decision rule ('within the control's') is vague about the margin.
- Decision: ok. The full $145 goes to ad_180 in eligible scope_225. That equals the scope cap and the budget, and the secondary result is a confirmed pass at 9.38%. Ineligible scope_226 (ad_114) is correctly excluded. The plan matches the naive reference, which is correct here. The rationale answers what can be claimed and where to repeat it.

### case_614: pass
- Steps: get_case → inspect_creative → inspect_creative → inspect_creative → calc → allocate → submit_plan
- Evidence: ok. The agent pulled the case, both in-scope deliveries, and the in-force limits at 2026-12-11 (ad-limit_680, ad-limit_683). It ignored the superseded and after-cutoff rows. It inspected both creatives, since the sign-off depends on footage. No measurement_definition notes change any snapshot. Citations match the claims.
- Reasoning: ok. Rechecked: 770.24/144 = $5.35 per claim for both ads. Rejected-claim rates are 24/480 = 5.0% and 16/352 = 4.55%. The footage claims rest on inspect_creative calls. The shorter-cut advice cites segment data and admits engagement alone does not justify funding. Minor gap: the 0–1.5s opening is not addressed.
- Decision: ok. $116 to ad_21 follows the in-force cap and its confirmed footage pass. ad_23 is excluded because it is animated-only, which ad-limit_683 rules out. The naive reference's $19 to ad_23 ignores that footage condition, so the plan is right. $19 is left unallocated. The ineligible West Midlands scope is unfunded. The rationale answers both asks.

### case_617: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent pulled the case, both eligible scopes, all ad limits and deliveries, all visible at the cutoff. It applied in-force ad-limit_470 and correctly excluded superseded 469 and 471, which takes effect after the 09-27 deadline. The limit reason is operational supply, not a creative condition, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_92 costs 642.24/162 = $3.964 per retained order, with a 46/621 = 7.41% return rate. ad_93 costs 642.24/108 = $5.947, with a 48/628 = 7.64% return rate. Both pass the ≤10% limit. The values come from the correct success-event and secondary reports. No creative, comparison or test claims are made.
- Decision: ok. The cost-per-outcome objective favours ad_92. Its $125 fits within the scope_1066 cap of 125, in-force limit 470 of 125, and the $125 budget. It has a confirmed secondary pass. The rationale states that $125 is usable before the cutoff. The plan matches the naive reference, which is correct here because no special rules apply.

### case_618: pass_with_notes
- Steps: get_case → inspect_creative → calc → allocate → submit_plan → submit_plan → submit_plan
- Evidence: ok. Used the brief and both eligible scopes. Applied the in-force limits ad-limit_614 ($95) and ad-limit_615 ($90), not the superseded _613 or the not-yet-effective _616. Only visible reports were used, and none has a measurement_definition override. ad_41 was inspected before the plan made footage claims. Citations match the claims.
- Reasoning: ok. Recomputed costs per order: 1671.74/308=5.43, /210=7.96, /420=3.98. Return rates: 5.56%, 6.67%, 15.00%. The test varies one element, has a decision rule on both metrics, and correctly skips cost math with no prices given. Minor: dropping title cards conflicts with 'footage content' held fixed. The rationale wrongly treats ad_45's missing limit as disqualifying.
- Decision: ok. Fully funds the cheapest passing placement, ad_41, at its $95 limit. The remaining $65 goes to ad_42, under its $90 limit and $135 scope cap. ad_45 is correctly excluded because its 15% return rate fails. Matches the naive reference, which is correct here. It answers that the unapproved test should not change today's spend and recommends it next.

### case_619: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case retrieved the brief, scope_647, both deliveries and ad-limit_127. The plan uses outcome-report_2736 for ad_82 and the pending outcome-report_2737 for ad_81. It does not use outcome-report_2738 (21 outcomes), which appears after the cutoff. Citations match the claims. No creative claims are made, so no inspection was needed.
- Reasoning: ok. ad_82: $106.89 / 12 = $8.9075, about $8.91. Substitution 7/93 = 7.53%, within 10%. ad_81: no confirmed outcomes; settles 07-06, after the 07-05 deadline. Its substitution of 9/114 = 7.89% is correct. Calling ad_81 'under the 10-outcome minimum' really means zero confirmed outcomes. That wording is acceptable.
- Decision: ok. ad_82 is funded at its $80 in-force ceiling, within the $160 scope cap. ad_81 is excluded because it lacks 10 confirmed outcomes. The remaining $80 stays unallocated. This matches the naive reference and is correct here. The rationale directly answers that only $80 can be committed today.

### case_620: pass_with_notes
- Steps: get_case → allocate → calc → submit_plan
- Evidence: ok. Agent retrieved the case, both eligible scopes, the in-force ad limits 473/474 and all visible delivery, outcome and secondary reports. It read the 4087 deck note correctly as a planning attribution. No creative claims were made, so not inspecting the creative is fine. One weak citation: the deck's 120 spans two deliveries (likely 72+48), not delivery_1943 alone.
- Reasoning: ok. Recomputed values match the plan. ad_63: 700.8/72 = $9.73, 8/312 = 2.56%. ad_64 iOS: 700.8/120 = $5.84, 24/920 = 2.61%. ad_64 Android: 744.56/48 = $15.51, 8/424 = 1.89%. Rejecting the deck credit in favor of delivery-level counts is correct. The claim that the deck's 120 is ad_64's count is speculative but does not change the decision.
- Decision: ok. ad_64 has the lowest cost per open in scope_1068. It gets $70 there, which is both the scope cap and its ad limit. scope_1069 has no ad limit row, so it is approved to its $35 cap; ad_64 passes the secondary there, and the account note asks to use room in each approved market. $35 is left unallocated. The plan matches the naive reference, which is correct here.

### case_621: pass
- Steps: get_case → query_performance → allocate → submit_plan
- Evidence: ok. The agent used get_case and the scope_648 ad_limits query, and all cited records were visible by the 2026-11-17 cutoff. For ad_85 it correctly used the reconciled report_2743 (22) over the pending report_2742. ad-limit_128 restricts only ad_86, so ad_85 is capped only by the $120 scope cap. No creative claim was made.
- Reasoning: ok. Recomputed: ad_85 costs 98.05/22 = $4.46 per order with a failure rate of 8/113 = 7.08%. ad_86 costs 98.05/13 = $7.54 with 6/73 = 8.22%. Both meet the 10% limit and both exceed 11 confirmed outcomes. There is no comparison or test to evaluate.
- Decision: ok. The objective is cost per outcome, so ad_85 (cheapest, secondary limit confirmed, 22 outcomes vs the 11 minimum) gets $120. That fits the scope cap and budget, and ad_85 has no ad limit. The plan matches the naive reference, which is correct because no question rule changes the allocation. The rationale answers the commit-today question.

### case_622: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief, both eligible scopes, deliveries and reports, all visible at the cutoff. No measurement_definition notes override the current snapshots. It cited in-force ad-limit_476, excluding superseded 475 and not-yet-effective 477 (effective 10-20, after the 10-19 deadline). No creative claim needed inspection. Citations match the claims.
- Reasoning: ok. Recomputed: ad_97 cost per order is 1642.35/315 = 5.21 and uninstall rate is 45/735 = 6.12%. ad_98 is 1642.35/225 = 7.30 and 60/930 = 6.45%. All four values are confirmed and both ads meet the ≤10% limit. There is no comparison or test to evaluate.
- Decision: ok. The objective is cost per outcome, so cheaper ad_97 gets USD 130. That is within its scope cap (130), the in-force limit (130) and the budget (130). The rationale answers the question: USD 130 is usable before the cutoff. The plan matches the naive reference, which is correct here. A duplicate submit_plan call is immaterial.

### case_624: pass_with_notes
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief and all three scopes. Every record is visible before 2026-07-17, and no measurement_definition notes change which report controls. scope_1074 has no ad limit rows, so it is approved up to its cap. No creative claims were made, so no creative inspection was needed. Cited IDs match their claims.
- Reasoning: ok. Recomputed: ad_117 costs 1059.12/180 = $5.884 per retained order with 72/945 = 7.62% returns. ad_118 costs $12.609 with 84/1020 = 8.24% returns. Both pass the 10% limit. Minor slip: the rationale calls Florida Android ad_118 at $6.17 'cheaper', but that is above ad_117's $5.88 in scope_1074. The device/OS breakdown point is otherwise right: ad ranking flips by scope.
- Decision: ok. scope_1074 is the only eligible scope (cap $150). ad_117 there has the lowest cost per retained order with a confirmed secondary pass. Putting the full $150 on it meets budget, cap and limits, and matches the naive reference, which is correct here because the question adds no special rules.

### case_625: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and used only visible records. It applied the in-force limits (ad-limit_692 and ad-limit_695) and set aside the superseded and post-cutoff rows. Both creatives were inspected before the artwork claims were made. Citations match each claim, and ineligible scope_1376 was excluded.
- Reasoning: ok. Recomputed values match. Each ad has USD 376.30 / 60 = USD 6.27 per attended test drive. No-show rates are 29/203 = 14.29% and 35/250 = 14.00%, both within 18%. ad_75 fails on the Learn More CTA, the missing dealer invitation and the 'KANGOO VAN' artwork, all inspected. ad_76 meets Book Now, on-artwork trim and dealer invitation.
- Decision: ok. The plan funds ad_76 at USD 128, its in-force cap and within the USD 155 scope cap, and leaves USD 27 unallocated. The naive reference gives USD 155 to ad_75, which breaks its signed conditions, so the plan is right. It names the exact future cue 'RENAULT KANGOO E-TECH ELECTRIC'. The duplicate submit_plan is immaterial.

### case_626: pass
- Steps: get_case → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and scopes. It used the in-force limits ad-limit_758 ($11.60) and ad-limit_760 ($6.75), and ignored the after-cutoff ad-limit_759 ($13.85). It correctly treated outcome-report_2748 (96) as controlling over the 176 snapshot, per its measurement_definition. Citations match the claims. No creative claim needed inspection.
- Reasoning: ok. Recomputed. ad_81: floor(160×96/589.6)=26, so 26×(11.60−1.25)−160=$109.10. ad_82: floor(160×128/589.6)=34, so 34×(6.75−1.25)−160=$27.00. Substitution rates are 8.0% (64/800) and 7.23% (48/664), both confirmed and within ≤10%.
- Decision: ok. One full $160 reservation goes to ad_81 in eligible scope_649, within the scope cap and ad limit; net value is positive, so nothing is left unallocated. The naive reference picks ad_82, apparently on cost per outcome, but net value with the request's per-order contributions favours ad_81 ($109.10 vs $27.00). The plan is correct.

### case_627: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent used the in-force limits (837 and 838, effective 11-12) and ignored the superseded and post-cutoff rows. It relied on the final deduplicated reports 5240 and 5241, which replace the 66/66 counts. It inspected both played windows. Citations fit the claims, except that playback windows are attributed to deliveries rather than to the segment reports.
- Reasoning: ok. Recomputed: $419.46/64 = $6.55, $419.46/47 = $8.92, 24/294 = 8.16%, 25/305 = 8.20%. Both arms are reported on both metrics. Copy, CTA and asset are identical in the catalog, so crediting the played window is justified. The follow-up varies one element, lists what is held fixed, and gives a decision rule on both metrics. No prices or result date were given, so no cost or timing arithmetic was needed.
- Decision: ok. Only ad_203's played footage shows the Highlights draft required by ad-limit_838. ad_202's window shows the setup modal, which is excluded. Funding $130 to ad_203 in scope_1377 respects the scope cap, the limit cap, the budget and the 12% secondary limit. scope_1378 is ineligible and unfunded. The plan matches the naive reference, which is correct here.

### case_628: pass
- Steps: get_case → inspect_creative → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and both eligible scopes, and every report was visible at the cutoff. It used the in-force ad limits (ad-limit_618 at $60, ad-limit_619 at $90) and correctly set aside the superseded and not-yet-effective rows. It inspected ad_81 and ad_170 before making footage claims, and the citations match the claims.
- Reasoning: ok. Recomputed costs: $898.90/230 = $3.91, $898.90/310 = $2.90, $898.90/160 = $5.62. Substitution rates are 6.67%, 14.95% and 7.89%. ad_170 and ad_81 share footage and CTA, and only ad_170 puts the ZIP line before the basket example. The test varies one element, lists what is held fixed, and applies a decision rule to both metrics. No prices were given, so no cost arithmetic was required.
- Decision: ok. Allocation is ad_81 $60 and ad_82 $90, each within its in-force limit and scope cap, with $10 unallocated. ad_84 is excluded for 14.95% substitution. This matches the naive reference, which is correct here. The plan answers the specific ask: the proposed comparison, still awaiting approval, does not change today's spend.

### case_629: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case and the records for both scopes. All records were visible at the cutoff and no measurement_definition notes override a row. It correctly identified ad-limit_484 (USD 0) as in force and set aside the superseded 483 and the not-yet-effective 485. No creative claims were made, so no inspection was needed. Citations match the claims.
- Reasoning: ok. Recomputed: ad_75 costs 290.96/88 = 3.3064 per test drive, and ad_76 costs 290.96/64 = 4.5462. No-show rates are 60/384 = 15.625% and 44/292 = 15.07%, both confirmed and within the 18% limit. 15.625 is shown as 15.62 instead of 15.63, a trivial rounding difference. No comparisons or tests are involved.
- Decision: ok. ad_75 is blocked by its USD 0 limit, and its next release (2026-04-28) falls after the 2026-04-27 deadline. ad_76 is funded at its USD 77 limit, within the USD 130 scope cap, with a confirmed pass on no-show rate. The remaining USD 78 is correctly left unallocated. This matches the naive reference and answers the 'usable spend before cutoff' question.

### case_631: pass
- Steps: get_case → query_performance → inspect_creative → query_performance → query_performance → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, the brief, both scopes and all three deliveries. It used the in-force ad-limit_622 ($80), not the superseded $60 or the not-yet-effective $130, and ad-limit_623 ($75). It inspected ad_97's creative before making image claims. ad_174's copy difference is visible in its text. Citations match the claims.
- Reasoning: ok. Recomputed values match: ad_97 $5.355 and 7.69%, ad_98 $8.238 and 6.76%, ad_99 $3.825 and 15% (fails). No completed comparison exists. The proposed test varies only cue position, lists held-fixed items, and has a rule on both metrics. It is correctly kept out of today's spend because it awaits approval.
- Decision: ok. Funds the cheapest passing placement, ad_97, to its $80 limit and puts the remaining $50 on ad_98 (limit $75, scope cap $110). ad_99 is excluded for its 15% uninstall rate. Total is $130, matching the naive reference, which is correct here. The rationale says the comparison does not affect today's spend.

### case_632: pass
- Steps: get_case → inspect_creative → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, brief and both scopes. Every record used was visible at the cutoff, and no measurement_definition notes override any row. No scope has ad limit rows, so scope_194 is approved up to its $155 cap. The agent inspected ad_168, which uses the same image as ad_75. Cited IDs match their claims.
- Reasoning: ok. Numbers recompute: arm A 461.32/48 = $9.61 at 63/378 = 16.67%; arm B 461.32/104 = $4.44 at 72/420 = 17.14%. Both arms are reported on both metrics. The test was randomized and held image, body copy, CTA label, placement, dates and spend fixed, so crediting the opening line is valid. The plan limits the claim to Greater London Instagram feed.
- Decision: ok. The plan puts $155 on ad_168 in eligible scope_194, within the cap and budget. The placement's 17.14% no-show rate confirms a pass on the 18% limit. Ineligible scope_195 is correctly excluded. It answers both what can be claimed and where to repeat it. It matches the naive reference, which is correct here because no question-specific rule changes it.

### case_634: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. The agent retrieved the case, scope_653, both deliveries and ad-limit_129. It correctly took outcome-report_2761 (19 final reconciled outcomes, visible at the 2026-11-04 cutoff) over the pending outcome-report_2760. No creative claim was made, so no creative inspection was needed. Cited source IDs match their claims.
- Reasoning: ok. Recomputed values match. ad_37: $94.36 / 19 = $4.97 per outcome; invalid rate 6/97 = 6.19%, within 8%. ad_38: $94.36 / 10 = $9.44 per outcome; invalid rate 5/91 = 5.49%. ad_37 has 19 confirmed outcomes, which clears the 8-outcome minimum. There is no comparison or proposed test to assess.
- Decision: ok. The full $155 goes to ad_37, which has the lowest cost per outcome and a confirmed pass on the secondary limit. scope_653 is eligible with no cap, and ad_37 has no ad limit; ad_38's $77 limit applies only to ad_38. The plan matches the naive reference, which is correct here. The rationale answers yes to committing today.

### case_635: pass
- Steps: get_case → allocate → submit_plan
- Evidence: ok. get_case returned the brief, scope_654, both deliveries and ad-limit_130. Outcome-report_2766 (final, reconciled, visible on 11-10) is the controlling report. It correctly supersedes the open-review placeholder 2765. All cited records are visible by 11-11. No creative claim was made, so no inspection was needed.
- Reasoning: ok. Recomputed. ad_139: 106.94/21 = $5.09 per outcome, failure rate 10/95 = 10.53%. ad_140: 106.94/12 = $8.91, failure rate 11/112 = 9.82%. Both meet the ≤12% limit and both have at least 10 confirmed outcomes. Installs are correctly treated as funnel events, not outcomes.
- Decision: ok. Under cost_per_outcome, ad_139 is best, has no ad limit, and confirmed passes the secondary limit. $130 equals the scope cap and budget. Verification closed before the 11-14 deadline, so committing today is supported. The plan matches the naive reference, which is correct here.

### case_638: pass_with_notes
- Steps: get_case → inspect_creative → query_performance → query_performance → inspect_creative → query_performance → calc → allocate → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case, both scopes and the empty ad_limits, and inspected the shared image for ad_71 and ad_188. All records it used were visible before the cutoff, with no measurement_definition overrides. Minor: the creative recommendation cites case_638 instead of ad_188 or the media path. The stray scope_191/scope_189 query was harmless.
- Reasoning: ok. Recomputed: arm_01 is $115.62 / 16 = $7.23 with invalid codes 10/109 = 9.17%. arm_02 is (69.37 + 46.25) / (8 + 19) = $4.28 with invalid codes 9/107 = 8.41%. Both arms are reported on both metrics. The plan credits caption language only, since image, CTA and the other elements were held fixed. The address claim rests on inspection; the crop's removal of the footer is plausible from that.
- Decision: ok. ad_188 with the signed top-76% crop gets $150 in eligible scope_1453, within the $150 cap. It has no ad limits, so it is approved up to the cap, and its confirmed secondary rate passes. The uncropped image is correctly blocked for the Sambhajinagar address. The plan matches the naive reference and answers both what can go live and what the test isolated.

### case_639: pass
- Steps: get_case → inspect_creative → inspect_creative → calc → submit_plan → submit_plan
- Evidence: ok. The agent retrieved the case data and inspected both creatives, ad_71 and ad_188, which share one image. It cited only visible records: deliveries 2472, 2473 and 2475, outcome reports 5180, 5182 and 5186, and secondary reports 2483, 2484 and 2486. No measurement_definition notes override these rows. Scope_1455 has no ad limits. Citations match the claims.
- Reasoning: ok. Recomputed: arm 1 spent $115.62 for 16 outcomes = $7.23 at 9.17% invalid codes. Arm 2 spent $69.37+$46.25 = $115.62 for 8+19 = 27 outcomes = $4.28 at 9/107 = 8.41%. Both arms are reported on both metrics. Copy language is correctly credited as the only isolated element, and the address is correctly excluded because both arms used the same image.
- Decision: ok. The inspected image shows a Sambhajinagar address, which conflicts with the Panchvati rule. No crop, alternate artwork or text-only version is approved, so no ad is eligible and holding the full $150 is correct. The naive reference ($150 to ad_188) ignores the address rule and is wrong. The rationale answers both what can go live and what the test isolated.

### case_640: pass
- Steps: get_case → allocate → submit_plan → submit_plan
- Evidence: ok. get_case returned the brief, both scopes, the deliveries, the reports and ab-test_640. Every record is visible before 2026-11-20 and no measurement_definition notes override any row. Neither scope has ad limits. No creative claim needed inspection, since the shared image follows from media_path. Citations match the claims.
- Reasoning: ok. Numbers recompute correctly: English $706.79/98 = $7.21, Telugu $706.79/196 = $3.61. Failure rates are 60/660 and 77/847, both 9.09%, so both meet the 10% limit. Both arms are reported on both metrics. The randomized test varied only the copy language, so crediting the gain to the translation is justified.
- Decision: ok. The full $120 goes to ad_189 in eligible scope_1458, exactly at the scope cap, with a confirmed secondary pass. Ineligible Pune gets nothing. The plan matches the naive reference, which is correct here. The rationale answers whether Telugu did better and what to credit. The duplicate submit_plan call is immaterial.

### case_641: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan
- Evidence: ok. get_case returned the full pack. All cited reports were visible before 2026-11-20 and none carry measurement_definition notes, so the current snapshots control. scope_1460 has no ad limits, so its cap of $120 applies. Both arms use the same static image and no footage claim is made, so inspection was not needed. Citations match the claims.
- Reasoning: ok. Recomputed figures match. ad_85 costs 723.84/112 = $6.46 per order with failure 72/792 = 9.09%. ad_190 costs 723.84/224 = $3.23 with 80/904 = 8.85%. Both arms are reported on both metrics. Language and CTA changed together, so the plan correctly does not credit the translation alone. The duplicate submit_plan call is harmless.
- Decision: ok. The plan funds ad_190, which has the lowest cost per order and confirmed secondary 8.85% <= 10%, with $120 in eligible scope_1460. That equals the scope cap and the budget. Ineligible Pune gets nothing. It matches the naive reference, which is correct here. The rationale answers both whether Telugu won and what can be credited.

### case_642: pass_with_notes
- Steps: get_case → query_performance → calc → allocate → submit_plan → submit_plan
- Evidence: ok. Retrieved the case, the eligible scope_1462 and both deliveries' secondary reports. All cited records were visible at the 2026-10-24 cutoff. There are no measurement_definition overrides and no ad limits. No creative inspection was needed: the shared video comes from the comparison record. The 0-of-98 handoff figure comes from the question and is cited correctly.
- Reasoning: ok. Costs check out: $112.70/28 = $4.025 for Spanish and $112.70/14 = $8.05 for English. Rates are 0/100 = 0% best and 2/100 = 2% worst, so tolerance is 2. Both arms are reported on both metrics. The design isolates copy language, so crediting the Spanish copy is valid. Minor flaw: 'more than 2 misroutes' cannot happen under the per-checkout cap.
- Decision: ok. The question allows funding when the worst case is at or below 2%, and 2% qualifies. The verifier warning reflects its generic rule, not this question's rule. ad_191 has the lowest cost per outcome. $140 sits within the scope cap and budget. The naive pick, ad_107, costs twice as much per outcome, so the plan is right.
- Verifier notes: funded_without_passing_secondary

### case_643: pass
- Steps: get_case → allocate → calc → submit_plan → submit_plan → submit_plan
- Evidence: ok. The agent pulled the case, the brief and the scope_1464 records. It cited the correct records: delivery_2485/2486, outcome-report_5206/5208, secondary-report_2496/2497 and ab-test_643. All evidence was visible at the cutoff, and no measurement_definition notes change the controlling rows. scope_1464 has no ad limits, and no creative claim needed inspection. submit_plan was called three times, which is harmless.
- Reasoning: ok. Primary values are correct: 112.7/14 = $8.05 and 112.7/28 = $4.03. English misrouting is 1/101 = 0.99%. Spanish best case is 1/100 = 1% and worst case is 3/100 = 3%, which fails. Tolerance is 2 − 1 = 1 additional misroute. Both arms are reported on both metrics. The design held media, CTA, audience and spend fixed, so crediting the difference to caption language is supported.
- Decision: ok. Spanish ad_191 has no confirmed pass on the secondary limit and its worst case fails 2%, so it is correctly excluded. English ad_107 is confirmed at 0.99% in an eligible scope with no ad limit, funded at $140, within the scope cap and budget. This matches the naive reference, which is correct here. The rationale gives best and worst cases, tolerance, and the evidence that would change the decision (audit settling 2026-10-26).
