# Plan: Dijital Fiyat Etiketi (ESL) Geçişi — Pilot Öncesi Başlangıç Planı

## Hedef ve Kritik Bulgular
- Ana hedef: Tek mağazada 500–1.000 etiketlik ölçülebilir bir pilot kurup 3 ay içinde ölçekleme kararını veriyle vermek.
- Migros 816 mağazasında aktif (%21 penetrasyon); diğer ulusal zincirlerde kamuya açık doğrulanmış yatırım yok — pazar olgunlaşıyor ama tam yaygınlaşma başlamamış.
- 1.000 etiketlik pilot ≈ 1,57 milyon TL; bütçenin %77'si etiket donanımı. Geri dönüş gerçekçi aralığı 1–3 yıl (tedarikçi beyanları iyimser).
- Mevzuat engel değil: Yönetmelik "yazılı, dijital veya elektronik" etikete izin veriyor; ancak zorunlu bilgiler ve okunabilirlik şartı aynen geçerli.
- Türkiye kritik bileşenlerde (E Ink film, TFT panel) ithalata bağlı; yerel katma değer montaj, gövde, firmware, yazılım ve entegrasyonda.

## Hemen Şimdi Başla (İlk Adım)
- **İlk adım:** Tek bir mağaza için baz veriyi (baseline) topla: yıllık fiyat değişikliği sayısı, bir etiket değişiminin süresi, mağaza başına SKU sayısı, ERP/POS'un etiket şablonunu besleyip besleyemediği.
- **Neden:** Raporun kendi karar çerçevesi bu dört soruya dayanıyor; bunlar olmadan pilot bütçesi ve ROI hesabı havada kalır. Ayrıca ilk yarım günde tamamlanabilir.
- **Bitti ölçütü:** Dört metrik tek sayfalık bir tabloda, kaynağı belirtilerek yazılı hale gelmiş olur.

## Aşamalı İlerleme Planı
1. **Aşama 1 — Uygunluk ve Baz Veri (0–2 hafta):** Baseline tablosunu tamamla, hedef mağazayı seç, kaba ROI hesabı yap (işçilik tasarrufu + fiyat hatası maliyeti − toplam sahip olma maliyeti) — *Bitti ölçütü:* Onaylı tek sayfalık iş gerekçesi ve seçilmiş pilot mağaza.*
2. **Aşama 2 — Tedarikçi RFP ve Sözleşme (2–6 hafta):** En az 2 tedarikçiden (yerli + yabancı) teklif al; protokol/kapsama garantisi, açık API, veri sahipliği, pil test raporu, −25 °C sertifikası, yerel servis SLA'sı ve BOM/menşe belgesi iste — *Bitti ölçütü:* Karşılaştırılabilir teklif matrisi ve paralı pilot sözleşmesi.*
3. **Aşama 3 — Pilot Kurulum ve Ölçüm (6 hafta–3 ay):** 500–1.000 etiket kur; fiyat doğruluğu, etiket değişim süresi, işçilik saati, arıza oranı ve pil tüketimini ölç; şablonu hukuk/uyum birimine onaylat — *Bitti ölçütü:* KPI tablosu + uyum onayı + ölçekleme önerisi.*
4. **Aşama 4 — Ölçekleme Kararı (3–9 ay):** 10 mağazaya yay, ERP/POS tam entegrasyonu ve merkezi şablon yönetimini kur — *Bitti ölçütü:* 10 mağazada çalışan entegrasyon ve tedarikçi SLA'sı.*
5. **Aşama 5 — Zincir Yaygınlaştırma (9–18 ay):** Segment bazlı boyut karması, yıllık iskonto müzakeresi, yedek parça/servis ağı — *Bitti ölçütü:* Onaylı çok yıllı yatırım ve servis planı.*

## Dikkat Edilecek Noktalar / Kilit Kararlar
- **Tedarikçi kilidi (vendor lock-in):** Yazılım ve veri sahipliği bağımlılığı yaratır — *Önlem:* Sözleşmede açık API ve veri sahipliği şartı; pilotu iki tedarikçiyle paralel yürüt.
- **Kur ve ithal modül maliyeti:** Bütçenin %77'si donanım; kur artışı ROI'yi bozar — *Önlem:* TL bazlı fiyat kilidi veya uzun vadeli sözleşme.
- **ERP/POS entegrasyonu:** En yüksek riskli teknik kalem; pilotu geciktirebilir — *Önlem:* Veri modelini Aşama 2'de netleştir, entegrasyonu KPI'ya bağla.
- **Mevzuat/okunabilirlik:** Küçük ekranda punto küçültmek denetimde sorun çıkarır — *Önlem:* Şablonu sabit alanlarla tasarla, punto alt sınırı tanımla, fiyat değişimlerini tarih/saat damgasıyla logla.
- **Pilotun ölçeksiz kalması:** Net KPI ve sponsor yoksa pilot karar üretmez — *Önlem:* Üst yönetim sponsoru ve pilot öncesi tek sayfalık başarı kriteri.
