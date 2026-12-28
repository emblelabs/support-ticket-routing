# What happens to open activities when you archive an Odoo user?

**Move the open task as well as the opportunity before archiving the user.** In our Odoo 19 Community test, moving the renewal alone left the next sales rep with an empty queue. Restoring the previous user did not bring the task back. Transferring both first preserved the original activity ID.

[Download the CRM handover check (ZIP)](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/exit-review/crm-handover.zip) · [See both accounts](accounts.csv) · [Read the incoming rep’s results](incoming.csv)

Extract the ZIP and open `handover.html` in a browser. Compare the saved outcomes, run six checks with a supplier and export your own answers. It works offline. The tool cannot access your CRM.

Emble Labs builds custom AI agents and integrations across help desks and business systems. We ran two separate exercises with fictional records. A sales rep changed the account on a ticket after the CRM had saved a price review. Before a call, Sales needs to know both **which account was approved** and **who has the next task**.

## A. Could a new team take over the queue?

Try [ticket 9](desk/README.md) without access to the connector. Keeping only the highest numbered comment per ticket would lose the staff note on two tickets. Filtering out empty comments would drop ticket 2 entirely, even though Odoo still had a task for it.

Our [manual review queue](desk/hold-queue.csv) starts with all 25 corrections. It links both opportunities to the activity and [all 29 visible comments](desk/final-view.csv). The source export gives no named assignee. “Assigned to Sales” leaves that question open. Hold the call until a person confirms the account and owner.

## B. Can the next rep find the task?

We used [ticket 24](../warning-recovery/views.csv#L162-L164) to seed a separate Odoo lab. In each fresh copy, activity 1 was a renewal price review on 24-C071. The ticket said 24-C017. We kept the review on the approved account, moved the opportunity to the incoming rep and archived the previous user. We changed what happened to the task.

| Trial | What changed | What the incoming rep could find at the end |
| --- | --- | --- |
| [restore](accounts.csv#L2-L3) | Reactivated the previous user after archiving | No task. The original ID was absent from the database. |
| [replace](accounts.csv#L4-L5) | Created a manual review after the loss | One open task with a **new** ID, 2. The script simulated a manager approving the replacement. |
| [transfer](accounts.csv#L6-L7) | Transferred the open activity before archiving | The original task, ID 1, open in the incoming rep’s queue. |
| [done](accounts.csv#L8-L9) | Marked the review done with feedback | No open task. The inactive original and completion note were both present. |
| [prompt](accounts.csv#L10-L11) | Marked done and requested a follow-up form | The same history as done. No one had a new task. |
| [next](accounts.csv#L12-L14) | Also saved a follow-up for the new rep | Inactive ID 1 and open ID 2, with one completion note on the opportunity. |

**An empty queue can mean a completed review or a lost one.** Compare [the two form responses](forms.csv). Both calls returned a scheduling form for the same lead. Only one trial saved the new activity. The two [final rows for that opportunity](accounts.csv#L13-L14) repeat its note count. There was one note in total.

## A test for an integration partner

Ask a second rep to find the saved task under their own login after the handover. Check the original ID, both accounts, the owner, the note and the approved next step. If the task is missing, look for the recorded outcome before creating anything new. Repeating a completed price review can create a second call.

If your CRM already handles the entire handover, use its assignment tools. When approval lives in the help desk and the action lives in Odoo, [see how Emble Labs would scope a pilot](https://github.com/emblelabs/.github/blob/main/buyer-review/rfp/crm-pilot.md). The checks above use fixed rules. No AI model made the assignments.

[Compare the help desk and CRM records](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) · [Book a 10-minute walkthrough with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the evidence

From this folder in a full repository checkout, these checks use only Python’s standard library.

~~~sh
python3 -I -B verify.py
python3 -B -m unittest test_verify
(cd desk && python3 -I -B handover.py && python3 -B -m unittest test_handover)
~~~

For a fresh database trial use [this Odoo Community revision](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f) and its dependencies, PostgreSQL 16 command-line tools on PATH and a non-root account. We used Python 3.12. Run only in a disposable local environment.

~~~sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
~~~

The [launcher](replay.sh) uses a private PostgreSQL socket, disables Odoo HTTP and cron, and [seeds fresh records](../shift-review/seed.py). The local IDs are specific to this fixture. No real accounts or live integrations are needed. The launcher stops PostgreSQL and leaves the printed temporary directory for inspection. Under `run`, compare the 30 observations from the incoming salesperson with the 13 rows from a [separate SQL query](final.sql). Each user could read all opportunities. The query checks the original ID across the database, including inactive records. The second account remains a control for a misdirected task. We did not migrate that account’s salesperson.

[The trial](leave.py) uses Odoo’s [user archive action](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/mail/models/res_users.py#L259-L262) with the usual active-record filter. That detail matters. In a separate control with the filter disabled during archive, the inactive activity disappeared too. The six cases above use the ordinary filter. We called [the scheduling method](https://github.com/odoo/odoo/blob/8cbf39884b28b9f362c815fbfba4ff26229cde2f/addons/mail/models/mail_activity.py#L494-L511) directly and simulated saving in a second transaction. We did not operate the form in a browser. Other versions, modules and configurations can behave differently.

Emble Labs · 28 December 2026. These are controlled lab observations. No customer deployment, staff response, real sales call or production access change was measured.
