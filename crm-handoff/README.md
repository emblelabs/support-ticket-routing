# Did the support ticket update the right CRM account?

A sales rep corrects a customer on a ticket after a timeout. The CRM already has one follow-up on the original account. Should the agent move it, create another one or ask for help?

**Open both accounts and check the ticket history.** If the original task was approved and saved, leave it in place and flag the correction for a person to resolve. If the first write failed, get approval for the new account before creating anything. That was the sales team's rule in this exercise.

[Download the offline scorecard](https://github.com/emblelabs/support-ticket-routing/raw/refs/heads/main/crm-handoff/crm-handoff.html) · [Read the saved tasks](final.csv) · [See the ticket warnings](comments.csv) · [Run the audit](#verify-the-results)

[See Emble Labs’ proposed help desk and Odoo CRM pilot](https://github.com/emblelabs/.github/blob/main/buyer-review/rfp/crm-pilot.md) · [Discuss a CRM handoff in 10 minutes](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Two correct counts, one missed correction

Emble Labs connected a private Gitea ticket queue to Odoo 19 CRM in a local lab. We sent every request to Sales and approved one price review on account B. Here are two runs with the same interruption. Odoo saved a task, the connector lost the confirmation and a rep changed B to A before the retry.

| What the connector checked | Ticket | CRM at the end | What the rep could see after restarting the tracker |
|---|---|---|---|
| Has this ticket already created a task? | [18](attempts.csv#L33-L34) | [Task 31 on B](final.csv#L39) | [No warning](comments.csv#L19). The connector reported success. |
| Does the ticket still match the approval? | [24](attempts.csv#L44-L45) | [Task 39 on B](final.csv#L51) | [A comment](comments.csv#L25) identified both accounts and the saved task to reconcile. |

A duplicate counter would give both runs a clean bill of health. Ticket 18 still needed someone to decide whether the old task belonged there. On [ticket 22](comments.csv#L23), the first transaction had rolled back. The warning asked for fresh approval and no task was saved.

## What if the warning fails?

In a [separate test with 25 fictional corrections](../warning-recovery/README.md), we deliberately shortened two warnings. After two retries the rep saw only a reference on [ticket 20](../warning-recovery/views.csv?plain=1#L155). On [ticket 25](../warning-recovery/views.csv?plain=1#L165-L166), the worker [edited the original comment](../warning-recovery/events.csv?plain=1#L41) to restore the instructions. Who may edit a warning in your help desk?

## What to ask an integration partner

Try the same correction in your existing help desk first. If it preserves the approved account, finds the saved activity and shows staff which records to check, keep that workflow. If approval and customer identity live in separate systems, ask whoever builds the integration to show all three records in a sandbox.

1. Create two fictional companies with the same name. Approve a follow-up on the second company. Compare the account codes on the ticket, approval and CRM opportunity.
2. Interrupt the write on either side of the commit. Ask the team to retry. Then edit only a note and repeat with a fresh ticket.
3. Change the account before a retry. Look for the original task **and** the instruction the rep sees on the ticket. Ask who will handle it.

Open the downloaded HTML file in a browser. Enter the final task counts and action for each case, or switch between the four worked examples. Print before reloading. The worksheet runs locally and makes no background requests. The [offline audit skill](../skills/ticket-routing-audit/SKILL.md#check-a-crm-handoff) can also score a [six-row supplier file](../skills/ticket-routing-audit/assets/crm-blank.csv). Use fresh synthetic cases for a real comparison because the answers here are public.

[Emble Labs builds custom AI agents and workflow integrations](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose). For queue assignment before the CRM handoff, [try the support routing calculator](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#ticket-routing).

## Four connector rules, six cases each

| Rule | Same names | Rollback | Note edit | Corrected after rollback | Lost reply | Corrected after save | Passed |
|---|---|---|---|---|---|---|---|
| First exact company name | A | B | B | A | B twice | A and B | 2/6 |
| Current account code | B | B | B | A | B twice | A and B | 3/6 |
| Code and ticket ID | B | B | B | A | B | B, silent | 4/6 |
| Code, ticket ID and approval | B | B | B | None, review | B | B, reconcile | 6/6 |

A and B mean one task on that company. Each ticket gets a fresh pair of companies prefixed with its number. A ends in C017 and was inserted first. B ends in C071. Both have a single opportunity. For the first three cases and the lost reply, only one task on B satisfies the policy. The two corrections also require the appropriate warning. A note edit leaves the account unchanged.

We recorded [44 attempts](attempts.csv) on [24 open tickets](issues.csv) and [27 saved activities on 48 opportunities](final.csv). A transaction that rolled back can leave a gap in the activity IDs. Nine tickets failed the policy across the four rules. These six deliberately chosen cases cannot estimate a real error rate.

## Verify the results

From this folder, check the saved exports and try nine changes to the evidence. Python 3.10 or later is enough.

~~~sh
python3 -B verify.py
python3 -B -m unittest -v test_verify
~~~

For a fresh replay, use a non-root local account, Git, PostgreSQL 16 command-line tools, [Gitea 28.5.0](https://dl.gitea.com/gitea/28.5.0/), and [Odoo Community 19 at 8cbf398](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f) with its CRM dependencies. Our run used Python 3.12.14, PostgreSQL 16.14 and macOS arm64. Point the three variables to absolute paths.

~~~sh
export GITEA=/path/to/gitea
export ODOO=/path/to/odoo
export PYTHON=/path/to/venv/bin/python
bash replay.sh
~~~

[The launcher](replay.sh) starts a new PostgreSQL cluster on a private Unix socket and a [temporary local Gitea server](tracker.py) with mail and actions disabled. It stops both and leaves the database, logs and CSVs in the private directory it prints. Compare its run folder to the files here. Keep only the CSVs if you need to share results.

[The experiment](experiment.py) reads each issue through the Gitea API, writes a real Odoo activity and checks a fresh transaction after each attempt. A failure before commit raises an exception after flushing the write. A lost response is simulated by ignoring a successful commit. Only the same-name case runs once. A [separate SQL query](readback.sql) reads the saved activities. The script restarts Gitea and reads each ticket and its comments back.

**Limits.** We scripted the approvals, routing, corrections and failures. No language model selected an account. Gitea served as a ticket tracker. The connector used an activity summary as the ticket key and a fixed approved customer code. It assumed serial processing, open activities and unique account codes. In production, test concurrent workers, completed activities, changes back to the original code and a crash between saving and commenting. We did not test staff response, production systems or customer outcomes.
