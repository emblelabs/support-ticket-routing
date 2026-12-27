# Support ticket routing with a review queue

Emble Labs · 27 December 2026 UTC

We wrote these rules before scoring the official test split. They describe a buyer exercise. This is a working protocol, with no preregistration or external audit.

## Question

With 77 possible support queues, can a team set aside ambiguous requests for review and still match the reference label on at least 95% of the remaining requests? How much must the team review? Does the overall number obscure a poorly served queue?

## Frozen choices

1. Use PolyAI's BANKING77 English split at commit 57ec275d8078af65b7731c2a98be812d844a6d6b with 10,003 training and 3,080 test rows. Preserve labels and punctuation. Split training rows into fit and calibration groups using the SHA-256 digest of lowercased, whitespace-normalized text modulo five. Remainder zero goes to calibration. Identical normalized requests stay together. Retain the official test split in full. Also report the result after excluding exact normalized overlaps with training as a sensitivity check.
2. Fit word unigrams and bigrams plus character sequences of 3 to 5 characters within word boundaries. Use separate TF-IDF vectorizers with sublinear term frequency and at least two documents per feature, combine, then normalize the joined vector to unit length. Train a linear support vector classifier with C=1, one versus rest, seed 42 and dual optimization. No neural model, paid API, human ratings or external training data.
3. Compare the closest training example by cosine similarity with the linear classifier using the difference between its best and second-best decision scores. Resolve ties with the earliest training row or first alphabetical label, respectively. Round the routing scores to six decimals. Neither score is a probability.
4. For each method separately, sort calibration examples by decreasing routing score. Among thresholds accepting at least 100 examples, choose the one accepting the most while meeting a 95% reference match rate. Keep equal scores together. Route no requests if no threshold qualifies. Repeat at 90% and 98% for context. Keep the same fitted models throughout.
5. Apply each fixed threshold once to the official test set. Report matched, mismatched, sent for review and auto-routed counts. Compare against routing everything. Show results for all labels, and report how many destination queues with at least 20 automatic assignments fall below the 95% target. Treat this as a descriptive flag. With so few examples, individual queue estimates are uncertain.
6. Count the load of review without assuming a person can fix every case. Costs, time savings, customer outcomes, real traffic mix and safety of unattended actions are unknown. A reference mismatch can reflect ambiguity or label quality. Do not treat selecting a queue as permission to change an account.

## Provenance

[PolyAI BANKING77](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data), from [Casanueva et al. (2020)](https://arxiv.org/abs/2003.04807). The [dataset card](https://huggingface.co/datasets/PolyAI/banking77) lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The analysis adds predictions, thresholds, route decisions and counts. No participant or author endorsement is implied. See also [Ying and Thomas (2022)](https://aclanthology.org/2022.insights-1.19/) on possible label errors.
