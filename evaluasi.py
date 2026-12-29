"""Jalankan sekali: python evaluasi.py (protokol sama dengan notebook)."""
import numpy as np, pandas as pd
from mesin import Mesin, METODE

m = Mesin(); df = m.df
kat = ["primary_category", "secondary_category"]
valid = df[df[kat].ne("").all(axis=1)]
valid = valid[valid.groupby(kat).product_id.transform("count") >= 2]
hasil = []
for metode in METODE:
    baris = []
    for i, r in valid.sample(100, random_state=42).iterrows():
        mask = np.ones(len(df), bool); mask[i] = False
        top = m.cari(f"{r.product_name} {r[kat[0]]} {r[kat[1]]}", metode, 10, mask)
        sama = (df[kat[0]] == r[kat[0]]) & (df[kat[1]] == r[kat[1]])
        total = int(sama.sum()) - 1
        rel = ((top[kat[0]] == r[kat[0]]) & (top[kat[1]] == r[kat[1]])).to_numpy(float)
        disk = 1 / np.log2(np.arange(2, len(rel) + 2))
        ideal = np.sort(rel)[::-1] @ disk
        baris.append([rel.sum() / 10, rel.sum() / total, (rel * rel.cumsum() / np.arange(1, len(rel) + 1)).sum() / min(total, 10),
                      1 / (rel.argmax() + 1) if rel.any() else 0, rel @ disk / ideal if ideal else 0])
    hasil.append([metode, *np.mean(baris, axis=0)])
out = pd.DataFrame(hasil, columns=["Metode", "Precision@10", "Recall@10", "MAP@10", "MRR@10", "NDCG@10"])
out.to_csv("hasil_evaluasi.csv", index=False); print(out)
