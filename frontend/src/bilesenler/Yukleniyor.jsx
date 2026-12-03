// Beklerken gösterilen küçük dönen simge + metin.
// role="status": ekran okuyucular bu alanın değiştiğini kullanıcıya duyurur.
export default function Yukleniyor({ metin = 'Yükleniyor…' }) {
  return (
    <div className="yukleniyor" role="status">
      <span className="donen" aria-hidden="true" />
      {metin}
    </div>
  )
}
