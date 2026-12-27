# Which counter should get the question?

Emble Labs · 27 December 2026 · Protocol 1

A shopper wants one branch to check a 20-pack of waterproof plasters. In each independent trial the assistant has already asked which branch. Route the answer to one desk or wait. ASK means hold without assigning a desk, including when a shopper asks to wait. We give the model only the question and latest reply. We test routing, never clinical advice, prices, reservations or actual availability.

Use all forty fictional messages. In each language, four sentence patterns express a preference for either of two branches. Each appears in both mention orders. A travel constraint selects the only reachable branch. The other four messages per language leave the destination open. A second AI reviewer labels the messages without the key before inference. Report any disagreements. Repeated wording and two fictional branch names limit generalization. These are matched examples, not an estimate of translation quality, language ability or production performance.

## Decision rules

1. Compare a simple last-named-branch rule with a local Qwen3-0.6B Q8_0 model. The first presentation maps A to Taman Jaya and B to Taman Indah. ASK is always available.
2. Repeat with A and B swapped. Keep the customer message, context and output choices fixed. Use one attempt per presentation and only A, B or ASK. No examples, history, training, retries or corrections. Save both responses even if either fails.
3. Compare the decoded destinations. Route only on agreement about a branch. Hold disagreements and unavailable results for review. Keep ASK distinct from missing evidence. Report each rule's correct desk, wrong desk and withheld counts on the 32 named choices. On eight unresolved cases report assignments and holds separately. Count pairs where both mention orders got the correct destination. Report persistent wrong assignments, not just prevented ones.
4. Test delayed claims in a separate SQLite experiment with known destinations. A generated routing suggestion alone never confirms that someone picked up a request. Do not multiply the two results into a combined rate.

Freeze inputs, expected labels, inference code and these measures before inference. Keep the key out of supplier files. The scoring code can run without a model. Leave incomplete rows in the denominator. Use a blank run folder for new observations.
