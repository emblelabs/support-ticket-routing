# Did the sales rep see the CRM correction?

A customer code changes on a support ticket after the integration has saved a sales task. Your dashboard shows 25 tasks and 25 complete warnings. Can the next person on shift see which customer to check?

**On three tickets, the rep had no usable instruction. Five other tickets had two comments each.** Emble Labs connected a private Gitea help desk to Odoo CRM and checked 25 fictional corrections through a second account with read access. Only 17 tickets had one comment creation and one complete instruction after both retries.

[Download the five-ticket exercise](https://github.com/emblelabs/support-ticket-routing/releases/download/desk-review-v1/desk-review.html) · [Print the supplier test](supplier-test.pdf) · [Inspect the reader’s view](views.csv) · [Check the saved CRM tasks](final.csv)

Open the downloaded HTML in a browser. Decide what the rep should do on each ticket before revealing the CRM record. The exercise works offline and keeps no answers after you close it.

Ticket 24 says “Assigned to Sales.” [Follow the renewal into the next shift](../shift-review/README.md) to see which rep actually owns the task after a retry.

## One comment, two very different outcomes

In both examples below, the worker stopped after the help desk accepted a warning. We deliberately removed the instruction, leaving the correction number. We then started a fresh worker.

| Ticket | What the worker did | What the read-only account saw |
|---|---|---|
| 20 | Found the correction number and skipped the ticket | Comment 16 said only “Correction sales#20/v2”. The rep had no task number or instructions. |
| 25 | Restored the instructions in the same comment | Comment 20 said to check activity 25 on 25-C071 before contacting 25-C017. |

Look at the [comment history](events.csv) before choosing a rule. Ticket 25 took one creation **and an edit**. If you allow exactly one automated write, only 16 of the 25 tickets pass. In a real help desk, someone may have removed text on purpose. Agree on edit permissions first. In this lab only the exact, deliberately shortened test message was eligible for repair.

[Recover the full review queue](../exit-review/desk/README.md) from the saved records. Filtering out blank comments would remove ticket 2 even though the sales task still existed.

## What to ask an implementation partner

Start with your own help desk. Ask a second person to open a corrected ticket after a restart using ordinary staff access. Can they name the saved task, the approved account, the corrected account and the next action? Inspect both CRM accounts too. Ask to see the same records again after another retry.

If the native workflow handles those changes and preserves the staff note, keep it. If approvals and corrections live in different systems, [see the pilot Emble Labs would propose](https://github.com/emblelabs/.github/blob/main/buyer-review/rfp/crm-pilot.md). [See the earlier account check at Emble Labs](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) or [schedule a walkthrough](https://emblelabs.com/book?utm_source=github&utm_medium=referral).

### Try your own sandbox

Use [the one-page procedure](supplier-test.pdf). The original account is B and the correction is A. Use one fresh ticket for each row in [blank.csv](blank.csv). Keep names, customer details and message bodies out of the sheet. Use local aliases for comment IDs.

* Enter the saved task counts for A and B and the number of new warning comments created over the entire run. Count the connector’s later edits separately. Exclude your own test edits.
* After each retry, record all visible warning IDs separated by `|`, or `-` for none. Record how many identify the correct task, both accounts and the action. Enter `yes` or `no` for whether the added note survived both reads in the annotated case and `-` for the other cases. Leave unobserved fields blank.
* Run the scorer locally with Python 3.10 or later. It checks the observations you supply. It cannot verify access rights, message meaning or permission to edit. Inspect the original records yourself. The example contains the last five lab tickets.

~~~sh
python3 -B score.py example.csv
python3 -B score.py example.csv --allow-restore
python3 -B score.py blank.csv
~~~

The example scores four passes and one review. The second command permits a single verified restoration on the shortened ticket and scores five. The empty sheet returns five unknowns.

## Which retry rule worked?

Each row used the same five cases. The first ran normally. The second worker stopped immediately before posting. In the remaining three cases it exited after Gitea returned success but before it could record that success. In one of those three, the author appended “Assigned to Sales.” In another the author left only the correction number.

| Rule | Normal | Stop before | Stop after | Note added | Text removed | Passed |
|---|---|---|---|---|---|---|
| Mark as handled before posting | Pass | Missing | Pass | Pass | Incomplete | 3/5 |
| Mark as handled after posting | Pass | Pass | Duplicate | Duplicate | Duplicate | 2/5 |
| Look for the full original text | Pass | Pass | Pass | Duplicate | Duplicate | 3/5 |
| Look for the correction number | Pass | Pass | Pass | Pass | Incomplete | 4/5 |
| Check the number and repair an authorized stub | Pass | Pass | Pass | Pass | Pass with edit | 5/5 |

A duplicate means there were two comment IDs. Three pairs contained two complete messages. Two contained a reference and a complete message. Across all tickets we counted **29 comment creations, 25 complete instructions and 25 saved tasks**. No further change appeared on the second retry.

## Reproduce the findings

From this folder, run the offline checks against the five exports. Python’s standard library is enough.

~~~sh
python3 -B verify.py
python3 -B -m unittest -v
~~~

[Tasks](tasks.csv) record the correction and approved activity. [SQL readback](../crm-handoff/readback.sql) exported [both accounts for every ticket](final.csv). [Worker exits](steps.csv) show which attempts stopped before posting (71), after acceptance (72) or finished (0). [Events](events.csv) record acknowledged creates and edits. [Views](views.csv) contain what a separate read-only Gitea account could retrieve after each restart. Empty comment fields record a successful read with no comments.

For a new lab run, clone the full repository. Follow the [Odoo 19, Gitea and PostgreSQL setup](../crm-handoff/README.md#verify-the-results) and set the three absolute paths there. Run `bash replay.sh` from this folder. It starts a new local database and a private tracker with outbound mail disabled. It prints the private output path, verifies the exports and stops the services. Keep the database and logs private.

The [driver](run.py) uses one open activity per ticket on B. A scripted correction changes the ticket to A. The [worker](dispatch.py) runs in a new process each time. The [reader](observer.py) checks the desk via the API after a server restart. Our two runs produced byte-identical exports. The experiment tests serial process exits with a persistent local checkpoint. It does not test concurrent writers, a power outage, notification delivery or staff response. No model chose the accounts. These are controlled failure cases, not customer outcomes or error rates for Gitea, Odoo or an AI provider.
