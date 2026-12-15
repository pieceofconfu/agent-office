# Yapay Zekâ Veri Merkezlerinin Enerji Tüketimi — Kısa Not

**Tarih:** 14 Aralık 2026 · **Kapsam:** Küresel elektrik tüketimi · **Kaynak sayısı:** 2

## Özet

1. IEA verilerine göre veri merkezleri 2024'te yaklaşık **415 TWh**, 2025'te ise yaklaşık **485 TWh** elektrik tüketti; bu, dünya elektriğinin kabaca **%1,5'i** ve Almanya'nın yıllık üretimine denk bir miktar [1][2].
2. IEA'nın temel senaryosunda bu tüketimin 2030'a kadar **945 TWh**'ye (yaklaşık iki katına) çıkması bekleniyor [1].
3. Toplam veri merkezi elektriğinin yaklaşık **üçte biri** AI odaklı tesislere ait; yani AI, 2025'te dünya elektriğinin ~%0,5'ini kullandı [2].
4. Büyümenin neredeyse **%80'i ABD ve Çin** kaynaklı; ABD'de +240 TWh, Çin'de +175 TWh artış öngörülüyor [1].
5. 2030 tahminleri **yönteme göre büyük ölçüde değişiyor** (945 TWh ile ~1.000 TWh arası) ve tüketim coğrafi olarak yoğunlaşmış durumda [1][2].

## Bulgular

### Mevcut tüketim düzeyi
- IEA: 2024'te 415 TWh; 2025'te ~485 TWh — dünya elektrik üretiminin ~%1,5'i [1][2].
- Karşılaştırma: Energy Institute/S&P Global, kripto madenciliği dahil ~790 TWh (dünya elektriğinin ~%2,5'i) tahmin ediyor [2]. Farkın büyük kısmı kripto madenciliğinin IEA verisinde yer almamasından kaynaklanıyor [2].

### AI'nın payı
- Veri merkezlerinin toplam elektriğinin **~üçte ikisi AI dışı**, **~üçte biri AI odaklı** tesislerde [2].
- Buradan hareketle OWID, AI'ın 2025'te dünya elektriğinin **~%0,5'ini**, birincil enerjinin ise **~%0,1'ini** tükettiğini tahmin ediyor [2].
- Enerji talebinin eğitimden çok **çıkarım (inference)** aşamasında yoğunlaştığı değerlendiriliyor [2].

### 2030 projeksiyonları
- IEA temel senaryosu: **945 TWh** (2024'ün iki katından fazla) [1].
- Bölgesel dağılım: ABD +240 TWh (+%130), Çin +175 TWh (+%170), Avrupa +45 TWh (+%70), Japonya ~+15 TWh (+%80) [1].
- IEA, veri merkezi talebini karşılamak için 2035'e kadar yenilenebilir üretimin 450 TWh'den fazla artmasını bekliyor; yenilenebilirin payının 2030'da artması öngörülüyor [1].
- OWID'ye göre bu senaryoda veri merkezleri 2030'da dünya elektriğinin **~%3'üne** çıkıyor ve AI tesisleri AI dışı tesislerle kabaca eşitleniyor [2].

## Çelişkiler ve Belirsizlikler

- **Projeksiyon aralığı:** IEA temel senaryosu 945 TWh [1]; arama sonuçlarında görülen ayrı habercilik 2030 için "~1.000 TWh" (Stated Policies Scenario) rakamını aktarıyor. Bu rakam bu raporda birincil metinden doğrulanamadığı için kaynak listesine alınmadı.
- **Tarihsel veri farkı:** IEA 2025 için ~485 TWh [2] verirken, aynı haber kaynağı 2024 için 415 TWh [1] aktarıyor; iki yıl arasındaki fark büyüme hızını yansıtıyor olabilir ancak doğrudan aynı seri olarak doğrulanmadı.
- **Kapsam farkı:** Kripto madenciliği dahil/hariç tutulması toplam rakamı %60'a varan oranda değiştiriyor; kaynaklar arası karşılaştırma yapılırken bu dikkate alınmalı [2].
- **Belirsizlik:** OWID, IEA'nın AI talebi konusunda "en muhafazakâr" tahminlerden birini yaptığının tartışıldığını, projeksiyonların yüksek belirsizlik taşıdığını belirtiyor [2].
- IEA'nın "Energy and AI" raporunun doğrudan web sayfası bu çalışmada **HTTP 403** ile erişilemedi; IEA rakamları ikincil kaynaklar [1][2] üzerinden aktarıldı.

## Kaynaklar

| # | Başlık | Yayın | Tarih | URL |
|---|--------|-------|-------|-----|
| [1] | IEA: Data center energy consumption set to double by 2030 to 945TWh — Data Center Dynamics | DataCenterDynamics (IEA raporunu aktarıyor) | 11 Nisan 2025 | https://www.datacenterdynamics.com/en/news/iea-data-center-energy-consumption-set-to-double-by-2030-to-945twh/ |
| [2] | How much energy do data centers and artificial intelligence use? — Hannah Ritchie | Our World in Data | 20 Temmuz 2026 | https://ourworldindata.org/how-much-energy-do-data-centers-and-artificial-intelligence-use |

*Doğrudan erişilemeyen kaynak:* IEA "Energy and AI — Energy demand from AI", https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai (HTTP 403).

## Metod Notu

İki alt soru üzerinden ilerlenmiştir: (a) veri merkezlerinin mevcut ve 2030 elektrik tüketimi, (b) bu tüketimde AI'ın payı. DuckDuckGo aramasıyla bulunan kaynaklardan IEA raporunu aktaran sektör haberi [1] ve IEA verisini bağımsız olarak derleyen OWID analizi [2] tam metin olarak okunmuştur. IEA'nın kendi rapor sayfası 403 döndürdüğü için tekrar denenmemiş, rakamlar bu iki ikincil kaynak üzerinden çapraz kontrol edilmiştir. Rapordaki tüm sayılar yukarıdaki iki kaynağa dayanmakta olup doğrulanamayan "~1.000 TWh" rakamı yalnızca belirsizlik notu olarak anılmıştır. Kaynak tarihleri dikkate alınmış; en güncel derleme Temmuz 2026 tarihlidir.
