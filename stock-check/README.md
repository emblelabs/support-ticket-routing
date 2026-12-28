# Can a pharmacy chatbot quote the right branch’s price?

[Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing) · [Bahasa Melayu](bahasa-melayu.md) · [Stock records](after.csv) · [Read the staff tasks](desks.csv)

A shopper asks for a 20-pack of waterproof plasters. Taman Jaya has three packs at RM12 each. The shopper changes branches.

> Tolong hantar pertanyaan saya ke kaunter Taman Indah. Tak perlu tanya Taman Jaya.

In [case C03](saved.csv), the answer changed to **one pack at RM15**. Using the Taman Indah staff account in Odoo, we read task 3 on product PL20. It included the shopper’s follow-up question in Malay. A bot could have selected the right desk and still quoted the wrong price.

## What did the integration actually do?

We connected [40 saved English and Malay routing decisions](../branch-check/results.csv) to Odoo 19 Inventory and two price lists. We added the same packaging question in the shopper’s language to each resolved request. Each case uses fictional data. The two staff accounts represent branch pharmacists.

| Customer reply | Taman Jaya tasks | Taman Indah tasks | Needs clarification | Held for review |
| --- | ---: | ---: | ---: | ---: |
| 20 English replies | 6 | 8 | 4 | 2 |
| 20 Malay replies | 6 | 7 | 2 | 5 |

For all 27 resolved requests, the quote, product and assigned desk matched the expected branch. **13 received no quote or staff task.** Five of those shoppers had clearly named a branch. That was where our first run stopped.

In a [second Odoo test](review/README.md), we assigned the seven disputed requests to one reviewer. We checked the messages under that staff account. The six requests for clarification stayed separate. A team still needs to decide how long either group can wait.

## What if the last pack goes while the chat is open?

Try these four changes during a supplier demo. Inspect the [saved replies and assignments](saved.csv) alongside the [attempts log](attempts.csv). Times are scripted offsets in seconds.

| Change | What we read back |
| --- | --- |
| F01 · Ask in English at second 0, reserve the three packs in Odoo, then check again in Malay at second 20. | Taman Jaya still had [three on hand](before.csv). Now [all three were reserved](after.csv). The reply said all packs were spoken for and omitted the price. |
| F02 · Make the stock lookup unavailable. | “Stock at Taman Indah is unconfirmed.” Quantity and price stayed blank. Staff could still see the follow-up. |
| F03 · Interrupt the write after creating the task but before commit. | No reply record or task survived. A retry saved both. |
| F04 · Lose the confirmation after commit and retry the same request. | Task 32 appeared on both reads. The staff account saw it once. |

The workflow used the saved model choices for routing. We supplied the language, product and branch for the four controls. Odoo supplied the inventory, reservation and prices. Our code formatted the replies, recorded each decision and created a product activity in the same transaction. We simulated the failed lookup, interrupted transaction and missing confirmation. The readback covers staff access. It cannot establish response time, delivery to WhatsApp, conversational memory, concurrent retry handling or customer outcomes.

[Watch the separate Nancy demo](https://emblelabs.com/nancy?utm_source=github&utm_medium=referral#pharmacist-handoff) or [book a 10-minute walkthrough](https://emblelabs.com/book?utm_source=github&utm_medium=referral). Bring a fictional product with two branch prices. Ask us to reserve the last pack and show the staff record.

## Verify the run

From this folder, check the five CSVs with Python 3.10 or later. The verifier uses the standard library. It checks the frozen input, both inventory snapshots, replies, tasks read under the two staff accounts, and IDs after retries.

```sh
python3 -B verify.py
python3 -B -m unittest test_verify
```

To rerun the integration, use a test machine with [Odoo 19 Community at this revision](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f), its Python dependencies and PostgreSQL 16 command-line tools. We used Python 3.12. Read [the launcher](replay.sh) and [connector](experiment.py) first. Run as an unprivileged user.

```sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
```

The launcher creates a fresh database on a private Unix socket, disables HTTP and scheduled jobs, prints its temporary directory and stops the server on exit. Find the new files under its run folder. Match request IDs across runs. Local task numbers can differ. The [stock query](stock.sql) reads the warehouse, reservations and price rules directly. A [separate query](readback.sql) joins committed decisions to Odoo activities. Each branch user reads their own assigned records through the Odoo ORM. No messages leave the lab.
