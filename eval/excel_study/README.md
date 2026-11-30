# Excel ile süre karşılaştırması (R7)

Sorumlu: Nilsu Kına · Hazırlık: Muhammed Said Tosun (Claude ile), 29 Kasım 2026

Soru: SQL bilmeyen bir analist aynı soruları Excel'de mi, Rowsetta'da mı daha hızlı ve doğru cevaplar? Sonuç, raporda "doğru tamamlanan görev başına kazanılan süre" olarak verilir.

## Seçilen yöntem (30 Kasım): KLM hesabı + ölçülen Rowsetta süresi

Excel süreleri Keystroke-Level Model (Card, Moran ve Newell, 1980) ile hesaplanır; Rowsetta süreleri demo bilgisayarında ölçülür. Adımlar, operatör süreleri ve varsayımlar `klm.py` içinde açıkça yazılıdır; belirsiz her noktada Excel lehine seçilmiştir (pivot tabloyu bilen, hata yapmayan kullanıcı). Rowsetta'nın yanlış cevapladığı göreve kazanç yazılmaz.

```bash
python eval/run.py --method D --questions eval/excel_study/tasks.jsonl --output-dir eval/excel_study/results
python eval/excel_study/klm.py
```

Aşağıdaki kullanıcı çalışması isteğe bağlıdır; katılımcı bulunursa KLM sonucunu doğrulamak için yapılır.

## Kullanıcı çalışması (isteğe bağlı)

### Hazırlık (bir kez, ~10 dk)

1. Excel dosyasını üret (~1,5 dk, 27 MB, `data/` altında kalır, repoya girmez):

   ```bash
   python eval/excel_study/export_excel.py
   ```

   `data/excel_study.xlsx` iki sayfa içerir: **Veri** (Rowsetta'nın kullandığı 539.391 satırın aynısı) ve **Tanımlar** (net satış, satılan adet, fatura sayısı, gerçek ürün). Excel kullanıcısı da aynı veriyi ve tanımları görür; karşılaştırılan şey araçtır, veri temizliği değil.
2. Rowsetta'yı aç: `streamlit run app.py` (Ollama açık olmalı, D yöntemi).
3. `sessions_template.csv` dosyasını `sessions.csv` adıyla kopyala; ölçümler buraya yazılır.

### Katılımcılar

- 4–6 kişi; ekip üyeleri değil (sistemi bildikleri için). Excel'i temel düzeyde (filtre, pivot tablo) kullanabilen ama SQL bilmeyen kişiler tercih edilir.
- Sıra dengelenir: P1, P3, P5 önce **Excel**, sonra **Rowsetta**; P2, P4, P6 önce **Rowsetta**, sonra **Excel**. Böylece ikinci turdaki öğrenme etkisi iki araca eşit dağılır.
- Başlamadan önce her araçta 2 dakikalık tanıtım: Excel'de Tanımlar sayfası, Rowsetta'da bir örnek soru (görevlerden biri değil, örneğin "Mayıs 2011'de Fransa'nın cirosu").

### Görevler

Görevler test ve geliştirme setindeki sorulardan farklıdır. Katılımcıya kâğıtta ya da ekranda bu metinle verilir:

| # | Görev | Zorluk |
| --- | --- | --- |
| G1 | Haziran 2011'de Hollanda'nın net satışı kaç GBP? | Kolay: tek filtre |
| G2 | 2011'de net satışı en yüksek 5 ülke hangileri? (büyükten küçüğe) | Orta: gruplama ve sıralama |
| G3 | Ekim 2011'de adet olarak en çok satılan 3 ürün hangileri? (sadece gerçek ürünler) | Orta-zor: ürün olmayan kodları ayıklamak |
| G4 | 2011'de Fransa'ya her ay kaç adet ürün satıldı? (12 ay) | Orta: aylara göre gruplama |
| G5 | 2011'de İspanya'ya kaç fatura kesildi? (iptal faturaları hariç) | Zor: farklı fatura sayısı |

### Ölçüm kuralları

- Süre, görev metni gösterildiği an başlar; katılımcı "bitti" deyip cevabı yazdığında durur. Saniye cinsinden kaydedilir.
- Görev başına üst sınır 10 dakika (600 sn). Süre dolarsa `seconds` = 600, `correct` = 0.
- Cevap aşağıdaki anahtara göre puanlanır: tutarlar kuruşuna kadar (±0,01 GBP), sıralı görevlerde sıra da doğru olmalı, G4'te 12 ayın hepsi doğru olmalı.
- Rowsetta'da açıklama sorusu çıkarsa katılımcı seçeneklerden birini seçebilir; geçen süre görev süresine dahildir.
- Gözlemci yardım etmez; sadece "araç çalışmıyorsa" teknik müdahale eder ve bunu `notes` sütununa yazar.

### Cevap anahtarı (UCI anlık görüntüsü, aktarım kuralı 0.2)

| # | Doğru cevap |
| --- | --- |
| G1 | £26.843,09 |
| G2 | United Kingdom £7.522.125,80 · Netherlands £275.877,06 · EIRE £254.246,87 · Germany £207.135,37 · France £187.828,54 |
| G3 | 84077 WORLD WAR 2 GLIDERS ASSTD DESIGNS 8.180 · 23084 RABBIT NIGHT LIGHT 6.319 · 22197 POPCORN HOLDER 5.865 |
| G4 | Oca 9.155 · Şub 5.301 · Mar 8.639 · Nis 2.216 · May 9.780 · Haz 9.441 · Tem 5.656 · Ağu 7.948 · Eyl 12.912 · Eki 13.737 · Kas 17.085 · Ara 3.631 |
| G5 | 86 (iptal faturaları da sayılırsa 101 — yanlış) |

### Kayıt ve analiz

`sessions.csv` her (katılımcı, araç, görev) için bir satırdır: `participant, first_tool, tool, task, seconds, correct, answer, notes`. Analiz:

```bash
python eval/excel_study/analyze.py eval/excel_study/sessions.csv
```

Çıktı: her aracın doğru görev oranı ve doğru görevlerdeki medyan süresi; iki araçta da doğru çözülen görevlerde (aynı kişi, aynı görev) medyan ve ortalama kazanılan süre; ilk kullanılan araca göre medyan kazanç (öğrenme etkisi kontrolü). Raporda bu çıktı, katılımcı sayısı, cihaz ve modelle birlikte verilir.
