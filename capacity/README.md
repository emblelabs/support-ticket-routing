# What happens to the first ticket that nobody has time to review?

A supplier offers to route incoming tickets automatically and send uncertain ones to staff. Your team can review 600 requests. Ask the supplier to show you request **601 in the review queue**. Does it wait, go straight to a customer service team, or disappear from the report?

[Run the notebook](https://colab.research.google.com/github/emblelabs/support-ticket-routing/blob/main/review-budget.ipynb) · [Read it without running code](../review-budget.ipynb) · [Inspect the 84 overflow decisions](overflow.csv)

## Two outcomes from the same requests

Emble Labs took the [published predictions](../results/decisions.csv) for 3,080 public BANKING77 requests and replayed them in one shuffled order. The [98% calibration setting](../results/summary.csv) flags 684 for staff. A referral uses one slot. No slots reopen during the exercise.

| When all 600 slots are taken | Assigned to staff | Still waiting for staff | Routed automatically | Of those, different from reference |
| --- | ---: | ---: | ---: | ---: |
| Keep the rest waiting | 600 | 84 | 2,396 | 39 |
| Route the rest immediately | 600 | 0 | 2,480 | 71 |

In this order, the first excess ticket arrived at position 2,708. The model's destination for row 2203 agreed with the reference. Four arrivals later, row 2545 went to general card issues. Its reference was virtual card issues. Inspecting just that first handoff would have missed the difference.

**Why did the earlier calculation leave just 49 disagreements?** It held the 600 narrowest score margins after seeing the entire batch. A desk promising an immediate decision has to explain how it will choose which tickets to hold before the rest arrive.

## What would a promise of at most 50 disagreements require?

If overflow is released immediately and every ordering of this fixed batch is equally likely, each group of excess tickets is a random sample without replacement. There are 253 label disagreements in the 684 flags and 39 outside them. To stay within 50, the overflow can contain at most 11 more. The [calculation](load.py) counts the possible groups with zero through 11 disagreements and divides by the number of possible groups of that size.

| Review slots | Mean automatic disagreements | Chance of at most 50 |
| ---: | ---: | ---: |
| 600 | 70.07 | Less than 0.001% |
| 655 | 49.73 | 62.46% |
| 662 | 47.14 | 93.24% |
| 663 | 46.77 | 95.46% |
| 684 | 39.00 | 100% |

At 655 slots the average meets the limit. **663** is the first capacity that clears a 95% probability in this calculation. These are two different ways to write a purchasing requirement. Neither supplies a staffing forecast.

## Run it with your own counts

From this repository's root, use Python 3.10 or later. No installation, sign-in, ticket text or network access is required. The notebook uses the same functions.

```sh
python3 -B capacity/load.py --slots 600 --limit 50 --seed 42
python3 -B capacity/load.py --slots 600 --seed 42 --csv
python3 -B -m unittest discover -s capacity
```

For a **different** fully labelled batch, replace the four numbers below. Count disagreements against the router's original proposed destination, even if a person later corrected it. Include every flagged request before applying a capacity limit. If the proposals for those requests are missing, the calculation is unavailable.

```python
from capacity.load import minimum_reviews
print(minimum_reviews(flagged=684, wrong_inside=253, wrong_outside=39, limit=50))
```

The result is the smallest number of reviews that gives at least a 95% chance of meeting the limit under random ordering and immediate release. A return value of `None` means there are already too many disagreements outside the review queue. This calculation accepts up to 10,000 flags.

## What to ask the team building the integration

Take one ticket across the boundary. Check the proposed queue, where the ticket waited, who could see it and whether a downstream follow-up still ran. Compare the same records after a restart. [Check a corrected support ticket in Odoo CRM](../warning-recovery/README.md) or [ask Emble Labs about a routing pilot](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing).

## Source and limits

Emble Labs reused its linear classifier scores on [PolyAI’s BANKING77](https://huggingface.co/datasets/PolyAI/banking77) by [Casanueva et al.](https://aclanthology.org/2020.nlp4convai-1.5/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We added a shuffled arrival position and two overflow policies. Python's Random(42) shuffles the one-based test IDs in ascending source order. Flag scores strictly below 0.582596. The CSV action column belongs to the 95% setting and is ignored here.

The source has no arrival times. Real traffic can cluster, staff can finish work and some errors cost more than others. A disagreement with a label may reflect ambiguity. We measured no human decisions, customer deployment, waiting time or financial result.
