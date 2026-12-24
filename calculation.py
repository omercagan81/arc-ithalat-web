from typing import Any

def hesapla_urun_ozet(
    exw_fiyat: float | None,
    koli_adet: float,
    koli_cbm: float | None,
    koli_brut_kg: float | None,
    gv_oran: float,
    igv_oran: float,
    emy_oran: float,
    damping_oran: float,
    tareks_gider: float,
    param: dict[str, float],
    diger_gider: float = 0.0,
    kkdf_oran: float = 0.0,
    gozetim: float = 0.0,
) -> dict[str, Any]:
    """Excel formülleriyle birebir aynı canlı maliyet hesaplaması."""
    if koli_adet <= 0:
        koli_adet = 1.0

    birim_cbm = (koli_cbm / koli_adet) if (koli_cbm is not None and koli_cbm > 0) else None
    birim_brut_kg = (koli_brut_kg / koli_adet) if (koli_brut_kg is not None and koli_brut_kg > 0) else None
    birim_brut_ton = (birim_brut_kg / 1000.0) if birim_brut_kg is not None else None

    if birim_cbm is not None or birim_brut_ton is not None:
        h_val = birim_cbm or 0.0
        t_val = birim_brut_ton or 0.0
        birim_wm = max(h_val, t_val)
        baskin = "Hacim (m³)" if h_val >= t_val else "Ağırlık (Ton)"
    else:
        birim_wm = None
        baskin = "Veri eksik"

    if koli_cbm is not None and koli_cbm > 0 and koli_brut_kg is not None and koli_brut_kg > 0:
        lojistik_durum = "Koli verisi tam"
        kaynak_not = "Kaynak koli hacmi ve ağırlığı"
    elif (koli_cbm is not None and koli_cbm > 0) or (koli_brut_kg is not None and koli_brut_kg > 0):
        lojistik_durum = "Eksik veri: lojistik alt sınır"
        kaynak_not = "Kısmi koli verisi; eksik lojistik teyit edilmeli"
    else:
        lojistik_durum = "Lojistik hesaplanamaz"
        kaynak_not = "Eksik lojistik kesinleştirilmeli"

    res: dict[str, Any] = {
        "birim_cbm": birim_cbm,
        "birim_brut_kg": birim_brut_kg,
        "birim_brut_ton": birim_brut_ton,
        "birim_wm": birim_wm,
        "baskin": baskin,
        "lojistik_durum": lojistik_durum,
        "kaynak_not": kaynak_not,
        "deniz_sigorta": None,
        "cin_ici": None,
        "liman": None,
        "ardiye": None,
        "ankara_nakliye": None,
        "ek_lojistik": None,
        "toplam_lojistik": None,
        "fob": None,
        "cif": None,
        "gv_usd": None,
        "igv_usd": None,
        "emy_usd": None,
        "damping_usd": None,
        "kdv_usd": None,
        "kkdf_usd": None,
        "fark": None,
        "matrah": None,
        "indirilemeyen": None,
        "tr_usd_haric": None,
        "tr_usd_dahil": None,
        "tr_tl_haric": None,
        "tr_tl_dahil": None,
    }

    if birim_wm is not None:
        n = birim_wm * param["deniz_sigorta"]
        o = birim_wm * param["cin_ici"]
        p = birim_wm * param["liman"]
        q = birim_wm * param["ardiye"]
        r = birim_wm * param["ankara_nakliye"]
        s = birim_wm * param["ek_lojistik"]
        t = n + o + p + q + r + s
        res.update({
            "deniz_sigorta": n,
            "cin_ici": o,
            "liman": p,
            "ardiye": q,
            "ankara_nakliye": r,
            "ek_lojistik": s,
            "toplam_lojistik": t,
        })

        # Gözetim varsa brüt kg olmadan vergi hesaplanamaz
        if exw_fiyat is not None and (gozetim <= 0 or birim_brut_kg is not None):
            fob = exw_fiyat + o
            cif = exw_fiyat + n + o
            esik = gozetim * (birim_brut_kg or 0.0)
            fark = max(0.0, esik - cif)
            matrah = cif + fark
            kkdf_usd = cif * kkdf_oran
            gv_usd = matrah * gv_oran
            igv_usd = matrah * igv_oran
            emy_usd = cif * emy_oran
            damping_usd = cif * damping_oran
            vergi_toplam = gv_usd + igv_usd + emy_usd + damping_usd
            odenen = exw_fiyat + t + vergi_toplam + kkdf_usd + tareks_gider + diger_gider
            kdv_usd = (odenen + fark) * param["kdv_orani"]
            indirilemeyen = (fark * (1 + gv_oran + igv_oran) + emy_usd + damping_usd) * param["kdv_orani"]
            tr_usd_haric = odenen + indirilemeyen
            tr_usd_dahil = odenen + kdv_usd
            kur = param["usd_tl"]
            res.update({
                "fob": fob,
                "cif": cif,
                "kkdf_usd": kkdf_usd,
                "fark": fark,
                "matrah": matrah,
                "indirilemeyen": indirilemeyen,
                "gv_usd": gv_usd,
                "igv_usd": igv_usd,
                "emy_usd": emy_usd,
                "damping_usd": damping_usd,
                "kdv_usd": kdv_usd,
                "tr_usd_haric": tr_usd_haric,
                "tr_usd_dahil": tr_usd_dahil,
                "tr_tl_haric": tr_usd_haric * kur,
                "tr_tl_dahil": tr_usd_dahil * kur,
            })

    return res

