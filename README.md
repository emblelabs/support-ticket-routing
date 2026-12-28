# Support ticket routing with human review

A provider says its ticket router gets 96% right. How big a review queue does your team need to get that number?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral) tested two ways of routing **3,080 English support requests** from [PolyAI’s BANKING77 benchmark](https://huggingface.co/datasets/PolyAI/banking77). The linear classifier matched **2,600 of 2,709** automatic assignments (95.98%). It sent **371** other requests for review. Counting only the percentage leaves out those 371 requests and the **109** automatic assignments that disagreed with the reference label.

[Download the Excel comparison](https://github.com/emblelabs/support-ticket-routing/raw/refs/heads/main/ticket-routing-review.xlsx) · [Open the data on Kaggle](https://www.kaggle.com/datasets/emblelabs/banking77-ticket-routing-with-human-review) · [Download the counts](results/summary.csv) · [Inspect all 77 queues](results/queues.csv) · [Check a decision](results/decisions.csv) · [Run the test](#run-the-test)

**Which requests never arrived?** On 18 desks, all 612 incoming assignments matched their labels. Another 31 requests labeled for those desks went elsewhere. [Read the original messages before seeing either model’s choice](sampling/two-way/README.md).

**When should a service desk link duplicate requests?** In our Odoo Project demo, finishing one repair also closed a different job 75 feet away. [Compare the two crew queues](service-requests/README.md) or [run the five-report supplier exercise in Excel](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/service-requests/dispatch.xlsx).

**Comparing two help desks?** [See how both can make one mistake on different tickets](audit.md) or [download the offline routing and CRM checks (ZIP)](https://emblelabs.com/assets/resources/ticket-routing-audit-d6f58c104666.zip). The examples use fictional records.

**Connecting a help desk to Odoo CRM?** In our [Gitea and Odoo lab test](crm-handoff/README.md), two retries kept the approved task. [Ticket 18](crm-handoff/comments.csv?plain=1#L19) showed no warning. [Ticket 24](crm-handoff/comments.csv?plain=1#L25) told Sales which accounts to check. [Check five tickets from the rep’s side](warning-recovery/README.md) or [see how Emble Labs would pilot the integration](https://github.com/emblelabs/.github/blob/main/buyer-review/rfp/crm-pilot.md).

**Could an old message send a visitor back to registration?** [Test a clinic queue transfer in English and Malay](queue-transfer/README.md). Keep the same ticket and check the phone and waiting room screen after every update.

**What if the customer names two branches?** In a separate [English and Malay routing test](branch-check/README.md), seven of 40 replies went to different desks when we swapped the labels A and B. We held those seven replies. [See what the reviewer could read in Odoo](stock-check/review/README.md).

**Which branch supplied the price?** [Check the saved Odoo tasks](stock-check/README.md) after a shopper switches branches and the last three packs are reserved. [Baca dalam bahasa Melayu](stock-check/bahasa-melayu.md).

**Who owns the next call?** One retry took the task away from the covering rep. [Compare five Odoo handoffs](shift-review/README.md) that all finished with one task.

**What happens when an Odoo user leaves?** We moved a renewal to the next rep. Archiving the previous user removed the open task. [Compare six handovers and try the offline supplier check](exit-review/README.md).

## If the team can review 400 requests

[Set your own limits](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing) for reviews and misroutes. Then [check how easily a sample of 20 could miss every error](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-sample) in the tickets that bypassed review.

Suppose you want no more than 50 automatic mismatches in this batch. At the 95% calibration target, the review queue fits but the 109 mismatches exceed the limit. Raising the target to 98% takes that down to 39, but now 684 requests need review. **None of the eight tested settings satisfies both limits.** Those example limits are illustrative. Other settings or other models could behave differently.

| Method | Calibration target | Automatic assignments | Sent to review | Automatic mismatches | Match among automatic assignments |
| --- | ---: | ---: | ---: | ---: | ---: |
| Closest training example | Route all | 3,080 | 0 | 663 | 78.47% |
| Closest training example | 90% | 1,405 | 1,675 | 153 | 89.11% |
| Closest training example | 95% | 441 | 2,639 | 26 | 94.10% |
| Closest training example | 98% | 0 | 3,080 | 0 | Undefined |
| Linear classifier | Route all | 3,080 | 0 | 292 | 90.52% |
| Linear classifier | 90% | 3,054 | 26 | 273 | 91.06% |
| Linear classifier | 95% | 2,709 | 371 | 109 | 95.98% |
| Linear classifier | 98% | 2,396 | 684 | 39 | 98.37% |

A higher target changed **which requests** landed on the desk. Moving the classifier from 95% to 98% shifted another 313 to review. Of those, 70 previously disagreed with their label and 243 already matched it. How well people would handle them remains unknown.

## Would 20 clean tickets persuade you?

After excluding seven automatic assignments whose text appeared in training, 109 of 2,702 assignments still differed from their reference labels. A random check of 20 would miss all 109 about **44% of the time**. Even checking the 29 tickets left in a budget of 400 reviews would miss all 109 about 30% of the time.

[Draw a sample and plan the review](sampling/README.md) · [Run the calculation in Colab](https://colab.research.google.com/github/emblelabs/support-ticket-routing/blob/main/sampling/sample-size.ipynb)

## Where did the 109 mismatches go?

![At the 95% calibration target, 27 of 77 destination queues fell below 95% agreement in the linear classifier test. Fifty reached or exceeded it.](routing.png)

Look at the queue for getting a virtual card. Of 47 automatic assignments, 38 matched. Of the nine others, six had a label about disposable cards. Ask the provider to show those boundaries in your own queue definitions. Two of the 40 requests labeled for this destination went to review.

Each destination received just 26 to 47 automatic assignments. Thirteen of the 27 below target would reach it if just one more assignment matched. In a [follow-up calculation](uncertainty.py), spreading the same 109 mismatches randomly across all 2,709 automatic assignments would give about 29 queues below 95% on average. The 27 observed here do not establish persistent differences between queues.

## When two models agree, should you skip review?

In a follow-up, we held the 600 requests where the two predictions differed. That left **122** automatic mismatches. Holding the 600 requests with the narrowest gap between the linear classifier’s first and second choices left **49**. The second rule still routed a lost-card request to the top-up queue. The first sent it for review.

[Inspect ticket 477 and all five categories that got worse](review-budget.ipynb) · [Run the notebook in Google Colab](https://colab.research.google.com/github/emblelabs/support-ticket-routing/blob/main/review-budget.ipynb)

This exploratory comparison ranks a complete batch. It uses the same public predictions as the table above, with a different rule for choosing the review queue. Both methods draw on the same training examples and features. A reviewer’s decision remains unknown.

**Can the provider make that decision as tickets arrive?** At the 98% setting, 684 requests needed review. With 600 staff slots, keeping the remaining 84 waiting left 39 automatic disagreements. Routing them immediately left 71 in one shuffled order. [Check what happened to ticket 601 in the review queue and try your own limits](capacity/README.md).

## How to use this when choosing a team

1. **Start with your current help desk.** Run the same held-back requests through its routing rules. Count automatic matches, mismatches and requests sent for review separately.
2. **Give every candidate a review budget.** Set the allowable errors and the number of requests your staff can check before showing the answers. Ask how many requests the proposed rule would divert to people at your busiest hour.
3. **Open one disputed request.** Can the reviewer see the message and the proposed change? In a [separate LangGraph exercise](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#inbox-test), an agent proposed a building pass when the sender wanted a booklet delivered elsewhere. Queue assignment alone cannot authorize an account change.

4. **Check the saved CRM task.** Change the customer after the first write. [Score the retry on both accounts](crm-handoff/README.md#what-to-ask-an-integration-partner) and look for the warning the rep needs.

If routing is the entire job and the existing desk meets both limits, keep it. For a separate approval exercise, [compare two providers on a building pass request](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#compare-agents). Emble Labs develops custom AI workflows. This experiment compares public methods, with no customer deployments or vendor rankings.

## Compare your own help desk and two providers

**Did the new router break anything the old one handled?** Our [paired audit](sampling/paired.md) found 102 new automatic mismatches. Only two were previously correct. The other 100 had gone to review. [Try the eight-ticket example](audit.md) before using the [offline comparison](skills/ticket-routing-audit/SKILL.md) to check both sets by ticket ID.

In the [workbook](ticket-routing-review.xlsx), change the two limits on **Benchmark**. The results come from the same eight settings above. A system that sends everything to staff can meet the error limit without automating anything. Check the number of automatic assignments as well.

On **Pilot**, choose a fresh batch from your own queue. Agree on the correct destination for each request before showing the batch to providers. Ask your current help desk and each provider to route exactly the same requests. Record three totals for each team, the automatic matches, automatic mismatches and requests held for review. The workbook checks that all three add up. All edits stay in your copy. You never need to enter ticket text or personal details.

The workbook works offline. On **Pilot**, use the link under your results to see how Emble Labs tested the review queue. **Source** links to the exact counts behind the example. These links open only when you choose them. To reproduce it, use Python 3.12 with XlsxWriter 3.2.9 and the rsvg-convert command. The optional test needs openpyxl 3.1.5 and LibreOffice with soffice on the path. The generator verifies the hashes of both the [company wordmark](https://emblelabs.com/assets/emblelabs-breaker.svg) and the summary before writing a fresh copy. Run the commands in a clean checkout.

```sh
curl -fsSL https://emblelabs.com/assets/emblelabs-breaker.svg -o emblelabs-breaker.svg
python3 build_workbook.py results/summary.csv emblelabs-breaker.svg
python3 check_workbook.py
```

## Run the test

To verify both sets of predictions against the tables, use Python 3.10+ and the standard library. Run these checks in a downloaded copy of the repository.

```sh
python3 check_results.py
python3 uncertainty.py
```

To refit, use Python 3.12 and a fresh virtual environment. The first run fetches three digest-checked files from the original data repository. Pass no flags to use the local copies afterwards. Predictions, source text and labels stay on your machine during fitting.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python evaluate.py --fetch
python check_results.py replay
diff -ru results replay
```

We used Python 3.12.14 on Apple silicon. Scores can differ slightly across numerical libraries. No hosted models, API keys or contacts with real customers are involved.

## How the test works

We split the 10,003 training examples by normalized text into 7,958 for fitting and 2,045 for choosing thresholds. The [protocol](PROTOCOL.md) describes the split and scoring rule. Both methods used the same words and character fragments. We compared finding the nearest example to training a linear support vector classifier. For each target we chose the setting that routed the most calibration examples while meeting the target with at least 100 automatic decisions. No closest-example setting qualified at 98%.

We then applied the settings without adjustment to the official 3,080 test examples. The target describes the calibration set. It cannot guarantee performance on new messages. Excluding seven test messages also present in the training split after lowercasing and normalizing whitespace gave 2,593 matches among 2,702 automatic assignments (95.97%) for the classifier’s 95% setting.

* **summary.csv** lists each method, calibration target and cutoff for calibration, test and the overlap check. A blank cutoff means all requests go to review. A blank match rate means no automatic assignments.
* **decisions.csv** has one row per test request per method. The one-based row number follows the original test CSV without its header. Use the supplied action for the 95% target, or compare the score to another cutoff for the same method. Neither score is a probability. Only labels and derived results are included here.
* **queues.csv** covers the 95% setting. Read “matched” over “routed_here” for the destination’s match rate. “Expected” counts requests with that reference label, including those routed elsewhere or sent for review. No destination in the closest-example method had 20 automatic assignments at that setting.

## Source and limits

[PolyAI BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data) by Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić, [Efficient Intent Detection with Dual Sentence Encoders](https://arxiv.org/abs/2003.04807), 2020. The [dataset card](https://huggingface.co/datasets/PolyAI/banking77) specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Emble Labs added predictions, routing decisions, a separate calibration split and summaries on 27 December 2026. We used the original reference labels unchanged.

The test contains 40 examples of every intent. Operational volumes are unlikely to be balanced. Some labels may be ambiguous or incorrect, as [Ying and Thomas (2022)](https://aclanthology.org/2022.insights-1.19/) discuss. The experiment measures label agreement. It cannot show customer outcomes, reviewer accuracy, savings, or the suitability of unattended financial actions. The original authors have not endorsed these findings.
