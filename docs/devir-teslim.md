# Devir teslim raporu

2 Aralık 2026 · Hazırlayan: Muhammed Said Tosun (Claude ile) · Teslim: 6 Aralık 2026, 23.59

Bu belge, 28 Kasım – 2 Aralık arasındaki çalışmayı devralacak kişi veya yapay zekâ oturumu içindir. Sonuçların ve görevlerin tamamı [`progress.md`](progress.md)'de; tasarım ve görev sahipleri [`architecture.md`](architecture.md)'de. Buradaki bilgiler o iki belgenin önüne geçmez; çelişki varsa onlar doğrudur.

## 1. Görev tablosuna göre 23 işten 16'sı bitti

- **Sistem uçtan uca çalışıyor:** Türkçe soru → eşleştirme → prompt → model → doğrulanmış SQL → GBP tablo ve grafik. Belirsiz soruda seçenek düğmeleri, verisi olmayan soruda açıklama var.
- **Resmi test sonucu (29 Kasım, dondurulmuş set):** A 17/60 · B 24/60 · C 54/60 · D 54/60 · E 59/60. Düzeltme hakkı hiç tetiklenmedi. Hata örneği: T005.
- **R7 (2 Aralık):** Rowsetta 5/5 doğru; Keystroke-Level Model'e göre Excel 275 sn, Rowsetta 211 sn; görev başına medyan kazanç 14,2 sn.
- R8 kapsamında macOS ve Ubuntu'da tek komutla temiz kurulum, 207 test ve gerçek yerel modelle tarayıcı kontrolü geçti.
- R8 düzeltmeleri `claude/great-keller-9lz3qy` dalında. Mimari çizimi, sunum, rapor ve teslim açık.

## 2. Kalan işler (sırayla)

| # | İş | Kim | Son tarih | Ne gerekiyor |
| --- | --- | --- | --- | --- |
| 7 | Excel kaydı (takım, T6, bileşenler) | Herkes | 30 Kas (geçti) | Yapıldı mı, grupta sorulmalı. Repodan görülemiyor. |
| 18 | Mimari çizimi, çalışan koddan (R3) | Said | 4 Ara | Model adı, sağlayıcı, nicemleme (Q4_K_M) ve her parçanın nerede çalıştığı çizimde olmalı. |
| 19 | Slaytlar + en fazla 2 dk video (R2) | Said | 5 Ara | Videoda iki yeni soru, biri zor; test setinden olmamalı. |
| 20 | Rapor (9 başlık) + literatür (R4) | Doruk | 6 Ara | En az 5 kaynak (hedef 7), her biri açılıp doğrulanır; KLM kaynağı dahil. |
| 21 | Rol tablosu (R9) | Doruk | 6 Ara | Excel kaydıyla aynı olmalı. |
| 22 | `ai-usage.md`'deki "TBD"ler (R10) | Herkes | 6 Ara | Herkes kendi satırını tamamlar; raporda tablo, sunumda tek slayt. |
| 23 | Teslim: rapor, sunum, video, repo linki | Herkes, kendi hesabından | 6 Ara 23.59 | |

## 3. 17. iş: temiz kurulum testi (R8)

**2 Aralık'ta tamamlandı.** README komutu sanal ortamı oluşturup kurulumu çalıştırıyor. Yerel düzeltmelerle her iki tarayıcı testinde de SQL, tablo ve çubuk grafik göründü. Tablodaki Finlandiya ve İsveç tutarları SQLite sorgusuyla doğrulandı. Tek denemede sonucun görünmesi macOS'ta 25,44 sn, yalnız CPU kullanan Ubuntu sanal makinesinde 405,13 sn sürdü. [Ortamlar ve ölçüm](progress.md#temiz-kurulum-r8-2-aralık)

## 4. Değiştirilmemesi gerekenler

- **Test seti donduruldu:** `eval/questions.jsonl`, SHA-256 `3806e5b10d5ff5741751698723c4428ffb0a773c65bbb2df3d1c140bafa34912`. Bu sonuçlardan sonra prompt, sözlük veya eşleştirme değişirse yeni sayılar "dondurma sonrası" diye ayrı raporlanır; resmi tablo değişmez.
- **Prompt sürümü 1.4** (`rowsetta/prompts.py`). Değişirse sürüm artırılır ve `ai-usage.md`'ye yazılır.
- **Veri kuralları (aktarım kuralı 0.2):** para tam sayı birimde (1 GBP = 10.000); satılan adet = net adet (iptaller düşülür); fatura sayısı = `COUNT(DISTINCT CASE WHEN net_qty > 0 THEN invoice_no END)`.
- **Gemini sadece ücretsiz katmanda:** faturalama hesabı yok; `gemini-3.5-flash-lite`, istekler arası 4,5 sn, 429'da 10/20/40 sn bekleme.
- **R7 ifadesi:** Excel süreleri Keystroke-Level Model ile *hesaplandı* (Card, Moran ve Newell, 1980); bu bir kullanıcı ölçümü diye sunulmaz, yöntem adıyla ve varsayımlarıyla yazılır. Yapay zekâ ajanları katılımcı olarak kullanılmaz.

## 5. Açık konular

1. Teslimde, doğrulanan kurulum ve Ollama düzeltmelerini içeren dalın bağlantısı kullanılmalı.
2. **Sonuç dosyaları repoda yok.** `eval/results/` `.gitignore`'da; resmi A–E çalıştırmasının (`*_20261129*.csv`) ve R7 ölçümünün (`eval/excel_study/results/D_20261202*.csv`) CSV'leri sadece Said'in Mac'inde. R6 "sayılar `eval/results/`'tan" diyor; değerlendiren kişi doğrulayabilsin diye bu resmi CSV'lerin repoya eklenmesi düşünülmeli (ekip kararı).
3. **Yapay zekânın payı büyük ve aynı yerde toplanmış:** test seti, kontrolü, eşleştirme ve prompt aynı asistanla yazıldı. `ai-usage.md`'de kayıtlı; her üye bu parçaları açıklayabilmeli.
4. **`types.py` sözleşmesi genişledi** (`LinkedQuestion.unsupported`, `options`; `Answer.options`). Ekibe duyurulmalı.

## 6. Çalışma kuralları

- Belgeler Türkçe; kod, yorum ve commit mesajları İngilizce.
- Yapay zekâyla yapılan her iş `docs/ai-usage.md` tablosuna bir satır olarak eklenir: tarih, araç, ne yapıldı, tür, kim, nasıl doğrulandı.
- Davranış değiştiren her kod değişikliği önce başarısız bir testle başlar.
- Rapordaki her sayı kendi çalıştırmamızdan gelir; her kaynak açılıp doğrulanır.
- `.env`, `data/`, `*.xlsx`, `*.sqlite` ve model dosyaları commit edilmez.

## 7. Sık kullanılan komutlar

```bash
python3 -m venv .venv && . .venv/bin/activate && ./scripts/setup.sh && streamlit run app.py
.venv/bin/python -m pytest -q            # 207 test
python eval/run.py --method D            # test setinde D; E için .env'de GEMINI_API_KEY
python eval/summarize.py                 # sonuç tablosu
python eval/run.py --method D --questions eval/excel_study/tasks.jsonl --output-dir eval/excel_study/results
python eval/excel_study/klm.py           # R7 tablosu
```
