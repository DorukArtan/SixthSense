# Rowsetta – Mimari ve Yol Haritası

26 Kasım 2026 · SixthSense · SWE015 Topic 6 (Text-to-SQL)

Rowsetta, Türkçe satış sorularını SQL'e çevirir ve sonuçları tablo veya grafikle gösterir. Varsayılan kurulum demo bilgisayarında çalışır. Gemini seçilirse model isteği Google'a gider. Teslim: 6 Aralık 2026, 23.59.

Bu dosya ekibin ortak dokümanının repo kopyasıdır. Görev dağılımı eklenince güncellenecek.

## Kapsam

Hedef: SQL bilmeyen bir satış analisti, Türkçe soruyu yazıp doğru cevabı Excel'den daha kısa sürede, hangi sorgunun çalıştığını da görerek alsın.

- **Kullanıcı:** Türkçe konuşan perakende satış analisti.
- **Veri:** UCI Online Retail (Aralık 2010 – Aralık 2011, GBP, İngiltere merkezli çevrimiçi satıcı).
- **Ders konusu:** T6 – Text-to-SQL. Uygulama soruyu, üretilen SQL'i, sonuç tablosunu ve grafiği göstermek zorunda.
- **Başarı ölçütü:** 60 soruluk test setinde execution accuracy, canlı demoda iki farklı yeni soru (biri zor) ve soru başına kazanılan süre.

### 100 için şart olanlar

1. Streamlit'te soru → SQL → tablo → grafik akışı
2. Türkçe sözlükle alan ve değer eşleştirme (schema linking)
3. SQLGlot ile "tek SELECT" kontrolü ve salt okunur SQLite bağlantısı
4. Hata olursa modele tek düzeltme hakkı (otomatik hata düzeltme)
5. Execution accuracy ölçümü
6. En az 3 alternatifin ölçülmesi (yerel ve ticari model karşılaştırması dahil)
7. Excel ile süre karşılaştırması (kazanç ve değer)

### Vakit kalırsa

- SQLite authorizer ile fonksiyon kısıtlaması (`mode=ro` ve `query_only` şimdilik yeterli)
- SQLGlot ile sütun ve CTE çözümlemesi (bilinmeyen sütunu SQLite zaten yakalıyor)
- Açıklama sorusunda önceki kısıtları taşıyan çok turlu akış
- İkinci, sınırları değiştirilmiş veri örneğinde tekrar test
- Atomik ve sürümlü veri dosyası değişimi

Kapsam dışı: stok, alış maliyeti, kâr marjı ve müşteri bazlı sorular. Uygulama bunlarda hangi verinin eksik olduğunu söyler.

## Mimari

![Rowsetta çalışma düzeni. Türkçe soru, seçilen model üzerinden doğrulamaya ve yerel SQLite sonucuna ulaşır.](rowsetta-mimari.svg)

[Çizimi tam boy aç · SVG](rowsetta-mimari.svg)

**Yerel demo (D).** Tarayıcı soruyu Streamlit'e gönderir. Akış denetleyicisi Türkçe sözlüğü kullanarak ölçü, ülke, dönem ve ürün ipuçlarını çıkarır. Açıklama gerektiğinde kullanıcı ölçü veya yılı seçip aynı soruyla devam edebilir. Model çağrısı gerektiğinde Ollama, demo bilgisayarında `qwen2.5-coder:7b-instruct-q4_K_M` modelini çalıştırır. Kurulu ağırlıkların biçimi GGUF, nicemlemesi Q4_K_M'dir. [Akış denetleyicisi](../rowsetta/pipeline.py) · [Model ayarları](../rowsetta/settings.py) · [Qwen model kartı](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)

**Bulut seçeneği (E).** Model istemcisi Google'ın `gemini-3.5-flash-lite` API'sine soruyu, şemayı, kuralları, eşleştirme ipuçlarını ve en çok dört geliştirme örneğini gönderir. Düzeltme isteğine önceki SQL ve hata mesajı da eklenir. Modelin iç sayısal hassasiyeti API yanıtında belirtilmez. Veri tabanı, sorgu yürütme ve sonuç satırları demo bilgisayarında kalır. [Prompt oluşturma](../rowsetta/prompts.py) · [Ollama ve Gemini istemcileri](../rowsetta/model.py)

**SQL ve sonuç.** Modelin `query` yanıtı SQL ve parametreleri taşır. SQLGlot ve SQLite `EXPLAIN` denetimlerinden geçen sorgu salt okunur bağlantıda çalışır. D ve E'de ilk sözdizimi, sütun veya parametre hatası aynı modele bir kez geri gider. İkinci sorgu da aynı denetimlerden geçer. Politika reddi veya süre aşımı hata yanıtıyla sonuçlanır. `clarify` ve `unsupported` yanıtlarını arayüz doğrudan gösterir. [SQL yürütücüsü](../rowsetta/sql.py) · [Yanıt türleri](../rowsetta/types.py) · [Sonuç sunumu](../rowsetta/present.py)

## Bileşenler ve arayüzler

Arayüz ve B–E değerlendirmeleri aynı akış denetleyicisini çağırır. A yöntemi sorguyu `eval/templates.py` içindeki şablonlardan üretir. Modüller soru, model yanıtı ve sorgu sonucunu aşağıdaki türlerle aktarır.

| # | Bileşen | Dosya | Girdi → çıktı | Bağımlı olduğu |
| --- | --- | --- | --- | --- |
| 1 | Veri aktarımı | `scripts/import_uci.py`, `db/schema.sql` | `Online Retail.xlsx` → `data/rowsetta.sqlite` + `data/import_report.json` | — |
| 2 | Sözlük ve eşleştirme | `rowsetta/linking.py`, `config/glossary_tr.json` | Türkçe soru → `LinkedQuestion` | Şema |
| 3 | Prompt oluşturma | `rowsetta/prompts.py` | `LinkedQuestion` + şema özeti + örnekler → model mesajları | 2 |
| 4 | Model istemcisi | `rowsetta/model.py` | mesajlar → `ModelResponse` + `ModelCall`; `OllamaBackend`, `GeminiBackend` | Ollama, Gemini API |
| 5 | SQL doğrulama ve çalıştırma | `rowsetta/sql.py` | `sql` + `params` → `QueryResult` ya da `SqlError` | 1 |
| 6 | Akış denetleyicisi | `rowsetta/pipeline.py` | soru → `Answer` | 2–5 |
| 7 | Sonuç sunumu | `rowsetta/present.py` | `QueryResult` → GBP biçimli tablo + grafik türü | — |
| 8 | Arayüz | `app.py` | kullanıcı sorusu → `Answer` ekranı | 6, 7 |
| 9 | Değerlendirme | `eval/questions.jsonl`, `eval/run.py`, `eval/templates.py` | test seti × yöntem → `eval/results/*.csv` | 5, 6 |

Sözleşmelerin kendisi: [`rowsetta/types.py`](../rowsetta/types.py). Ortam ayarları: [`rowsetta/settings.py`](../rowsetta/settings.py).

## Veri katmanı

GPT paketindeki iki tablolu şema korunuyor; tek ekleme ürün olmayan kodları ayıran `is_product` alanı ([`db/schema.sql`](../db/schema.sql)). Para tam sayı birimde tutulur (1 GBP = 10.000 birim), tarih aralıkları başlangıç dahil, bitiş hariçtir.

### Aktarım kuralları

1. Excel `pandas.read_excel` ile okunur. Fiyat `Decimal(str(x))` ile çevrilir; `Decimal(x)` kullanılırsa 2.55 gibi fiyatlar 2.5499… olur ve yanlışlıkla elenir.
2. Fatura numarası C ile başlıyorsa ya da miktar negatifse `net_qty = -abs(miktar)`.
3. A ile başlayan faturalar ("Adjust bad debt") tamamen dışlanır; pozitif fiyatlı olanı da satış sayılmamalı.
4. Sıfır miktar, pozitif olmayan fiyat ve boş zorunlu alan elenir; her eleme nedeni sayılıp `import_report.json`'a yazılır.
5. Standart desene (5 rakam + isteğe bağlı harf) uymayan stok kodları listelenir, sahibi bunları elle sınıflandırır ve `is_product = 0` olanlar `config/non_product_codes.json`'a yazılır.
6. Ürün adı, kabul edilen satırlardaki en son dolu açıklamadır.
7. Müşteri kimliği aktarılmaz.
8. Rapor: ham, kabul edilen ve elenen satır sayısı, kaynak dosya özeti (SHA-256), kural sürümü.

### Türkçe sözlükte olması gerekenler

- **Ülkeler:** İngilizce kayıtlı. "Fransa → France", "İrlanda → EIRE", "Güney Afrika → RSA", "İngiltere / Birleşik Krallık → United Kingdom". Tam liste aktarımdan sonra `SELECT DISTINCT country` ile çıkarılır.
- **Ölçüler:** "ciro, satış tutarı, hasılat → net_sales", "kaç adet, satılan adet → sold_qty", "kaç fatura, sipariş sayısı → invoice_count", "iade, iptal → credit".
- **Tarihler:** Türkçe ay adları ve ekleri ("Mayıs'ta", "mart ayında"), "ilk çeyrek", "son 3 ay". Yıl verilmezse veri aralığına bakılır: Aralık dışındaki aylar sadece 2011'de var, sadece Aralık için yıl sorulur. Tanımlar (`linking.py`): "9 Aralık 2011" o gün; "ilk çeyrek" Ocak–Mart; "son 3 ay" verinin son takvim ayı dahil son üç takvim ayı (Ekim–Aralık 2011, Aralık 9'unda biter); "geçen yıl", "bu ay" gibi göreli ifadeler ve yılsız Aralık / dördüncü çeyrek belirsizdir.
- **Ürünler:** Ürün adları İngilizce. Ürünle ilgili test soruları ürün koduyla ya da İngilizce adıyla sorulur.

### Bilinen veri tuzakları (test sorusu olarak da kullanılır)

- Aynı gün iptal edilen çok büyük siparişler var (±80.995 adet): brüt satışı şişirir, net satışı etkilemez.
- "Satılan adet" (`sold_qty`) iptalleri düşer: net adettir (29 Kasım kararı, aktarım kuralı 0.2, prompt 1.3). Eski tanımla (sadece pozitif satırlar) tamamı 12 dakika sonra iptal edilen 80.995 adetlik PAPER CRAFT, LITTLE BIRDIE 2011'in ve Aralık 2011'in en çok satan ürünü görünüyordu. Test seti dosyası değişmedi (SHA-256 aynı) ama adet sorularının referans sonuçları değişti; karar test seti hiç çalıştırılmadan verildi. Geliştirme setindeki D sonuçları eski tanımla alındı, yeniden çalıştırılmalı.
- POST, DOT, M gibi kodlar ürün sıralamasında üst sıralara çıkabilir; `is_product = 1` filtresi bunu önler.
- Aynı faturada tekrar eden satırlar ayrı satır olarak kalır (bilinçli karar, raporda belirtilir).

## Sorgu akışı

Model bir SQL taslağı, açıklama isteği veya kapsam dışı yanıtı üretebilir. Tablodaki sayıları SQLite hesaplar.

1. **Eşleştirme:** `linking.py`, sözlükle ölçüyü, ülkeleri ve dönemi bulur. Ölçü belirsizse ("en çok satan" = adet mi tutar mı?) modele gitmeden açıklama sorusu döner.
2. **Prompt:** Şema, ölçü tanımları, eşleşen değerler ve geliştirme setinden en fazla dört örnek. Test soruları asla örnek olarak konmaz.
3. **Model:** Ollama structured output (ya da Gemini JSON modu), sıcaklık 0. Yanıt `MODEL_RESPONSE_SCHEMA`'ya uymak zorunda.
4. **Doğrulama:** SQLGlot (`dialect="sqlite"`) ile tek ifade, sadece `SELECT` ya da `WITH … SELECT`, tablolar sadece `sales` ve `products`. Ardından SQLite `EXPLAIN` ile hazırlanır; bilinmeyen sütun burada yakalanır. Parametre adları SQL'dekilerle eşleşmeli.
5. **Çalıştırma:** `file:...?mode=ro` + `PRAGMA query_only=ON`, 3 saniye süre sınırı (progress handler), en fazla 201 satır çekilir (200 gösterilir, 201. satır "kesildi" işareti).
6. **Tek düzeltme hakkı:** 4. ya da 5. adımda söz dizimi, sütun veya parametre hatası olursa hata mesajı ve ilk SQL modele geri verilir. İkinci hata `error` ile biter. Güvenlik reddi ve süre aşımı düzeltmeye gitmez.
7. **Sunum:** `present.py` tutarları GBP'ye çevirip iki ondalığa yuvarlar, grafik türünü sütunlardan seçer.

```json
{
  "kind": "query",
  "sql": "SELECT country, SUM(net_u) AS net_sales_u FROM sales WHERE invoice_at >= :start AND invoice_at < :end AND country IN (:c1, :c2) GROUP BY country ORDER BY net_sales_u DESC",
  "params": {"start": "2011-05-01 00:00:00", "end": "2011-06-01 00:00:00", "c1": "France", "c2": "Germany"},
  "metric": "net_sales",
  "message": null
}
```

| Durum | Ne zaman | Ekranda |
| --- | --- | --- |
| `ok` | Sorgu çalıştı, satır var | Soru, SQL, parametreler, tablo, grafik, süre |
| `empty` | Sorgu çalıştı, satır yok | SQL, sütun başlıklarıyla boş tablo, "Bu filtrelerle kayıt bulunamadı" |
| `clarify` | Ölçü ya da dönem belirsiz | Türkçe açıklama sorusu, sözlük eşleştirmesi seçenek ürettiğinde seçim düğmeleri |
| `unsupported` | Veride olmayan bilgi (maliyet, kâr, stok) | Eksik bilginin adı |
| `error` | İkinci hata, süre aşımı, model kapalı | Kısa hata açıklaması + denenen SQL |

Grafik kuralı: kategoriye göre sıralama → çubuk, zamana göre → çizgi, tek sayı → değer kartı. Grafik Streamlit'in yerleşik Altair desteğiyle çizilir.

## Değerlendirme

Ana metrik execution accuracy: 60 yanıtlanabilir sorudan kaçı referans SQL ile aynı sonucu veriyor. Hatalar ve çözülemeyen sorular paydada kalır. Tüm sayılar bizim çalıştırmalarımızdan gelir. Dosya biçimi: [`eval/README.md`](../eval/README.md).

### Test seti

- **60 yanıtlanabilir soru:** 20 filtre/gruplama, 20 sıralama veya iki tablolu, 20 zaman/iptal senaryosu. Hepsi tek anlamlı yazılır.
- **6 belirsiz soru:** doğru davranış `clarify`.
- **6 kapsam dışı soru:** doğru davranış `unsupported`.
- **Ayrı geliştirme seti:** 20 soru. Prompt ve sözlük sadece bununla ayarlanır; test seti 2 Aralık'ta dondurulur.
- Her sorunun referans SQL'ini bir kişi yazar, başka biri sonucu kontrol eder.

### Karşılaştırılan yöntemler (R5)

| Yöntem | Ne yapıyor | Neyi gösteriyor |
| --- | --- | --- |
| A · Şablon | 8–10 hazır SQL şablonu + anahtar kelime eşleştirme, LLM yok | Kural tabanlı yaklaşımın kapsam sınırı |
| B · Doğrudan LLM | Soru + şema, tek çağrı | Sözlüksüz taban çizgi |
| C · LLM + sözlük | B + Türkçe eşleştirme ve ölçü tanımları | Schema linking'in katkısı |
| D · Rowsetta (yerel) | C + tek düzeltme hakkı, yerel model | Seçilen sistem |
| E · Rowsetta (API) | D ile aynı akış, ticari model (Gemini Flash) | Yerel ve ticari model farkı: doğruluk, hız, maliyet, gizlilik |

A–D aynı çalıştırıcıyı ve SQL kontrolünü kullanır. B–D aynı yerel modeli ve ayarları kullanır. Gemini'nin ücretsiz katmanında gönderilen veri ürün geliştirmede kullanılabildiği için bu, gizlilik sütununa yazılır.

**İlk karşılaştırma (geliştirme seti, 28 Kasım, demo MacBook, `qwen2.5-coder:7b`).** Örnekler aynı setten geldiği için iyimser; rapordaki R5 tablosu dondurulmuş test setinden yapılır.

| Yöntem | SQL doğru | Açıklama / kapsam dışı | Medyan uçtan uca süre | Sonuç dosyası |
| --- | --- | --- | --- | --- |
| B | 5/8 | 0/2 | 6,8 sn | `eval/results/B_20261128T222843445077Z.csv` |
| C | 8/8 | 2/2 | 7,4 sn | `eval/results/C_20261128T223003127385Z.csv` |
| D | 8/8 | 2/2 | 7,3 sn | `eval/results/D_20261128T220918477045Z.csv` |

Prompt 1.4 ile (29 Kasım, "satılan adet" net) geliştirme setinde D: 20/20 ve E (`gemini-3.5-flash-lite`): 20/20. Geliştirme seti 20 soruya çıkınca D: 20/20 (`eval/results/D_20261128T224536042995Z.csv`); prompt'ta örneği olmayan D011–D020 de 10/10. Sorular, prompt ve eşleştirme aynı kişi tarafından yazıldığı için bu sayı da iyimser; test setini başka biri yazmalı. Kazancın tamamı B → C adımından (Türkçe eşleştirme ve ölçü tanımları) geliyor. D bu 10 soruda düzeltme hakkını hiç kullanmadı; etkisi test setinde ölçülecek. A ve E henüz çalıştırılmadı.

### Test seti sonuçları (resmi, 29 Kasım)

Dondurulmuş test seti (SHA-256 `3806e5b10d5f…`), demo MacBook, prompt 1.4, aktarım kuralı 0.2, tek çalıştırma. Tablo `python eval/summarize.py` çıktısıdır; dosyalar `eval/results/{A,B,C,D,E}_20261129T13…–14…Z.csv`.

| Yöntem | Doğruluk (60) | İlk deneme | Açıklama (6) | Kapsam dışı (6) | Düzeltilen | Medyan / p95 sn | Girdi / çıktı token |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A · Şablon | 17 (%28,3) | 17 | 0 | 0 | — | 0,0 / 0,0 | — |
| B · Doğrudan LLM | 24 (%40,0) | 24 | 0 | 3 | 0 | 6,7 / 8,4 | 48.026 / 9.976 |
| C · LLM + sözlük | 54 (%90,0) | 54 | 5 | 5 | 0 | 6,6 / 9,1 | 121.518 / 8.041 |
| D · Rowsetta (yerel, `qwen2.5-coder:7b`) | 54 (%90,0) | 54 | 5 | 5 | 0 | 6,4 / 8,3 | 121.518 / 8.041 |
| E · Rowsetta (`gemini-3.5-flash-lite`, ücretsiz katman) | 59 (%98,3) | 59 | 6 | 6 | 0 | 4,4 / 4,8 | 130.405 / 9.628 |

Kategoriye göre doğruluk (filtre / sıralama / zaman-iade, her biri 20): A 7/8/2, B 11/4/9, C 19/20/15, D 19/20/15, E 20/20/19. E'nin süresi ücretsiz katmanın 4,5 sn bekleme aralığını içermez. E için maliyet 0 (faturalama hesabı yok); gönderilen veri ücretsiz katmanda Google ürünlerinde kullanılabilir.

**Hata analizi (D).** Sekiz yanlışın hiçbiri SQL hatası değil; hepsi çalışan ama soruya uymayan sorgular. Bu yüzden düzeltme hakkı hiç tetiklenmedi ve C ile D aynı sonucu verdi.

- Eşleştirme yanlış ipucu verdi (4): T005 ve T053 "ilk / ikinci yarı" sözlükte yok, ipucu tüm 2011 oldu ve model ona uydu; T057 iki günlü aralık ("1 Aralık'tan 7 Aralık'a") tüm Aralık oldu; T069 "müşterilerimiz" eki tanınmadı, kapsam dışı yerine açıklama istendi.
- Model gruplamayı yanlış yaptı (3): T048 ülke sütununu atladı; T049 "günlük" için gün yerine saniyeli zaman damgasıyla grupladı (200 satırı aştı); T054 iki Aralık yerine Aralık 2010 – Aralık 2011 arasındaki 13 ayı listeledi.
- Belirsizlik fark edilmedi (1): T066 "en popüler" sözlükte yok; model açıklama istemeden adete göre cevapladı.
- E'nin tek yanlışı T054: Gemini hangi tarih aralıklarının kastedildiğini sordu.

Rapordaki hata örneği (başlık 7) için öneri: T005. Eşleştirme "2011'in ilk yarısı" için yanlış bir dönem ipucu (tüm 2011) verdi; model ipucuna güvenip Ocak–Aralık fatura sayısını döndürdü. Bu sonuçlardan sonra prompt veya sözlükte yapılan bir değişiklik bu tabloyu değiştirmez; sonraki sayılar "dondurma sonrası" diye ayrı raporlanır.

### Excel karşılaştırması (R7, 2 Aralık)

| Görev | Excel (KLM) | Rowsetta | Rowsetta doğru | Kazanç |
| --- | --- | --- | --- | --- |
| G1 · Haziran 2011, Hollanda net satış | 41,4 sn | 39,1 sn | evet | 2,3 sn |
| G2 · 2011'in ilk 5 ülkesi | 62,4 sn | 54,0 sn | evet | 8,3 sn |
| G3 · Ekim 2011'in ilk 3 ürünü (adet) | 68,2 sn | 49,8 sn | evet | 18,4 sn |
| G4 · 2011'de Fransa'ya aylık adet | 58,3 sn | 44,1 sn | evet | 14,2 sn |
| G5 · 2011'de İspanya'ya fatura sayısı | 44,7 sn | 24,4 sn | evet | 20,3 sn |
| **Toplam** | **275 sn** | **211 sn** | **5/5** | **64 sn (%23)** |

- **Yöntem:** Excel süresi Keystroke-Level Model ile hesaplandı (Card, Moran ve Newell, 1980; tuş 0,28 · fareyle hedefe gitme 1,10 · tık 0,10 · el değiştirme 0,40 · zihinsel hazırlık 1,35 sn). Rowsetta süresi = soruyu ve cevabı yazmanın aynı modelle hesaplanan süresi + demo MacBook'ta ölçülen yanıt süresi (D, `qwen2.5-coder:7b` Q4_K_M, prompt 1.4, tek çalıştırma). Adımlar `eval/excel_study/klm.py` içinde.
- **Excel lehine varsayımlar:** pivot tabloyu bilen, hiç hata yapmayan, menü aramayan kullanıcı; G5 için Excel 365 formülü hazır biliniyor. Gerçek kullanıcıda Excel süresi büyük olasılıkla daha uzun olur.
- **Rowsetta'da sürenin çoğu yazma:** soruyu ve cevabı yazmak 18–48 sn, yanıt süresi 6–8 sn. G1'in yanıtı ~16,5 sn sürdü; çalıştırmanın ilk sorusu olduğu için büyük olasılıkla modelin belleğe yüklenmesini içeriyor. Tabloda ölçülen değer kullanıldı.
- **En büyük kazanç zor görevlerde:** G5 (farklı fatura sayısı, Excel'de formül) ve G3 (ürün olmayan kodları ayıklama, pivotta iki filtre).

### Kaydedilecek ölçümler

- **Doğruluk:** ilk deneme ve düzeltme sonrası execution accuracy; sıralı sorularda sıra da kontrol edilir. Tutarlar yuvarlanmadan önce karşılaştırılır.
- **Davranış:** 6 belirsiz soruda doğru `clarify` oranı, 6 kapsam dışı soruda doğru `unsupported` oranı.
- **Düzeltme:** düzeltmeye giden sorgu sayısı ve bunların kaçının düzeldiği.
- **Hız:** medyan ve p95 uçtan uca süre (model ısınmışken), ilk açılış süresi, soru başına model çağrısı.
- **Maliyet:** API için gerçek token sayısı × liste fiyatı; yerel model için ek maliyet sıfır, donanım ve süre ayrıca yazılır.
- **Kazanç (R7):** 5 görev; Excel süresi Keystroke-Level Model ile hesaplanır, Rowsetta süresi aynı modelle yazma + ölçülen yanıt süresi. Doğru tamamlanan görev başına süre farkı raporlanır.
- **Hata örneği:** raporun 7. başlığı için en az bir yanlış cevap ve nedeni saklanır.

### 1. gün model denemesi

27 Kasım'da 10 geliştirme sorusuyla üç aday denenir: `qwen2.5-coder:7b` (GPT'nin seçimi), Qwen3 8B sınıfı daha yeni bir genel model ve Gemini Flash. Demo bilgisayarında en iyi doğruluk/süre dengesini veren yerel model D'nin modeli olur.

**Sonuç (28 Kasım, demo MacBook'u).** `python eval/pilot.py` ile 10 geliştirme sorusu (8 SQL, 1 belirsiz, 1 kapsam dışı), her modele aynı sıfır örnekli prompt ve tek deneme (düzeltme hakkı yok). Sonuç dosyaları: `eval/results/pilot_20261128T182022Z.csv` (Gemma, düşünme açık) ve `eval/results/pilot_20261128T205619Z.csv` (diğerleri).

| Model | Düşünme | SQL doğru | Açıklama / kapsam dışı | Medyan model süresi |
| --- | --- | --- | --- | --- |
| `qwen2.5-coder:7b-instruct-q4_K_M` | — | 6/8 | 0/2 | 5,6 sn |
| `gemma4:e4b` | açık | 7/8 | 0/2 | 23,4 sn |
| `gemma4:e4b` | kapalı | 4/8 | 1/2 | 3,9 sn |
| `qwen3:8b` | kapalı | 2/8 | 1/2 | 8,5 sn |

**Karar:** D yöntemi `qwen2.5-coder:7b-instruct-q4_K_M` ile çalışır: hızlı modeller içinde en doğrusu ve hataları büyük ölçüde eşleştirme ve düzeltme hakkıyla kapatılabilecek türden. Gemma düşünme açıkken daha doğru ama soru başına ~23 sn sürüyor. 8 soru küçük bir örnek; 1–2 soruluk farklar tesadüf olabilir. Gemini Flash henüz denenmedi (API anahtarı bekleniyor).

Ortak hatalar ve çözüldükleri yer:

- "9 Aralık" tüm Aralık olarak okundu; "Ireland" yazıldı ("EIRE" olmalı) → `linking.py` tarihi ve ülkeyi çözüp modele verir.
- Belirsiz ("en iyi") ve kapsam dışı ("stoğu") sorulara SQL yazıldı → `linking.py` bunları modele gitmeden yakalar; "stok → stoğu" gibi k/ğ yumuşamasına dikkat.
- Fatura sayısına iptal faturaları da katıldı (üç modelde de) → ekip kararı: iptaller sayılmayacaksa prompt bunu açıkça söyler.
- `qwen3:8b` düşünme açıkken 60 sn süre sınırını aştı ve parametre adlarını `:start` diye yazdı → istemci artık `think=False` gönderiyor ve baştaki `:`, `@`, `$` işaretini siliyor.

## Repo yapısı ve çalışma düzeni

```
SixthSense/
├── README.md                  # kurulum + tek çalıştırma komutu
├── requirements.txt
├── .env.example               # GEMINI_API_KEY=, OLLAMA_MODEL=
├── .gitignore                 # .env, data/, *.xlsx, *.sqlite, eval/results/
├── app.py                     # Streamlit
├── rowsetta/
│   ├── types.py               # ortak veri sınıfları (ilk gün)
│   ├── settings.py            # ortam ayarları
│   ├── linking.py
│   ├── prompts.py
│   ├── model.py
│   ├── sql.py
│   ├── pipeline.py
│   └── present.py
├── config/
│   ├── glossary_tr.json
│   └── non_product_codes.json
├── db/schema.sql
├── scripts/
│   ├── setup.sh               # bağımlılık + veri indir + aktar + ollama pull
│   └── import_uci.py
├── eval/
│   ├── README.md
│   ├── dev_questions.jsonl
│   ├── questions.jsonl
│   ├── templates.py           # yöntem A
│   └── run.py
├── tests/                     # GPT paketindeki doğrulama, pytest'e çevrildi
└── docs/
    ├── architecture.md
    ├── ai-usage.md
    └── archive/gpt-architecture-draft.md
```

R8 için Ollama açıkken repo kökünde şu komut çalıştırılır. Kurulum Excel dosyasını (22,6 MB) ve model ağırlıklarını indirir.

```bash
python3 -m venv .venv && . .venv/bin/activate && ./scripts/setup.sh && streamlit run app.py
```

### Çalışma kuralları

- Herkes kendi modülü için `feature/<modül>` branch'i açar; `main`'e küçük PR'larla, en az bir kişinin onayıyla girer.
- `types.py` 27 Kasım akşamı dondurulur. Değişiklik gerekirse grupta haber verilir.
- Her modülün en az bir testi olur ve 12 satırlık sentetik veriyle (`tests/fixtures/`) çalışır; gerçek veri gelmeden kimse beklemez. Testler: `python -m pytest -q`.
- API anahtarı sadece `.env`'de. Repoya anahtar girerse anahtar hemen iptal edilir.
- Yapay zekâ ile üretilen her parça PR açıklamasına "AI: araç, ne için, nasıl kontrol edildi" satırıyla yazılır ve [`docs/ai-usage.md`](ai-usage.md)'ye eklenir (R10).

## Yol haritası

Tüm işler bugün paralel başlıyor; her kontrol noktası bir öncekinin şartları tamamlanmadan geçilmez.

```mermaid
gantt
    title Rowsetta · 26 Kasım – 6 Aralık 2026
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Altyapı ve veri
    Repo iskeleti + types.py       :2026-11-26, 2d
    UCI aktarımı + sözlük          :2026-11-26, 3d
    section Model ve akış
    Model pilotu                   :2026-11-27, 2d
    Akış + SQL + düzeltme          :2026-11-27, 5d
    section Arayüz
    Streamlit ekranı               :2026-11-28, 5d
    section Değerlendirme
    Test seti (72 soru)            :2026-11-26, 7d
    Değerlendirme A–E              :2026-12-02, 2d
    Excel süre ölçümü              :2026-12-03, 1d
    section Rapor ve sunum
    Rapor + literatür              :2026-11-27, 9d
    Slaytlar + video               :2026-12-04, 2d
    section Kontrol noktaları
    Kayıt + ilk uçtan uca          :milestone, 2026-11-30, 0d
    Test seti dondurulur           :milestone, 2026-12-02, 0d
    Kod dondurma                   :milestone, 2026-12-04, 0d
    Teslim (her üye)               :milestone, 2026-12-06, 0d
```

1. **30 Kasım – Kayıt + ilk uçtan uca:** Excel kaydı "Complete"; gerçek veride bir Türkçe soru Streamlit'te SQL, tablo ve grafiğe ulaşıyor.
2. **2 Aralık – Test seti dondurulur:** 72 soru ve referans SQL'leri iki kişi tarafından kontrol edildi; prompt ve sözlük artık sadece geliştirme setine göre değişir.
3. **4 Aralık – Kod dondurma:** temiz bir bilgisayarda README'deki tek komutla kurulum çalışıyor; mimari çizimi koddan yeniden çizildi; tüm sonuç tabloları `eval/results/` dosyalarından.
4. **6 Aralık 23.59 – Teslim:** rapor PDF, sunum PDF, video linki ve repo linki her üyenin kendi hesabından yüklendi.

## Durum (30 Kasım)

Güncel ilerleme raporu: [`progress.md`](progress.md) (sonuçlar, kararlar, riskler, kalan işler, teslim kontrol listesinin durumu).

| # | Bileşen | Sahibi | Durum |
| --- | --- | --- | --- |
| 1 | Veri aktarımı | Mehmet Doruk Artan | ✅ 539.391 satır, aktarım kuralı 0.2 ("satılan adet" net) |
| 2 | Sözlük ve eşleştirme | Duygu Özbek | ✅ 37 ülke, dönemler, belirsizlik ve kapsam dışı; seçenek düğmeleri için `options` (yazan: Muhammed Said Tosun) |
| 3 | Prompt oluşturma | Muhammed Said Tosun | ✅ Prompt 1.4 |
| 4 | Model istemcisi | Muhammed Said Tosun | ✅ Ollama (`qwen2.5-coder:7b`) ve Gemini (`gemini-3.5-flash-lite`, ücretsiz katman) |
| 5 | SQL doğrulama ve çalıştırma | Mehmet Doruk Artan | ✅ |
| 6 | Akış denetleyicisi | Muhammed Said Tosun | ✅ Açıklama/kapsam dışı modelden önce, D ve E'de tek düzeltme hakkı |
| 7 | Sonuç sunumu | Nilsu Kına | ✅ GBP, grafik seçimi (yazan: Muhammed Said Tosun) |
| 8 | Arayüz | Nilsu Kına | ✅ Form, açıklama düğmeleri, SQL, GBP tablo, grafik |
| 9 | Değerlendirme | Mehmet Doruk Artan, Duygu Özbek | ✅ 20 geliştirme + 72 test sorusu (donduruldu), A–E çalıştırması, özet betiği |

Kontrol noktaları: 28 Kasım aktarım ✅ · 30 Kasım ilk uçtan uca akış ✅ (28 Kasım) · 2 Aralık test seti ✅ (29 Kasım'da donduruldu) · 4 Aralık kod dondurma ⏳ · 6 Aralık teslim ⏳.

## Teslim kontrol listesi

- [ ] **Kayıt:** Excel'de takım, T6 konusu ve her üyenin teknik bileşeni girildi, Status "Complete" (30 Kasım 23.59)
- [ ] **R1 Uygulama:** Streamlit, yazılan yeni soruya cevap veriyor
- [ ] **R2 Canlı demo:** videoda ve sunumda iki farklı yeni soru, biri zor
- [x] **R3 Mimari çizimi.** [Güncel çizim](rowsetta-mimari.svg) modelleri, çalışma yerlerini, dış hizmetleri ve SQL akışını gösterir.
- [ ] **R4 Literatür:** en az 5 kaynak (hedef 7), her biri açılıp doğrulandı
- [ ] **R5 Alternatifler:** A–E karşılaştırma tablosu, model seçimi gerekçesi dahil
- [ ] **R6 Sonuçlar:** test seti dondurulmuş, tüm sayılar `eval/results/` dosyalarından
- [ ] **R7 Kazanç:** Excel karşılaştırması, hesap yöntemiyle
- [x] **R8 Repo.** Teslimde README, tek kurulum komutu ve `requirements.txt` bulunmalı. Anahtarlar ve model ağırlıkları Git dışında tutulmalı. Temiz kurulum ve tarayıcı testi macOS ve Ubuntu'da geçti. Doğrulanan sürüm `claude/great-keller-9lz3qy` dalında.
- [ ] **R9 Rol tablosu:** raporda ve Excel'le aynı
- [ ] **R10 AI kullanımı:** raporda tablo + sunumda tek slayt
- [ ] **Rapor:** 9 başlık sırasıyla, en az bir hata örneği
- [ ] **Video:** en fazla 2 dakika, gizli pencerede link açılıyor
- [ ] **Teslim:** her üye kendi hesabından yükledi (6 Aralık 23.59)

## Görev dağılımı

En kritik bileşenler (veri, LLM akışı, SQL güvenliği, değerlendirme çalıştırıcısı) Mehmet Doruk Artan ve Muhammed Said Tosun'te; arayüz, sunum, Türkçe eşleştirme ve test seti Nilsu Kına ile Duygu Özbek'te.

| Üye | Teknik bileşenler (bileşen tablosundaki no.) | Dosyalar | Ek sorumluluk |
| --- | --- | --- | --- |
| Muhammed Said Tosun | 3 Prompt oluşturma · 4 Model istemcisi · 6 Akış denetleyicisi | `rowsetta/prompts.py`, `rowsetta/model.py`, `rowsetta/pipeline.py` | 27 Kasım model pilotu; tek düzeltme hakkı; B–E yöntemlerinin akıştaki ayarları; mimari çiziminin koddan yeniden çizimi (R3); slaytlar ve video (R2) |
| Mehmet Doruk Artan | 1 Veri aktarımı · 5 SQL doğrulama ve çalıştırma · 9 Değerlendirme (çalıştırıcı + yöntem A) | `scripts/import_uci.py`, `db/schema.sql`, `rowsetta/sql.py`, `eval/run.py`, `eval/templates.py` | `config/non_product_codes.json`; sonuç tabloları (`eval/results/`); rapor ve literatür (R4); rol tablosu (R9); temiz bilgisayarda kurulum testi (R8) |
| Nilsu Kına | 7 Sonuç sunumu · 8 Arayüz | `rowsetta/present.py`, `app.py` | Test setindeki referans SQL'lerin kontrolü; Excel süre ölçümü (R7) |
| Duygu Özbek | 2 Sözlük ve eşleştirme · 9 Değerlendirme (test seti) | `rowsetta/linking.py`, `config/glossary_tr.json`, `eval/questions.jsonl`, `eval/dev_questions.jsonl` | 72 soruluk test seti ve 20 soruluk geliştirme seti |

Kritik yol: gerçek veride test için Mehmet Doruk Artan'un aktarımı 28 Kasım'a, ilk uçtan uca akış için Muhammed Said Tosun'in `pipeline.py`'si 30 Kasım'a yetişmeli. O zamana kadar herkes `tests/fixtures/` içindeki sentetik veriyle çalışır.

### Sıradaki işler (28 Kasım – 6 Aralık)

Kalan bütün işler tarih ve bağımlılık sırasıyla. 28 Kasım'da sahibi olmayan işler (17–21) Mehmet Doruk Artan ve Muhammed Said Tosun'e verildi; ekip kabul etti. Muhammed Said Tosun'in bu işleri kod dondurmadan sonraya konuldu, çünkü 30 Kasım'a kadar kritik yolda o var.

| # | İş | Sahibi | Bağlı olduğu iş | Tarih |
| --- | --- | --- | --- | --- |
| 1 | ✅ İlk 10 geliştirme sorusu, SQL'leriyle | Muhammed Said Tosun | — | 29 Kasım |
| 2 | ✅ Model pilotu: 3 aday × 10 geliştirme sorusu (28 Kasım'da yapıldı; Gemini Flash bekliyor) | Muhammed Said Tosun | 1 | 29 Kasım |
| 3 | ✅ `linking.py` ve sözlükte tam ülke listesi (28 Kasım'da yapıldı) | Muhammed Said Tosun (Duygu Özbek'in yerine) | — | 29 Kasım |
| 4 | ✅ `prompts.py`, `model.py`, `pipeline.py` (28 Kasım; geliştirme setinde D: 10/10 prompt 1.1 ile; örnekler aynı setten olduğu için iyimser) | Muhammed Said Tosun | 2, 3 | 30 Kasım |
| 5 | ✅ `present.py` ve arayüzde grafik (28 Kasım'da yapıldı) | Muhammed Said Tosun (Nilsu Kına'nın yerine) | — | 30 Kasım |
| 6 | ✅ İlk uçtan uca akış: gerçek veride bir Türkçe soru → SQL, tablo, grafik (28 Kasım) | Muhammed Said Tosun, Nilsu Kına | 4, 5 | 30 Kasım |
| 7 | Excel kaydı: takım, T6 ve her üyenin teknik bileşeni, Status "Complete" | Herkes | — | 30 Kasım 23.59 |
| 8 | ✅ Kalan 10 geliştirme sorusu (28 Kasım'da yapıldı) | Muhammed Said Tosun (Duygu Özbek'in yerine) | — | 1 Aralık |
| 9 | ✅ 72 soruluk test seti ve referans SQL'leri (28 Kasım; Claude ile taslak, sistemde çalıştırılmadı) | Muhammed Said Tosun (Duygu Özbek'in yerine) | — | 2 Aralık |
| 10 | ✅ Referans SQL kontrolü ve dondurma (29 Kasım: 60 cevap ham Excel'den pandas ile bağımsız yeniden hesaplandı, 4 soru düzeltildi; SHA-256 `3806e5b10d5ff574…`, `tests/test_question_sets.py` korur) | Muhammed Said Tosun (Nilsu Kına'nın yerine, Claude ile) | 9 | 2 Aralık |
| 11 | ✅ B–E yöntemlerinin akıştaki ayarları (28 Kasım; B, C, D geliştirme setinde çalıştırıldı, E Gemini anahtarını bekliyor) | Muhammed Said Tosun | 4 | 2 Aralık |
| 12 | ✅ Açıklama sorusunun cevabını akışa geri verme (29 Kasım): belirsiz ölçüde [Satılan adet] [Net satış tutarı], yılsız Aralık / 4. çeyrekte [2010] [2011] düğmeleri; `pipeline.answer(..., choices=...)`, `LinkedQuestion.options`, `Answer.options` | Muhammed Said Tosun | 4 | 2 Aralık |
| 13 | ✅ A–E değerlendirmeleri ve sonuç tabloları (29 Kasım; "Test seti sonuçları" bölümü) | Muhammed Said Tosun (Mehmet Doruk Artan'ın yerine) | 10, 11 | 3 Aralık |
| 14 | ✅ Gemini (E) ücretsiz katmanda, faturalama hesabı yok (29 Kasım): `gemini-3.5-flash-lite` (15 RPM, 500 RPD); istekler 4,5 sn aralıklı, 429'da 10/20/40 sn bekleyip tekrar; geliştirme setinde E: 20/20 (prompt 1.4) | Muhammed Said Tosun (istemci), Mehmet Doruk Artan (çalıştırma) | 4 | 3 Aralık |
| 15 | ✅ Excel karşılaştırması (R7), Keystroke-Level Model ile (2 Aralık; "Excel karşılaştırması" bölümü): 5/5 doğru, Excel 275 sn → Rowsetta 211 sn, görev başına medyan kazanç 14,2 sn | Muhammed Said Tosun (Nilsu Kına'nın yerine) | 6 | 3 Aralık |
| 16 | ✅ Rapor için yanlış cevap örneği ve nedeni (29 Kasım; hata analizi, önerilen örnek T005) | Muhammed Said Tosun (Mehmet Doruk Artan'ın yerine) | 13 | 3 Aralık |
| 17 | ✅ 2 Aralık'ta macOS ve Ubuntu'da temiz kurulum, 207 test ve yerel modelle tarayıcı kontrolü geçti. [R8 sonuçları](progress.md#temiz-kurulum-r8-2-aralık) | Mehmet Doruk Artan | 13 | 4 Aralık |
| 18 | ✅ 2 Aralık · [Çalışan kodun mimari çizimi (R3)](rowsetta-mimari.svg) | Muhammed Said Tosun | 6 | 4 Aralık |
| 19 | Slaytlar ve en fazla 2 dakikalık video (R2) | Muhammed Said Tosun | 13 | 5 Aralık |
| 20 | Rapor (9 başlık) ve literatür; her kaynak açılıp doğrulanır (R4) | Mehmet Doruk Artan | 13, 15 | 6 Aralık |
| 21 | Rol tablosu, Excel kaydıyla aynı (R9) | Mehmet Doruk Artan | 7 | 6 Aralık |
| 22 | AI kullanımı (R10): herkes `docs/ai-usage.md`'deki kendi satırlarını tamamlar; rapor tablosu Mehmet Doruk Artan, slayt Muhammed Said Tosun | Herkes | — | 6 Aralık |
| 23 | Teslim: rapor, sunum, video ve repo linki, her üye kendi hesabından | Herkes | 19, 20 | 6 Aralık 23.59 |

## Kaynaklar

Raporda kullanılmadan önce her kaynağı ekipten biri açıp doğrulamalı (uydurma kaynak = 0).

**Literatür (R4, hedef 7)**

- Wang vd., [RAT-SQL](https://aclanthology.org/2020.acl-main.677/), ACL 2020 — schema linking.
- Pourreza ve Rafiei, [DIN-SQL](https://papers.neurips.cc/paper_files/paper/2023/hash/72223cc66f63ca1aa59edaec1b3670e6-Abstract-Conference.html), NeurIPS 2023 — ayrı düzeltme aşaması.
- Zhong, Yu ve Klein, [Distilled Test Suites](https://aclanthology.org/2020.emnlp-main.29/), EMNLP 2020 — sonuç üzerinden anlam kontrolü.
- Li vd., [BIRD](https://arxiv.org/abs/2305.03111), NeurIPS 2023 — gerçek değerler ve veri içeriğiyle test.
- Aktaş vd., [BIRDTurk](https://aclanthology.org/2026.sigturk-1.13/), SIGTURK 2026 — Türkçede performans düşüşü.
- Kanburoğlu ve Tek, [TURSpider](https://research.itu.edu.tr/en/publications/turspider-a-turkish-text-to-sql-dataset-and-llm-based-study/), IEEE Access 2024 — Spider'ın Türkçe insan çevirisi.
- Kanburoğlu ve Tek, [TUR2SQL](https://github.com/alibugra/TUR2SQL), UBMK 2023 — ilk açık Türkçe Text-to-SQL veri seti.

**Veri ve araçlar**

- [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) — Chen, D., DOI 10.24432/C5BW33
- [Ollama model etiketi](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M) · [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Gemini API fiyatlandırma ve ücretsiz katman](https://ai.google.dev/gemini-api/docs/pricing)
- [SQLGlot](https://sqlglot.com/sqlglot.html) · [Python sqlite3](https://docs.python.org/3/library/sqlite3.html) · [SQLite generated columns](https://sqlite.org/gencol.html)
- [Streamlit](https://docs.streamlit.io/get-started/fundamentals/main-concepts)
- Card, Moran ve Newell, [The keystroke-level model for user performance time with interactive systems](https://doi.org/10.1145/358886.358895), Communications of the ACM 23(7), 1980 — R7 hesap yöntemi (açılıp doğrulanacak).
