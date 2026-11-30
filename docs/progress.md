# Rowsetta – İlerleme raporu

30 Kasım 2026 · SixthSense · Teslim: 6 Aralık 2026, 23.59

Bu rapor projenin o anki durumunu özetler: neler bitti, hangi sonuçlar alındı, hangi kararlar verildi, neler kaldı. Ayrıntılar [`architecture.md`](architecture.md)'de, yapay zekâ kullanımının satır satır kaydı [`ai-usage.md`](ai-usage.md)'de.

## Özet

- **Sistem uçtan uca çalışıyor.** Streamlit'te Türkçe soru → doğrulanmış SQL → GBP tablo ve grafik; belirsiz sorularda seçenek düğmeleri, verisi olmayan sorularda açıklama. İlk uçtan uca akış 28 Kasım'da, hedeften (30 Kasım) iki gün önce çalıştı.
- **Resmi test sonucu:** dondurulmuş 72 soruluk test setinde yerel Rowsetta (D) %90, Gemini ile (E) %98,3 doğruluk. Kazancın neredeyse tamamı Türkçe eşleştirmeden (B → C: %40 → %90).
- **23 işten 14'ü bitti**, 15. işin hazırlığı tamam. Kod tarafında açık iş yok; kalanlar ölçüm (R7), kurulum testi, mimari çizimi, sunum, rapor ve teslim.
- **Bugün son gün:** Excel kaydı (7. iş) 30 Kasım 23.59.

## Sonuçlar

### Test seti (resmi, 29 Kasım)

Dondurulmuş test seti (SHA-256 `3806e5b10d5f…`), demo MacBook, prompt 1.4, tek çalıştırma. Kaynak: `python eval/summarize.py` ve `eval/results/*_20261129*.csv`.

| Yöntem | Doğruluk (60) | Açıklama (6) | Kapsam dışı (6) | Medyan / p95 süre |
| --- | --- | --- | --- | --- |
| A · Şablon, LLM yok | 17 (%28,3) | 0 | 0 | 0,0 / 0,0 sn |
| B · Doğrudan LLM | 24 (%40,0) | 0 | 3 | 6,7 / 8,4 sn |
| C · LLM + Türkçe eşleştirme | 54 (%90,0) | 5 | 5 | 6,6 / 9,1 sn |
| D · Rowsetta, yerel (`qwen2.5-coder:7b`, Q4_K_M) | 54 (%90,0) | 5 | 5 | 6,4 / 8,3 sn |
| E · Rowsetta, Gemini (`gemini-3.5-flash-lite`, ücretsiz) | 59 (%98,3) | 6 | 6 | 4,4 / 4,8 sn |

- **Düzeltme hakkı hiç tetiklenmedi** (C = D). D'nin 8 yanlışının hiçbiri SQL hatası değil; hepsi çalışan ama soruya uymayan sorgular.
- **Hataların kaynağı:** 4'ü eşleştirmenin yanlış dönem ipucu ("ilk yarı", iki günlü aralık) veya tanınmayan ek ("müşterilerimiz"); 3'ü modelin gruplama hatası; 1'i fark edilmeyen belirsizlik ("en popüler"). Rapordaki hata örneği için öneri: T005.
- Bu sonuçlardan sonra prompt veya sözlük değiştirilmedi. Sonradan yapılacak her değişikliğin sayıları "dondurma sonrası" diye ayrı raporlanmalı.

### Geliştirme seti (20 soru)

Prompt 1.4 ile D 20/20, E 20/20. Örnekler bu setten geldiği ve sorular, prompt ve eşleştirme aynı kişi tarafından yazıldığı için iyimser.

### Model pilotu (28 Kasım, 10 geliştirme sorusu, düzeltmesiz)

`qwen2.5-coder:7b` 6/8 SQL, 5,6 sn · `gemma4:e4b` düşünme açık 7/8, 23,4 sn · düşünme kapalı 4/8, 3,9 sn · `qwen3:8b` 2/8, 8,5 sn. Hızlı modeller içinde en doğrusu olduğu için D'de `qwen2.5-coder:7b` seçildi.

## Yapılanlar

| Alan | Ne yapıldı |
| --- | --- |
| Veri | UCI Online Retail aktarımı: 541.909 satırdan 539.391'i kabul (aktarım kuralı 0.2). Salt okunur SQLite. |
| SQL güvenliği | Tek SELECT, tablo izinleri, 3 sn süre ve 200 satır sınırı, 10 MB değer sınırı, sondaki `;;` toleransı. |
| Türkçe eşleştirme | `linking.py`: ölçü, 37 ülke, gün/ay/yıl/çeyrek/"son N ay", stok kodu, belirsizlik (ölçü, dönem) ve kapsam dışı konular; k/p/t yumuşaması (stoğu, adedi, çeyreği). |
| Prompt, model, akış | Prompt 1.4; Ollama ve Gemini istemcileri; modelden önce açıklama/kapsam dışı; D ve E'de tek düzeltme hakkı; Gemini ücretsiz katman için 4,5 sn aralık ve 429'da tekrar. |
| Arayüz | Soru formu, açıklama düğmeleri (ölçü, yıl), SQL ve parametreler, GBP tablo, çubuk/çizgi grafik ve değer kartı, süreler. |
| Değerlendirme | 20 geliştirme sorusu; 72 soruluk test seti (60 cevabı ham Excel'den pandas ile bağımsız yeniden hesaplandı, 29 Kasım'da donduruldu); A–E çalıştırması; özet betiği (`eval/summarize.py`); R7 için Excel çalışma seti (`eval/excel_study/`). |
| Kalite | Kod incelemesinde bulunan 9 hata düzeltildi; 195 test, her yeni davranış için önce başarısız olan test. Graphify ile kod–belge bilgi grafı (`graphify-out/`). |

## Alınan kararlar

| Tarih | Karar |
| --- | --- |
| 28 Kasım | D'nin modeli `qwen2.5-coder:7b-instruct-q4_K_M` (pilot sonucu). |
| 28 Kasım | Ollama'da düşünme kapalı (`think=False`); `qwen3:8b` düşünürken 60 sn sınırını aşıyordu. |
| 28 Kasım | Atanmamış işler Doruk'a (rapor, literatür, rol tablosu, kurulum testi) ve Said'e (mimari çizimi, slaytlar, video) verildi; ekip kabul etti. |
| 29 Kasım | Test seti donduruldu; değişirse `tests/test_question_sets.py` başarısız olur. |
| 29 Kasım | "Satılan adet" iptaller düşülmüş net adettir (tamamen iptal edilen 80.995 adetlik sipariş artık sıralamalarda çıkmıyor). Karar test seti çalıştırılmadan verildi. |
| 29 Kasım | E yöntemi Gemini ücretsiz katmanında, faturalama hesabı olmadan çalışır (`gemini-3.5-flash-lite`, 15 istek/dk, 500 istek/gün). |
| 29 Kasım | "Son N ay" = verinin son takvim ayı dahil son N takvim ayı. |

## Riskler ve açık konular

1. **Çalışmanın hiçbiri henüz GitHub'da değil.** 28–30 Kasım'da yapılan commit'ler sadece Said'in bilgisayarında ve Claude oturumunda var; Doruk, Nilsu ve Duygu'da yok. Said'in kendi bilgisayarından `claude/great-keller-9lz3qy` dalını push edip `main`'e PR açması gerekiyor.
2. **R7:** Excel süreleri Keystroke-Level Model (Card, Moran ve Newell, 1980) ile hesaplanır, Rowsetta süreleri ölçülür (`eval/excel_study/klm.py`). Raporda yöntem adıyla belirtilir; yapay zekâ ajanlarının süresi insan kazancını ölçmediği için kullanılmaz.
3. **Yapay zekânın payı büyük ve aynı yerde toplanmış.** Test setini ve kontrolünü, eşleştirmeyi ve prompt'u aynı asistan yazdı; bu `ai-usage.md`'de açıkça kayıtlı ve sonuçlar iyimser olabilir. Ders kuralı gereği her üye bu parçaları açıklayabilmeli.
4. **Temiz kurulum denenmedi.** `setup.sh` paketleri sistem Python'una kurar; Said'in Mac'inde `python3` PlatformIO'nun Python'uydu ve `.venv` gerekti. 17. işte temiz bir bilgisayarda denenmeli; gerekirse `setup.sh` sanal ortam kurmalı.
5. **`types.py` sözleşmesi iki kez genişledi** (`LinkedQuestion.unsupported`, `options`; `Answer.options`). Varsayılanlı alanlar, eski kod bozulmaz; ekibe duyurulmalı.
6. **README eski:** "modules raise NotImplementedError" diyor; teslimden önce güncellenmeli.

## Kalan işler

| # | İş | Kim | Tarih |
| --- | --- | --- | --- |
| 7 | Excel kaydı: takım, T6, her üyenin bileşeni | Herkes | **30 Kasım 23.59** |
| 15 | Excel karşılaştırması (R7): 5 görevi D ile çalıştırıp `klm.py` tablosunu almak | Said veya Nilsu | 3 Aralık |
| 17 | Temiz bilgisayarda tek komutla kurulum (R8) | Doruk | 4 Aralık |
| 18 | Mimari çizimi, çalışan koddan (R3) | Said | 4 Aralık |
| 19 | Slaytlar ve en fazla 2 dakikalık video (R2) | Said | 5 Aralık |
| 20 | Rapor (9 başlık) ve literatür: 7 kaynağın her biri açılıp doğrulanır (R4) | Doruk | 6 Aralık |
| 21 | Rol tablosu, Excel kaydıyla aynı (R9) | Doruk | 6 Aralık |
| 22 | `ai-usage.md`'deki "TBD"ler (R10) | Herkes | 6 Aralık |
| 23 | Teslim: rapor, sunum, video, repo linki | Herkes, kendi hesabından | 6 Aralık 23.59 |

## Teslim kontrol listesi

| Şart | Durum |
| --- | --- |
| Kayıt (Excel) | ⏳ Bugün |
| R1 Uygulama yeni soruya cevap veriyor | ✅ |
| R2 Canlı demo (iki yeni soru, biri zor) | ⏳ Video ve sunumda |
| R3 Mimari çizimi koddan | ⏳ 18. iş |
| R4 Literatür (en az 5, hedef 7, doğrulanmış) | ⏳ 7 kaynak listelendi, doğrulanmadı |
| R5 A–E karşılaştırması ve model seçimi gerekçesi | ✅ Tablo ve pilot belgede |
| R6 Dondurulmuş test seti, sayılar `eval/results/`'tan | ✅ |
| R7 Excel karşılaştırması, hesap yöntemiyle | 🟡 KLM hesabı hazır; Rowsetta ölçümü kaldı |
| R8 Repo: README, tek komut, anahtar/ağırlık yok, temiz bilgisayarda denendi | 🟡 Push ve temiz kurulum testi bekliyor |
| R9 Rol tablosu | 🟡 Belgede var, raporda yok |
| R10 Yapay zekâ kullanımı | 🟡 Kayıt tutuluyor; "TBD"ler ve rapor tablosu kaldı |

## Nasıl çalıştırılır

```bash
python -m venv .venv && source .venv/bin/activate
./scripts/setup.sh            # paketler, UCI verisi, SQLite, yerel model
streamlit run app.py          # arayüz
python -m pytest -q           # 195 test
python eval/run.py --method D # test setinde D (E için .env'de GEMINI_API_KEY)
python eval/summarize.py      # sonuç tablosu
```
