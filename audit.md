# Would you switch help desks for one fewer manual review?

Two routers each send one of eight fictional tickets to the wrong queue. The new router needs one fewer review. Before switching, open **T02**. A returns request that used to reach the right desk now goes to repair.

| Eight tickets | Correct | Wrong | Needs review |
|---|---:|---:|---:|
| Current router | 5 | 1 | 2 |
| Proposed router | 6 | 1 | 1 |

Both meet the example limits of two reviews and one error. Ask the supplier to show how a reviewer would catch T02 and what happens to the customer’s request while it waits.

[Try a second check on public routing data](sampling/two-way/README.md). A desk received 26 matching tickets and missed five requests with its label. Which export would show both?

## Reproduce the comparison

[Download the Emble Labs routing audit (ZIP)](https://emblelabs.com/assets/resources/ticket-routing-audit-d6f58c104666.zip) · [Check which version you have](https://github.com/emblelabs/.github/blob/main/buyer-review/current/README.md)

Extract the ZIP into an empty private folder. Open a terminal in the folder containing `SKILL.md`, `assets` and `scripts`. The two commands below use Python 3.10 or later and run offline without extra packages or a help desk login.

```sh
python3 -IBS scripts/compare.py assets/key.csv assets/baseline.csv assets/candidate.csv --max-review 2 --max-errors 1 --changes changes.csv
```

Open `changes.csv` in that folder. Alongside T02, you’ll find **T04**, a mistake the new router fixes, and **T05**, a request it now routes correctly without staff help. To run again, choose a fresh filename such as `second.csv` or omit `--changes changes.csv`. The script refuses to overwrite a report.

## What if the ticket also creates a CRM task?

This separate example scores six saved outcomes. It makes no changes to a CRM.

```sh
python3 -IBS scripts/crm.py assets/crm-ticket.csv
```

**Four of six cases pass.** After an account correction, one retry creates a task without fresh approval. In another case, a task already exists on the original account. The system reports success even though a person needs to check that task. Ask the supplier to show both accounts and the warning the rep sees.

For a supplier demo, copy `assets/crm-blank.csv`, follow the [six scenarios](skills/ticket-routing-audit/SKILL.md#check-a-crm-handoff) and replace `assets/crm-ticket.csv` in the command with your completed copy. Leave unknown counts blank until verified. Use fictional records only and keep the files private.

[Inspect the Gitea and Odoo handoff](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) · [Discuss a pilot with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
