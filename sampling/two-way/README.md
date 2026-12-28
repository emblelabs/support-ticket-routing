# Which support tickets never reached the right desk?

**All 26 requests sent to the virtual card troubleshooting desk matched its label.** A buyer checking that desk alone would see a perfect result. Start from the 40 requests with that label and the picture changes. The classifier routed five elsewhere and held nine for review.

In Emble Labs’ test on PolyAI’s BANKING77 data, every arrival matched its label at 30 of 77 desks. **18 of those 30 desks also had requests routed elsewhere.** All 612 automatic arrivals at those 18 desks matched. Another 31 requests labeled for them went elsewhere. These are disagreements with benchmark labels. The original words sometimes give a reviewer reason to question a label.

[Download the offline reviewer and counts (ZIP)](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/sampling/two-way/queue-review.zip) · [Inspect all 77 desks](desks.csv) · [Reproduce in the notebook](../inspection-replay.ipynb)

## Review a request before seeing the answer

1. Extract the ZIP and open `queue-review.html` in a recent browser. The counts work immediately. For a spreadsheet, open `desks.csv`.
2. Save PolyAI’s [original test.csv](https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data/test.csv) unchanged. Select it in the reviewer. The file check expects this exact public version. Keep private tickets out of this exercise.
3. Try **Lost or stolen card**. For each message, decide whether to send it here, route it elsewhere or ask a follow-up. Once you finish, compare your answers with the reference, the linear classifier and the closest training example.
4. Save your decisions as a CSV if needed. The download includes row numbers, labels and the choices you made. It omits message text. Processing stays in the tab. Reload to clear the session.

The exercise includes every automatic linear disagreement involving your desk, plus the first two matching arrivals there and the first two matches at other desks. The browser shuffles their order. This is a targeted discussion sample. It cannot estimate accuracy or staff performance.

## The five lost-card cases

| Which requests would an operator find? | Test IDs | Why inspect them? |
| --- | --- | --- |
| Labeled for this desk but sent elsewhere | 468, 477 | One went to a cash withdrawal queue and the other to top-ups. The closest-example method held both for review. |
| Sent here with another label | 1405, 1673, 2853 | On 1673 the message describes cards while the label refers to a phone. On 2853 the label is about activation. Ask which detail the operator should verify. |

Count by CSV **record** after the header. Three requests contain line breaks. A text editor’s line number can point at the wrong ticket. We kept the original labels and made no judgment about customer intent.

## How to evaluate an implementation partner

Before the demo, pick one high-consequence queue. Ask for all requests assigned to it **and** an independently labeled list of requests that should reach it. Reconcile both by ticket ID. Ask who owns an exception if it leaves the first queue without creating a task in the next system.

[See what the CRM rep received after a correction](../../crm-handoff/README.md) · [Compare the routing workload](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing) · [Book a call with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the result

Emble Labs, December 28, 2026. We used all 3,080 English test records at the linear model’s [95% calibration setting](../../PROTOCOL.md), including seven text overlaps with training. Those seven routed to matching labels. Of 2,709 automatic decisions, 109 disagreed with the reference. Each disagreement appears once on the receiving side and once on the sending side. Count it once overall. The other 371 requests went to review. The [600-review experiment](../../review-budget.ipynb) uses different rules.

Filter [desks.csv](desks.csv) to positive `arrivals`, zero `inbound` and positive `outbound`. Sum `arrivals` and `outbound`. For each desk, `reference = matched + held + outbound` and `arrivals = matched + inbound`.

From this directory in the repository, run the [independent count](verify.py) on the [raw predictions](../../results/decisions.csv) with Python 3.10 or newer. To rebuild the ZIP, save the [Emble Labs wordmark](https://emblelabs.com/assets/emblelabs-breaker.svg) beside [build.py](build.py) and [the template](reader.html).

```sh
python3 -B verify.py ../../results/decisions.csv desks.csv
python3 -B build.py emblelabs-breaker.svg
```

[PolyAI BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data) by Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić, [2020 paper](https://aclanthology.org/2020.nlp4convai-1.5/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Emble Labs produced the routing predictions, counts and comparison. No customer deployment or endorsement is implied.
