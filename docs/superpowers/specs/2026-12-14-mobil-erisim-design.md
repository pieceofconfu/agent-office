# Ajan Ofisi — Telefondan Erişim (Tasarım)

Tarih: 2026-12-14
Durum: Onay bekliyor

## Amaç ve neden

Ajan ofisini yalnızca ofisteki bilgisayardan değil, ev dışındayken telefondan da
kullanmak. Uygulama zaten HTTP + JSON API ile çalıştığı için mobil istemci
yazmaya gerek yok; aynı web arayüzü telefonda kullanılabilir hale getirilecek.

## Hedefler

- Telefon, ev dışından (mobil veri dahil) ofise bağlanabilsin.
- Sunucu internete doğrudan açılmasın; yalnızca kullanıcının kendi cihazları
  erişebilsin (Tailscale).
- API, Tailscale'in yanında ikinci bir katman olarak erişim anahtarı istesin.
- Arayüz telefon dikey ekranında rahat kullanılsın: tek kolon masa kartları,
  tam ekran yan panel, altta sabit gönderim kutusu.

## Hedef olmayanlar

- Gerçek mobil uygulama (Flutter/React Native) veya PWA kurulumu.
- Çok kullanıcılı hesaplar, rol yönetimi.
- Port yönlendirme, genel internet adresi, Cloudflare/ngrok.
- Kimlik bilgilerinin diske kalıcı yazılması (token her açılışta üretilebilir).

## Yaklaşımlar

1. **Tailscale (seçilen):** PC ve telefona Tailscale kurulur, aynı hesapla
   giriş yapılır. Sunucu `0.0.0.0` üzerinde dinler; telefon `http://100.x.y.z:8765`
   ile bağlanır. Trafik WireGuard ile şifreli, cihazlar dışında görünmez.
   Ücretsiz, port yönlendirme yok. Bedeli: iki cihaza uygulama kurulumu ve
   PC'nin açık kalması.
2. **Cloudflare Tunnel + Access:** Genel HTTPS adresi + e-posta doğrulaması.
   Alan adı ve daha uzun kurulum gerektirir; tek kullanıcı için gereğinden fazla.
3. **ngrok:** Hızlı ama ücretsiz planda adres değişken ve uç nokta halka açık.
   Güvenlik modeline uymadığı için elendi.

## Tasarım

### Sunucu (`agent_office.py`, `office.py`)

- Yeni `--host` seçeneği (varsayılan `127.0.0.1`). Tailscale kullanımında
  `--host 0.0.0.0`.
- Yeni `--token` seçeneği ve `AGENT_OFFICE_TOKEN` ortam değişkeni. Verilmezse
  açılışta `secrets.token_urlsafe(24)` ile üretilir ve konsola yazılır.
- Loopback dışına bağlanırken token yoksa sunucu başlamaz; `--insecure` ile
  bilinçli olarak atlanabilir. Bu, yanlışlıkla korumasız açmayı engeller.
- `/api/*` uçları `Authorization: Bearer <token>` ister; karşılaştırma
  `secrets.compare_digest` ile. Eksik/yanlış token → `401` + Türkçe hata.
  `GET /` (HTML) korumasız kalır; veri içermez, API yine kapalıdır.
- Yeni `GET /api/ping` (token ister) arayüzün anahtarı doğrulaması için.
- Mevcut uçlar ve yanıt biçimleri değişmez.

### Arayüz (`ui/index.html`)

- Token, ilk açılışta küçük bir giriş katmanında sorulur ve `localStorage`'da
  tutulur; tüm `fetch` çağrılarına `Authorization` başlığı eklenir. `401`
  alınırsa giriş katmanı yeniden açılır ve anahtar silinir.
- `≤600px` için yeni kırılma noktası:
  - Üst bar sadeleşir (özet/ipucu/saat gizlenir), rozet ve bağlantı durumu kalır.
  - Masalar tek kolon; dokunma hedefleri en az 44px.
  - Masa seçilince yan panel tam ekran açılır; kapat düğmesi ofise döner.
  - Gönderim kutusu ekran altında sabit; `env(safe-area-inset-bottom)` boşluğu;
    `textarea` 16px (iOS'ta otomatik yakınlaştırmayı önler).
  - Yükseklik `100dvh`; `touch-action: manipulation`.
- Sekme arka plandayken durum yoklaması duraklar, geri dönünce devam eder
  (pil ve mobil veri tasarrufu).
- Masaüstü görünümü değişmez.

### Kurulum belgesi (`README.md`)

- "Telefondan erişim (Tailscale)" bölümü: iki cihaza kurulum, `tailscale ip -4`,
  sunucuyu `--host 0.0.0.0` ile başlatma, telefonda adres + token girme,
  Windows güvenlik duvarı notu, PC'nin uykuya geçmemesi için öneri.
- Güvenlik notu güncellenir: artık loopback dışına çıkılabilir, bu yüzden token
  zorunlu; genel internete port açılmamalı.

## Doğrulama

- Demo modda `curl` ile: tokensiz istek `401`, doğru token `200`,
  `POST /api/prompt` çalışıyor.
- Loopback dışı host + tokensiz başlatma reddediliyor.
- Tarayıcıda 390×844 görünümde (devtools cihaz emülasyonu) ofis, panel ve
  gönderim akışı elle kontrol edilir.
- Mevcut masaüstü akışı bozulmuyor.

## Açık noktalar (uygulama sırasında)

- Tailscale IP'si değişirse adres değişebilir; MagicDNS adı belgede alternatif
  olarak anlatılır.
