# Plan: Housekeeping Simulator — Sıfırdan Başlangıç Planı

## Hedef ve Kritik Bulgular
- Ana hedef: 2–3 hafta içinde, tek odada temizleme döngüsünün "eğlenceli mi?" sorusunu yanıtlayan oynanabilir bir prototip çıkarmak.
- Bu tür oyunlarda ürünün kaderini grafik değil, temizleme etkileşiminin verdiği tatmin (geri bildirim, ses, ilerleme hissi) belirler.
- Kapsam tuzağı: gerçekçi simülasyon derinliği ile oyun eğlencesi çatışır; önce eğlence, sonra detay.
- İçerik maliyeti (oda/nesne çeşitliliği) en büyük gizli yük; prototipte tek oda ve 5–8 etkileşimli nesneyle sınırlı kalınmalı.
- Motor/platform kararı henüz verilmemişse bu, ilk günün tek kararı olmalı; değiştirmek sonradan pahalıya patlar.

## Hemen Şimdi Başla (İlk Adım)
- **İlk adım:** Core loop'u tek sayfada çiz ve tek bir motor seç (bilgi birikimine göre Unity veya Godot); boş projede gri kutulu tek oda kur — zemine "kir" katmanı, elinde bir temizlik aracı ve temizlenince azalan bir kir göstergesi.
- **Neden:** Oyunun tümü bu döngüye dayanır; döngü tutmazsa içerik, ekonomi ve sanat yatırımı boşa gider. Yarım günde kurulabilir ve ilk hissiyatı verir.
- **Bitti ölçütü:** 60 saniye oynanabilen, bir yüzeyi temizleyip "tamamlandı" geri bildirimi alınan bir sahne çalışıyor.

## Aşamalı İlerleme Planı
1. **Aşama 1 — Etkileşim Prototipi (1–3 hafta):** Temizleme mekaniğini (sürtme/ilerleme, kir azalması, ses-feedback) cilala; 2–3 farklı araç ve yüzeyle varyasyon dene — *Bitti ölçütü:* 3 kişiye oynatıp "temizlemek tatmin edici" geri bildirimini almak.*
2. **Aşama 2 — Oda Döngüsü ve Puanlama (3–5 hafta):** Tek odayı baştan sona oynanabilir yap: görev listesi → temizlik → kontrol/puan → ödül; süre ve hata kaydı ekle — *Bitti ölçütü:* Başlangıçtan ödüle kesintisiz tamamlanan 5–10 dakikalık tek seviye.*
3. **Aşama 3 — İlerleme ve Ekonomi (5–9 hafta):** Para/yıldız, araç yükseltmeleri, kişiselleştirme ve 3–5 oda çeşidiyle tekrar oynanabilirlik kur — *Bitti ölçütü:* Oyuncunun birden fazla oda arasında seçim yapıp ilerlediği kapalı bir döngü.*
4. **Aşama 4 — Cila ve Dikey Dilim (9–14 hafta):** UX, menü, ses, kayıt, ayarlar ve görsel kimlik; ilk 15–20 dakikalık "vertical slice" hazırla — *Bitti ölçütü:* Dış oyuncularla yapılan playtest'te tamamlanma oranı ve geri bildirim toplanmış demo.*
5. **Aşama 5 — Yayın Hazırlığı (sonrası):** Platform/hedef kitle kararı, mağaza sayfası, fiyatlandırma ve pazarlama planı — *Bitti ölçütü:* Yayın tarihi ve dağıtım kanalı netleşmiş.*

## Dikkat Edilecek Noktalar / Kilit Kararlar
- **Motor/platform seçimi:** Sonradan değişimi maliyetli — *Önlem:* İlk gün ekip becerisi + hedef platforma göre netleştir, kararı yazılı kayda geçir.
- **Kapsam kayması:** "Şu özellik de olsun" prototipi öldürür — *Önlem:* Aşama başına sabit özellik listesi ve "sonra" havuzu tut.
- **Mekaniğin sıkıcılığı:** Uzun sürtme tekrara dönüşür — *Önlem:* Kısa görevler, ses/parçacık ödülü ve araç çeşitliliğiyle ritmi kır.
- **İçerik üretim yükü:** Her oda ayrı sanat/level işi — *Önlem:* Modüler oda kitleri ve yeniden kullanılabilir nesne setiyle üret.
- **Ekip/bütçe belirsizliği:** Tek kişi mi ekip mi, hobi mi ticari mi? — *Önlem:* Aşama 1'i tek kişilik varsayımla planla; ticari hedef varsa Aşama 3'te netleştir.
