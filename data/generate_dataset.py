"""Generate a synthetic retail/customer dataset used for testing and benchmarking.

Usage: python data/generate_dataset.py --rows 1000000 --out data/customers.csv

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import argparse
import numpy as np
import pandas as pd

ITEMS = ["bread", "milk", "eggs", "cheese", "coffee", "tea", "sugar", "rice",
         "chicken", "apples", "bananas", "tomatoes", "oil", "pasta", "juice"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=1_000_000)
    ap.add_argument("--out", default="data/customers.csv")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    n = a.rows
    age = rng.integers(18, 75, n)
    income = np.round(rng.normal(1500, 600, n).clip(200, 6000), 2)
    visits = rng.poisson(6, n)
    tenure = rng.integers(1, 120, n)
    city = rng.choice(["Gaza", "Khan Younis", "Rafah", "Deir al-Balah", "Jabalia"], n)
    spend = np.round(20 + 0.08 * income + 9.5 * visits + 0.4 * tenure
                     + rng.normal(0, 25, n), 2)
    churn = ((visits < 4) & (tenure < 30) | (rng.random(n) < 0.05)).astype(int)
    # market basket: correlated items so FP-Growth finds rules
    base = rng.integers(0, len(ITEMS), (n, 3))
    baskets = []
    for i in range(n):
        s = {ITEMS[j] for j in base[i]}
        if "bread" in s and rng.random() < 0.7:
            s.add("milk")
        if "coffee" in s and rng.random() < 0.6:
            s.add("sugar")
        baskets.append(" ".join(sorted(s)))
    df = pd.DataFrame({"customer_id": np.arange(1, n + 1), "age": age, "income": income,
                       "visits": visits, "tenure_months": tenure, "city": city,
                       "monthly_spend": spend, "churn": churn, "basket": baskets})
    # inject ~1% missing values to exercise cleaning
    for c in ["income", "visits"]:
        df.loc[rng.random(n) < 0.01, c] = np.nan
    # inject ~0.5% exact duplicate records to exercise duplicate removal
    dups = df.sample(frac=0.005, random_state=a.seed)
    df = pd.concat([df, dups]).sample(frac=1, random_state=a.seed).reset_index(drop=True)
    df.to_csv(a.out, index=False)
    print(f"wrote {len(df)} rows ({len(dups)} duplicates) -> {a.out}")


if __name__ == "__main__":
    main()
