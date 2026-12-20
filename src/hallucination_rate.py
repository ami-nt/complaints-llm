import pandas as pd

out = pd.read_csv("results/hallucination_per_output.csv")
try:
    flags = pd.read_csv("results/h2_flags_to_check.csv")
    yes = flags[flags["confirmed"].astype(str).str.strip().str.lower() == "yes"][["setup", "seed", "id"]]
except pd.errors.EmptyDataError:                      # the script found no H2 flags at all
    yes = pd.DataFrame({"setup": [], "seed": [], "id": []})
out = out.merge(yes.assign(h2=1), on=["setup", "seed", "id"], how="left")
out["h2"] = out["h2"].fillna(0)
out["halluc"] = ((out["h1"] == 1) | (out["h2"] == 1)).astype(int)
rate = out.groupby(["setup", "seed"])["halluc"].mean().groupby("setup").agg(["mean", "std"]).round(3)
print("Hallucination rate (H1 or confirmed H2), mean and std over 3 seeds:\n", rate)
rate.to_csv("results/hallucination_confirmed.csv")

h3 = pd.read_csv("results/h3_check.csv")
for setup in ("few_shot", "lora", "qlora"):
    col = f"h3_{setup}"
    if col in h3:
        n_yes = (h3[col].astype(str).str.strip().str.lower() == "yes").sum()
        print(f"H3 {setup}: {n_yes} of {len(h3)} replies contradict the complaint")
