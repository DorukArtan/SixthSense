# Rowsetta – İlerleme raporu

2 Aralık 2026 (ilk sürüm 30 Kasım) · SixthSense · Teslim: 6 Aralık 2026, 23.59

Bu rapor projenin o anki durumunu özetler: neler bitti, hangi sonuçlar alındı, hangi kararlar verildi, neler kaldı. Ayrıntılar [`architecture.md`](architecture.md)'de, yapay zekâ kullanımının satır satır kaydı [`ai-usage.md`](ai-usage.md)'de. İşi devralacak kişi için özet: [`devir-teslim.md`](devir-teslim.md).

## Özet

- **Sistem uçtan uca çalışıyor.** Streamlit'te Türkçe soru → doğrulanmış SQL → GBP tablo ve grafik; belirsiz sorularda seçenek düğmeleri, verisi olmayan sorularda açıklama. İlk uçtan uca akış 28 Kasım'da, hedeften (30 Kasım) iki gün önce çalıştı.
- **Resmi test sonucu:** dondurulmuş 72 soruluk test setinde yerel Rowsetta (D) %90, Gemini ile (E) %98,3 doğruluk. Kazancın neredeyse tamamı Türkçe eşleştirmeden (B → C: %40 → %90).
- **Excel karşılaştırması (R7):** 5 görevin 5'ini Rowsetta doğru cevapladı. Keystroke-Level Model'e göre Excel'de 275 sn süren iş Rowsetta'da 211 sn; görev başına medyan kazanç 14,2 sn.
- Görev tablosuna göre **23 işten 17'si bitti**. Temiz kurulum macOS ve Ubuntu'da doğrulandı. R8 düzeltmeleri `463d077` commit'iyle yayımlandı.
- **Kontrol edilmeli:** Excel kaydının (7. iş) son günü 30 Kasım'dı; yapıldığı repodan görülemiyor.
- 4 Aralık kod dondurması için hazırlanan [mimari çizim](rowsetta-mimari.svg) `claude/great-keller-9lz3qy` dalında.

## Görevler: hangisi tamam, hangisi kalan

Numaralar `architecture.md` içindeki "Sıradaki işler" tablosuyla aynıdır. ✅ bitti · 🟡 sürüyor · ⏳ yapılacak · ❓ durumu repodan görülemiyor.

| # | İş | Kim | Tarih | Durum |
| --- | --- | --- | --- | --- |
| 1 | İlk 10 geliştirme sorusu ve SQL'leri | Said (Duygu yerine) | 29 Kas | ✅ 28 Kas |
| 2 | Model pilotu (3 aday) | Said | 29 Kas | ✅ 28 Kas · `qwen2.5-coder:7b` seçildi |
| 3 | `linking.py` ve tam ülke listesi | Said (Duygu yerine) | 29 Kas | ✅ 28 Kas · 37 ülke |
| 4 | `prompts.py`, `model.py`, `pipeline.py` | Said | 30 Kas | ✅ 28 Kas · prompt 1.4 |
| 5 | `present.py` ve grafik | Said (Nilsu yerine) | 30 Kas | ✅ 28 Kas |
| 6 | İlk uçtan uca akış (Streamlit) | Said, Nilsu | 30 Kas | ✅ 28 Kas |
| 7 | Excel kaydı: takım, T6, her üyenin bileşeni | Herkes | 30 Kas 23.59 | ❓ Yapıldı mı kontrol edilmeli |
| 8 | Kalan 10 geliştirme sorusu | Said (Duygu yerine) | 1 Ara | ✅ 28 Kas |
| 9 | 72 soruluk test seti ve SQL'leri | Said (Duygu yerine) | 2 Ara | ✅ 28 Kas |
| 10 | Referans SQL kontrolü ve dondurma | Said (Nilsu yerine) | 2 Ara | ✅ 29 Kas · SHA-256 `3806e5b10d5f…` |
| 11 | B–E yöntem ayarları | Said | 2 Ara | ✅ 28 Kas |
| 12 | Açıklama düğmeleri (ölçü, yıl) | Said | 2 Ara | ✅ 29 Kas |
| 13 | A–E değerlendirmesi, test setinde | Said (Doruk yerine) | 3 Ara | ✅ 29 Kas · D 54/60, E 59/60 |
| 14 | Gemini (E), ücretsiz katman | Said, Doruk | 3 Ara | ✅ 29 Kas |
| 15 | Excel karşılaştırması (R7), KLM | Said (Nilsu yerine) | 3 Ara | ✅ 2 Ara · 5/5 doğru, medyan kazanç 14,2 sn |
| 16 | Rapor için hata örneği | Said (Doruk yerine) | 3 Ara | ✅ 29 Kas · T005 |
| 17 | Temiz bilgisayarda tek komutla kurulum (R8) | Doruk | 4 Ara | ✅ 2 Ara · macOS ve Ubuntu'da gerçek modelle tarayıcı kontrolü ve 207 test geçti. |
| 18 | Mimari çizimi, çalışan koddan (R3) | Said | 4 Ara | ✅ 2 Ara · [Bileşenler ve veri akışı](rowsetta-mimari.svg) |
| 19 | Slaytlar ve en fazla 2 dakikalık video (R2) | Said | 5 Ara | ⏳ |
| 20 | Rapor (9 başlık) ve literatür doğrulama (R4) | Doruk | 6 Ara | ⏳ |
| 21 | Rol tablosu (R9) | Doruk | 6 Ara | ⏳ |
| 22 | `ai-usage.md`'deki "TBD"ler (R10) | Herkes | 6 Ara | ⏳ |
| 23 | Teslim: rapor, sunum, video, repo linki | Herkes, kendi hesabından | 6 Ara 23.59 | ⏳ |

Görev tablosuna göre 17 iş tamamlandı. Listenin dışında bitenler: kod incelemesindeki 9 hatanın düzeltilmesi, "satılan adet"in net olarak yeniden tanımlanması, sonuç özeti betiği, bu rapor.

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

### Temiz kurulum (R8, 2 Aralık)

`0383328` sürümünün temiz klonlarına yerel R8 düzeltmeleri uygulandı. İlk README komutunda sistem Python'u her iki ortamda da paket kurulumunu PEP 668 nedeniyle reddetti. Güncel README komutu önce `.venv` oluşturuyor. İki kurulum da UCI dosyasını indirip SQLite'a 539.391 satır aktardı. Her iki ortamda 207 test geçti.

Her iki ortamın tarayıcı testinde de yeni Türkçe soru için SQL, tablo ve çubuk grafik görüntülendi. İki tablodaki tutarlar bağımsız SQLite sorgusuyla eşleşti. Finlandiya £205,16, İsveç £509,50 çıktı.

| Ortam | Sorunun gönderilmesiyle sonucun ekranda görünmesi arasındaki süre (tek deneme) |
| --- | --- |
| macOS, Homebrew Python 3.12.9 | 25,44 sn |
| Ubuntu 24.04.5 ARM64, OrbStack sanal makinesi, Python 3.12.3, 8 GiB, yalnız CPU | Soğuk başlangıçta 405,13 sn (6 dk 45 sn) |

Ubuntu'da Ollama modeli boş depoya indirildi. İlk iki deneme 60 ve 120 sn'de zaman aşımına uğradı. Son denemede arayüz, Ollama yanıtını parçalar halinde okudu. 120 sn'lik sınır iki parça arasında veri gelmeden geçen süreye uygulanıyor.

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

1. Teslimde, temiz kurulumdan geçen sürümü içeren GitHub dalının bağlantısı kullanılmalı.
2. **R7:** Excel süreleri Keystroke-Level Model (Card, Moran ve Newell, 1980) ile hesaplandı, Rowsetta'nın yanıt süresi ölçüldü. Raporda yöntem adıyla ve varsayımlarıyla belirtilmeli; kaynak açılıp doğrulanmalı (20. iş).
3. **Yapay zekânın payı büyük ve aynı yerde toplanmış.** Test setini ve kontrolünü, eşleştirmeyi ve prompt'u aynı asistan yazdı; bu `ai-usage.md`'de açıkça kayıtlı ve sonuçlar iyimser olabilir. Ders kuralı gereği her üye bu parçaları açıklayabilmeli.
4. README'deki sanal ortam adımı macOS ve Ubuntu'da PEP 668 kurulum hatasını giderdi. Yalnız CPU kullanan makinedeki yanıt süreleri ve tarayıcı kontrolü [R8 sonuçlarında](#temiz-kurulum-r8-2-aralık).
5. **`types.py` sözleşmesi iki kez genişledi** (`LinkedQuestion.unsupported`, `options`; `Answer.options`). Varsayılanlı alanlar, eski kod bozulmaz; ekibe duyurulmalı.

## Kalan işler

Yukarıdaki "Görevler" tablosunda ⏳, 🟡 ve ❓ olan satırlar.

## Teslim kontrol listesi

| Şart | Durum |
| --- | --- |
| Kayıt (Excel) | ❓ Son gün 30 Kasım'dı; kontrol edilmeli |
| R1 Uygulama yeni soruya cevap veriyor | ✅ |
| R2 Canlı demo (iki yeni soru, biri zor) | ⏳ Video ve sunumda |
| R3 Mimari çizimi koddan | ✅ [Çizim](rowsetta-mimari.svg) kullanıcı girdisinden çıktıya veri akışını, bileşenlerin çalıştığı yerleri, modelleri ve dış servisleri gösteriyor. |
| R4 Literatür (en az 5, hedef 7, doğrulanmış) | ⏳ 7 kaynak listelendi, doğrulanmadı |
| R5 A–E karşılaştırması ve model seçimi gerekçesi | ✅ Tablo ve pilot belgede |
| R6 Dondurulmuş test seti, sayılar `eval/results/`'tan | ✅ |
| R7 Excel karşılaştırması, hesap yöntemiyle | ✅ 5/5 doğru, 275 → 211 sn |
| R8 Repo: README, tek komut, anahtar/ağırlık yok, temiz bilgisayarda denendi | ✅ macOS ve Ubuntu kurulumları doğrulandı. Test edilen sürüm `claude/great-keller-9lz3qy` dalında (`463d077`). |
| R9 Rol tablosu | 🟡 Belgede var, raporda yok |
| R10 Yapay zekâ kullanımı | 🟡 Kayıt tutuluyor; "TBD"ler ve rapor tablosu kaldı |

## Nasıl çalıştırılır

```bash
python3 -m venv .venv && . .venv/bin/activate && ./scripts/setup.sh && streamlit run app.py
.venv/bin/python -m pytest -q           # 207 test
.venv/bin/python eval/run.py --method D # test setinde D (E için .env'de GEMINI_API_KEY)
.venv/bin/python eval/summarize.py      # sonuç tablosu
```
