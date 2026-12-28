# Did the new ticket router fix old mistakes or make new ones?

**Of 102 new automatic mismatches, 100 came from tickets that the other method sent to a person.** Two came from tickets that it had routed correctly. A buyer comparing only the change from 26 to 109 mismatches would see an increase of 83 and miss that distinction.

[Run the audit with fictional tickets or your own test codes](../skills/ticket-routing-audit/SKILL.md) · [Inspect the two sets of decisions](../results/decisions.csv) · [Compare enterprise AI workflows](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing)

## Follow the same 3,080 tickets

Emble Labs compared the closest-example and linear classifier methods from our [BANKING77 experiment](../README.md) at the same 95% calibration target. Read across each row to see what the linear classifier did with those tickets.

| Closest example | Linear matched | Linear disagreed | Linear sent to review | Total |
| --- | ---: | ---: | ---: | ---: |
| Matched | 410 | 2 | 3 | 415 |
| Disagreed | 10 | 7 | 9 | 26 |
| Sent to review | 2,180 | 100 | 359 | 2,639 |
| Total | 2,600 | 109 | 371 | 3,080 |

Ten of the original 26 mismatches became correct automatic assignments. Nine moved to a reviewer. No one scored what that reviewer would decide. Seven stayed wrong. Among the two regressions, test row 6 changed from card arrival to delivery estimate and row 1194 changed from why verification is required to how to verify identity.

### Is the customer asking why or how?

Filter the reference column to `why_verify_identity`. Of 40 such requests, the closest-example method sent 27 to staff and matched 13. The linear classifier sent seven to staff, matched 27 and missed six. Three went to instructions for completing verification and three to the queue for people who could not complete it. Five of the six had previously gone to review.

Ask a supplier how its system distinguishes a customer asking why verification is necessary from one asking how to do it. What evidence would cause it to hold a reply for a person?

### How much can the desk handle?

If the desk can review 400 tickets and tolerate at most 50 automatic mismatches, neither setup fits. The closest-example method needs 2,239 more review slots. The linear classifier fits the review budget but exceeds the mismatch limit by 59. Ask a supplier which of the 100 newly misrouted cases it would return to staff, and what the revised queue would cost in time. Test any revised rule on a fresh batch.

## Reproduce the result

In a full checkout, run these from the repository root with Python 3.10 or later. The first command checks the public input digest and scores both sets by ticket ID. The second tests the standalone command with synthetic cases.

```sh
python3 -B sampling/paired.py
python3 -B skills/ticket-routing-audit/scripts/test_compare.py
```

For the fictional exercise, compare the [first router](../skills/ticket-routing-audit/assets/baseline.csv) and the [proposed replacement](../skills/ticket-routing-audit/assets/candidate.csv) before opening the [expected decisions](../skills/ticket-routing-audit/assets/key.csv).

Each router makes one automatic mistake in those eight tickets. The new one fixes T04 but sends T02 to repair instead of returns. T05 goes from review to the right queue. A total alone hides all three changes.

The public table uses all test rows, including seven with normalized text also in training. The test has 40 examples per category. Neither the mix nor the labels necessarily represent a particular support desk. These are two methods tested by Emble Labs, with no claim about a client or any supplier.

[PolyAI BANKING77](https://huggingface.co/datasets/PolyAI/banking77) by Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić, [2020](https://arxiv.org/abs/2003.04807), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Emble Labs added predictions, routing decisions and the comparison. See the [protocol](../PROTOCOL.md) for the split and limits.
