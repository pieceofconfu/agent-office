# Ajan Ofisi v2 — sahne + PWA

<img width="1904" height="909" alt="Screenshot 2026-12-15 132037" src="https://github.com/user-attachments/assets/712ff380-0789-47d5-823b-78c9599af5ce" />


Ajan Ofisi'nin ikinci sürümü: kart ızgarası yerine **canvas ofis sahnesi**.
Ajanlar masalarında gömlek/kravatla oturur, çalışırken klavye ve ekran animasyonu
görünür; görev yokken masalarından kalkıp ofiste dolaşır, yeni görev gelince
masalarına döner. Sağ üstteki **Ofis Genel Görünümü** tüm ofisi canlı gösterir.

Bu klasör **bağımsızdır**: `D:\Projects\ajan-ofisi` altındaki mevcut uygulama
değiştirilmedi. Yeni sürümü beğenmezseniz bu klasörü silmeniz yeterli; eski
uygulama `.\launch_ajan_ofisi.ps1` ile eskisi gibi çalışır.

## Neler var?

- **Masa sahnesi:** Her ajan için masa, monitör, klavye, sandalye, isim plakası;
  role göre gömlek ve kravat renkleri (Araştırma: lacivert/kırmızı,
  Planlama: yeşil/amber, Editör: bordo/gümüş).
- **Durum animasyonları:** `thinking` (düşünme noktaları, ekran çizgileri),
  `tool` (mor kıvılcımlar, dönen dişli), `done` (yeşil onay), `error` (kırmızı
  uyarı + sarsılma), `queued` (amber bekleme). Çalışırken eller klavyede hareket
  eder, ekran ve klavye ışıkları yanar.
- **Boşta dolaşma:** `idle` / `done` / `error` durumundaki ajanlar 3–9 sn sonra
  masadan kalkar, koridordan geçip dinlenme alanı, kahve makinesi, kitaplık, su
  sebili, fikir panosu veya pencereye yürür; 2–6 sn duraklar, bazen ikinci bir
  noktaya gider, sonra masasına döner. Yeni görev/kuyruk geldiğinde anında
  masaya yönelir. Bu simülasyon **tamamen istemci tarafındadır**; backend durum
  verisine yazmaz.
- **Minimap:** Sağ üstte ofisin tamamı; masa konumları, ajan işaretçileri
  (durum rengi), seçili ajan ve kameranın görüş alanı. Minimap'e tıklamak
  kamerayı oraya götürür; ajan işaretçisine yakın tıklamak o ajanı seçer.
  Başlıktaki `− / +` düğmesi minimap'i daraltır (zoom yaparken sahneyi
  kapatmaması için; tercih hatırlanır).
- **Kamera:** Sürükle = kaydır, tekerlek/pinç = yakınlaştır, çift tık = ajana
  odaklan, `+ / − / ⤢` düğmeleri.
- **Paneller:** Seçili ajanın son promptu, araç çağrıları, renkli günlüğü, çıktısı,
  oturum/maliyet bilgisi; "Paneli temizle".
- **Gönderim:** Hedef ajan seç veya "Tümüne" işaretle; `Ctrl+Enter` ile gönder.
  Mevcut `POST /api/prompt` ve `POST /api/clear` aynen kullanılır.
- **Mobil:** ≤900 px'de sahne tam ekran; ajana dokununca detay **alttan açılan
  panel** olarak gelir. Alt gönderim çubuğu dokunmatik dostudur
  (`env(safe-area-inset-bottom)`, 16 px yazı ile iOS zoom'u engellenir).
- **PWA:** `manifest.webmanifest`, service worker, 192/512/maskable ikonlar,
  kurulum düğmesi. Uygulama kabuğu önbelleğe alınır; `/api/*` asla önbelleğe
  alınmaz.

## Kurulum

Python tarafı mevcut projeyle aynıdır. `run.ps1` önce bu klasördeki `.venv`'i,
yoksa `D:\Projects\ajan-ofisi\.venv`'i kullanır.

```powershell
cd D:\Projects\ajan-ofisi-v2
.\run.cmd          # PowerShell betik politikası kapalıysa bunu kullan
.\run.ps1          # betikler izinliyse
```

> **`run.ps1 cannot be loaded because running scripts is disabled`** alırsan
> `.\run.cmd` kullan (PowerShell politikasına takılmaz). Tek seferlik alternatif:
> `powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --mode live --open`.
> Kalıcı çözüm (isteğe bağlı, kullanıcı kapsamı):
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.

Kendi izole venv'ini istersen:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\run.ps1
```

## Masaüstünde çalıştırma

```powershell
.\run.cmd                     # betik politikası engelliyorsa
.\run.cmd --mode demo --open
.\run.cmd --mode live --open

.\run.ps1                     # betikler izinliyse aynı komutlar
.\run.ps1 --mode demo --open
.\run.ps1 --mode live --open
```

Varsayılan adres `http://127.0.0.1:8765/`. Eski sürüm aynı portta açıksa
`--port 8766` verin.

Canlı mod için `ANTHROPIC_API_KEY` ya da `ANTHROPIC_AUTH_TOKEN` +
`ANTHROPIC_BASE_URL` gerekir (eski projedeki aynı kurallar). Model/tur ayarları
`AGENT_OFFICE_MODEL`, `AGENT_OFFICE_RESEARCH_MAX_TURNS` vb. ortam
değişkenleriyle aynen çalışır.

### Masaüstü kısayolu

Kurulumda masaüstüne **`Ajan Ofisi v2`** kısayolu eklendi
(`C:\Users\erimo\OneDrive\Desktop\Ajan Ofisi v2.lnk`).

- Çift tıklama: uygulama 8766 portunda çalışmıyorsa başlatır ve tarayıcıyı açar;
  zaten çalışıyorsa yalnızca tarayıcıyı açar (ikinci sunucu açmaz).
- Başlatıcı, canlı kimlik bilgilerini önce ortamdan, yoksa
  `C:\Users\erimo\.claude-evren\settings.json` içindeki `env` bloğundan yükler.
  `ANTHROPIC_API_KEY` veya `ANTHROPIC_AUTH_TOKEN` + `ANTHROPIC_BASE_URL` varsa
  **CANLI**, yoksa **DEMO** başlar. Model `AGENT_OFFICE_MODEL` /
  `ANTHROPIC_MODEL` değerinden gelir.
- Konsol penceresi **simge durumunda** açılır; görev çubuğundaki
  "Ajan Ofisi v2" penceresini kapatmak uygulamayı durdurur. Mod değiştirdiysen
  (demo → canlı) eski konsolu kapatıp kısayolu yeniden açmalısın.
- Eski sürüm 8765'i kullanmaya devam edebilir; kısayol 8766 kullandığı için
  ikisi aynı anda çalışabilir.
- Kısayolu yeniden oluşturmak veya başka bir bilgisayara taşımak için:
  ```powershell
  .\create_shortcut.cmd
  ```
- Canlı modu elle başlatmak / zorlamak için:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .\launch_live.ps1 -Mode live
  # demo: -Mode demo, tarayıcısız: -NoBrowser, farklı port: -Port 8767
  ```

### PWA olarak kurma (masaüstü)

Chrome/Edge'de adres çubuğundaki "Yükle" simgesi veya sağ üstteki **Kur**
düğmesi. HTTPS veya `localhost` gerekir; `127.0.0.1` buna dahildir.

## Telefondan kullanma

### 1) Aynı Wi-Fi — tek tık (hızlı test)

Masaüstündeki **“Ajan Ofisi v2 - Mobil”** kısayolunu çift tıkla; veya:

```powershell
.\run_mobile.cmd
```

- Sunucu `0.0.0.0:8766` üzerinde, kimlik bilgisi varsa **CANLI** başlar.
- Konsol iki şeyi yazar:
  - `LAN : http://192.168.0.53:8766/?t=...` → telefonda açacağın adres
  - token (URL’de de var)
- Token `.mobile_token` dosyasında saklanır; her açılışta değişmez. Telefon
  anahtarı bir kez alır ve hatırlar. Sıfırlamak için dosyayı silip yeniden başlat.
- Telefon aynı Wi-Fi’de olmalı. IP DHCP ile değişebilir; güncel adres konsolda.

**Windows güvenlik duvarı:** Bu kurulumda ağ profili “Public (Genel)” ve 8766
için özel kural yok. Telefon erişemiyorsa bir kez:

1. `allow_mobile_firewall.cmd` dosyasına çift tıkla (UAC izni ister). Bu, 8766
   TCP portunu **yalnızca yerel alt ağdan** gelen bağlantılara açar.
2. Alternatif: Windows “Güvenlik Duvarı erişime izin veriyor mu?” diye sorarsa
   izin ver; veya Wi-Fi profilini **Özel/Private** yap.

Kaldırmak için yönetici PowerShell:

```powershell
netsh advfirewall firewall delete rule name="Ajan Ofisi v2 8766"
```

> Not: Düz HTTP üzerinden sayfa çalışır, ancak **service worker/PWA kurulumu
> güvenli bağlam ister**. Telefonda gerçek “uygulama olarak yükle” deneyimi için
> aşağıdaki HTTPS yolunu kullanın. HTTP’de tarayıcı menüsünden “Ana ekrana ekle”
> yalnızca kısayol oluşturur.

### 2) Tailscale Serve ile HTTPS + kurulabilir PWA (önerilen)

> Bu makinede Tailscale şu an kurulu değil. Kurmak istersen bir sonraki adımda
> birlikte kurabiliriz; kurulum yönetici izni ve hesap girişi ister.

1. Bilgisayara ve telefona Tailscale kurun, aynı hesapla giriş yapın.
2. Sunucuyu yerelde çalıştırın (masaüstü kısayolu zaten 8766’da çalıştırır):
   ```powershell
   .\run.cmd --port 8766
   ```
3. Bilgisayarda HTTPS köprüsünü açın (Tailscale sürümüne göre hedef biçimi
   değişebilir):
   ```powershell
   tailscale serve --bg 8766
   ```
4. Yazdırılan `https://<makine>.<tailnet>.ts.net/` adresini telefonda açın.
   HTTPS olduğu için **Kur / Ana Ekrana Ekle** çalışır; service worker devreye
   girer.

### Güvenlik / erişim anahtarı

- `127.0.0.1` dışına bağlanırken (`--host 0.0.0.0` gibi) anahtar verilmediyse
  sunucu otomatik bir token üretir ve konsola yazar. `/api/*` istekleri
  `Authorization: Bearer <token>` ister; arayüz anahtarı bir kez sorar ve
  `localStorage`'da tutar. Sabit anahtar için `--token ...` veya
  `AGENT_OFFICE_TOKEN` kullanın.
- `--insecure` yalnızca bilinçli test içindir; ofisi korumasız açar.
- `GET /` ve statik dosyalar anahtarsız sunulur (veri içermez); API kapalıdır.
- Portu genel internete yönlendirmeyin; Tailscale/yerel ağ kullanın.

## Test

```powershell
# 1) API + token testi (sunucuyu kendisi başlatır, portları kendisi seçer)
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe tests\api_check.py

# 2) Görsel/akış testi — önce 8768'de demo sunucu:
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe agent_office.py --mode demo --port 8768
# başka terminalde:
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe tests\visual_check.py

# 3) PWA + token kapısı — önce 8770'de token'lı sunucu:
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe agent_office.py --mode demo --port 8770 --token test123
# başka terminalde:
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe tests\pwa_check.py
```

`tests/api_check.py` uçları, statik dosyaları, demo akışını (araç çağrıları +
çıktı), `clear` davranışını ve 401/200 token kurallarını doğrular.
`tests/visual_check.py` 1440×900 ve 390×844 ekran görüntülerini
`tests/artifacts/` altına yazar; ajan sayısı, JS hatası, mobil taşma, minimap
tıklaması, panel açılması ve prompt gönderimini doğrular; 24 sn sonra ajanların
dolaşmaya başladığını gözlemler. `tests/pwa_check.py` service worker'ı,
çevrimdışı kabuğu ve erişim anahtarı ekranını doğrular.

Playwright test bağımlılığı bu kurulumda **eski projenin venv'ine** kuruldu
(`pip install playwright`); uygulamanın çalışması için gerekli değildir. Kendi
venv'inde test etmek istersen Playwright'ı oraya da kurabilirsin.

```powershell
D:\Projects\ajan-ofisi\.venv\Scripts\python.exe -m pip install playwright
```

### Elle kontrol listesi

- [ ] Masaüstü: ajanlar masada oturuyor; gömlek/kravat ve animasyonlar görünür.
- [ ] 10 sn bekle: boştaki ajanlar kalkıp dolaşıyor, sonra masaya dönüyor.
- [ ] Prompt gönder: durum `Düşünüyor → Araç → Tamamlandı` ilerler; panel güncellenir.
- [ ] Minimap'te bir noktaya tıkla: kamera oraya gider; ajana tıkla: seçilir.
- [ ] Mobil (390×844): taşma yok, ajana dokununca panel alttan açılır,
      gönderim çubuğu ekranda kalır.
- [ ] Kur düğmesi / tarayıcı kurulumu PWA'yı yükler.

## Dosyalar

```
ajan-ofisi-v2/
├── agent_office.py        # HTTP sunucu + statik/PWA + --host/--token
├── office.py              # (kopya) kayıt defteri, yönlendirme
├── agents/                # (kopya) ajan altyapısı
│   └── research_agent.py  # + eksik `import asyncio` düzeltmesi (demo)
├── ui/
│   ├── index.html         # uygulama kabuğu
│   ├── styles.css         # masaüstü + mobil düzen, bottom sheet
│   ├── scene.js           # canvas dünya, karakterler, dolaşma, kamera, minimap
│   ├── app.js             # API, paneller, token, PWA kaydı
│   ├── manifest.webmanifest
│   ├── sw.js              # uygulama kabuğu önbelleği (API hariç)
│   ├── icons/             # 192/512/maskable/apple ikonları
│   └── icon.ico
├── tests/
│   ├── api_check.py       # stdlib API + token testi
│   ├── visual_check.py    # Playwright görsel/akış testi
│   └── pwa_check.py       # service worker + token kapısı testi
├── run.cmd                # betik politikasına takılmayan başlatıcı
├── launch_desktop.cmd     # masaüstü kısayolunun hedefi (8766, akıllı açılış)
├── launch_live.ps1        # kimlikleri yükleyip canlı/demo başlatır
├── run_mobile.cmd         # mobil/LAN başlatıcı (sabit token, 0.0.0.0:8766)
├── allow_mobile_firewall.cmd # 8766 için yerel alt ağ firewall kuralı (UAC)
├── create_shortcut.cmd    # masaüstü + mobil kısayolları oluşturur
├── run.ps1
├── requirements.txt
└── README.md
```

Eski projedeki `agent_office.py`'ye göre sunucu tarafındaki eklemeler:
statik dosya yolları, `/api/ping`, `--host`, `--token`, `--insecure`, LAN adresi
yazdırma. `GET /api/state`, `POST /api/prompt`, `POST /api/clear` gövdeleri ve
yanıtları **aynıdır**.

## Geri dönüş

Eski uygulama hiç değişmedi:

```powershell
cd D:\Projects\ajan-ofisi
.\launch_ajan_ofisi.ps1
```

Yeni sürümü kaldırmak için `D:\Projects\ajan-ofisi-v2` klasörünü silin. İki
uygulama aynı venv'i paylaşabilir; aynı anda çalıştırırken farklı `--port`
kullanın.

## Sınırlar

- Tek kullanıcı/yerel kullanım için tasarlandı; çok kullanıcılı hesap yok.
- Dolaşma simülasyonu sayfa yenilenince sıfırlanır (konumlar kalıcı değil).
- PWA kurulumu güvenli bağlam ister (`localhost` veya HTTPS).
- Canlı mod maliyeti ve tur limitleri eski projedeki gibidir.
