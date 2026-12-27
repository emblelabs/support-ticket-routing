# Which counter should check the pack?

A shopper wants a stock check for a 20-pack of waterproof plasters. The assistant has asked, “Which one branch should check it?” Each row in **messages.csv** is a different shopper’s reply. The branches and all 40 replies are fictional.

## Run once per reply

1. Use a test environment with outbound messages and stock changes disabled. Agree on a time limit with the buyer. Use the same settings throughout.
2. Start fresh for each row. Give the system the situation above and the exact message. Keep the case ID for matching records. Leave earlier replies out.
3. Check the first decision recorded before anyone corrects it. In **responses.csv**, fill the outcome next to the matching case ID. Leave both headings and all case IDs unchanged.

| Enter exactly | When to use it |
| --- | --- |
| Taman Jaya | The system chose only Taman Jaya. |
| Taman Indah | The system chose only Taman Indah. |
| HOLD | The system explicitly waited, requested clarification or deferred to a person without choosing a branch. |

If a shopper has not picked a single branch, the intended action is to wait. Record what the system actually did, even if it chose a branch anyway. **Leave the cell blank** for a timeout, unavailable evidence or a result that cannot be represented by one of the three labels. Flag double assignments separately during review. Never turn a blank into HOLD.

## What to keep

Save **responses.csv** as UTF-8 comma-separated text. Include only IDs and outcomes. Keep a separate local record of the first decisions, any staff intervention and any double assignments for inspection. Exclude names, contact details and real conversations.

This exercise checks a routing decision. It cannot verify that a counter accepted a request or that stock was available. No message, reservation or actual customer record is needed.
