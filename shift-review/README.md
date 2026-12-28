# Who owns the CRM follow-up after a retry?

A rep goes off shift and hands a renewal to a colleague. A few seconds later, an old support request runs again. The CRM still shows one task. Who will find it in their queue?

**The retry took the task back from the covering rep in one Odoo test.** In a second test, the integration checked who owned the task before repeating the transfer. The covering rep kept it. Counting duplicates would have passed both tests.

Emble Labs ran five handoff rules in separate copies of Odoo 19 Community. All five finished with one open task on the approved account. The table shows the owner of the opportunity and the person responsible for the next action after the retry.

| Handoff rule | Opportunity | Follow-up | What a reviewer could miss |
| --- | --- | --- | --- |
| Rely on the existing ticket note | Early shift | Early shift | “Assigned to Sales” names no individual. |
| Move the opportunity | Late shift | Early shift | The task is still with the rep who left. |
| Move the task | Early shift | Late shift | The salesperson on the opportunity is unchanged. |
| Move both, then repeat the transfer | Late shift | Late shift | A later delegation was undone. |
| Move both, then check the task owner before retrying | Late shift | Covering rep | The newer assignment survived. |

[Compare the two retries in the reps’ queues](queues.csv#L35-L52) · [See both accounts in every database](saved.csv) · [Inspect the owner check](move.py)

What if the previous rep leaves altogether? [Check which tasks survived archiving an Odoo user](../exit-review/README.md).

## What to ask a provider to show

Use a fictional renewal. Agree on who should own the opportunity and who should handle the next call. These can be different people.

1. Save one task. Replay the same request after a shift change. Ask to see the salesperson and the assignee separately.
2. Have the new assignee delegate the call. Resend the original handoff. Open the covering rep’s own task list and check the account, task ID and owner.
3. Ask what happens if the rep edits the task during the retry. This test leaves that question open. A team promising concurrent updates should demonstrate the conflict in its own system.

If built-in assignment rules already handle this, keep them. For a handoff across a help desk and CRM, [compare implementation options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) or [bring the two records to a call with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral).

## Check the evidence

The [saved ticket correction](../warning-recovery/views.csv#L162-L164) says “Assigned to Sales.” The original [CRM records](../warning-recovery/final.csv) show a price review for account 24-C071. The correction to 24-C017 still needed approval. We used those fictional records to seed a new database, gave the task to the early shift and cloned the database five times. Task ID 1 is local to each copy. We did not edit the ticket or rerun the classifier.

Each of three sales users could read all leads. After each committed step we queried Odoo as each user with normal permissions. `my_opportunities` counts only the opportunity for 24-C071 owned by that user. `my_tasks` counts the user’s open CRM activities in the test database. The late shift delegated the task only in the last two runs. A separate SQL query checked both accounts and found zero outgoing mail rows at final readback in every copy.

The 51 observations cover 17 stages seen by three users. They establish assignment. We did not test screen layout, notifications, acknowledgment or response time. The guard checks only the current task owner. It cannot detect an edit that returns ownership to the early shift, an independent change to the opportunity or a simultaneous write. These are scripted integration tests with synthetic accounts, with no customer outcomes or model quality scores.

## Reproduce

From this directory, check the recorded results with Python 3.10 or later and the standard library.

~~~sh
python3 -B verify.py
python3 -B -m unittest test_verify
~~~

To repeat the database experiment as a non-root user, install [Odoo Community at the tested revision](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f) and its dependencies. Put PostgreSQL 16 tools on PATH. We used Python 3.12 and PostgreSQL 16.14.

~~~sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
~~~

The script checks the input hashes, starts a private PostgreSQL cluster on a local socket and runs Odoo with HTTP and cron disabled. It prints the temporary folder, checks the fresh CSVs in its `run` directory and stops PostgreSQL. The folder remains for inspection. Expect 51 rep observations and 10 account records. No live CRM, help desk or credentials are needed.
