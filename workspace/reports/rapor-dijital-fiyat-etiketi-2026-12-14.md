# Türkiye'de Dijital Fiyatlandırma Etiketleri: Kullanım, Maliyet ve Üretim

**Kısa Ar-Ge Raporu**

**Hazırlanma tarihi:** 14 Aralık 2026

**Kapsam:** Türkiye'de elektronik raf etiketi (ESL) kullanan ve geçiş yapmayı değerlendiren firmalar; sistemin çalışma biçimi, maliyet yapısı, üretim süreci ve mevzuat uyumu.

---

## Yönetici Özeti

Dijital fiyatlandırma etiketi ya da elektronik raf etiketi (ESL), raf kenarındaki kâğıt etiketin yerini alan, e-kâğıt (E Ink) ekranlı, pille çalışan ve kablosuz olarak merkezden güncellenen bir cihazdır. Sistem üç katmandan oluşur: merkezi yönetim yazılımı (CMS), mağaza içi baz istasyonu/gateway ve etiketlerin kendisi (Displaydata, 2025).

Türkiye'de kamuya açık en olgun uygulama Migros'tur. Migros, Ar-Ge merkezinde geliştirdiği ve tasarımını tescillediği yerli ESL sistemini 816 mağazasında aktif olarak kullanmaktadır (Anadolu Ajansı, 2026). Şirketin 12 Aralık 2026 itibarıyla 3.839 mağazası bulunduğu dikkate alındığında bu, mağaza ağının yaklaşık %21'ine karşılık gelir (Migros, 2026). Zincir marketlerde ESL kullanımının yaygınlaştığı sektör basınına da yansımıştır; ancak Migros dışındaki ulusal zincirler için kamuya açık, doğrulanmış bir yatırım duyurusu bu araştırmada tespit edilmemiştir (Bisektör, 2026; Evrensel, 2026).

Maliyet, etiket boyutuna ve proje ölçeğine göre geniş bir bantta değişmektedir. Türkiye'de Aralık 2026 liste fiyatları 469–13.698 TL arasındadır; yaygın kullanılan 2,9 inç model yaklaşık 676 TL, 4,2 inç model yaklaşık 1.518 TL'dir (TY Bilgisayar, 2026). Küresel piyasada etiket başına maliyet 5–20 ABD doları, uçtan uca mağaza kurulumu ise 20.000–100.000+ ABD doları olarak raporlanmaktadır (Wang, 2025b).

Bu raporda modellenen 1.000 etiketlik bir pilot yatırımın toplam bütçesi yaklaşık 1,57 milyon TL'dir; bunun %77'si etiket donanımına gitmektedir. Üretim tarafında değer zinciri E Ink film, TFT arka panel, sürücü entegre devresi, kablosuz SoC, pil, gövde ve yazılımdan oluşur. Türkiye'de RF Paper (Konya) ve Softwise (İzmir) gibi firmalar yerli üretim ve yazılım iddiasıyla faaliyet göstermekte; yaygın model ise ithal edilen E Ink modüllerinin yerelde monte edilmesi, yazılım entegrasyonu ve saha kurulumudur (RF Paper, 2026a; Softwise, 2026).

Mevzuat açısından engel yoktur: Fiyat Etiketi Yönetmeliği'nin 5. maddesi etiketin "yazılı, dijital veya elektronik" olarak konulmasına açıkça izin verir; ancak zorunlu bilgiler ve okunabilirlik şartı değişmez (T.C. Resmî Gazete, 2014). 11 Ekim 2025 tarihli değişiklik, elektronik cihazla fiyat gösterimini tanımlamış ve indirimli satışlarda "önceki fiyat" süresini kısaltmıştır (T.C. Resmî Gazete, 2025).

**Öneri:** Geçiş düşünen firmalar tek mağazada 500–1.000 etiketlik bir pilotla başlamalı; fiyat doğruluğu, etiket değişim süresi, işçilik saati ve pil ömrü ölçülmeli; tedarikçi seçiminde protokol, yazılım bağımsızlığı ve yerel servis kapasitesi birlikte değerlendirilmelidir.

---

## 1. Giriş ve Yöntem

Bu rapor, masaüstü araştırma yöntemiyle hazırlanmıştır. Birincil kaynak olarak resmî mevzuat metinleri, şirket basın açıklamaları ve yayımlanmış fiyat listeleri; ikincil kaynak olarak sektör raporları ve uzman tedarikçi yayınları kullanılmıştır. Saha görüşmesi, tedarikçi teklifi veya birincil anket verisi toplanmamıştır. Bu nedenle maliyet rakamları liste fiyatıdır; proje bazlı iskontolar ve kur farkları nedeniyle nihai tekliflerde sapma görülebilir.

Raporun sınırlılığı, Türkiye'de ESL kullanan firmaların tam listesinin kamuya açık olmamasıdır. Migros dışındaki kullanıcılar büyük ölçüde tedarikçilerin referans sayfalarından ve sektör haberlerinden derlenmiştir. "Geçiş düşünen firmalar" ifadesi, kamuya açık bir niyet beyanına değil; mağaza sayısı, fiyat değişim sıklığı ve operasyonel yapıya dayanan segment değerlendirmesine işaret eder.

---

## 2. Dijital Fiyatlandırma Etiketi Nasıl Çalışır?

### 2.1 Üç katmanlı sistem mimarisi

ESL sistemi, birbirini tamamlayan üç bileşenden oluşur:

1. **Merkezi yönetim yazılımı (CMS):** Fiyat, ürün adı, birim fiyat, kampanya ve barkod/QR bilgilerinin tanımlandığı kontrol katmanıdır. ERP, POS ve stok sistemleriyle API, veritabanı veya dosya üzerinden entegre olur (Displaydata, 2025; RF Paper, 2026b).
2. **Baz istasyonu / gateway:** CMS'den gelen veriyi mağaza içindeki etiketlere kablosuz olarak dağıtır. Gateway sayısı mağaza büyüklüğü, raf yerleşimi ve sinyal engellerine göre belirlenir; tipik kapsama yarıçapı 25 metre olarak verilmektedir (Displaydata, 2025).
3. **Etiket:** E-kâğıt ekran, sürücü elektroniği, kablosuz modül, anten, pil ve gövdeden oluşan uç cihazdır. Her etiketin benzersiz bir kimliği vardır ve CMS'de ilgili ürünle eşleştirilir (Displaydata, 2025).

### 2.2 E-kâğıt teknolojisi ve enerji tüketimi

E Ink ekran, berrak bir sıvı içinde asılı duran, elektrik yüküyle hareket eden siyah ve beyaz pigment mikrokapüllerinden oluşur. Elektrik alanı uygulandığında parçacıklar yüzeye doğru hareket eder ve görüntü oluşur. Ekran **bistabildir**: görüntü, güç kesildikten sonra da kalır; enerji yalnızca içerik yenilenirken harcanır (Displaydata, 2025; Wang, 2025a).

Bu özellik, ESL'yi LCD'den ayıran temel avantajdır. E Ink, tipik olarak 5 yıla kadar pil ömrü, 180°'ye varan görüş açısı ve güçlü mağaza aydınlatması altında kâğıt benzeri okunabilirlik sunar (E Ink, 2026). Soğutucu ve dondurucu reyonlar için -25 °C'de çalışabilen Aurora serisi; promosyon vurgusu için siyah-beyaz-kırmızı-sarı renkli Spectra 3000/3100 serisi mevcuttur (E Ink, 2026). Yenileme süresi tam ekranda yaklaşık 0,5–2 saniyedir; bu nedenle saniyeler altı dinamik fiyatlandırma için uygun değildir (Wang, 2025a).

### 2.3 Haberleşme protokolleri

ESL'lerde farklı kablosuz protokoller kullanılır. Seçim; mağaza büyüklüğü, pil ömrü hedefi, güncelleme sıklığı ve mevcut ağ altyapısına göre yapılır.

**Tablo 1.** ESL sistemlerinde yaygın kablosuz protokollerin karşılaştırması

| Protokol | Tipik menzil | Enerji verimliliği | Güçlü yönü | Sınırlılığı |
|---|---|---|---|---|
| Sub-1 GHz RF | Mağaza geneli | Yüksek | Duvarlardan geçiş ve kapsama | Veri hızı düşük |
| 2,4 GHz tescilli | Mağaza geneli | Yüksek | Yaygın ekosistem, hızlı eşleştirme | Girişime duyarlı |
| Bluetooth LE (BLE) | ~100 m | Çok yüksek | Mevcut cihazlarla uyum, düşük maliyet | Küçük mağazada verimli |
| NFC | ~10 cm | Çok yüksek | Telefonla kurulum ve bakım | Toplu güncelleme yok |
| Wi-Fi | ~100 m | Düşük | Yüksek veri hızı | Pil ömrü kısa, ağ tıkanıklığı |

*Not.* Displaydata (2025) ve Wang (2025a) kaynaklarından derlenmiştir.

Piyasada en yaygın yaklaşım, mağaza genelinde 2,4 GHz tescilli protokol veya sub-1 GHz radyo; kurulum ve bakımda ise NFC'dir. BLE, özellikle küçük ve orta ölçekli mağazalarda altyapı maliyetini düşürür (Displaydata, 2025; elektroniketiket.org, 2026).

### 2.4 Veri akışı ve güncelleme

Tipik akış şöyledir:

1. ERP/POS'ta ürün fiyatı veya kampanya bilgisi değişir.
2. CMS bu değişikliği algılar veya planlanan zamanda tetikler.
3. CMS, etiket kimliğine göre yeni görüntüyü hazırlar ve gateway'e gönderir.
4. Gateway, radyo paketini ilgili etikete iletir.
5. Etiket ekranı yenilenir; işlem onayı ve pil durumu CMS'e geri bildirilir.
6. Hata durumunda etiket yeniden denenir; başarısız güncelleme raporlanır (Displaydata, 2025; Wang, 2025a).

Migros örneğinde bu akış, ürün menşei, içerik ve besin değerleri gibi ek bilgilerin de etikete taşınmasına imkân vermektedir. Şirket, merkezi güncellemelerde %100 doğruluk ve LED aydınlatma ile sipariş toplama desteği sağladığını açıklamıştır (Anadolu Ajansı, 2026).

### 2.5 Kurulum adımları

Kurulum genellikle mağaza kapanmadan, 4–6 adımda tamamlanır:

1. **Saha keşfi:** Raf yerleşimi, kat planı ve sinyal engelleri çıkarılır.
2. **Gateway planı:** Kapsama alanına göre gateway sayısı ve konumu belirlenir.
3. **Etiket montajı:** Raf profiline uygun klips, ray veya yapışkan aparatla etiketler yerleştirilir.
4. **Eşleştirme:** Her etiket, barkod/QR okutularak ilgili SKU ile eşleştirilir.
5. **Yazılım ve entegrasyon:** CMS kurulur; ERP/POS bağlantısı ve şablonlar yapılandırılır.
6. **Test ve devreye alma:** Toplu fiyat güncellemesi, kapsama testi ve hata kontrolü yapılır (Displaydata, 2025; RF Paper, 2026b).

---

## 3. Türkiye Pazarı: Kullanan Firmalar ve Geçiş Eğilimi

### 3.1 Migros: kamuya açık en olgun uygulama

Migros, ESL'yi Türkiye'de ilk kez hayata geçiren şirket olarak konumlanmaktadır. Şirketin Ar-Ge merkezi tarafından geliştirilen ve özgün sistem tasarımı tescillenen yerli çözüm, 816 mağazada aktiftir. Sistem; fiyat ve ürün bilgilerini merkezi olarak %100 doğrulukla güncelleme, menşe/içerik/besin değeri gösterme, LED ile sipariş toplama ve kampanya vurgulama gibi işlevler sunmaktadır (Anadolu Ajansı, 2026).

Migros'un toplam mağaza sayısı 12 Aralık 2026 itibarıyla 3.839'dur (Migros, 2026). Buna göre ESL penetrasyonu yaklaşık %21'dir. Bu oran, sistemin artık pilot aşamasını geçtiğini; ancak zincir genelinde tam yaygınlaşmanın henüz tamamlanmadığını gösterir.

### 3.2 Zincir marketlerde yaygınlaşma

Haziran 2026'da yayımlanan sektör haberleri, Türkiye genelindeki zincir marketlerde ESL kullanımının hızla yaygınlaştığını; fiyatların tek merkezden saniyeler içinde güncellenebildiğini aktarmaktadır (Bisektör, 2026; Evrensel, 2026). Aynı haberlerde, dinamik fiyatlandırmanın denetim ve şeffaflık açısından yeni tartışmalar doğurabileceği; fiyat değişikliklerinin tarih/saat kaydıyla tutulmasının önemli olabileceği vurgulanmaktadır (Bisektör, 2026).

Bu yaygınlaşma, tedarikçi tarafında da görülebilir: RF Paper'ın referans listesinde İTOPYA, OPET, Mado, D&P Perfumum ve çeşitli otel zincirleri yer almaktadır (RF Paper, 2026a). Ancak bu liste tedarikçinin kendi yayınıdır; bağımsız denetimden geçmemiştir.

### 3.3 Doğrulanmış ve bildirilen kurulumlar

**Tablo 2.** Türkiye'de ESL kullanımına dair kamuya açık kayıtlar

| Kurum | Sektör | Kapsam | Kaynak türü |
|---|---|---|---|
| Migros | Gıda perakendesi | 816 mağaza; yerli Ar-Ge, tescilli tasarım | Şirket açıklaması / AA |
| İTOPYA | Elektronik perakendesi | Tedarikçi referansı | Tedarikçi web sitesi |
| OPET | Akaryakıt / market | Tedarikçi referansı | Tedarikçi web sitesi |
| Mado | Kafe / gıda | Şube düzeyinde kullanım | Tedarikçi web sitesi |
| D&P Perfumum | Kozmetik | AVM mağazaları | Tedarikçi web sitesi |
| Otel zincirleri | Konaklama | Resepsiyon / bilgilendirme | Tedarikçi web sitesi |

*Not.* Migros verisi bağımsız haber ajansı kaynaklıdır; diğer satırlar RF Paper (2026a) referans listesine dayanır ve tedarikçi beyanıdır.

### 3.4 Geçiş düşünen firmalar için segment haritası

Türkiye'de ESL için en yüksek potansiyel; fiyat değişim sıklığı yüksek, SKU sayısı fazla ve mağaza içi işçilik maliyeti yüksek formatlardadır. Aşağıdaki tablo, kamuya açık veriler ve operasyonel özellikler üzerinden yapılan bir değerlendirmedir; şirketlerin niyet beyanı değildir.

**Tablo 3.** Segment bazında ESL uygunluk ve öncelik değerlendirmesi

| Segment | Tipik etiket | Uygunluk | Öncelik | Doğrulanmış durum |
|---|---|---|---|---|
| Ulusal zincir marketler | 2,9–4,2 inç | Çok yüksek | 1 | Migros aktif; diğerlerinde kamuya açık duyuru yok |
| Eczane / kozmetik | 1,54–2,9 inç | Yüksek | 2 | Tedarikçi referansları mevcut |
| Elektronik / yapı market | 4,2–7,5 inç | Yüksek | 2 | İTOPYA referansı |
| Akaryakıt marketleri | 2,9–4,2 inç | Orta-yüksek | 3 | OPET referansı |
| Otel / hastane / eğitim | 4,2–7,5 inç | Orta | 3 | Otel referansları |
| Depo / lojistik | 2,9–4,2 inç, LED'li | Orta | 4 | Sınırlı |

*Not.* Yazar değerlendirmesi; Migros (2026), Anadolu Ajansı (2026) ve RF Paper (2026a) verilerine dayanır.

Geçiş kararında dört soru belirleyicidir: (a) yılda kaç fiyat değişikliği yapılıyor, (b) bir etiket değişimi kaç dakika sürüyor, (c) mağaza başına kaç SKU var, (d) ERP/POS verisi etiket şablonunu besleyecek olgunlukta mı? Fiyat değişimi seyrek ve işçilik maliyeti düşükse, ESL'nin geri dönüşü uzar.

---

## 4. Maliyet Analizi

### 4.1 Maliyet kalemleri

ESL yatırımı altı kalemden oluşur:

1. **Etiket donanımı:** Adet × birim fiyat; boyut, renk, NFC ve LED özelliğine göre değişir.
2. **Gateway ve ağ:** Mağaza başına cihaz sayısı; güç ve ağ bağlantısı.
3. **Montaj aksesuarları:** Raf profiline uygun klips, ray, stand ve koruyucu kasa.
4. **Kurulum ve entegrasyon:** Saha keşfi, montaj, eşleştirme, ERP/POS bağlantısı, eğitim.
5. **Yazılım:** Tek seferlik lisans veya aylık/yıllık bulut aboneliği.
6. **Bakım:** Pil değişimi, arıza, yedek etiket ve destek (FI Teknoloji, 2026; ESLink Technologies, 2026).

### 4.2 Türkiye'de birim fiyatlar

**Tablo 4.** Boyuta göre elektronik raf etiketi liste fiyatları (Aralık 2026)

| Ekran boyutu | Liste fiyatı (TL, KDV dahil) | Tipik kullanım |
|---|---:|---|
| 2,9 inç | 675,89 | Standart market rafı |
| 3,5 inç | 909,57 | Raf kenarı, geniş ürün adı |
| 4,2 inç | 1.517,99 | Detaylı ürün bilgisi, QR |
| 5,8 inç | 2.930,48 | Reyon, promosyon |
| 7,5 inç | 3.457,95 | Endekap, büyük format |

*Not.* TY Bilgisayar (2026) RF Paper ürünleri liste fiyatları. Tüm boyutlarda aralık 469–13.698 TL'dir; proje bazlı iskonto uygulanabilir.

![Şekil 1. Türkiye'de elektronik raf etiketi liste fiyatları](assets/fig1_fiyatlar.svg)

*Şekil 1.* Türkiye'de elektronik raf etiketi liste fiyatları. Kaynak: TY Bilgisayar (2026).

Küresel karşılaştırma için etiket başına 5–20 ABD doları, tam mağaza kurulumu için 20.000–100.000+ ABD doları aralığı raporlanmaktadır (Wang, 2025b). Gateway birim maliyeti yaklaşık 250 ABD doları; 10.000 metrekarelik bir mağaza için yaklaşık 8 gateway öngörülmektedir (Wang, 2025b). Yazılım tarafında yıllık 10.000–50.000 ABD doları lisans veya aylık 200–500 ABD doları SaaS modeli yaygındır (Wang, 2025b).

### 4.3 1.000 etiketlik pilot bütçesi

Aşağıdaki model, 600 adet 2,9 inç, 300 adet 4,2 inç ve 100 adet 7,5 inç etiketten oluşan bir mağaza varsayımına dayanır. Gateway, montaj, kurulum ve yazılım kalemleri sektör ortalamalarından türetilmiş **varsayımlardır**; teklif aşamasında doğrulanmalıdır.

**Tablo 5.** 1.000 etiketlik pilot yatırım bütçesi (TL)

| Kalem | Hesap | Tutar (TL) | Pay |
|---|---|---:|---:|
| Etiket donanımı | 600×675,89 + 300×1.517,99 + 100×3.457,95 | 1.206.726 | %77,0 |
| Gateway | 4 × 12.750 | 51.000 | %3,3 |
| Montaj aksesuarları | 1.000 × 60 | 60.000 | %3,8 |
| Kurulum ve ERP entegrasyonu | Tek seferlik | 150.000 | %9,6 |
| Yazılım (5 yıl) | 12.000 × 5 | 60.000 | %3,8 |
| Pil ve yedek etiket | Yıl 4 | 40.000 | %2,6 |
| **Toplam** |  | **1.567.726** | **%100** |

*Not.* Yazar modeli. Etiket fiyatları TY Bilgisayar (2026); gateway için 250 ABD doları × 51 TL kuru; montaj, kurulum ve yazılım varsayımdır. Etiket başına ortalama toplam maliyet ≈ 1.568 TL'dir.

![Şekil 2. 1.000 etiketlik pilot yatırım bütçesi dağılımı](assets/fig3_butce.svg)

*Şekil 2.* 1.000 etiketlik pilot yatırım bütçesi dağılımı. Kaynak: Yazar modeli; etiket fiyatları TY Bilgisayar (2026).

Bütçenin %77'sinin etiket donanımına gitmesi, ölçek ekonomisinin önemini gösterir. 5.000+ adet siparişlerde %15–25 iskonto mümkündür (ESLink Technologies, 2026). Buna karşılık gateway, montaj ve kurulum kalemleri mağaza sayısı arttıkça etiket başına maliyette görece düşer.

### 4.4 Geri dönüş süresi

Tedarikçi yayınları orta ölçekli bir markette 12–18 ay, büyük zincirlerde 8–12 ay geri dönüş öngörmektedir (ESLink Technologies, 2026; Softwise, 2026). Bağımsız olmayan bu beyanlar, fiyat değişim sıklığı ve işçilik maliyeti yüksek olduğunda gerçekçidir. Daha temkinli bir çerçeve, tam otomasyon ve ERP entegrasyonu sağlanmış mağazalarda 1–3 yıl geri dönüş öngörür (Wang, 2025b).

Geri dönüş hesabında üç değişken kritiktir:

- **Fiyat değişim sıklığı:** Yılda 12 kez etiket değiştiren bir mağaza ile 100 kez değiştiren mağaza arasında işçilik tasarrufu 8 kata kadar fark eder.
- **İşçilik maliyeti:** Etiket değişiminin saatlik maliyeti; vardiya içi kesintiler ve hata düzeltme süresi dahil edilmelidir.
- **Fiyat hatası maliyeti:** Raf-kasa uyumsuzluğu; ceza, iade ve müşteri kaybı açısından ölçülmelidir.

### 4.5 Gizli ve dönemsel maliyetler

Teklif karşılaştırmasında sık gözden kaçan kalemler şunlardır: raf profiline özel aparatlar, ek gateway ve kablolama, ERP/POS entegrasyon geliştirmesi, şablon tasarımı, personel eğitimi, pil değişimi, yedek etiket stoğu, yazılım yenileme bedeli ve saha ziyareti giderleri (FI Teknoloji, 2026). Bu kalemler, ilk 12 ay bütçesini görünür liste fiyatının %15–30 üzerine çıkarabilir.

---

## 5. Dijital Fiyat Etiketi Nasıl Üretilir?

### 5.1 Değer zinciri

Bir ESL etiketinin üretimi, üç ayrı sanayi katmanını birleştirir:

1. **Görüntü katmanı:** E Ink filmi (mikrokapül/pigment) ve TFT arka panel. Bu katman, küresel ölçekte E Ink Holdings ve lisanslı üreticiler tarafından sağlanır (E Ink, 2026; Wang, 2025a).
2. **Elektronik katman:** Sürücü entegre devresi, kablosuz SoC/MCU, güç yönetimi, PCB, anten ve pil.
3. **Montaj ve yazılım katmanı:** Gövde, cam/plastik ön yüz, montaj klipsi, firmware, güvenlik anahtarları, test ve paketleme.

### 5.2 Üretim adımları

Tipik bir üretim hattı şu sırayı izler:

1. **E Ink film üretimi:** Mikrokapüller veya Microcup yapısı, film üzerine kaplanır; renkli versiyonlarda ek pigment katmanları eklenir.
2. **TFT arka panel:** Segmentli veya aktif matris panel üretilir; cam ya da esnek substrat kullanılır.
3. **Modül lamine ve bonding:** E Ink film, TFT panel ile lamine edilir; sürücü IC, COG/FPC yöntemiyle bağlanır.
4. **PCB montajı (SMT):** Kablosuz SoC, flash bellek, güç yönetimi ve anten PCB üzerine yerleştirilir; reflow lehimleme yapılır.
5. **Firmware ve kimlik:** Etiket yazılımı yüklenir; benzersiz MAC/ID, şifreleme anahtarı ve ürün kimliği atanır.
6. **Gövde montajı:** Pil (CR2450/CR2477), ekran modülü, PCB ve montaj aparatı gövdeye monte edilir; IP54/IP68 koruma sağlanır.
7. **Test ve paketleme:** Ekran testi, RF menzil testi, pil ölçümü, yaşlandırma ve kutu paketleme yapılır (Wang, 2025a; E Ink, 2026).

### 5.3 Temel bileşenler (BOM)

**Tablo 6.** Elektronik raf etiketi bileşenleri ve tedarik yapısı

| Bileşen | İşlev | Tipik tedarik yapısı |
|---|---|---|
| E Ink film | Görüntü oluşturma | E Ink Holdings ve lisanslı film üreticileri |
| TFT arka panel | Piksel sürme | Asya merkezli panel üreticileri |
| Sürücü IC | Ekran sürücüsü | COG/FPC bonding |
| Kablosuz SoC/MCU | 2,4 GHz / BLE / sub-1 GHz | Küresel ve Çinli yarı iletken firmaları |
| Güç yönetimi + pil | 5–10 yıl çalışma | CR2450/CR2477, düşük sıcaklık versiyonları |
| PCB + anten | Haberleşme | 2–4 katmanlı PCB, yerel/Asya montaj |
| Gövde + aparat | Koruma ve montaj | ABS/PC enjeksiyon, IP54/IP68 |
| Firmware + güvenlik | Güncelleme, AES, kimlik doğrulama | Etiket üreticisi / yazılım ekibi |
| Test | Kalite güvencesi | RF, ekran, pil, yaşlandırma |

*Not.* E Ink (2026), Wang (2025a) ve Displaydata (2025) kaynaklarından derlenmiştir.

### 5.4 Türkiye'de üretim ve montaj

Türkiye'de ESL alanında faaliyet gösteren yerli firmalar, ağırlıklı olarak yazılım, montaj, entegrasyon ve saha hizmeti sunmaktadır:

- **RF Paper (Konya):** Kendisini "Türkiye'nin lider elektronik raf etiketi üreticisi" olarak konumlandırmakta; 1,54–7,5 inç aralığında ürünler, demo kitleri ve montaj aksesuarları sunmaktadır (RF Paper, 2026a).
- **Softwise (İzmir, DEPARK):** Yerli ESL üretimi ve satışı yaptığını; 2,4 GHz protokolü, ERP/POS entegrasyonu ve 5–10 yıl pil ömrü sunduğunu belirtmektedir (Softwise, 2026).
- **Ntag:** "Yerli ve milli üretim" vurgusuyla market, eczane ve mağaza çözümleri sunmaktadır (Ntag, 2026).

Bu beyanlar tedarikçi kaynaklıdır. E Ink film ve TFT panel gibi kritik bileşenlerin küresel tedarik zincirine bağlı olduğu; Türkiye'deki katma değerin çoğunlukla PCB montajı, gövde, firmware, yazılım ve entegrasyonda yoğunlaştığı değerlendirilmektedir. Yerli üretim iddiasının doğrulanması için tedarikçiden BOM, menşe beyanı ve üretim yeri belgesi istenmelidir.

### 5.5 Üretimde kritik parametreler

Kaliteyi belirleyen başlıca parametreler: pil ömrü (güncelleme sıklığına bağlı), RF anten kazancı ve kapsama, ekran yenileme süresi, düşük sıcaklık performansı, IP koruma sınıfı, ESD dayanımı, firmware güncelleme güvenliği ve etiket kimliğinin değiştirilemezliğidir. Özellikle soğuk zincirde -25 °C, açık alanda UV ve nem dayanımı ayrıca test edilmelidir (E Ink, 2026).

---

## 6. Pazar Büyüklüğü ve Rekabet

Küresel ESL pazarı 2025'te yaklaşık 1,97 milyar ABD doları büyüklüğe ulaşmış; 2030'a kadar yıllık %13,9 bileşik büyümeyle 3,78 milyar ABD dolarına ulaşması öngörülmektedir (Mordor Intelligence, 2025). Pazarın itici güçleri; perakendede fiyat doğruluğu, işçilik maliyeti, dinamik fiyatlandırma ve mağaza içi dijitalleşmedir.

![Şekil 3. Küresel elektronik raf etiketi pazar büyüklüğü](assets/fig2_pazar.svg)

*Şekil 3.* Küresel elektronik raf etiketi pazar büyüklüğü. Kaynak: Mordor Intelligence (2025).

Pazarın lider oyuncuları arasında Hanshow, Pricer, SoluM, VusionGroup (SES-imagotag), DIGI, Displaydata ve Opticon yer alır. VusionGroup, 2025'te 1,527 milyar avro gelir elde etmiş; gelirini bir önceki yıla göre %51 artırmıştır. Şirket, Walmart supercenter'larda EdgeSense yaygınlaştırmasını ve Carrefour (Fransa), DM (Almanya) gibi perakendecilerle Avrupa projelerini duyurmuştur (Vusion, 2026). Bu ölçek, ESL'nin küresel perakendede ana akım hale geldiğini gösterir.

**Tablo 7.** Önde gelen ESL tedarikçileri ve Türkiye erişimi

| Tedarikçi | Ülke | Protokol | Türkiye erişimi |
|---|---|---|---|
| Hanshow | Çin | HiLPC + BLE | Distribütör ve entegratörler |
| Pricer | İsveç | IR + radyo hibrit | Yetkili çözüm ortakları |
| SoluM | Güney Kore | 2,4 GHz + NFC | Bölgesel distribütörler |
| VusionGroup | Fransa | 2,4 GHz + BLE | Yerel entegratörler |
| DIGI | Japonya | 2,4 GHz | DIGI Türkiye (İstanbul) |
| Displaydata | Birleşik Krallık | 2,4 GHz mesh | Proje bazlı entegratör |
| ZKONG | Çin | BLE 5.0 | Türkçe site; net partner yok |
| RF Paper | Türkiye | 2,4 GHz | Doğrudan satış |
| Softwise | Türkiye | 2,4 GHz | Doğrudan satış |

*Not.* elektroniketiket.org (2026) marka profilleri ve şirket web sitelerinden derlenmiştir.

---

## 7. Mevzuat ve Uyum

### 7.1 Yasal dayanak

Fiyat etiketi, 6502 sayılı Tüketicinin Korunması Hakkında Kanun'un 54. maddesine dayanan Fiyat Etiketi Yönetmeliği ile düzenlenir. Yönetmelik 28 Haziran 2014 tarihli Resmî Gazete'de yayımlanmış ve çeşitli tarihlerde değiştirilmiştir (T.C. Resmî Gazete, 2014).

Yönetmeliğin 5. maddesi, satıcının perakende satışa arz edilen malın veya ambalajının üzerine "kolaylıkla görülebilir ve okunabilir şekilde yazılı, dijital veya elektronik etiket" koymasını düzenler (T.C. Resmî Gazete, 2014). Bu hüküm, ESL kullanımını açıkça serbest bırakır; ayrı bir izin veya bildirim gerekmez (eslturk, 2026).

11 Ekim 2025 tarihli değişiklikle (RG 33044) elektronik cihazla fiyat gösterimi tanımlanmış; kitap, dergi ve gazete gibi ürünlerde elektronik cihaz kullanımına ilişkin hüküm eklenmiş ve indirimli satışlarda "önceki fiyat" süresi kısaltılmıştır (T.C. Resmî Gazete, 2025; T.C. Ticaret Bakanlığı, 2025). Bu değişiklik, dijital fiyat gösteriminin hukuki çerçevesini güçlendirmiştir.

### 7.2 Etikette bulunması zorunlu bilgiler

ESL kullanılsa da etiket içeriği değişmez. Zorunlu bilgiler şunlardır:

- Malın üretim yeri,
- Ayırt edici özelliği,
- Tüm vergiler dahil satış fiyatı,
- Birim fiyat,
- Satış ve birim fiyatın uygulanmaya başladığı tarih,
- Türkiye'de üretilen mallarda yerli üretim logosu (T.C. Ticaret Bakanlığı, 2025; eslturk, 2026).

### 7.3 Uyum riskleri ve öneriler

En yaygın uyum riski, küçük ekranda zorunlu bilgileri sığdırmak için punto küçültmektir. Yönetmelik "kolaylıkla görülebilir ve okunabilir" şartını aradığından, bu durum denetimde sorun yaratabilir (eslturk, 2026). Diğer riskler: indirimli fiyatın ve önceki fiyatın doğru gösterilmemesi, birim fiyatın eksik bırakılması, ekran arızası nedeniyle fiyatın görünmemesi ve fiyat değişikliklerinin kayıt altına alınmamasıdır.

Öneriler:

1. Etiket şablonunu hukuk/uyum birimine onaylatın.
2. Zorunlu alanları şablonun sabit bölgelerine yerleştirin; punto alt sınırını tanımlayın.
3. Fiyat değişikliklerini tarih/saat damgasıyla loglayın; denetim için saklayın.
4. Ekran arızası durumunda yedek kâğıt etiket prosedürü tanımlayın.
5. İndirimli satışlarda "önceki fiyat" ve süre kurallarını yazılım kuralına bağlayın.

---

## 8. Riskler ve Kritik Başarı Faktörleri

**Tablo 8.** ESL geçişinde başlıca riskler ve azaltım önlemleri

| Risk | Etki | Azaltım |
|---|---|---|
| Döviz kuru ve ithal modül maliyeti | Yüksek | Yerli tedarikçi, uzun vadeli fiyat kilidi, TL bazlı sözleşme |
| Tedarikçi kilidi (vendor lock-in) | Yüksek | Açık API, veri sahipliği, çoklu tedarikçi |
| RF kapsama ve girişim | Orta | Saha keşfi, ek gateway, kanal planlaması |
| Pil ömrü ve bakım | Orta | Güncelleme sıklığını optimize etme, yedek pil stoku |
| ERP/POS entegrasyonu | Yüksek | Veri modeli hazırlığı, pilot entegrasyon, test |
| Mevzuat ve denetim | Orta | Şablon onayı, loglama, okunabilirlik testi |
| Siber güvenlik / fiyat manipülasyonu | Yüksek | AES, karşılıklı kimlik doğrulama, rol bazlı erişim |
| E-atık ve çevresel etki | Düşük-orta | Geri dönüşüm, pil toplama, uzun ömürlü donanım |
| Pilotun ölçeksiz kalması | Orta | Net KPI, mağaza seçimi, değişim yönetimi |

*Not.* Yazar değerlendirmesi; Wang (2025a), FI Teknoloji (2026) ve eslturk (2026) kaynaklarına dayanır.

Kritik başarı faktörleri: üst yönetim sponsoru, net ROI hedefi, mağaza operasyon ekibinin sürece erken dahil edilmesi, veri kalitesi, tedarikçi SLA'sı ve pilot sonrası ölçekleme planıdır.

---

## 9. Sonuç ve Öneriler

Türkiye'de dijital fiyatlandırma etiketi pazarı, Migros'un 816 mağazalık uygulamasıyla olgunlaşma aşamasına girmiştir. Zincir marketlerde yaygınlaşma eğilimi güçlüdür; ancak Migros dışındaki büyük zincirlerin kamuya açık yatırım duyuruları sınırlıdır. Bu durum, önümüzdeki 12–24 ayda rekabetçi bir yatırım dalgası için alan olduğunu gösterir.

Maliyet tarafında etiket donanımı toplam bütçenin yaklaşık dörtte üçünü oluşturur. 1.000 etiketlik bir pilotun 1,5–1,7 milyon TL bandında kurulabileceği; proje iskontosu ve mağaza yapısına göre bu tutarın değişebileceği değerlendirilmektedir. Geri dönüş süresi, fiyat değişim sıklığı ve işçilik maliyetine bağlı olarak 1–3 yıl aralığındadır; tedarikçilerin 8–18 ay beyanları iyimser senaryo olarak okunmalıdır.

Üretim tarafında Türkiye, E Ink film ve TFT panel gibi kritik bileşenlerde dışa bağımlıdır; yerel katma değer montaj, gövde, firmware, yazılım ve entegrasyonda yoğunlaşmaktadır. Yerli üretim iddiasında bulunan tedarikçilerden BOM ve menşe belgesi istenmesi, satın alma kararının sağlamlığı için gereklidir.

**Uygulama yol haritası:**

1. **Faz 1 – Pilot (0–3 ay):** Tek mağaza, 500–1.000 etiket, iki tedarikçiyle paralı pilot. KPI: fiyat doğruluğu, etiket değişim süresi, işçilik saati, arıza oranı, pil tüketimi.
2. **Faz 2 – Ölçekleme (3–9 ay):** 10 mağaza, ERP/POS tam entegrasyonu, merkezi şablon yönetimi, tedarikçi SLA'sı.
3. **Faz 3 – Zincir (9–18 ay):** Mağaza segmentasyonuna göre boyut karması, yıllık iskonto müzakeresi, yedek parça ve servis ağı.

**Tedarikçi RFP'sinde sorulması gerekenler:** Protokol ve kapsama garanti, API açıklığı, veri sahipliği, pil ömrü test raporu, -25 °C sertifikası, IP sınıfı, yerel servis müdahale süresi, yazılım yenileme bedeli, eğitim kapsamı ve referans mağaza ziyareti.

---

## Kaynakça

Anadolu Ajansı. (2026, 20 Nisan). *Migros Jet Kasa ve elektronik raf etiketiyle mağaza içi operasyonlarını sadeleştiriyor*. https://www.aa.com.tr/tr/isdunyasi/genel/migros-jet-kasa-ve-elektronik-raf-etiketiyle-magaza-ici-operasyonlarini-sadelestiriyor/701773

Bisektör. (2026, 22 Haziran). *Elektronik raf etiketleriyle marketlerde anlık fiyat güncelleme dönemi*. https://www.bisektor.com/elektronik-raf-etiketleri/

Displaydata. (2025, 10 Mart). *How do electronic shelf labels work? Technology behind ESLs*. https://www.displaydata.com/2025/03/10/how-do-electronic-shelf-labels-work/

E Ink. (2026). *Electronic shelf label*. https://www.eink.com/application/detail/ESL

elektroniketiket.org. (2026). *Markalar — ESL üreticileri — Elektronik fiyat etiketleri*. https://elektroniketiket.org/markalar

ESLink Technologies. (2026, Haziran). *Elektronik raf etiketi fiyatları 2026*. https://www.eslinktechnologies.com/tr/rehber/esl-fiyatlari-2026

eslturk. (2026, 13 Ağustos). *Fiyat Etiketi Yönetmeliği'ne göre elektronik raf etiketi*. https://eslturk.com/blog/fiyat-etiketi-yonetmeligi-elektronik-etiket

Evrensel. (2026, 19 Haziran). *Zincir marketlerde yeni dönem: Fiyatlar saniyeler içinde zamlanacak*. https://www.evrensel.net/haber/5988912/zincir-marketlerde-yeni-donem-fiyatlar-saniyeler-icinde-zamlanacak

FI Teknoloji. (2026). *Elektronik raf etiketi fiyatları ve maliyet rehberi*. https://fiteknoloji.com/elektronik-raf-etiketi-fiyatlari.html

Migros. (2026). *Markalarımız*. https://www.migroskurumsal.com/hakkimizda/markalarimiz

Mordor Intelligence. (2025). *Electronic shelf labels market size, share & 2030 growth trends report*. https://www.mordorintelligence.com/industry-reports/electronic-shelf-labels-market

Ntag. (2026). *Elektronik raf etiketi çözümleri*. https://ntag.tr/

RF Paper. (2026a). *Hakkımızda*. https://rf-paper.com/tr/hakkimizda/

RF Paper. (2026b). *Nasıl çalışır?* https://rf-paper.com/tr/sikca-sorulanlar/

Softwise. (2026). *Yerli elektronik raf etiketi (ESL)*. https://www.softwise.com.tr/tr/urunler/elektronik-raf-etiketi-esl/

T.C. Resmî Gazete. (2014, 28 Haziran). *Fiyat Etiketi Yönetmeliği* (No. 29044). https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=19819&MevzuatTur=7&MevzuatTertip=5

T.C. Resmî Gazete. (2025, 11 Ekim). *Fiyat Etiketi Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik* (No. 33044). https://www.resmigazete.gov.tr/eskiler/2025/10/20251011-6.htm

T.C. Ticaret Bakanlığı. (2025, 17 Temmuz). *Ticaret Bakanlığı Fiyat Etiketi Yönetmeliği'nde tüketici lehine yeni düzenlemeleri hayata geçiriyor*. https://ticaret.gov.tr/haberler/ticaret-bakanligi-fiyat-etiketi-yonetmeliginde-tuketici-lehine-yeni-duzenlemeleri-hayata-geciriyor

TY Bilgisayar. (2026). *Elektronik raf etiketleri*. https://tybilgisayar.com/kategori/elektronik-raf-etiketleri

Vusion. (2026, 26 Şubat). *Vusion 2025 annual results: Strong growth in revenue and profitability*. https://www.vusion.com/newsroom/vusion-2025-annual-results-strong-growth-revenue-and-profitability

Wang, P. (2025a, 18 Haziran). *Technical analysis of electronic shelf labels (ESL): Architecture, key components, and innovation*. AI Eink Smart Blog. https://blog.aieinksmart.com/technical-analysis-of-electronic-shelf-labels-esl-architecture-key-components-and-innovation/

Wang, P. (2025b, 1 Aralık). *The real cost of electronic shelf labels in 2025*. AI Eink Smart Blog. https://blog.aieinksmart.com/real-cost-of-electronic-shelf-labels/
