# How many AI-routed support tickets should you check?

A supplier shows you 20 tickets. All 20 reached the right queue. Could a buyer picking the tickets at random see the same result, even with 109 mismatches in the batch?

**Yes. In this test, 43.76% of random samples of 20 would miss every mismatch.** Checking 72 tickets gives a 95.05% chance of finding at least one. Those numbers depend on the batch and the number of mismatches you want to catch.

[Open the calculator at Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-sample) · [Download the offline exercise](https://github.com/emblelabs/support-ticket-routing/releases/download/sampling-v1/ticket-review.html) · [Inspect the calculations](sample-size.ipynb) · [Run in Google Colab](https://colab.research.google.com/github/emblelabs/support-ticket-routing/blob/main/sampling/sample-size.ipynb)

In the offline file, select **Reveal the labels** to check 20 real row IDs against the published predictions. Try a fresh draw. For your own plan, change the three counts at the top. The random draws below always use the public benchmark.

**What did the requests actually say?** [Review the original messages with the labels hidden](two-way/README.md). Compare three lost-card arrivals to the two requests the desk never saw. The reviewer uses the full batch. The random sampling analysis below excludes seven training overlaps.

## Check the figures yourself

Use [sample-size.ipynb](sample-size.ipynb) to plan a review or [inspection-replay.ipynb](inspection-replay.ipynb) to follow the individual tickets. Both use Python 3.10 or later and the same file of predictions.

- **Kaggle.** Attach Emble Labs’ [BANKING77 Ticket Routing with Human Review](https://www.kaggle.com/datasets/emblelabs/banking77-ticket-routing-with-human-review) dataset to the notebook and run all cells. Internet access can stay off.
- **Local Python.** Start in the repository root or the `sampling` folder, or put [decisions.csv](../results/decisions.csv) in the notebook’s working folder.
- **Colab.** With no local file, the notebook reads the [pinned CSV](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/76de229da4d77c1dc6c1c713faa48d7f800c351a/results/decisions.csv) from GitHub.

Both notebooks check the file against the published SHA-256 digest. If a copy differs, the calculation stops. Check for an older `decisions.csv` in your working folder first. The first count to verify is **109 disagreements in 2,702 automatic assignments** after removing the seven text overlaps.

## What 400 reviews buy you

Suppose your team has time to handle 400 requests. The classifier has already sent 371 to staff, so you have room for 29 spot checks if each takes the same effort. A random inspection that size would miss all 109 mismatches almost three times in ten.

| Random checks | Chance of missing all 109 | Chance of finding one or more |
|---:|---:|---:|
| 20 | 43.76% | 56.24% |
| 29 | 30.10% | 69.90% |
| 71 | 5.17% | 94.83% |
| 72 | 4.95% | 95.05% |

These are calculated probabilities for a fixed set of 2,702 assignments. The table assumes that a reviewer spots every disagreement in the sample. The denominator comes from our [linear classifier at the 95% calibration setting](../PROTOCOL.md). Of 3,080 requests, 2,709 were assigned automatically. We removed seven whose normalized text appeared in training. That left 109 mismatches among 2,702 assignments. The 95% detection goal in the table is a separate choice.

## What can the last nine checks miss?

Given 20 clean checks, the last nine have a **31.20%** chance of catching a mismatch. But a team worried specifically about lost cards has a different problem. Only two of the automatic assignments with a lost-card reference went elsewhere. Across all random samples of 29, just **2.14%** would include either one.

[Replay 50,000 inspections on the actual ticket IDs](inspection-replay.ipynb) · [Run the replay in Colab](https://colab.research.google.com/github/emblelabs/support-ticket-routing/blob/main/sampling/inspection-replay.ipynb)

In [decisions.csv](../results/decisions.csv), select `method = linear`, `action = route` and `seen_in_training = 0`. Filter on `reference = lost_or_stolen_card` to see 32 assignments. Keep the two where `proposed != reference` to isolate test rows 468 and 477. Filtering on the queue that received the tickets would hide both of them.

## What to ask each provider

1. **Who selects the tickets?** Have the buyer freeze the batch and pick uniformly at random without repeating a ticket. A supplier’s handpicked demonstration has no calculable detection probability from this table.
2. **How small a problem matters?** If the team tolerates 50 mismatches, the first unacceptable count is 51. To have at least a 95% chance of noticing one when there are exactly 51, you need **153** checks. Smaller problems take more work to spot.
3. **What happens when the labels differ?** Inspect the original request and the action taken. A label can be ambiguous. One mismatch alone cannot show that the limit was exceeded. A clean sample cannot rule out rare failures. Test high-impact actions separately.

[Compare the same task across enterprise AI agent providers](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#compare-agents). Emble Labs built this exercise from public data. We did not measure staff performance or test a customer deployment.

## Reproduce the numbers

For N assignments with M mismatches, the chance of seeing zero in k uniform draws without replacement is C(N − M, k) / C(N, k). The [Python calculation](audit.py) counts combinations exactly. The [browser version](plan.js) evaluates the equivalent product and checks ties against the exact 1-in-20 threshold.

From this folder in a copy of the repository, use Python 3.10 or later. The first two commands work offline. To rebuild the single HTML file, provide the [original wordmark](https://emblelabs.com/assets/emblelabs-breaker.svg) locally. Both the CSV and the wordmark are checked against their published digests.

```sh
python3 -B audit.py ../results/decisions.csv
python3 -B -m unittest test_audit
curl -fsSL https://emblelabs.com/assets/emblelabs-breaker.svg -o emblelabs-breaker.svg
python3 -B build.py emblelabs-breaker.svg
```

**Data credit.** [PolyAI BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data), Iñigo Casanueva, Tadas Temčinas, Daniela Gerz, Matthew Henderson and Ivan Vulić, [2020 paper](https://arxiv.org/abs/2003.04807), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Emble Labs added predictions, filtered decisions and calculated sample sizes on 27 December 2026. We retained the reference labels. The authors have not endorsed this work.
