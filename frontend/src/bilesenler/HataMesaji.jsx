// Hata kutusu. "mesaj" boşsa hiçbir şey çizmez; böylece çağıran taraf
// {hata && <HataMesaji .../>} yazmak zorunda kalmaz.
export default function HataMesaji({ mesaj }) {
  if (!mesaj) return null
  return (
    <div className="hata" role="alert">
      {mesaj}
    </div>
  )
}
