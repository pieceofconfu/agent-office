<img width="1431" height="840" alt="image" src="https://github.com/user-attachments/assets/09d7a8d0-5fcb-40fe-aa50-dc78ccbb13f3" /># Ajan Ofisi Studio

Python tabanlı, **2.5D izometrik görselleştirmeli** ve **Tek Otorite Planlama Ajanı** yönetiminde çalışan modüler çoklu-ajan ofis ve pipeline uygulaması.

<img width="1431" height="840" alt="image" src="https://github.com/user-attachments/assets/edebe9af-f134-4ceb-a25c-f90cd3256e02" />


## Pipeline Mimarisi ve Yönetim İlkeleri

Akış: **`Prompt → Planlama Ajanı (Tek Otorite) → Seçilen Ajanlar → Test & Uyum → (Sapma varsa Planlama Revizyonu) → Açıklama (Gerekliyse) → Çıktı`**

1. **Tek Otorite Planlama Ajanı:** Hiçbir ajan kapsam genişletmez veya kendiliğinden iş başlatmaz; tüm aşama seçimi ve görev talimatları Planlama Ajanı'ndan çıkar.
2. **İhtiyaca Göre Aşama Seçimi:** Planlama Ajanı başlangıç dokümantasyonunu üretir ve yalnızca gerekli ajanları seçer; atlanan aşamaların gerekçesini kaydeder.
3. **Hata ve Sapmalarda Planlama'ya Danışma:** Test Ajanı başlangıç dokümantasyonundan sapma veya hata bulduğunda doğrudan yama yapmaz; bulguları Planlama Ajanı'na iletir (`test → planlama`) ve yalnızca Planlama'nın onayladığı aşamalar yeniden çalıştırılır (sonsuz döngüye karşı `max_revisions` korumalı).

### Ofisteki Ajan Rolleri
- **Planlama Ajanı (`planlama`):** Giriş dokümantasyonu, aşama seçimi, kök neden ve revizyon kararları.
- **Araştırma Ajanı (`arastirma`):** Sağlayıcıdan bağımsız canlı web araması + sayfa okuması (`core/web_research.py`) ve kaynaklı rapor.
- **Çözümleme Ajanı (`cozumleme`):** Mimari kararlar ve Backend/Frontend görev sözleşmeleri.
- **Backend Kodlama (`kodlama_backend`) & Frontend Kodlama (`kodlama_frontend`):** Sözleşmeye bağlı, paralel çalışabilen kodlama uzmanları.
- **Sadeleştirme Ajanı (`sadelestirme`):** Ölü kod, tekrar ve "slop" temizliği (davranışı bozmadan).
- **Test Ajanı (`test`):** İlk dokümantasyonla uyum ve kabul ölçütü doğrulaması (`PASS` / `FAIL`).
- **Açıklama Ajanı (`aciklama`):** Testler geçtikten sonra (Planlama Ajanı gerekli gördüğünde) yapılanları, değişen dosyaları ve kilit kod akışını 4 net başlıkta özetler; kod değiştirmez, kapsam genişletmez.
- **Editör Ajanı (`editor`):** Bağımsız Türkçe metin düzenleme ve özetleme uzmanı.

## Örnek Senaryolar

### 1. Tam Uygulama: Etiket Yazma ve Basma Uygulaması
- **Planlama Ajanı:** Donanım (termal yazıcı ZPL/TSPL/PDF), arayüz önizleme ve doğrulama gereksinimlerini belirleyip tüm aşamaları seçer:
  `arastirma → cozumleme → (kodlama_backend || kodlama_frontend) → sadelestirme → test → aciklama`.
- **Hata/Revizyon Senaryosu:** Test Ajanı geçersiz boyut veya yazıcı hata yönetiminde sapma tespit ederse `FAIL` raporuyla Planlama Ajanı'na döner; Planlama yalnızca `kodlama_backend → sadelestirme → test` revizyon turunu onaylar (araştırma ve çözümlemeyi gereksiz yere tekrarlamaz).
- Demo modunda bu döngüyü canlı izlemek için prompta `"hata senaryosu"` ekleyebilirsin (ör. `Etiket yazma ve basma uygulaması - hata senaryosu`).

### 2. Küçük Düzeltme: Buton Rengi / Metin Güncellemesi
- **Planlama Ajanı:** `arastirma`, `cozumleme`, `kodlama_backend` ve `aciklama` aşamalarını gerekçeli olarak **atlar**; yalnızca `kodlama_frontend → sadelestirme → test` çalıştırır.

## Çalıştırma ve Test

```powershell
cd D:\Projects\ajan-ofisi-studio
python app.py
```

- Tarayıcıda `http://127.0.0.1:8765` açılır.
- Alt çubukta varsayılan hedef **Zincir (Planlama Otoritesi)** seçilidir; prompt yazıp **Gönder** dediğinde tüm akış 2.5D ofiste masadan masaya uçan 3D görev küpleriyle canlı izlenir.
- Canlı LLM için sağ üstteki **Demo modu (API ekle)** düğmesinden **Evren API (`evren_...`)**, Gemini, Anthropic veya OpenAI anahtarını girebilirsin.
- Her pipeline koşusu tüm aşama çıktıları ve `pipeline-ozeti.json` ile `outputs/pipeline-<slug>-<tarih>/` klasörüne kaydedilir.

Otomatik testler:

```powershell
cd D:\Projects\ajan-ofisi-studio
python -m unittest discover -s tests -v
```
