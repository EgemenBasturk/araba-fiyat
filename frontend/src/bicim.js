// Sayı/para biçimlendirme yardımcıları (bileşen değil, düz fonksiyonlar).
// Ayrı dosyada duruyorlar çünkü Vite'ın "fast refresh"i, bileşen dosyası sadece
// bileşen dışa aktarırsa en iyi çalışır.

// Biçimleyicileri bir kez oluşturuyoruz; her çağrıda yeniden kurmak gereksiz iş olur.
const tlBicim = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 0 })
const sayiBicim = new Intl.NumberFormat('tr-TR')
const yuzdeBicim = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 })

// 1234567 → "1.234.567 TL"
export const tlYaz = (tutar) => `${tlBicim.format(Math.round(tutar))} TL`
// 6671 → "6.671"
export const sayiYaz = (sayi) => sayiBicim.format(sayi)
// 7.42 → "7,4" (Türkçede ondalık ayıracı virgül)
export const yuzdeYaz = (sayi) => yuzdeBicim.format(sayi)

// Hasar durumu kodlarını Türkçe etikete çevirir (API'deki değerler → kullanıcının gördüğü metin).
const HASAR_ETIKETLERI = {
  yok: 'Hasar kaydı yok',
  var: 'Hasar kaydı var',
  agir_hasar: 'Ağır hasarlı',
  belirtilmemis: 'Hasar belirtilmemiş',
  bilinmiyor: 'Hasar bilgisi yok',
}
export const hasarYaz = (kod) => HASAR_ETIKETLERI[kod] ?? kod

// Oyun tiplerinin ekranda görünen adları.
export const OYUN_ADLARI = {
  fiyat_tahmin: 'Fiyatı Tahmin Et',
  yuksek_dusuk: 'Yüksek mi Düşük mü',
  modele_karsi: 'Modele Karşı',
}
