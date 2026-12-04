// Oyuncu bilgisini tarayıcıda saklar (localStorage): sayfa yenilense de "giriş" kalsın.
// localStorage sadece metin tutar → nesneyi JSON.stringify ile yazıp JSON.parse ile okuyoruz.
// Şifre yok: bu bir "kim olduğunu hatırla" kolaylığı, güvenlik değil.

const ANAHTAR = 'araba-fiyat-oyuncu'

export function kayitliOyuncu() {
  try {
    return JSON.parse(localStorage.getItem(ANAHTAR))
  } catch {
    return null // bozuk veri varsa yok say
  }
}

export const oyuncuyuKaydet = (oyuncu) => localStorage.setItem(ANAHTAR, JSON.stringify(oyuncu))
export const oyuncuyuSil = () => localStorage.removeItem(ANAHTAR)
