import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler
)

# ── Loglama ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Adımlar ───────────────────────────────────────────────────────────────────
STEP_1, STEP_2, STEP_3, STEP_4, STEP_5 = range(5)

# ── Takı kataloğu ─────────────────────────────────────────────────────────────
# Her takı: isim, fiyat, kısa açıklama, emoji
CATALOG = {
    "minimal_kolye": {
        "isim": "İnce Zincir Altın Kolye",
        "fiyat": "₺850",
        "aciklama": "Sade ve zarif, her kombinle uyumlu 14 ayar altın zincir.",
        "emoji": "🔗",
        "tags": {"sade", "minimal", "günlük", "gold", "klasik"}
    },
    "tas_yuzuk": {
        "isim": "Pırlanta Taşlı Yüzük",
        "fiyat": "₺2.400",
        "aciklama": "Göz alıcı taşıyla özel günlere yakışan şık yüzük.",
        "emoji": "💍",
        "tags": {"gösterişli", "özel", "lüks", "gold", "romantik"}
    },
    "dogal_tas_bileklik": {
        "isim": "Doğal Taş Bileklik",
        "fiyat": "₺420",
        "aciklama": "Ametist ve turkuaz taşlarla el yapımı, ruhani enerji bilekliği.",
        "emoji": "📿",
        "tags": {"doğal", "spiritüel", "renkli", "silver", "bohem"}
    },
    "geometrik_kupeler": {
        "isim": "Geometrik Gümüş Küpeler",
        "fiyat": "₺380",
        "aciklama": "Modern geometrik tasarım, güçlü ve çarpıcı duruşuyla öne çıkar.",
        "emoji": "🔷",
        "tags": {"modern", "güçlü", "sade", "silver", "günlük"}
    },
    "vintage_broc": {
        "isim": "Vintage Broş",
        "fiyat": "₺560",
        "aciklama": "Retro ilhamlı, çiçek motifli nostaljik altın kaplama broş.",
        "emoji": "🌸",
        "tags": {"vintage", "romantik", "özel", "gold", "klasik"}
    },
    "bohem_kolye": {
        "isim": "Bohem Tüy Kolye",
        "fiyat": "₺290",
        "aciklama": "Özgür ruhlu, tüy ve boncuk detaylı uzun kolye.",
        "emoji": "🪶",
        "tags": {"bohem", "renkli", "günlük", "doğal", "özgür"}
    },
    "tennis_bileklik": {
        "isim": "Taşlı Tennis Bileklik",
        "fiyat": "₺1.800",
        "aciklama": "Sıra sıra taşlarla bezeli, her ortama yakışan zarif bileklik.",
        "emoji": "✨",
        "tags": {"lüks", "gösterişli", "gold", "özel", "klasik"}
    },
    "kucuk_yildiz_kupeler": {
        "isim": "Küçük Yıldız Küpeler",
        "fiyat": "₺220",
        "aciklama": "Minimalist yıldız tasarımıyla tatlı ve genç ruhlu küpeler.",
        "emoji": "⭐",
        "tags": {"minimal", "genç", "günlük", "silver", "sade"}
    },
}

# ── Soru akışı ────────────────────────────────────────────────────────────────
SORULAR = [
    {
        "soru": "✨ Merhaba! Ben stilinize özel takı öneri botuyum!\n\nİlk olarak: *Genel tarzın nasıl?*",
        "secenekler": [
            ("💎 Sade & Minimal", "minimal"),
            ("🌿 Doğal & Bohem", "bohem"),
            ("👑 Lüks & Gösterişli", "lüks"),
            ("🔮 Modern & Geometrik", "modern"),
        ]
    },
    {
        "soru": "💛 *Hangi metali tercih edersin?*",
        "secenekler": [
            ("Altın (Gold) ✨", "gold"),
            ("Gümüş (Silver) 🤍", "silver"),
            ("Fark etmez 💫", "fark_etmez"),
        ]
    },
    {
        "soru": "📅 *Bu takıyı genellikle ne zaman kullanacaksın?*",
        "secenekler": [
            ("Günlük hayatta 🌞", "günlük"),
            ("Özel günlerde 🎉", "özel"),
            ("Her ikisi de 🌟", "her_ikisi"),
        ]
    },
    {
        "soru": "💰 *Bütçen ne kadar?*",
        "secenekler": [
            ("500₺ altı 🌱", "ucuz"),
            ("500₺ – 1.500₺ 🌿", "orta"),
            ("1.500₺ üzeri 💎", "pahalı"),
        ]
    },
    {
        "soru": "💌 *Kendinle ilgili hangisi daha doğru?*",
        "secenekler": [
            ("Romantik & Duygusal 🌹", "romantik"),
            ("Güçlü & Bağımsız 💪", "güçlü"),
            ("Özgür & Yaratıcı 🦋", "özgür"),
            ("Klasik & Zarif 🎩", "klasik"),
        ]
    },
]

# ── Yardımcı: klavye oluştur ──────────────────────────────────────────────────
def klavye_olustur(secenekler):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(text, callback_data=data)]
        for text, data in secenekler
    ])

# ── Öneri motoru ──────────────────────────────────────────────────────────────
def oneri_bul(cevaplar: list[str]) -> list[dict]:
    """Kullanıcı cevaplarına göre en uygun 3 takıyı döndür."""
    fiyat_aralik = cevaplar[3]  # ucuz / orta / pahalı

    def fiyat_uygun(taki):
        fiyat_str = taki["fiyat"].replace("₺", "").replace(".", "")
        fiyat = int(fiyat_str)
        if fiyat_aralik == "ucuz":
            return fiyat < 500
        elif fiyat_aralik == "orta":
            return 500 <= fiyat <= 1500
        else:
            return fiyat > 1500

    # Etiket eşleşmesi
    kullanici_etiketler = set()
    for c in cevaplar:
        kullanici_etiketler.add(c)
        if c == "fark_etmez":
            kullanici_etiketler.update({"gold", "silver"})
        if c == "her_ikisi":
            kullanici_etiketler.update({"günlük", "özel"})

    skorlar = []
    for key, taki in CATALOG.items():
        if not fiyat_uygun(taki):
            continue
        eslesme = len(taki["tags"] & kullanici_etiketler)
        skorlar.append((eslesme, taki))

    skorlar.sort(key=lambda x: x[0], reverse=True)
    return [t for _, t in skorlar[:3]] or list(CATALOG.values())[:3]

# ── Handler'lar ───────────────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["cevaplar"] = []
    soru = SORULAR[0]
    await update.message.reply_text(
        soru["soru"],
        parse_mode="Markdown",
        reply_markup=klavye_olustur(soru["secenekler"])
    )
    return STEP_1

async def adim_isle(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    cevap = query.data
    ctx.user_data["cevaplar"].append(cevap)
    adim = len(ctx.user_data["cevaplar"])

    if adim < len(SORULAR):
        soru = SORULAR[adim]
        await query.edit_message_text(
            soru["soru"],
            parse_mode="Markdown",
            reply_markup=klavye_olustur(soru["secenekler"])
        )
        return adim  # STEP_1..STEP_4

    # ── Tüm sorular bitti → öneri ──────────────────────────────────────────
    oneriler = oneri_bul(ctx.user_data["cevaplar"])

    mesaj = "🎁 *Sana özel takı önerilerim:*\n\n"
    for i, t in enumerate(oneriler, 1):
        mesaj += (
            f"{i}. {t['emoji']} *{t['isim']}*\n"
            f"   💰 {t['fiyat']}\n"
            f"   _{t['aciklama']}_\n\n"
        )
    mesaj += "👇 Beğendiğin var mı? Bizimle iletişime geçebilirsin!"

    tekrar_klavye = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Tekrar Dene", callback_data="restart")]
    ])

    await query.edit_message_text(
        mesaj,
        parse_mode="Markdown",
        reply_markup=tekrar_klavye
    )
    return ConversationHandler.END

async def restart(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    ctx.user_data["cevaplar"] = []
    soru = SORULAR[0]
    await query.edit_message_text(
        soru["soru"],
        parse_mode="Markdown",
        reply_markup=klavye_olustur(soru["secenekler"])
    )
    return STEP_1

async def iptal(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ İptal edildi. Yeniden başlamak için /start yaz.")
    return ConversationHandler.END

# ── Ana uygulama ──────────────────────────────────────────────────────────────
def main():
    TOKEN = "BURAYA_BOT_TOKEN_YAZ"  # @BotFather'dan alınan token

    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            STEP_1: [CallbackQueryHandler(adim_isle)],
            STEP_2: [CallbackQueryHandler(adim_isle)],
            STEP_3: [CallbackQueryHandler(adim_isle)],
            STEP_4: [CallbackQueryHandler(adim_isle)],
            STEP_5: [CallbackQueryHandler(adim_isle)],
        },
        fallbacks=[
            CommandHandler("iptal", iptal),
            CallbackQueryHandler(restart, pattern="^restart$"),
        ],
    )

    app.add_handler(conv)

    print("✅ Bot çalışıyor... Durdurmak için Ctrl+C")
    app.run_polling()

if __name__ == "__main__":
    main()
