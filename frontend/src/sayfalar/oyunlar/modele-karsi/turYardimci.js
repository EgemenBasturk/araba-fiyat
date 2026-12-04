// Modele Karşı oyununun küçük yardımcıları (bileşen değil, düz fonksiyonlar).
// Not: PUAN burada hesaplanmıyor — puanı sunucu verir. Burada sadece sunucudan gelen
// puanları karşılaştırıyor ve ekranda göstermek için yüzde farkı buluyoruz.

// Tahmin gerçek fiyattan yüzde kaç sapmış? İşaretli: +12 = %12 fazla, -5 = %5 eksik.
export const farkYuzde = (tahmin, gercek) => ((tahmin - gercek) / gercek) * 100

// "+12,3%" / "−5%" biçimi. Unicode eksi (−) rakamlarla daha düzgün hizalanır.
const yuzdeBicim = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 })
export function farkYaz(yuzde) {
  if (Math.abs(yuzde) < 0.05) return '%0'
  return `${yuzde > 0 ? '+' : '−'}%${yuzdeBicim.format(Math.abs(yuzde))}`
}

// Turu kim kazandı? Kimin (sunucunun verdiği) puanı yüksekse o; eşitse berabere.
export function turKazanani(tur) {
  if (tur.puan > tur.model_puani) return 'sen'
  if (tur.puan < tur.model_puani) return 'model'
  return 'berabere'
}

// Turlar listesinden skor tabelası: kaç tur kim kazandı + modelin toplam puanı.
// Modelin toplamını sunucu ayrıca tutmuyor (liderliğe sadece oyuncu girer),
// o yüzden turlarda gelen model_puani değerlerini topluyoruz.
export function skorlariHesapla(turlar) {
  const skor = { sen: 0, model: 0, berabere: 0, modelToplam: 0 }
  for (const tur of turlar) {
    skor[turKazanani(tur)] += 1
    skor.modelToplam += tur.model_puani
  }
  return skor
}
