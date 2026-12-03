import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App from './App.jsx'

// BrowserRouter en dışta: içindeki her bileşen adres (URL) bilgisine erişebilsin.
// StrictMode geliştirmede bazı hataları yakalamak için efektleri iki kez çalıştırır;
// konsolda iki istek görürsen sebebi bu, üretimde (build) tek çalışır.
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
