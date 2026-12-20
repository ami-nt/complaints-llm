# DSSC5113 Final Project (Option C): small LLM for Kazakh and Russian complaints

I wrote sections 1-9 on 16 Dec 2026, before collecting data or training and on 20 Dec I added rules 7–13 while labeling. Later I only fill in the TODO parts.

## 1. Research question

Which way of adapting Qwen2.5-0.5B-Instruct gives the best JSON field accuracy for its compute on Kazakh, Russian and mixed complaints: 4-shot prompting, LoRA, or QLoRA (LoRA with 4-bit quantization)?

## 2. Hypotheses

1. LoRA will beat 4-shot prompting, and the 95% CI of the difference will not include 0 (a 0.5B model follows long prompts badly).
2. QLoRA will be close to LoRA in accuracy, but it will save less memory than expected and will be slower (the embeddings stay in 16-bit, activations take most of the memory, and 4-bit weights must be dequantized).
3. All setups will do best on Russian and worst on mixed complaints (the Qwen2.5 model card lists Russian but not Kazakh).

## 3. Output format

Input: one complaint. Output: one line of JSON with four keys, then a short polite reply (1-3 sentences) in the complaint's language.

```text
{"product": "electronics", "problem_type": "damaged", "customer_request": "replacement", "language": "mixed"}
Кешіріңіз, тауар сынған күйде келгені үшін. Тапсырысыңызды тексеріп, ауыстыру бойынша хабарласамыз.
```

The JSON comes first, so it is complete even if the reply is cut off.

## 4. Labels

| Field | Allowed values |
|---|---|
| language | kz, ru, mixed |
| problem_type | damaged, wrong_item, late |
| product | food_grocery, clothing_shoes, kids_toys, electronics, beauty_health, home_kitchen, books_stationery, other, unknown |
| customer_request | refund, replacement, delivery, compensation, cancel, apology_explanation, unspecified |

What the values mean:

- **language:** kz = Kazakh grammar (single Russian words, missing Kazakh letters or Latin letters are still kz); ru = Russian grammar (single Kazakh words are still ru); mixed = at least one full clause in each language.
- **problem_type:** damaged = broken, torn, wet, dirty or stained, spoiled, expired, not working, or working incorrectly (freezes, lags, a function or sensor gives wrong results); wrong_item = a different product, size, colour, model or quantity, missing items, a fake, or an objective difference from the listing (its photo, video or a stated feature); late = came late, did not come, or was lost.
- **product:** I check the categories in the order above and take the first one that fits. electronics = anything with a plug or battery; other = a product is named but fits no category; unknown = no product is named.
- **customer_request:** refund = all money back; replacement = exchange, resend or repair; delivery = "where is my order?"; compensation = partial refund, discount or bonus; apology_explanation = an explanation, an apology or "sort it out"; unspecified = no request.

## 5. Scoring rules

- **Valid JSON:** the output starts with a JSON object with exactly these four keys (a code fence at the start is removed first). Invalid JSON gets 0 on all four fields.
- **Normalization** (the same for every setup and for my labels): lowercase, trim spaces, spaces and hyphens become "_", synonyms become codes with one fixed table (for example kazakh → kz, kk → kz, broken → damaged). A value still not in the list is wrong.
- **Main metric:** the mean of the four field exact matches for each complaint, averaged over the test set.

## 6. Rules for unclear cases

1. Several problems: I label the one the request is about; if that is unclear, the first one mentioned.
2. Only the box is damaged and the item is fine: damaged only if there is no other problem.
3. Several requests: I label the first one. A question ("when will it come?") is a request.
4. A part names the category ("экран" → electronics). A size, colour or brand alone → unknown.
5. Language is decided by grammar, not by the alphabet or single borrowed words.
6. Reply language for mixed complaints: the language with more words.
   
Rules 7-13 were added on 20 Dec 2026 while labeling, before the test set was frozen.

8. Quality alone is not a problem. I do not keep a complaint that only says the item is small, thin, cheap, weak, not worth the price or "not what I expected", or that only describes a personal effect (skin, smell, taste). "Works but weakly" (battery drains fast, charges slowly, quiet sound) is quality; "does not work at all" or "works incorrectly" is damaged. With rule 1, I skip the quality parts.
9. "Not as described" counts only when the customer compares the item with the listing (photo, video, description or a stated feature, e.g. "battery for 3 days"). A comparison with their own expectations or with another product they had does not count.
10. Electronics are damaged only if they never worked or failed within 7 days. A later failure is durability, and I do not keep it. If no time is given, I treat it as a defect from the start.
11. I label what the customer complains about, not whether the complaint is fair ("stopped working after I washed my hands" → damaged).
12. A packaging complaint where nothing was damaged ("packed badly, what if it broke?") is not kept.
13. A request the customer says they already made ("I asked for a refund") counts as their request. The shop cancelling an order is not the customer's cancel.
14. A normal watch is clothing_shoes (an accessory); a smartwatch is electronics.
    
Examples (written by me, not from the test set):

| Complaint | product | problem_type | customer_request | language |
|---|---|---|---|---|
| Тапсырысым екі апта кешікті, ақшамды қайтарыңыз. | unknown | late | refund | kz |
| Заказ пришёл, бірақ экраны сынған. Ауыстырып беріңіздерші. | electronics | damaged | replacement | mixed |
| Қорап мыжылған, бірақ ішіндегі тауар бүтін. Жеткізу де 3 күнге кешікті. | unknown | late | unspecified | kz |
| Посылка третью неделю стоит на складе. Отмените заказ и верните деньги! | unknown | late | cancel | ru |
| Где мой заказ?? Обещали доставить в пятницу, сегодня уже среда. | unknown | late | delivery | ru |
| Нан мен сүт әкелді, сүттің мерзімі өтіп кеткен. Енді осы дүкеннен алмаймын. | food_grocery | damaged | unspecified | kz |
| Тапсырыс келмеди, кашан жеткизесиздер? | unknown | late | delivery | kz |
| Размер не тот, и ещё на неделю опоздали. Хочу вернуть деньги. | unknown | wrong_item | refund | ru |


## 7. Hallucination rubric

An output is hallucinated if:

- **H1:** the JSON gives a product or a request that the complaint does not mention (my label is unknown or unspecified). Checked automatically.
- **H2:** the reply makes up details: order numbers, dates, amounts, names or exact promises. A script flags digits, money and date words, and I confirm each flag by hand.
- **H3:** the reply contradicts the complaint or talks about another problem. Checked by hand on the same 20 random complaints for every setup.

Not hallucinations: a general apology, "we will check and contact you", asking for the order number, or a wrong label for something the complaint does say (that is an accuracy error).

Hallucination rate = the share of test complaints with H1 or H2. H3 is reported separately (n = 20).

## 8. Data

**Test set:** at least 150 real customer complaints, collected and labeled by me. Source: public customer reviews on Kaspi.kz product pages (the page and date of each complaint are in the file).

I keep a complaint if it:

1. was written by a real customer (not by me, not by AI, not from a dataset);
2. was posted after 30 Sep 2023 (after the KazSAnDRA period);
3. is about damaged, wrong or late goods;
4. is in Kazakh, Russian or both and has at least 4 words;
5. is not a duplicate.

**Privacy:** before committing, I replace names, phones, addresses, order numbers, emails, usernames and links with `<NAME>`, `<PHONE>`, `<ADDRESS>`, `<ORDER_ID>`, `<EMAIL>`, `<USER>`, `<URL>`.

**Files:** `data/raw/test_raw.csv` (complaints before labeling) and `data/test/test.csv` (with my labels). Both are committed before any training. SHA-256 of test.csv: 7a9ba31594e4aeb68857e0d5947be6f2dc267ca1d7b232acbaa3c114c35ef8ab. Release tag: `test-set-frozen`. I never edit the test set after this.

**Training and validation data:** 1,000 / 200 LLM-generated complaints, marked is_synthetic=1 (see data/synthetic/README.md; rebuild with python src/generate_synthetic.py, seed 13).

**Leakage check:** he highest similarity between a test complaint and any training or validation text is 0.286 (character 5-gram Jaccard, results/leakage_check.csv); no test complaint is above 0.8.

## 9. Experiments (plan)

- Model: Qwen/Qwen2.5-0.5B-Instruct.
- Setups: 4-shot prompting; LoRA on all 7 projection matrices (r = 8 or 32, alpha = 2r, chosen on validation); QLoRA (the same, with the base model in 4-bit NF4).
- Training: lr 2e-4, 2 epochs, loss on the answer tokens only, the same number of steps in every run.
- Decoding: greedy, the same max_new_tokens for all setups.
- Seeds: 3 per setup (for few-shot, the seed picks the examples).
- Metrics: field exact match (main), valid JSON rate, hallucination rate, peak GPU memory, latency, training time.
- CI: paired bootstrap (10,000 resamples) over the test complaints, LoRA minus few-shot.
- Hardware: Kaggle, one T4 GPU.
- All choices are made on validation; the test set is run once at the end.

## 10. Results
Test set, 164 complaints, mean ± std over 3 seeds (`results/test_results.csv`):

| Setup | Mean EM | Valid JSON | Hallucination (auto) | Train GPU | Answer GPU | s/answer | Train min |
|---|---|---|---|---|---|---|---|
| 4-shot | 0.477 ± 0.030 | 1.00 | 0.70 | – | 1.57 GB | 2.45 | – |
| LoRA r=32 | 0.741 ± 0.002 | 1.00 | 0.17 | 10.64 GB | 1.55 GB | 4.51 | 2.6 |
| QLoRA r=32 | 0.749 ± 0.019 | 1.00 | 0.13 | 12.90 GB | 0.53 GB | 6.40 | 3.3 |

- LoRA − 4-shot = +0.264, 95% CI [0.234, 0.294] (paired bootstrap over the 164 complaints).
- QLoRA − LoRA = +0.008, 95% CI [−0.009, 0.025] (`results/main_comparison.json`).
- Results by language: `results/results_by_language.csv`.

## 11. How to reproduce

- **Environment:** Kaggle, one T4 GPU. Versions are in `requirements.txt` (torch 2.11.0+cu130, transformers 5.27.1, peft 0.22.0, accelerate 1.16.0, bitsandbytes 0.51.0).
- **Synthetic data:** `python src/generate_synthetic.py` (seed 13).
- **Test files:** `python src/make_test_files.py labeling_filled.xlsx` (my labeling sheet, not in the repo because it holds unmasked text).
- **Part A** (validation and the rank choice): `notebooks/part_a_validation_run.ipynb`.
- **Final run** (re-training r = 32 with seeds 0–2, then the test set once): the final-run notebook in `notebooks/`, run on Kaggle (GPU T4 x2, Internet on, Save & Run All). Settings: `configs/final_config.json`.
- **Recompute any reported number:**
  - `python src/score_predictions.py "results/predictions/test_lora_s*.jsonl"`
  - `python src/score_predictions.py --compare lora few_shot`
  - `python src/score_predictions.py results/predictions/test_lora_s0.jsonl --id t005` (traces one complaint)
- **All runs:** `results/experiment_log.csv` (final run) and `results/experiment_log_part_a.csv` (Part A).

## 12. Weights and demo

- **Weights:** `adapters.zip` in the release `weights-v1`: https://github.com/ami-nt/complaints-llm/releases/tag/weights-v1
- **Demo** (CPU, Python 3.10 or newer):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-demo.txt
# unzip adapters.zip in the repository root
python demo.py "Тапсырысым екі апта кешікті, ақшамды қайтарыңыз"
```

## 13. AI use

I used Claude (claude.ai chat) to explain concepts; to suggest the label schema,
labeling rules and rubric, which I reviewed; to draft parts of the README; and to suggest code that I ran
and checked: the labeling sheet, test-set checker, page-splitting script, synthetic-data generator, Kaggle
notebooks, scoring script and demo. I collected and labeled the test set myself. I ran all experiments
myself. No coding agents or tools that edit my repository were used.
