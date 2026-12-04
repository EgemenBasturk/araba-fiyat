import { NavLink, Route, Routes } from 'react-router-dom'
import AnaSayfa from './sayfalar/AnaSayfa.jsx'
import Liderlik from './sayfalar/Liderlik.jsx'
import Tahmin from './sayfalar/Tahmin.jsx'
import FiyatTahminOyunu from './sayfalar/oyunlar/FiyatTahminOyunu.jsx'
import ModeleKarsiOyunu from './sayfalar/oyunlar/ModeleKarsiOyunu.jsx'
import YuksekDusukOyunu from './sayfalar/oyunlar/YuksekDusukOyunu.jsx'

// Uygulamanın iskeleti: üstte menü, altta adrese göre değişen sayfa.
// Yeni bir oyun eklerken: sayfalar/ altına bileşeni yaz, buraya bir <Route> ve
// (istersen) menüye bir <NavLink> ekle.
export default function App() {
  return (
    <>
      <header className="ust-menu">
        <nav className="kapsayici">
          {/* NavLink, aktif sayfadaysa otomatik "active" sınıfı ekler → CSS'te vurgulanır.
              "end": "/" sadece tam ana sayfada aktif olsun, her adreste değil. */}
          <NavLink to="/" end className="logo">
            🚗 Araba Fiyat
          </NavLink>
          <NavLink to="/" end>Ana sayfa</NavLink>
          <NavLink to="/tahmin">Fiyat tahmini</NavLink>
          <NavLink to="/liderlik">Liderlik</NavLink>
        </nav>
      </header>

      <main className="kapsayici">
        <Routes>
          <Route path="/" element={<AnaSayfa />} />
          <Route path="/tahmin" element={<Tahmin />} />
          <Route path="/oyun/fiyat-tahmin" element={<FiyatTahminOyunu />} />
          <Route path="/oyun/yuksek-dusuk" element={<YuksekDusukOyunu />} />
          <Route path="/oyun/modele-karsi" element={<ModeleKarsiOyunu />} />
          <Route path="/liderlik" element={<Liderlik />} />
          <Route path="*" element={<p>Sayfa bulunamadı.</p>} />
        </Routes>
      </main>
    </>
  )
}
