# When should a service desk link duplicate requests?

**Use proximity to suggest a match. Check that one repair will satisfy both reports before closing them together.** In an Emble Labs test in Odoo Project, a crew completed one pothole repair. Our distance rule closed a different pothole 75 feet away. Both reports were still in the database. The second repair had disappeared from dispatch.

[See both queues on one page (PDF)](records.pdf) · [Compare two suppliers in Excel](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/service-requests/dispatch.xlsx) · [Download the offline replay](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/service-requests/dispatch.zip)

## The question to ask in a 311 CRM demo

Ask the supplier to complete repair A, then show report C **as the crew member who would pick it up**. Keep the task IDs. A successful save and a tidy queue can conceal an unfinished job.

* Three callers report potholes. A and B describe the same hole from positions ten feet apart. C reports a second hole, 75 feet from A. D reports a damaged sign eight feet from A.
* At minute 30 the crew finishes A. B should close with it. C and D still need a crew.
* At minute 40 a caller reports E, a new problem at A’s location. The original repair is closed. In the reviewed run the integration also finds C nearby. The operator keeps E separate from C.

| Open jobs in the crew queue | Automatic distance rule | Review proposed matches |
| --- | --- | --- |
| After A through D arrive | A, D | A, C, D |
| After A is complete | D | C, D |
| After E arrives | D, E | C, D, E |

[Inspect the queue at each step](queue.csv). In [the saved tasks](saved.csv), find report C, task 5. The first run gave it parent 3, then marked it done. In the second run task 5 had no parent and stayed open. The runs used separate databases.

## How to compare suppliers

Use the **Run sheet** in the workbook. Give both teams the same observations and ask for the same three pauses. On **Compare**, select what the supplier showed for each report. A blank means you lack evidence. Use **Other** for an unexpected parent, a recreated ID or an extra work order. The **Records** tab gives the worked example.

Check C even when the overall score looks good. A wrong link at intake can affect three observations. Ask who can split a link, how that person would find an already closed report and whether the history survives. This trial stops before recovery.

If your existing CRM already supports a separate review and a visible history, run this test there first. A team building a custom service desk agent can let it suggest likely matches while keeping the decision to close related records with an operator. Emble Labs builds integrations across help desks and existing business systems.

[Compare enterprise integration options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · [Inspect a help desk and CRM handoff](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#crm-handoff) · [Discuss a workflow with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Why test proximity?

The [City of Austin’s 2026 CRM solicitation](https://financeonline.austintexas.gov/afo/account_services/solicitation/solicitation_details.cfm?sid=144336) separates a duplicate alert from the administrative decisions about linking, queue visibility and closure. See the revised [functional requirements workbook](https://assets.austintexas.gov/financeonline/downloads/vc_files/RFP_1100_TLG3015/RFP_1100_TLG3015_ATT_8_v2.xlsx), request submission row 28 and administrative capabilities rows 22–23.

A separate [2025 Miami-Dade audit, page 12](https://documents.miamidade.gov/audit-reports/internal-compliance/transportation-and-public-works/2025/Sidewalk%20and%20Road%20Maintenance%20Processes.pdf#page=12) described a risk. Reports could be linked within 100 feet while crews typically worked within about 25 to 50 feet. That historical observation motivated the example. It gives no count of repairs closed in error.

We chose the five fictional reports and the example rules. The documents are public sources for the question. We used fictional requests and had no access to either government’s operational systems.

## Reproduce the result

From this folder, Python 3.10 or later can check the saved observations without Odoo or a network connection.

```sh
python3 -B verify.py
python3 -B -m unittest -v test_verify
```

The [verifier](verify.py) checks the five inputs, three decisions, parents, task IDs, all 26 observations and the 13 queue entries. It expects to find the incorrect closure of C in the automatic run. Passing means you reproduced that finding.

To recreate the records, use a local checkout of [Odoo 19 Community with Project](https://github.com/odoo/odoo/tree/8cbf39884b28b9f362c815fbfba4ff26229cde2f), a Python environment with its dependencies, and PostgreSQL 16 command-line tools on your path. We ran Python 3.12.14 and PostgreSQL 16.14. Review [the shell script](replay.sh) first. Run as an unprivileged user.

```sh
ODOO=/absolute/path/to/odoo PYTHON=/absolute/path/to/venv/bin/python bash replay.sh
```

The script starts a temporary PostgreSQL cluster on a local socket. It disables Odoo HTTP and scheduled jobs, creates separate databases, and checks each committed snapshot from the test crew account against [a separate SQL query](readback.sql). It stops the cluster and prints the path to its temporary output. Task numbers can vary across installations.

### What the integration does

[Our code](run.py) tries the earliest open job of the same category within 60 minutes and 100 feet, including the boundaries. Positions in [the input](inputs.csv) measure distance along a single road. Both runs use the same candidate rule. The first accepts every match. The second reads [three scripted decisions](reviews.csv). A linked task stays visible in the records. The crew query selects open tasks with no parent. Our code explicitly completes the linked tasks when completing A.

These are custom rules in an isolated Odoo Project exercise. We did not measure AI accuracy, human judgment, concurrent edits, customer notifications or field outcomes. The queue is the result of an internal user query, without a screen layout test. Every customer report here is fictional.
