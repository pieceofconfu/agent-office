# Ajan Ofisi v2 — Sahne + PWA Tasarımı

Tarih: 2026-12-15
Durum: Uygulandı
Klasör: `D:\Projects\ajan-ofisi-v2` (eski proje değiştirilmedi)

## Amaç

Mevcut kart ızgaralı 2D web arayüzünü, masaüstü ve mobilde akıcı çalışan,
kurulabilir (PWA) bir ofis uygulamasına dönüştürmek. Ajanlar masalarında
gömlek/kravatla çalışsın; boştayken ofiste dolaşsın; sağ üstteki minimap tüm
ofisi göstersin; prompt/araç/günlük/çıktı akışı korunsun.

## Hedefler

- Canvas ofis sahnesi: masalar, monitörler, karakterler, durum animasyonları.
- İstemci taraflı `idle` dolaşma simülasyonu; görev gelince masaya dönüş.
- Sağ üstte canlı minimap; tıklayınca kamera geçişi.
- `GET /api/state`, `POST /api/prompt`, `POST /api/clear` sözleşmesi aynen.
- Masaüstü: sahne + yan panel; mobil: tam ekran sahne + alttan panel.
- PWA: manifest, service worker, ikonlar, kurulum; API önbelleğe alınmaz.
- Eski klasöre dokunmadan kolay geri dönüş.

## Hedef olmayanlar

- Gerçek mobil/desktop mağaza paketi (Electron/Tauri/Capacitor) — sonraki adım.
- Çok kullanıcılı hesaplar, rol yönetimi, kalıcı konum.
- Backend'de yeni ajan durumu/kuyruk semantiği.

## Yaklaşımlar

### Sahne çizimi

1. **DOM + CSS/SVG karakterler (elenmedi, daha zayıf):** Paneller aynı kalır,
   ama onlarca yürüyen öğe, kamera/zoom ve minimap senkronu zor.
2. **Canvas 2D + DOM panel (seçildi):** Yürüme yolları, kamera pan/zoom ve
   minimap tek dünya modelinden üretilir; 60 fps, harici bağımlılık yok.
   Karakterler vektör çizilir; paneller HTML kalır.
3. **Kart ızgarası + dekoratif avatarlar:** En ucuz, "ofis sahnesi" beklentisini
   karşılamaz.

### Paketleme

- **A) PWA (seçildi):** Mevcut Python sunucusundan servis; manifest + SW.
  Sıfır ek bağımlılık; telefonda HTTPS (Tailscale Serve) ile kurulabilir.
- B) Electron/Tauri: ayrı araç zinciri ve dağıtım; şimdilik gereksiz.
- C) Capacitor: native derleme; tek kullanıcı/yerel kullanım için ağır.

## Tasarım

### Sunucu (`agent_office.py`)

- `/`, `/styles.css`, `/app.js`, `/scene.js`, `/manifest.webmanifest`, `/sw.js`,
  `/icons/*`, `/icon.ico` sunulur. `sw.js` için `Service-Worker-Allowed: /`.
- `/api/*` aynı sözleşme; ek `/api/ping` token doğrulaması için.
- `--host` (varsayılan `127.0.0.1`), `--token`, `--insecure`.
  Loopback dışına tokensiz bağlanılırsa `secrets.token_urlsafe` ile otomatik
  token üretilir, konsola yazılır. Karşılaştırma `secrets.compare_digest`.
- LAN IPv4 adresleri konsola yazılır (`LAN : http://…/?t=…`).

### İstemci

- `scene.js`: 1440×N dünya; masa yerleşimi ajan sayısına göre (3 sütun).
  Masalar `baseY` sırasına göre çizilir; masa ön paneli oturan ajanın alt
  gövdesini kapatır. Sandalye ayrı katmanda karakterin arkasında.
- Karakter: vektör gövde, gömlek, yaka, kravat, saç/gözlük/kulaklık; oturunca
  kollar klavyede, yürürken bacak/kol salınımı. Durum efektleri baş üstünde.
- Dolaşma durum makinesi: `seated → walking → pausing → walking/return → seated`.
  Uygunluk: `!busy && queue===0 && status ∈ {idle, done, error}` (done/error
  için ~6,5 sn bekleme). Rota: masa önü → sütun aralığı → koridor → hedef.
  Görev gelince mevcut konumdan koridora ve masaya dönüş (hız 1.35×).
- Kamera: merkez + zoom; sürükle, tekerlek, pinç, `+ / − / ⤢`. Mobilde dikey
  doldurup ilk masaya odaklanır; masaüstünde minimap'e yer açmak için sahne
  hafif sola kaydırılır.
- Minimap: dünya, masalar, dinlenme alanı, ajan noktaları (durum rengi, seçili
  beyaz halka, çalışan nabız), görüş alanı dikdörtgeni. Tıklama → seçim/odak.
- `app.js`: 700 ms yoklama, panel diff'leri, hedef seçimi, `Ctrl+Enter`,
  maliyet/oturum, toast, token kapısı (`localStorage` + `?t=`), PWA kurulumu,
  görünürlükte duraklatma, mobil bottom sheet.
- `sw.js`: uygulama kabuğu precache; gezinme network-first + cache fallback;
  statik stale-while-revalidate; `/api/*` her zaman ağ.

### Güvenlik

- API token'ı yalnızca loopback dışına çıkınca zorunlu; `--insecure` bilinçli
  istisna. Token URL'den bir kez alınır, sonra adres çubuğundan silinir.
- Düz HTTP'de PWA kurulumu çalışmaz; HTTPS için Tailscale Serve anlatılır.

## Doğrulama

- `curl` ile: state 200, prompt gönderimi, clear; token yokken 401, doğru
  token ile 200; statik yollar 200.
- Demo akışı: research ajanı 6 araç çağrısı + çıktı ile `done` (v2'de eksik
  `import asyncio` düzeltildi).
- Playwright: 1440×900 ve 390×844; ajan sayısı, JS hatası yok, minimap ekrana
  sığıyor, minimap tıklaması paneli açıyor, prompt gönderimi log üretiyor,
  24 sn sonra ajanlar dolaşıyor. Ekran görüntüleri `tests/artifacts/`.
