-- =====================================================================
-- 03_temizlik.sql — Yarıda bırakılan oyunları kapatan fonksiyon (02_oyun.sql'den SONRA)
-- Çalıştırma: pgAdmin Query Tool'a yapıştır > ▶   ya da   psql araba_fiyat -f sql/03_temizlik.sql
-- Baştan çalıştırılabilir (CREATE OR REPLACE), veriye dokunmaz; sadece fonksiyonu tanımlar.
--
-- Kullanım:
--   SELECT * FROM yarim_oyunlari_kapat();               -- varsayılan: 1 saattir hareketsiz oyunlar
--   SELECT * FROM yarim_oyunlari_kapat('10 minutes');   -- eşik değiştirilebilir
-- Düzenli çalıştırmak için: scripts/temizlik.sh + cron (README'ye bak).
-- =====================================================================

-- Neden FONKSİYON? Aynı iki sorguyu her seferinde elle yazmak yerine veritabanında isimli bir
-- iş olarak saklıyoruz: cron da, pgAdmin de, API de aynı tek satırla çağırır, kural tek yerde durur.
-- (SQL Server'da bunun karşılığı STORED PROCEDURE. PostgreSQL'de PROCEDURE da var ama sonuç
--  döndürmek için FUNCTION daha pratik: SELECT ile çağrılır, "kaç oyun kapandı" bilgisini döner.)
CREATE OR REPLACE FUNCTION yarim_oyunlari_kapat(esik INTERVAL DEFAULT '1 hour')
RETURNS TABLE (bitirilen INT, silinen INT)
LANGUAGE plpgsql
AS $$
DECLARE
    v_bitirilen INT;
    v_silinen   INT;
BEGIN
    -- 1) HİÇ TURU OLMAYAN eski oyunlar: "Başla"ya basıp çıkmış. Liderlikte 0 puanla
    --    yer kaplamasınlar → SİL. (Turları yok, CASCADE'e bile gerek yok.)
    --    NOT EXISTS: "bu oyuna ait tek bir tur bile yoksa". NOT IN yerine bunu kullanıyoruz:
    --    NULL tuzağı yok ve PostgreSQL bunu verimli bir "anti-join"e çevirir.
    DELETE FROM oyunlar o
    WHERE o.bitis IS NULL
      AND o.baslangic < now() - esik
      AND NOT EXISTS (SELECT 1 FROM oyun_turlari t WHERE t.oyun_id = o.id);
    GET DIAGNOSTICS v_silinen = ROW_COUNT;     -- az önceki komut kaç satırı etkiledi?
    --
    -- 2) TURU OLAN ama son turu eşikten eski oyunlar → BİTİR.
    --    Bitiş zamanı olarak now() değil SON TURUN zamanını yazıyoruz: oyun gerçekte o an bitti.
    --    UPDATE ... FROM: başka bir sorgunun sonucuyla eşleştirerek güncellemek
    --    (SQL Server'da UPDATE ... FROM ... JOIN yazımına benzer).
    UPDATE oyunlar o
    SET bitis = son.zaman
    FROM (SELECT oyun_id, MAX(oynanma) AS zaman
          FROM oyun_turlari
          GROUP BY oyun_id) AS son
    WHERE son.oyun_id = o.id
      AND o.bitis IS NULL
      AND son.zaman < now() - esik;
    GET DIAGNOSTICS v_bitirilen = ROW_COUNT;
    --
    RETURN QUERY SELECT v_bitirilen, v_silinen;
END;
$$;

-- Bu iki komut bir fonksiyonun içinde olduğu için TEK transaction'da çalışır:
-- ikincisi hata verirse birincinin sildikleri de geri gelir.
--
-- Oyuncu tam o anda oynuyorsa? Eşik 1 saat, yani 1 saattir hiç cevap vermemiş biri.
-- Geri dönüp cevap gönderirse API 409 ("oyun bitti") döner, arayüz bitiş ekranını gösterir.
-- Aynı anda cevap gönderiyorsa: API oyun satırını FOR UPDATE ile kilitliyor, bu UPDATE de aynı
-- satırı kilitlemek zorunda → biri diğerini bekler, ikisi birbirinin işini bozmaz.
