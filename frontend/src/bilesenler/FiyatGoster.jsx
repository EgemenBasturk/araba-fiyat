import { tlYaz } from '../bicim.js'

// TL tutarını Türkçe biçimde gösterir: 1234567 → "1.234.567 TL".
// className dışarıdan verilebilir: aynı bileşen büyük sonuçta da küçük metinde de kullanılsın.
export default function FiyatGoster({ tutar, className = '' }) {
  return <span className={`fiyat ${className}`}>{tlYaz(tutar)}</span>
}
