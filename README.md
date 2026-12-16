# Ajan Ofisi

Python ile çalışan, birden çok ajanı **sanal bir ofis sahnesinde** görselleştirip
yönettiğin yerel kontrol paneli. Promptları arayüzden yazarsın; ajanın durumu
(Boşta / Bekliyor / Düşünüyor / Araç çalıştırıyor / Tamamladı / Hata), araç
çağrıları, günlük ve çıktısı canlı olarak görünür.

<img width="1914" height="902" alt="Screenshot 2026-12-14 204258" src="https://github.com/user-attachments/assets/8c32712c-9562-42c4-adbe-ba8de5abbb74" />

## Mimari

```
Tarayıcı (ui/index.html)
   │  GET /api/state  (600 ms polling)
   │  POST /api/prompt, /api/clear
   ▼
agent_office.py  — stdlib ThreadingHTTPServer + JSON API
   │  run_coroutine_threadsafe
   ▼
office.py        — ajan kayıt defteri, yönlendirme, snapshot
   │
   ▼
agents/base.py   — BaseAgent (durum, kuyruk, worker, thread-safe snapshot)
agents/*.py      — ResearchAgent (Claude Agent SDK), PlanningAgent, EditorAgent
```

- **UI ile ajan katmanı ayrık:** Ajanlar saf Python; UI yalnızca JSON okur.
- **Asenkron:** Her ajanın kendi `asyncio.Queue`'su ve kalıcı worker task'i var.
  HTTP thread'i işi `run_coroutine_threadsafe` ile asyncio döngüsüne bırakır;
  arayüz hiç donmaz.
- **Thread güvenliği:** Ajan durumu `RLock` ile korunur; HTTP `snapshot()` okur.
- **Kuyruk:** Ajan meşgulken gelen prompt "Bekliyor" durumuna alınır ve sırayla
  işlenir.

### Neden yerel web arayüzü?

PySide6 bu Python sürümünde tekerlek riski taşır; pygame-ce'de metin kutusu,
kayan log ve panel widget'larını elle yazmak gerekir. Stdlib HTTP + tek
HTML/CSS/JS sayfası sıfır ek GUI bağımlılığıyla ofis sahnesi, animasyonlu durum
kartları ve panelleri en hızlı ve bakımı en kolay şekilde verir. Ajanlar yine
tamamen Python'da çalışır; tarayıcı yalnızca görünüm katmanıdır.

## Kurulum

```powershell
cd D:\Projects\ajan-ofisi
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Çalıştırma

```powershell
python agent_office.py --open
# veya
python agent_office.py --port 8765
```

Ardından `http://127.0.0.1:8765/` adresini aç.

| Seçenek | Açıklama |
| --- | --- |
| `--port` | Yerel port (varsayılan 8765) |
| `--mode auto` | `ANTHROPIC_API_KEY` varsa canlı, yoksa demo |
| `--mode demo` | Ağa çıkmadan simülasyon (varsayılan anahtar yoksa) |
| `--mode live` | Gerçek Claude Agent SDK çalıştırması |
| `--open` | Tarayıcıyı otomatik açar |

### Canlı mod

Hazır başlatıcı (venv + kimlik kontrolü):

```powershell
.\run_live.ps1 --open
```

Doğrudan:

```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
python agent_office.py --mode live --open
```

Canlı mod, `arastirma-ajani` projesindeki Agent SDK yaklaşımını kullanır:
`ResearchAgent` yerel web araçları (`mcp__web__search`, `mcp__web__fetch`) ve
`Write` ile gerçek rapor üretir; `PlanningAgent` verilen raporu `Read` ile okuyup
kısa, adımlı bir başlangıç/ilerleme planı çıkarır (istenirse `python-docx` ile
`.docx`); `EditorAgent` araçsız olarak metni düzenler.
Canlı modda SDK yoksa/anahtar geçersizse ajan kartı **Hata** durumuna geçer ve
günlükte nedeni görünür.

#### Demo'dan canlıya geçiş kontrol listesi

1. **API anahtarı** (önerilen yol): Anthropic Console → API Keys'ten bir
   `sk-ant-...` anahtarı al. `claude.ai` abonelik girişi Agent SDK uygulamaları
   için onaylı yol değildir.
2. Anahtarı **aynı PowerShell oturumunda** tanımla, koda yazma:

   ```powershell
   cd D:\Projects\ajan-ofisi
   .\.venv\Scripts\Activate.ps1
   $env:ANTHROPIC_API_KEY = "sk-ant-..."
   python agent_office.py --mode live --open
   ```

   `--mode auto` (varsayılan) da anahtarı görünce canlıya geçer; `--mode demo`
   anahtar olsa bile simülasyonda tutar.
3. Üst çubuktaki rozet **CANLI** olmalı. Değilse anahtar o süreçte görünmüyor
   demektir (yeni terminal / farklı kullanıcı).
4. Küçük bir promptla doğrula: Araştırma ajanında araç listesinde `WebSearch`
   görünmeli, çıktı `workspace/reports/` altına yazılmalı. Planlama ajanına bir
   rapor yolu verip `workspace/outputs/plan-*.md` (istenirse `.docx`) ürettiğini
   doğrula. Editör ajanı `workspace/outputs/` altına dosya yazar.
5. CLI bulunamazsa `claude --version` çalışıyor mu bak; `CLINotFoundError`
   alırsan native kurulum: `irm https://claude.ai/install.ps1 | iex`.
6. Maliyet: araştırma ajanı en fazla 40, planlama 24, editör 6 tur çalışır. Daha ucuz model
   için `$env:AGENT_OFFICE_MODEL = "claude-sonnet-5-5"`; panelde varsa maliyet
   görünür.

#### Mevcut özel ağ geçidiyle deneme

Ortamında `ANTHROPIC_AUTH_TOKEN` ve `ANTHROPIC_BASE_URL` zaten tanımlıysa,
auto mod bunları canlı saymaz (yalnızca `ANTHROPIC_API_KEY` arar). Zorlamak
için `--mode live` kullan:

```powershell
python agent_office.py --mode live --open
```

SDK, Claude Code CLI'yi alt süreç olarak başlatır ve bu env değişkenlerini
devralır. `ResearchAgent` artık sunucu taraflı `WebSearch`/`WebFetch`
kullanmaz; arama ve sayfa getirme işini **yerel MCP araçları** yapar
(`agents/web_tools.py`). Bu yüzden ağ geçidi modeliyle gerçek araştırma da
çalışır. Ağ geçidi `claude-opus-5-5` yerine başka bir model sunuyorsa
`$env:AGENT_OFFICE_MODEL = "<desteklenen-model-id>"` ayarla.

**Test edilen durum (bu kurulumda):** `deepseek-v4.1-flash` ile Editör ve
Araştırma ajanları canlı modda çalıştı. Araştırma ajanı 2 arama + 4 sayfa
getirme yapıp kaynaklı raporu `workspace/reports/` altına yazdı; IEA sayfası
403 döndüğünde bunu raporda "erişilemedi" olarak işaretledi.

#### Yerel web araçları

- `mcp__web__search`: DuckDuckGo HTML araması (lite yedekli), başlık/URL/özet.
- `mcp__web__fetch`: URL indirir, HTML→temiz metin, 1.5 MB ve 15 sn sınırı.
- 25 URL'lik fetch önbelleği (aynı sayfa tekrar indirilmez), http/https ve
  özel IP engeli.
- Sınırlar: DDG HTML yapısı değişebilir; 403/JS gerektiren siteler ve PDF
  içeriği desteklenmez; arama kalitesi genel arama motorlarından düşüktür.
  Ajan erişemediği kaynağı raporunda belirtir.

#### Tur sınırlarını ayarlama

Maliyeti sınırlamak için:

```powershell
$env:AGENT_OFFICE_MODEL = "deepseek-v4.1-flash"
$env:AGENT_OFFICE_RESEARCH_MAX_TURNS = "8"
$env:AGENT_OFFICE_PLANNING_MAX_TURNS = "8"
$env:AGENT_OFFICE_EDITOR_MAX_TURNS = "6"
```

Demo modu arayüzü ve akışı test etmek içindir; üretilen raporlar açıkça
"demo" olarak işaretlenir ve `workspace/` altına yazılır.

## Arayüz

- **Ofis sahnesi:** Her ajan bir masa kartı. Kartta avatar, ad, rol, durum
  rozeti, sıra sayısı ve son aktivite balonu var. Çalışan ajan parlar; seçili
  masa vurgulanır.
- **Yan panel:** Seçili ajanın son promptu, araç çağrıları, renkli günlüğü ve
  çıktısı; "Paneli temizle" düğmesi.
- **Gönderim:** Alt kutuya görev yaz, hedef ajanı seç (veya "Tümüne gönder"),
  `Gönder` ya da `Ctrl+Enter`.

## Yeni ajan ekleme (adım adım)

1. `agents/` altında yeni bir dosya aç, örn. `agents/reminder_agent.py`:

   ```python
   import asyncio
   from .base import AgentStatus, BaseAgent

   class ReminderAgent(BaseAgent):
       id = "reminder"
       name = "Hatırlatıcı Ajanı"
       role = "Görev ve tarih hatırlatma"
       avatar = "⏰"
       color = "#22c55e"
       allowed_tools: list[str] = []

       async def run_live(self, prompt: str) -> None:
           # Gerçek iş: Agent SDK, API çağrısı veya yerel mantık.
           self.output = f"Canlı hatırlatıcı: {prompt}"
           self.set_status(AgentStatus.DONE, "Hatırlatıcı hazır")

       async def run_demo(self, prompt: str) -> None:
           self.set_status(AgentStatus.THINKING, "Planlanıyor")
           self.log("Tarih ifadesi çıkarılıyor", "status")
           await asyncio.sleep(0.8)
           self.output = f"Demo hatırlatıcı: {prompt}"
           self.set_status(AgentStatus.DONE, "Hazır")
   ```

2. `agents/__init__.py` içine ekle:

   ```python
   from .reminder_agent import ReminderAgent
   # build_agents() listesine:
   ReminderAgent(workspace=workspace, live=live),
   ```

3. Uygulamayı yeniden başlat. Ajanın masası, hedef listesi ve paneli otomatik
   oluşur; ofis düzeni ajan sayısına göre kendini düzenler.

Gerçek model kullanacak ajanlar için `agents/research_agent.py` içindeki
`run_live` örneğini (Agent SDK `query()`, durum güncellemeleri, araç kaydı)
kopyalayıp kendi sistem promptunu ve araç listesini uyarlayabilirsin.

## HTTP API (yerel)

| Uç | Gövde | Yanıt |
| --- | --- | --- |
| `GET /api/state` | — | `{mode, agents:[...]}` |
| `POST /api/prompt` | `{"agent_id":"research","prompt":"..."}` (`agent_id:"all"` olabilir) | `{"ok":true,"queued":[...]}` |
| `POST /api/clear` | `{"agent_id":"research"}` | `{"ok":true,"cleared":[...]}` |

## Dosyalar

```
ajan-ofisi/
├── agent_office.py       # giriş noktası: asyncio döngüsü + HTTP sunucu
├── office.py             # kayıt defteri, yönlendirme, snapshot
├── agents/
│   ├── __init__.py       # ajan kayıt listesi (yeni ajan buraya)
│   ├── base.py           # BaseAgent, AgentStatus, worker/kuyruk
│   ├── web_tools.py      # yerel arama + fetch MCP sunucusu
│   ├── research_agent.py # Web araştırma + rapor (Agent SDK)
│   └── editor_agent.py   # metin düzenleme uzmanı
├── ui/index.html         # ofis sahnesi + paneller (CSS/JS gömülü)
├── requirements.txt
└── workspace/            # reports/ ve outputs/ (çalışma anında oluşur)
```

## Sorun giderme

| Belirti | Neden / çözüm |
| --- | --- |
| `No module named 'claude_agent_sdk'` | Ofis, SDK'nın kurulu olmadığı sistem Python'u ile başlatılmış. Proje venv'ini kullan: `.\.venv\Scripts\python.exe agent_office.py --mode live --open` veya önce `.\.venv\Scripts\Activate.ps1`. |
| Rozet DEMO | `--mode live` ile başlatılmamış (auto yalnızca `ANTHROPIC_API_KEY` arar). |
| `CLINotFoundError` | Claude Code CLI yok/görünmüyor; `claude --version` kontrol et, gerekirse `irm https://claude.ai/install.ps1 \| iex`. |
| `Not logged in · Please run /login` | CLI'ye kimlik bilgisi gitmiyor. `ANTHROPIC_API_KEY` ya da `ANTHROPIC_AUTH_TOKEN` + `ANTHROPIC_BASE_URL` tanımla. `/login` komutunu ofis promptuna değil, Claude Code CLI terminaline yaz. |
| 401 / auth hatası | `ANTHROPIC_API_KEY` veya ağ geçidi token'ı geçersiz. |
| Araştırma 403'te takılıyor | Site fetch'i engelliyor; ajan bir kez deneyip başka kaynağa geçmeli. Tekrar deniyorsa `AGENT_OFFICE_RESEARCH_MAX_TURNS` değerini düşür. |

## Notlar ve sınırlar (MVP)

- Sunucu yalnızca `127.0.0.1`'e bağlanır; kimlik doğrulama yoktur. Bu makine
  dışına açmayın.
- Günlükler bellektedir (son 250 satır); uygulama kapanınca temizlenir.
  Üretilen dosyalar `workspace/` altında kalır.
- Aynı ajanın oturumu (`session_id`) canlı modda korunur; yeni promptlar
  `resume` ile aynı bağlamda sürer.
- maliyet bilgisi Agent SDK'dan geldiğinde panel oturum satırında gösterilir.
