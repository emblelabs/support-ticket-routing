# A · Can Sales recover a correction after the connector is off?

Ticket 9 needs a price review. [Comment 7](../../warning-recovery/views.csv#L124-L128) includes “Assigned to Sales.” Comment 23 repeats the warning without that note. If the departing supplier leaves just the higher comment ID, the incoming team loses the only trace of that instruction on this ticket.

**Keep the call on hold.** [Activity 9 belongs to opportunity 18](../../warning-recovery/final.csv#L18-L19) on 09-C071. The ticket now says 09-C017. Neither comment names a rep or approves the change. Ask Sales to confirm the account and name the person responsible before anyone calls.

## Try the handover

1. Find [ticket 9 in the hold queue](hold-queue.csv#L10). Check the activity and both opportunities against the CRM. A vertical bar separates comment IDs.
2. Read [both comments in the final view](final-view.csv#L19-L23). Check the [annotation](../../warning-recovery/events.csv#L10-L11) and [second post](../../warning-recovery/events.csv#L34). This file preserves all 30 rows of the final read, including multiline text and [the blank observation for ticket 2](../../warning-recovery/views.csv#L109).
3. Ask a supplier to repeat this with fictional records and your own exports. Have a colleague recover the queue using their own access. Check who can approve a correction before restoring automation.

## What disappeared in the smaller export?

Emble Labs tried keeping only the largest nonempty numeric comment ID per ticket. That left 24 of 25 tickets. Ticket 2 had a [saved activity](../../warning-recovery/final.csv#L4-L5) and no comment. The shortcut hid five pairs of comments and dropped two of five Sales notes, on 9 and [14](../../warning-recovery/views.csv#L138-L142). The rule uses ID size alone. It makes no assumption about edit time.

Starting from [all 25 corrections](../../warning-recovery/tasks.csv) kept every ticket and all 29 visible comments. The queue flags the five annotated comments and the [one restored instruction](../../warning-recovery/events.csv#L41). A blank comment field means no comment was visible in that read.

This is a proposed review queue from a [local Gitea and Odoo trial](../../warning-recovery/README.md). The notes and corrections were scripted. All 25 account pairs disagree. The holds are our proposed action. None of the four files establishes a named owner. No access was revoked and no customer was contacted. The separate Odoo ownership trial uses different records.

## Rebuild offline

From this folder in the repository, run the following with Python 3.10 or later. No packages or credentials are needed.

~~~sh
python3 -I -B handover.py
python3 -B -m unittest test_handover
python3 -I -B handover.py --out recovered
~~~

The first command checks both CSVs against the four original exports. The last creates a new folder and refuses to overwrite an existing one. The script accepts only these fictional inputs. Use the original [reader snapshots](../../warning-recovery/views.csv) for earlier states and [events](../../warning-recovery/events.csv) for changes.

[Compare integration options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) · [Discuss a handover with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
