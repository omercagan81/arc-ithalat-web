import io, os
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from supabase import create_client, Client
from calculation import hesapla_urun_ozet

st.set_page_config(page_title="ARC | İthalat Maliyet Sihirbazı", page_icon="📦", layout="wide")

DEFAULTS = {
    "deniz_sigorta":187.5, "cin_ici":15.0, "liman":20.0, "ardiye":5.0,
    "ankara_nakliye":15.0, "ek_lojistik":7.5, "usd_tl":50.0,
    "ambalaj_agirlik_carpani":1.08, "kdv_orani":0.20, "hacim_dis_koli_payi":1.10,
}

@st.cache_resource
def db_client() -> Client:
    url = st.secrets.get("SUPABASE_URL", os.getenv("SUPABASE_URL", ""))
    key = st.secrets.get("SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))
    if not url or not key:
        raise RuntimeError("Supabase bağlantısı ayarlanmamış. README dosyasındaki kurulum adımlarını izleyin.")
    return create_client(url, key)

try:
    db = db_client()
except Exception as e:
    st.title("ARC Dış Ticaret | İthalat Maliyet Sihirbazı")
    st.error(str(e))
    st.info("Bu klasör web uygulamasının başlangıç paketidir. Önce Supabase projesi ve Streamlit Cloud bağlantısı kurulmalıdır.")
    st.stop()


def get_settings():
    rows = db.table("app_settings").select("key,value").execute().data or []
    result = DEFAULTS.copy()
    for row in rows:
        if row["key"] in result:
            result[row["key"]] = float(row["value"])
    return result

def get_products():
    return db.table("products").select("*").order("created_at", desc=True).execute().data or []

def get_gtip():
    return db.table("gtip_memory").select("*").order("hs_code").execute().data or []

def num(v, default=0.0):
    if v is None or str(v).strip()=="": return default
    return float(str(v).replace(",", "."))

def money(v, suffix="$", decimals=2):
    if v is None: return "—"
    return f"{v:,.{decimals}f} {suffix}".replace(",", "X").replace(".", ",").replace("X", ".")

settings = get_settings()
products = get_products()
gtip_rows = get_gtip()

st.markdown("# ARC Dış Ticaret  ·  İthalat Maliyet Sihirbazı")
st.caption("Ortak çalışma alanı · Herkes aynı ürün ve parametre kayıtlarını görür")
with st.container(border=True):
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Toplam ürün", len(products))
    c2.metric("GTİP kaydı", len(gtip_rows))
    c3.metric("USD / TL", f"{settings['usd_tl']:,.2f}")
    c4.metric("Son yenileme", datetime.now().strftime("%H:%M:%S"))

p1,p2,p3,p4 = st.tabs(["Ürün Girişi", "Ortak Ürün Listesi", "Parametreler", "GTİP Hafızası"])

with p1:
    st.subheader("Yeni ürün ekle")
    with st.form("product_form", clear_on_submit=True):
        a,b = st.columns(2)
        hs_code = a.text_input("HS / GTİP Kodu *", placeholder="8205.59")
        part_code = b.text_input("Parça / Ürün Kodu *")
        product_name = st.text_input("Ürün İsmi *")
        description = st.text_area("Ürün özellikleri / açıklama")
        a,b,c = st.columns(3)
        qty = a.number_input("QTY / CTN", min_value=0.0001, value=1.0)
        cbm = b.number_input("Koli hacmi (m³)", min_value=0.0, value=0.0, format="%.6f")
        gross = c.number_input("Koli brüt ağırlık (kg)", min_value=0.0, value=0.0, format="%.4f")
        a,b,c = st.columns(3)
        net = a.number_input("Birim net ağırlık (kg)", min_value=0.0, value=0.0, format="%.4f")
        exw = b.number_input("Birim fiyat EXW ($) *", min_value=0.0, value=0.0, format="%.4f")
        tareks_cost = c.number_input("TAREKS gideri ($/birim)", min_value=0.0, value=0.0)
        a,b,c,d = st.columns(4)
        gv = a.number_input("GV %", min_value=0.0, value=10.0)/100
        igv = b.number_input("İGV %", min_value=0.0, value=0.0)/100
        emy = c.number_input("EMY %", min_value=0.0, value=0.0)/100
        damping = d.number_input("Damping %", min_value=0.0, value=0.0)/100
        a,b,c = st.columns(3)
        kkdf = a.number_input("KKDF %", min_value=0.0, value=0.0)/100
        surveillance = b.number_input("Gözetim USD/brüt kg", min_value=0.0, value=0.0)
        tareks = c.selectbox("TAREKS", ["Yok", "Var"])
        a,b = st.columns(2)
        tse = a.selectbox("TSE durumu", ["Kapsam dışı", "TSE iznine tabi", "Belirtilmemiş"])
        ce = b.selectbox("CE durumu", ["Kapsam dışı", "CE belgesi gerekli", "Belirtilmemiş"])
        submitted = st.form_submit_button("Ürünü ortak listeye ekle", type="primary", use_container_width=True)
    if submitted:
        if not hs_code.strip() or not part_code.strip() or not product_name.strip() or exw < 0:
            st.error("GTİP, parça kodu, ürün adı ve EXW fiyatı zorunludur.")
        else:
            rec = {"hs_code":hs_code.strip(), "part_code":part_code.strip(), "product_name":product_name.strip(),
                   "description":description, "qty_per_carton":qty, "carton_cbm":cbm or None,
                   "net_weight_kg":net or None, "gross_weight_kg":gross or None, "exw_price":exw,
                   "gv_rate":gv,"igv_rate":igv,"emy_rate":emy,"damping_rate":damping,
                   "kkdf_rate":kkdf,"surveillance_usd_kg":surveillance,"tareks":tareks,
                   "tareks_cost":tareks_cost if tareks=="Var" else 0,"tse_status":tse,"ce_status":ce}
            try:
                db.table("products").insert(rec).execute()
                st.success("Ürün ortak listeye eklendi. Diğer kullanıcılar sayfayı yenilediğinde görecek.")
                # Keep a GTIP memory record aligned with the saved product.
                digits = ''.join(ch for ch in hs_code if ch.isdigit())
                if digits:
                    db.table("gtip_memory").upsert({"hs_code":hs_code.strip(),"hs6":digits[:6],"description":product_name[:100],
                        "gv_rate":gv,"igv_rate":igv,"emy_rate":emy,"damping_rate":damping,
                        "kkdf_rate":kkdf,"surveillance_usd_kg":surveillance,"tareks":tareks,
                        "tse_status":tse,"ce_status":ce,"updated_at":datetime.now(timezone.utc).isoformat()}, on_conflict="hs_code").execute()
                st.rerun()
            except Exception as e: st.error(f"Kayıt yapılamadı: {e}")

with p2:
    st.subheader("Herkesin gördüğü ürünler")
    st.caption("Değişiklikleri görmek için sayfayı yenileyin. Düzenleme ve silme işlemleri herkesi etkiler.")
    if products:
        rows=[]
        for x in products:
            calc=hesapla_urun_ozet(x.get("exw_price"),x.get("qty_per_carton") or 1,x.get("carton_cbm"),x.get("gross_weight_kg"),
                x.get("gv_rate") or 0,x.get("igv_rate") or 0,x.get("emy_rate") or 0,x.get("damping_rate") or 0,
                x.get("tareks_cost") or 0,settings,kkdf_oran=x.get("kkdf_rate") or 0,gozetim=x.get("surveillance_usd_kg") or 0)
            rows.append({"Parça Kodu":x.get("part_code"),"Ürün":x.get("product_name"),"GTİP":x.get("hs_code"),
                         "EXW $":x.get("exw_price"),"W/M":calc.get("birim_wm"),"Maliyet TL (KDV hariç)":calc.get("tr_tl_haric"),
                         "TAREKS":x.get("tareks"),"TSE":x.get("tse_status"),"CE":x.get("ce_status")})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        export = pd.DataFrame(rows)
        buf=io.BytesIO()
        with pd.ExcelWriter(buf,engine="openpyxl") as writer: export.to_excel(writer,index=False,sheet_name="Maliyet")
        st.download_button("Excel olarak indir",buf.getvalue(),"ARC_ortak_urun_listesi.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.divider()
        for x in products:
            label=f"{x.get('part_code','')} — {x.get('product_name','')} ({x.get('hs_code','')})"
            with st.expander(label):
                st.write(x.get("description") or "Açıklama yok")
                left,right=st.columns(2)
                with left:
                    if st.button("Bu kaydı sil",key=f"del_{x['id']}",type="secondary"):
                        try: db.table("products").delete().eq("id",x["id"]).execute(); st.rerun()
                        except Exception as e: st.error(str(e))
                with right:
                    st.caption("Düzenlemek için kaydı silip Ürün Girişi sekmesinden yeniden ekleyin. Tam düzenleme formu sonraki geliştirme adımında eklenecek.")
    else: st.info("Henüz ürün kaydı yok.")

with p3:
    st.subheader("Ortak lojistik ve kur parametreleri")
    labels={"deniz_sigorta":"Deniz + sigorta ($/W/M)","cin_ici":"Çin içi nakliye ($/W/M)","liman":"Liman ($/W/M)",
            "ardiye":"Ardiye ($/W/M)","ankara_nakliye":"Ankara nakliye ($/W/M)","ek_lojistik":"Ek lojistik ($/W/M)",
            "usd_tl":"USD / TL kuru","kdv_orani":"KDV oranı (%)","ambalaj_agirlik_carpani":"Ambalaj ağırlık çarpanı","hacim_dis_koli_payi":"Dış koli hacim payı"}
    with st.form("settings_form"):
        vals={}
        cols=st.columns(2)
        for i,(key,label) in enumerate(labels.items()):
            default=settings[key]*(100 if key=="kdv_orani" else 1)
            vals[key]=cols[i%2].number_input(label,value=float(default),format="%.4f")
        save=st.form_submit_button("Ortak parametreleri kaydet",type="primary")
    if save:
        try:
            for k,v in vals.items():
                value=v/100 if k=="kdv_orani" else v
                db.table("app_settings").upsert({"key":k,"value":value},on_conflict="key").execute()
            st.success("Ortak parametreler kaydedildi."); st.rerun()
        except Exception as e: st.error(f"Parametreler kaydedilemedi: {e}")

with p4:
    st.subheader("Ortak GTİP hafızası")
    with st.form("gtip_form"):
        a,b=st.columns(2)
        gh=a.text_input("HS / GTİP kodu")
        gd=b.text_input("Açıklama")
        a,b,c,d=st.columns(4)
        ggv=a.number_input("GV %",min_value=0.0,value=10.0)/100
        gigv=b.number_input("İGV %",min_value=0.0)/100
        gemy=c.number_input("EMY %",min_value=0.0)/100
        gdamp=d.number_input("Damping %",min_value=0.0)/100
        a,b,c=st.columns(3)
        gkkdf=a.number_input("KKDF %",min_value=0.0)/100
        gsurv=b.number_input("Gözetim USD/kg",min_value=0.0)
        gtareks=c.selectbox("TAREKS durumu",["Yok","Var"],key="gtareks")
        save_g=st.form_submit_button("GTİP kaydını ortak hafızaya ekle / güncelle")
    if save_g:
        if not gh.strip(): st.error("GTİP kodu zorunlu.")
        else:
            try:
                digits=''.join(ch for ch in gh if ch.isdigit())
                db.table("gtip_memory").upsert({"hs_code":gh.strip(),"hs6":digits[:6],"description":gd,"gv_rate":ggv,
                    "igv_rate":gigv,"emy_rate":gemy,"damping_rate":gdamp,"kkdf_rate":gkkdf,"surveillance_usd_kg":gsurv,
                    "tareks":gtareks,"updated_at":datetime.now(timezone.utc).isoformat()},on_conflict="hs_code").execute()
                st.success("GTİP kaydı kaydedildi."); st.rerun()
            except Exception as e: st.error(str(e))
    if gtip_rows:
        st.dataframe(pd.DataFrame(gtip_rows),use_container_width=True,hide_index=True)
    else: st.info("GTİP hafızası boş. Mevcut gtip_veritabani.xlsx dosyası sonraki adımda içe aktarılabilir.")

st.divider()
st.caption("ARC İthalat Maliyet Sihirbazı · Bu sürüm ortak veri altyapısı için ilk web prototipidir. Yayına almadan önce hesaplama ve Excel çıktıları eski masaüstü sürümüyle karşılaştırılmalıdır.")
