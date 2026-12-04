"""Oyun kuralları ve puanlama — veritabanı ya da FastAPI bilmeyen saf fonksiyonlar.

Neden ayrı dosya? Kurallar değişince (ör. "%20 hata kaç puan?") tek yere bakarsın,
ve bu fonksiyonlar sunucu/veritabanı olmadan bir satırda test edilebilir.
"""

# Fiyatı Tahmin Et ve Modele Karşı: kaç soruluk bir oyun?
TUR_SAYISI = 10

# Yüksek mi Düşük mü: her doğru cevap kaç puan? (yanlışta oyun biter)
YUKSEK_DUSUK_PUANI = 10

# Yüksek mi Düşük mü'de iki aracın fiyatı en az bu oranda farklı olsun
# (1.15 = biri diğerinden en az %15 pahalı). Neredeyse aynı fiyatlı iki araç sormak yazı-tura olurdu.
YUKSEK_DUSUK_MIN_ORAN = 1.15

# Hangi ilanlar oyunda sorulabilir? (ilan_detay üzerinde WHERE koşulu)
# Model analizinde en kötü tahminlerin hep aynı ilanlar olduğunu görmüştük:
#   - yıla göre imkânsız km (2025 model, 166 bin km → muhtemelen yıl yanlış girilmiş),
#   - çok eski klasikler (fiyatı yaşla değil koleksiyon değeriyle belirleniyor),
#   - uç fiyatlar.
# Bunları oyundan çıkarıyoruz: 6.671 ilandan ~6.450'si kalıyor.
OYUNA_UYGUN = """
    yil >= 1995
    AND km <= 60000 * GREATEST(yas, 1)
    AND fiyat BETWEEN 100000 AND 20000000
"""


def fiyat_puani(tahmin: float, gercek: float) -> int:
    """Fiyat tahmini için 0–100 puan. Yüzde hataya göre doğrusal:
         %0 hata → 100,  %10 → 80,  %25 → 50,  %50 ve üstü → 0.
    Yüzde kullanıyoruz ki 200 bin TL'lik araçta 50 bin TL yanılmak (çok kötü) ile
    5 milyonluk araçta 50 bin yanılmak (mükemmel) aynı puanı almasın."""
    hata = abs(tahmin - gercek) / gercek
    return max(0, round(100 * (1 - hata / 0.5)))
