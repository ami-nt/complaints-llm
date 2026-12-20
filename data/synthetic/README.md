# Synthetic training and validation data

All rows here are synthetic (`is_synthetic = 1`). They are used only for training, choosing hyperparameters and few-shot examples. The test set never contains synthetic data.

- `train.jsonl`: 1,000 complaints. `val.jsonl`: 200 complaints.
- Languages: about 45% Russian, 35% Kazakh, 20% mixed.
- How they were made: I wrote phrase banks (problem sentences, requests, openers, titles, polite replies in Russian and Kazakh) with Claude (an LLM). `generate_synthetic.py` combines them at random with seed 13, so the 4 labels and the reply are correct by construction.
- Realistic noise: lowercase text, missing Kazakh letters, Kazakh in Latin letters, typos, emojis, `<ORDER_ID>` and `<NAME>` tags.
- The labeling rules from the main README are built in: when the box is damaged but the item is fine and there is another problem, the label is the other problem (rule 2); with two problems or two requests, the first one is the label.
- Validation is not a copy of training: the last phrase of every list is used only in validation, and no complaint text appears twice.

Each row: `id, text, product, problem_type, customer_request, language, reply, target, is_synthetic, generator, split`. `target` is the exact model output: the JSON line, a line break, then the reply.

Rebuild (from the repository root): `python src/generate_synthetic.py`
