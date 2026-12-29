"""Mesin pencarian, mengikuti langkah di notebook ditambah reranking."""
import ast, re
from pathlib import Path
import numpy as np
import pandas as pd
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer

METODE = ["BM25", "Dense Retrieval", "Hybrid Search", "Hybrid + Reranking"]

def daftar(v):
    if pd.isna(v): return ""
    try:
        o = ast.literal_eval(str(v))
        return " ".join(map(str, o)) if isinstance(o, (list, tuple, set)) else str(o)
    except (ValueError, SyntaxError):
        return str(v)

def bersih(s):
    s = re.sub(r"[^a-z0-9\s]", " ", str(s).lower().replace("&", " and "))
    return re.sub(r"\s+", " ", s).strip()

class Mesin:
    def __init__(self, csv="product_info.csv", emb="dense_embeddings.npy"):
        df = pd.read_csv(csv).drop_duplicates("product_id").reset_index(drop=True)
        kol = ["product_name", "brand_name", "primary_category", "secondary_category", "tertiary_category", "highlights", "ingredients"]
        for c in ["highlights", "ingredients"]: df[c] = df[c].apply(daftar)
        df[kol] = df[kol].fillna("").astype(str)
        df["document"] = ("product " + df.product_name + " brand " + df.brand_name + " category " + df.primary_category + " " + df.secondary_category + " " + df.tertiary_category + " " + df.highlights + " " + df.ingredients).apply(bersih)
        self.df = df
        self.tfidf = TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, max_df=0.95, sublinear_tf=True, stop_words="english")
        self.matriks = self.tfidf.fit_transform(df.document)
        self.bm25 = BM25Okapi([d.split() for d in df.document])
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.emb = np.load(emb) if Path(emb).exists() else None
        if self.emb is None or len(self.emb) != len(df):
            self.emb = self.model.encode(df.document.tolist(), batch_size=64, normalize_embeddings=True)
            np.save(emb, self.emb)
        self.ce = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    def cari(self, q, metode, k=10, mask=None):
        mask = np.ones(len(self.df), bool) if mask is None else mask
        def urut(s, n):
            s = np.where(mask, s, -np.inf)
            i = np.argsort(s)[::-1][:min(n, int(mask.sum()))]
            return i, s[i]
        padat = lambda: self.emb @ self.model.encode([q], normalize_embeddings=True)[0]
        bm = lambda: np.asarray(self.bm25.get_scores(bersih(q).split()))
        if metode == "BM25": i, s = urut(bm(), k)
        elif metode == "Dense Retrieval": i, s = urut(padat(), k)
        else:
            tf = (self.matriks @ self.tfidf.transform([bersih(q)]).T).toarray().ravel()
            gabung = {}
            for skor in (tf, bm(), padat()):
                for r, x in enumerate(urut(skor, 100)[0], 1):
                    gabung[x] = gabung.get(x, 0) + 1 / (60 + r)
            kandidat = sorted(gabung, key=gabung.get, reverse=True)
            if metode == "Hybrid + Reranking" and kandidat:
                kandidat = kandidat[:30]
                r = self.df.iloc[kandidat]
                teks = r.product_name + ". " + r.secondary_category + " " + r.tertiary_category + ". " + r.highlights + ". " + r.ingredients.str[:600]
                nilai = self.ce.predict([(q, t) for t in teks])
                o = np.argsort(nilai)[::-1][:k]
                i, s = [kandidat[j] for j in o], nilai[o]
            else:
                i, s = kandidat[:k], [gabung[x] for x in kandidat[:k]]
        return self.df.iloc[list(i)].assign(skor=list(s))
