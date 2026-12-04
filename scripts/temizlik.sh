#!/bin/zsh
# Yarıda bırakılan oyunları kapatır. cron bunu düzenli aralıklarla çalıştırır.
# Elle denemek için:  ./scripts/temizlik.sh   → çıktı logs/temizlik.log'a eklenir.
#
# cron neden tam yol ister? cron, senin terminalindeki ayarları (PATH, ~/.zshrc) YÜKLEMEZ;
# "psql" dersen bulamaz. O yüzden her programı tam adresiyle yazıyoruz.

KOK="$(cd "$(dirname "$0")/.." && pwd)"
PSQL=/opt/homebrew/opt/postgresql@18/bin/psql
mkdir -p "$KOK/logs"

# -A: hizasız  -t: başlıksız  -F: sütun ayıracı → "bitirilen=1 silinen=0" gibi tek satır
SONUC=$("$PSQL" araba_fiyat -At -F ' silinen=' -c "SELECT * FROM yarim_oyunlari_kapat()" 2>&1)
echo "$(date '+%Y-%m-%d %H:%M:%S') bitirilen=$SONUC" >> "$KOK/logs/temizlik.log"
