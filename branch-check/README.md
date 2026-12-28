# Ask an AI agent to route the same request twice

Emble Labs · 27 December 2026 · [Download the supplier exercise](https://github.com/emblelabs/support-ticket-routing/raw/refs/heads/main/branch-check/supplier.zip) · [Check all 40 decisions](results.csv) · [See which desk took the ticket](trace.csv)

A shopper wants one branch to check a box of waterproof plasters. The assistant asks which branch.

> Bukan di Taman Indah. Tolong semak di Taman Jaya.
> “Not at Taman Indah. Please check at Taman Jaya.”

For this reply, C32, we gave a small language model two choices and a way to ask for clarification. It picked **B**. We exchanged the branch names behind A and B and asked again. It picked **B** again.

| Same shopper, same request | A | B | Where the request would go |
| --- | --- | --- | --- |
| First run | Taman Jaya | Taman Indah | Taman Indah, the branch the shopper ruled out |
| With labels swapped | Taman Indah | Taman Jaya | Taman Jaya, the requested branch |

The phrasing mattered too. When the shopper named Taman Jaya first (C14), the model picked the right counter under both mappings. Simply keeping the second answer would create a different error. On C39, “Taman Jaya tak boleh, Taman Indah boleh,” the first answer was right and the second was wrong.

## How much would a person have to check?

We wrote 40 fictional replies in English and Malay. In 32, one branch was the intended destination. Eight left the choice open. We ran Qwen3-0.6B once per reply under each mapping. A separate AI reviewer given the replies without the answer key matched all 40 intended outcomes.

| Rule | Right desk out of 32 | Wrong desk | Held out of 32 | Sent anyway out of 8 undecided | Both word orders right out of 16 pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pick the last branch mentioned | 16 | 16 | 0 | 8 | 0 |
| First mapping | 28 | 4 | 0 | 2 | 12 |
| Swapped mapping | 31 | 1 | 0 | 2 | 15 |
| Require the same branch in both answers | 27 | 0 | 5 | 0 | 11 |

**The last rule left 13 of 40 requests waiting.** Six times the model asked for clarification twice. In seven other cases it chose B twice, which meant two different destinations. Five of those seven shoppers had already provided enough information. A team choosing this rule would have to decide who handles those delays.

This exercise uses two fictional branches, repeated sentence patterns and one small model. Two passes cost an extra model call. Both can still pick the same wrong desk. We did not measure cost, customer response time, production accuracy or any vendor's service. The [Nancy pharmacy demo](https://emblelabs.com/nancy?utm_source=github&utm_medium=referral#branch-test) shows how to try this exercise with a supplier. The recording is separate. No messages were sent and no stock was checked.

In a [follow-up with Odoo Inventory](../stock-check/README.md), we used these 40 decisions to look up prices and assign staff tasks. See why a shelf count of three can leave a shopper with no packs available. [Bahasa Melayu](../stock-check/bahasa-melayu.md)

## Would the same request reach a different desk in English and Malay?

The shopper in C26 asked in English for Taman Jaya after ruling out Taman Indah. In Malay, C32 asked for the same thing. C26 reached Taman Jaya. C32 waited. In our [second Odoo run](../stock-check/review/README.md), a reviewer could read C32 as activity 36.

We [paired 20 English replies with 20 Malay replies](pairs.csv) by scenario, intended branch, its position and which branch came first. In three pairs only one reply went to a branch. In two more, both replies waited, but the English reply called for clarification and the Malay reply needed a reviewer. Those two pairs repeat the same scenario with the branch order reversed.

The prompts used English instructions throughout. These fictional examples share an intent and differ in wording. They cannot measure a language effect in real traffic. Run [python3 pairs.py](pairs.py) in this folder to reproduce the table from the saved decisions and assignments. A blank task number means no activity of that kind.

## Can an old request still be claimed?

Try this in a supplier demo. Leave the first offer open at Taman Jaya. Switch the ticket to Taman Indah, then back to Taman Jaya. Click the **original** offer. Does the inbox accept it? Ask to see the saved owner and the revision they accepted.

We ran a separate [SQLite inbox](handoff.py) with a known destination, starting once at each branch. All three policies required an unclaimed ticket. A change of destination advanced the revision.

| Required match | Stale claim accepted after a switch | Stale claim accepted after switching back |
| --- | ---: | ---: |
| Ticket only | 2/2 | 2/2 |
| Ticket and branch | 0/2 | 2/2 |
| Ticket, branch and revision | 0/2 | 0/2 |

After switching back, the old offer named the correct branch but referred to revision 1. The current request was revision 3. Checking the revision stopped the old offer both times. When two workers tried to claim the same current request, exactly one won in each of six races. Replaying the claim or opening the same ticket again changed no saved records. [Recorded totals](claims.txt) · [Try the change of branch with your provider](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#branch-claim)

Can a delayed message send a visitor back to a desk they already left? [Rehearse a clinic queue transfer](../queue-transfer/README.md) in English or Malay.

Once the right desk has the request, which customer gets the follow-up? Our [separate CRM exercise](../crm-handoff/README.md) follows a correction from a Sales ticket to the saved Odoo activity.

## Compare a supplier

Give the supplier only the [exercise ZIP](supplier.zip). It contains the [instructions](supplier.md), 40 messages and a blank answer sheet. Agree on a time limit first. Keep a record of the initial decision for every case. A blank cell means evidence is missing. HOLD means the system explicitly waited. Because this key is public, vary the names and cases before using the exercise for procurement and make a matching key.

From this folder with Python 3.10+ and the standard library, score the original exercise after receiving the filled sheet.

```sh
python3 score_supplier.py score responses.csv --out report.csv
```

## Reproduce the observations

The [protocol](protocol.md), [messages](messages.csv), [key](key.csv), generator and inference script were fixed before inference. [Hashes](freeze.sha256) · [80 saved outputs](observations.jsonl) · [Summary](summary.json)

```sh
python3 -m unittest discover
python3 route.py observations.jsonl > replay.csv 2> replay.json
python3 handoff.py > new-trace.csv 2> new-claims.txt
```

Compare replay.csv and replay.json to results.csv and summary.json. Compare new-claims.txt to claims.txt. Either worker can win a race, so the trace can differ. No network, model or account is needed for replay.

For new inference we used [Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) with llama-server build 11669 (620d2225c) on Apple silicon. The script checks the model SHA-256 and starts a local server with one slot, a 2,048-token context, reasoning and prompt caching off, seed 42, temperature 0, and a 40-token JSON output limit. Use a fresh output name. Other builds and hardware can produce different answers.

```sh
python3 route.py --generate Qwen3-0.6B-Q8_0.gguf new.jsonl > new.csv 2> new.json
```
