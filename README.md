# ARC İthalat Maliyet Sihirbazı — Web başlangıç paketi

Bu paket, mevcut CustomTkinter masaüstü uygulamasının web'e taşınması için ilk ortak-veri prototipidir. Streamlit arayüzü ve Supabase PostgreSQL ortak veritabanını kullanır.

## Neler var?
- Tarayıcıdan erişilen ürün giriş ekranı
- Ortak ürün listesi ve Excel'e temel çıktı
- Ortak lojistik/kur parametreleri
- Ortak GTİP hafızası
- Masaüstü programındaki `hesapla_urun_ozet` hesaplama fonksiyonunun ayrı modüle alınmış hali

## Yayına alma
1. https://supabase.com üzerinden yeni bir proje oluşturun.
2. Supabase > SQL Editor bölümüne `supabase_schema.sql` dosyasının tamamını yapıştırıp çalıştırın.
3. Supabase > Project Settings > API bölümünden Project URL ve `anon` public key değerlerini alın.
4. https://share.streamlit.io üzerinden GitHub hesabınızı bağlayıp bu klasörü bir GitHub deposuna yükleyin.
5. Streamlit Cloud'da `app.py` dosyasını ana dosya seçin.
6. Streamlit uygulamasının **Settings > Secrets** bölümüne şu değerleri ekleyin:

```toml
SUPABASE_URL = "https://PROJE_KODU.supabase.co"
SUPABASE_ANON_KEY = "SUPABASE_ANON_PUBLIC_KEY"
```

7. Uygulamayı deploy edin. Oluşan Streamlit adresini ekiple paylaşın.

## Çok önemli güvenlik uyarısı
İstenen “linki bilen herkes düzenleyebilsin” modeli için SQL politikaları `anon` rolüne okuma/yazma/silme izni verir. Linki alan biri ürünleri silebilir, parametreleri değiştirebilir veya verileri dışarı aktarabilir. Hassas ticari fiyatlar için bu erişim modeli önerilmez. Supabase `service_role` anahtarını ASLA Streamlit Secrets'e veya istemci koduna koymayın; yalnızca `anon` public key kullanılmalıdır. Mümkünse yayına geçmeden önce giriş sistemi veya en azından salt-okunur/editleyici ayrımı ekleyin.

## Mevcut programdan henüz taşınmamış / doğrulanması gerekenler
Masaüstü uygulamasındaki bütün ekranlar henüz birebir taşınmış değildir. Özellikle mevcut Excel dosyasına devam ederek ekleme, Excel'den içe aktarma, ürün fotoğraflarının bulutta saklanması, tüm sütunları ve görselleri içeren orijinal Excel çıktısı, tam ürün düzenleme ekranı ve GTİP Excel dosyasının ilk içe aktarımı sonraki aşamalardır. İlk kullanımdan önce hesaplama sonuçları eski programla test edilmelidir.

## Yerel test
```bash
pip install -r requirements.txt
streamlit run app.py
```
