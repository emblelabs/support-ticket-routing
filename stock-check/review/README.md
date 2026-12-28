# Who picks up a pharmacy request when the bot can’t choose a branch?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing) · Odoo 19 lab · 28 December 2026 · Fictional requests

> Bukan di Taman Indah. Tolong semak di Taman Jaya.

The shopper in C32 asked for Taman Jaya. The two routing passes disagreed, so the [original test](../README.md) stopped there. A shopper could wait even though they had already given a clear answer.

We added a step that assigns every held request to a reviewer outside either branch. In [Rina Tan’s inbox](inbox.csv), activity 36 showed C32, the Malay message and product PL20. For C13, the shopper ruled out both branches. Rina could also see that message and decide what to ask next.

## What changed across the 40 requests?

| Saved decision | Result |
| --- | --- |
| 27 named branches | All original branch tasks, replies and prices stayed intact. |
| 7 held for review | Seven separate activities reached Rina’s account. Five shoppers had named a branch. Two ruled out both. The workflow chose no branch and saved no price or reply. |
| 6 clarification requests | These stayed separate with no task, price or reply. |

[Check every assignment](assignments.csv) against the [original records](../saved.csv). The activity type is **Branch review**. Each summary shows **Normal priority** and a request ID. Priority is a label. We tested read access under the reviewer’s ordinary account. We did not measure resolution, waiting time or delivery. No messages left the lab.

## Who else could read those tasks?

Both branch accounts could read all seven review activities. The reviewer could also read all 27 branch activities. [See the three account checks](visibility.csv). Each account could read the summary, note and assignee when we looked up the activities on the shared product without filtering by owner.

Assigning an activity tells someone who should handle it. In this setup it does nothing to keep the message private. If your branches must keep requests separate, require a test with the intended permissions before using real customer data. These results apply only to this lab.

## Reproduce the check

From this folder, run `python3 -B verify.py` to check the saved files. The parent verifier also counts four controls outside the 40 requests.

For a fresh run, follow the [parent setup](../README.md#verify-the-run), then run here as an unprivileged user.

```sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
```

The [launcher](replay.sh) runs the original lab, [assigns the holds](review.py) and [reads the committed links](assignments.sql). It compares stock and the original records byte for byte before and after. Two fresh runs produced identical CSVs. On another installation, compare request IDs because local task numbers can differ.

[See the separate Nancy demo](https://emblelabs.com/nancy?utm_source=github&utm_medium=referral#pharmacist-handoff) · [Book a walkthrough](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
