import base64, html, re, time
from pathlib import Path
import pandas as pd
import streamlit as st
from mesin import Mesin, METODE

st.set_page_config("GlowMatch: Curhat Kulitmu", layout="wide")

KELUHAN = {
 "Jerawat": ("jerawat|beruntus", "acne blemishes"), "Komedo dan pori": ("komedo|pori", "pores blackheads"),
 "Kulit kering": ("kering|mengelupas", "dryness hydrating"), "Kulit berminyak": ("minyak", "oily skin oil control"),
 "Kusam": ("kusam|cerah", "dullness brightening"), "Flek dan bekas jerawat": ("flek|noda|bekas", "dark spots uneven tone"),
 "Kerutan": ("kerut|garis halus|penuaan|kendur", "fine lines wrinkles anti aging"), "Kemerahan dan sensitif": ("merah|sensitif|iritasi|perih", "redness sensitive soothing")}
BAHAN = {"Niacinamide": "niacinamide", "Salicylic acid (BHA)": "salicylic acid", "Glycolic acid (AHA)": "glycolic acid",
 "Hyaluronic acid": "hyaluron", "Ceramide": "ceramide", "Retinol": "retinol", "Vitamin C": "ascorb", "Peptide": "peptide", "Centella asiatica": "centella"}

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;800&family=Libre+Caslon+Text:wght@700&family=Playfair+Display:ital,wght@0,800;1,600&display=swap');
.stApp{background:radial-gradient(ellipse 45% 30% at 0 0,#FBE3C2 98%,#0000),radial-gradient(ellipse 40% 28% at 100% 8%,#FBE3C2 98%,#0000),radial-gradient(ellipse 60% 22% at 70% 100%,#FBE3C2 98%,#0000),#FBF0D9;background-attachment:fixed}
html,body,.stApp p,.stApp label,.stApp input,.stApp button{font-family:'Nunito',sans-serif}
header[data-testid=stHeader]{background:transparent}.block-container{max-width:1180px;padding-top:3rem}
.stTabs [role=tablist]{justify-content:center;flex-wrap:wrap;gap:.4rem;background:#FFFAF0;border:2px solid #E7CDAA;border-radius:28px;padding:.45rem;height:auto;overflow:visible;box-shadow:0 10px 24px #6b443022}
.stTabs [role=tablist]::after,.stTabs [role=tablist]::before,.stTabs .react-aria-SelectionIndicator,.stTabs [data-baseweb=tab-highlight],.stTabs [data-baseweb=tab-border]{display:none}
.stTabs [role=tab]{height:auto;margin:0;padding:.55rem 1rem;border-radius:99px;transition:background .2s,transform .2s}
.stTabs [role=tab] p{font-weight:800;font-size:.95rem;color:#6B4A3D;white-space:nowrap}
.stTabs [role=tab]:hover{background:#F6DFC0;transform:translateY(-2px)}
.stTabs [role=tab][aria-selected=true]{background:#AD7057;box-shadow:0 6px 14px #ad705755}
.stTabs [role=tab][aria-selected=true] p{color:#fff}
.judul{font:700 clamp(1.7rem,3.4vw,2.7rem)/1.22 'Libre Caslon Text',serif;color:#17120F;margin:1.5rem 0 1rem}
.judul{font-family:'Playfair Display',serif;font-size:clamp(2.2rem,4.4vw,3.8rem);font-weight:800;line-height:1.12;letter-spacing:-.01em}
.judul span{display:block}.judul em{font-weight:600;color:#AD7057;background:linear-gradient(transparent 68%,#F6D3A5 68%,#F6D3A5 92%,transparent 92%);padding:0 .1em}
.stApp p.sub{border-left:4px solid #AD7057;padding-left:14px;font-size:1.05rem;color:#6B4A3D;line-height:1.6;max-width:32rem;margin-bottom:1.2rem}
.lead{font-size:1.05rem;line-height:1.7;max-width:34rem}
.foto{position:relative;height:430px}.pol{position:absolute;width:52%;padding:10px;background:#fff;border:4px solid #CDBFA8;box-shadow:0 14px 28px #6b443033}
.pol img,.pol svg{width:100%;height:210px;object-fit:cover;display:block}
.kartu{background:#FFFAF0;border:2px solid #E7CDAA;border-radius:22px 22px 8px 8px;padding:1.2rem;margin-bottom:1rem;min-height:235px}
.kartu h4{margin:.2rem 0;font-family:'Libre Caslon Text',serif;font-size:1.08rem;line-height:1.4}.kartu p{margin:.3rem 0}
.tag{display:inline-block;background:#F6DFC0;border-radius:99px;padding:2px 10px;margin:3px 4px 0 0;font-size:.8rem}
div[data-testid=stForm]{background:#FFFAF0;border:3px solid #9B766A;border-radius:28px}
.stFormSubmitButton button{background:#AD7057;color:#fff;border:0;border-radius:99px;padding:.5rem 2rem;font-weight:800}
@media(max-width:700px){.foto{height:330px}.pol img,.pol svg{height:140px}}
</style>""", unsafe_allow_html=True)

@st.cache_resource(show_spinner="Menyiapkan katalog produk, mohon tunggu…")
def muat(): return Mesin()

INFO = {
 "Niacinamide": ("Membantu mengontrol minyak, menyamarkan noda, dan mendukung skin barrier.", "Umumnya lembut; mulai dari kadar rendah bila kulit sensitif."),
 "Salicylic acid (BHA)": ("Larut dalam minyak, membantu membersihkan pori, komedo, dan jerawat.", "Bisa membuat kering; jangan berlebihan."),
 "Glycolic acid (AHA)": ("Eksfoliasi permukaan kulit, membantu kulit kusam.", "Wajib pakai tabir surya."),
 "Hyaluronic acid": ("Menarik dan menahan air sehingga kulit terasa lembap.", "Lanjutkan dengan pelembap."),
 "Ceramide": ("Membantu memperkuat skin barrier.", "Cocok untuk kulit kering."),
 "Retinol": ("Membantu menyamarkan garis halus dan mengatasi jerawat.", "Pakai malam hari dengan tabir surya di siang hari; hindari saat hamil."),
 "Vitamin C": ("Antioksidan yang membantu mencerahkan.", "Simpan jauh dari panas dan cahaya."),
 "Peptide": ("Mendukung kekencangan dan kelembapan kulit.", "Hasilnya bertahap."),
 "Centella asiatica": ("Membantu menenangkan kulit kemerahan.", "Tetap lakukan uji tempel.")}

def buat_query(teks, pilih=(), bahan=()):
    istilah = [v[1] for n, v in KELUHAN.items() if n in pilih or re.search(v[0], teks.lower())]
    return " ".join(istilah + [BAHAN[x].replace("ascorb", "vitamin c").replace("hyaluron", "hyaluronic acid") for x in bahan]) or teks.strip()

def simpan(produk):
    rak = st.session_state.rak
    if produk["id"] in rak: del rak[produk["id"]]
    else: rak[produk["id"]] = produk

st.session_state.setdefault("rak", {})

def gambar(n, bentuk, warna):
    f = Path(f"assets/foto{n}.jpg")
    if f.exists(): return f'<img src="data:image/jpeg;base64,{base64.b64encode(f.read_bytes()).decode()}">'
    return f'<svg viewBox="0 0 200 210" style="background:{warna}"><g fill="#FFF6E8" stroke="#8A5443" stroke-width="3" stroke-linejoin="round">{bentuk}</g></svg>'

beranda, produk, favorit, adu, kamus, banding, tentang = st.tabs([":material/home: Beranda", ":material/shopping_bag: Produk", ":material/bookmark: Rak Favorit", ":material/compare_arrows: Adu Metode", ":material/menu_book: Kamus Bahan", ":material/bar_chart: Perbandingan", ":material/info: Tentang"])

with beranda:
    kiri, kanan = st.columns([1.15, 1], gap="large")
    kiri.markdown('<div class="judul"><span>Curhat Kulitmu,</span><span>Temukan <em>Jodoh</em></span><span><em>Skincare-mu</em></span></div><p class="sub"><b>GlowMatch</b>: Sistem Temu Kembali Produk Skincare Berbasis Keluhan Kulit dan Bahan Aktif</p><p class="lead">Perbandingan BM25, Dense Retrieval, Hybrid Search, dan Reranking. Buka menu <b>Produk</b>, pilih keluhan kulit dan bahan aktif, lalu lihat produk yang paling sesuai.</p>', unsafe_allow_html=True)
    botol = '<rect x="68" y="80" width="64" height="105" rx="14"/><rect x="84" y="55" width="32" height="25"/><path d="M90 55V30h20v25"/>'
    jar = '<rect x="45" y="100" width="110" height="75" rx="18"/><rect x="52" y="72" width="96" height="28" rx="6"/>'
    tube = '<path d="M65 35h70l-12 130H77z"/><rect x="76" y="165" width="48" height="24" rx="4"/>'
    kanan.markdown('<div class="foto">' + "".join(f'<div class="pol" style="{p}">{gambar(n, b, w)}</div>' for n, b, w, p in [
        (3, tube, "#EBD3C1", "left:22%;top:160px;transform:rotate(3deg)"), (2, jar, "#D9B8A3", "right:0;top:20px;transform:rotate(9deg)"),
        (1, botol, "#F3D9C9", "left:0;top:10px;transform:rotate(-8deg)")]) + "</div>", unsafe_allow_html=True)

with produk:
    with st.form("cari"):
        teks = st.text_input("Ceritakan keluhan kulit Anda", placeholder="Contoh: kulit berminyak dan banyak bekas jerawat")
        a, b = st.columns(2)
        pilih = a.multiselect("Keluhan kulit", list(KELUHAN))
        bahan = b.multiselect("Bahan aktif (produk harus memuat semuanya)", list(BAHAN))
        c, d, e = st.columns(3)
        metode = c.selectbox("Metode pencarian", METODE, index=3)
        k = d.slider("Jumlah hasil", 3, 15, 9)
        harga = e.slider("Harga maksimum (USD)", 10, 500, 500)
        kirim = st.form_submit_button("Cari produk")
    if kirim:
        st.session_state.pop("hasil", None)
        query = buat_query(teks, pilih, bahan)
        if not query:
            st.warning("Isi keluhan atau pilih bahan aktif terlebih dahulu.")
        else:
            m = muat(); df = m.df
            mask = (df.primary_category == "Skincare") & (df.price_usd <= harga)
            for x in bahan: mask &= df.ingredients.str.lower().str.contains(BAHAN[x], regex=False)
            st.session_state.hasil = (query, m.cari(query, metode, k, mask.to_numpy()))
    if "hasil" in st.session_state:
        query, hasil = st.session_state.hasil
        st.caption(f"Kueri yang dicari: {query}")
        if hasil.empty: st.info("Tidak ada produk yang cocok. Kurangi bahan aktif atau naikkan harga maksimum.")
        kolom = st.columns(3)
        for n, (_, r) in enumerate(hasil.iterrows()):
            tag = "".join(f'<span class="tag">{t}</span>' for t, kunci in BAHAN.items() if kunci in r.ingredients.lower())
            nilai = "belum ada" if pd.isna(r.rating) else f"{r.rating:.1f} dari 5"
            with kolom[n % 3]:
                st.markdown(f'<div class="kartu"><p>{n+1}. {html.escape(r.brand_name)}</p><h4>{html.escape(r.product_name)}</h4><p><b>${r.price_usd:,.2f}</b>, rating {nilai}</p>{tag}</div>', unsafe_allow_html=True)
                ada = r.product_id in st.session_state.rak
                st.button("Hapus dari rak" if ada else "Simpan ke rak", key=f"simpan_{r.product_id}", on_click=simpan,
                    args=({"id": r.product_id, "Produk": r.product_name, "Merek": r.brand_name, "Harga (USD)": float(r.price_usd)},))
        if not hasil.empty: st.download_button("Unduh hasil (CSV)", hasil[["product_name", "brand_name", "price_usd", "rating", "skor"]].to_csv(index=False), "hasil.csv")

with favorit:
    st.subheader("Rak skincare-ku")
    rak = st.session_state.rak
    if not rak:
        st.info("Rak masih kosong. Cari produk di menu Produk, lalu tekan 'Simpan ke rak'.")
    else:
        isi = pd.DataFrame(rak.values()).drop(columns="id")
        a, b = st.columns(2)
        a.metric("Jumlah produk", len(isi))
        b.metric("Total harga", f"${isi['Harga (USD)'].sum():,.2f}")
        st.dataframe(isi, hide_index=True, width="stretch")
        st.download_button("Unduh rak (CSV)", isi.to_csv(index=False), "rak_favorit.csv")
        st.button("Kosongkan rak", on_click=rak.clear)

with adu:
    st.subheader("Satu keluhan, empat metode")
    with st.form("adu"):
        keluhan = st.text_input("Tulis keluhan", placeholder="Contoh: kulit kering dan kemerahan")
        mulai = st.form_submit_button("Adu sekarang")
    if mulai:
        query = buat_query(keluhan)
        if not query:
            st.warning("Tulis keluhan terlebih dahulu.")
        else:
            m = muat()
            mask = (m.df.primary_category == "Skincare").to_numpy()
            st.caption(f"Kueri yang dicari: {query}")
            for kol, nama in zip(st.columns(len(METODE)), METODE):
                awal = time.perf_counter()
                top = m.cari(query, nama, 5, mask)
                lama = time.perf_counter() - awal
                kol.markdown(f"**{nama}**")
                kol.caption(f"{lama:.2f} detik")
                for n, (_, r) in enumerate(top.iterrows(), 1):
                    kol.markdown(f'<div class="kartu" style="min-height:150px"><p>{n}. {html.escape(r.brand_name)}</p><p><b>{html.escape(r.product_name)}</b></p></div>', unsafe_allow_html=True)

with kamus:
    st.subheader("Kenali bahan aktifmu")
    nama = st.selectbox("Pilih bahan", list(INFO))
    manfaat, catatan = INFO[nama]
    st.success(manfaat)
    st.warning(catatan)
    st.caption("Informasi umum, bukan saran medis.")

with banding:
    st.subheader("Hasil evaluasi pada 100 kueri, 10 hasil teratas")
    if Path("hasil_evaluasi.csv").exists():
        ev = pd.read_csv("hasil_evaluasi.csv").set_index("Metode")
    else:
        ev = pd.DataFrame([[.769,.0353,.6872,.8552,.8876],[.760,.0271,.7045,.8733,.8878],[.826,.0347,.7676,.9092,.9321]],
            index=METODE[:3], columns=["Precision@10","Recall@10","MAP@10","MRR@10","NDCG@10"])
        st.info("Angka berasal dari notebook. Reranking belum dievaluasi; jalankan evaluasi.py untuk menambahkannya.")
    ukur = st.selectbox("Metrik", ev.columns, index=4)
    st.bar_chart(ev[ukur], color="#AD7057", horizontal=True)
    st.dataframe(ev.style.format("{:.4f}").highlight_max(color="#F2D3A8"), width="stretch")
    st.caption("Relevansi memakai proxy: produk dianggap relevan bila kategori utama dan subkategorinya sama dengan produk asal kueri.")

with tentang:
    st.markdown("""### Cara kerja
- **BM25** mencocokkan kata pada kueri dengan kata pada data produk.
- **Dense Retrieval** membandingkan makna kalimat memakai Sentence-BERT.
- **Hybrid Search** menggabungkan peringkat TF-IDF, BM25, dan Dense dengan Reciprocal Rank Fusion.
- **Reranking** mengurutkan ulang 30 kandidat teratas memakai cross-encoder.

Data produk berbahasa Inggris, sehingga keluhan diterjemahkan lewat kamus istilah. Hasil pencarian bukan saran medis.""")
