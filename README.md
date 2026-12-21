# Hisob worker

Hisob ilovasi savollariga (ilova va Telegram) Mac'siz javob beruvchi fon ishchisi.
Foydalanuvchining o'z Claude obunasi (`claude setup-token`) bilan ishlaydi. Render'ning tekin tarifida turadi.

Render so'raydigan qiymatlar:
- `CLAUDE_CODE_OAUTH_TOKEN` — Mac terminalida `claude setup-token` chiqargan token.
- `HISOB_LINK_CODE` — Hisob → Sozlamalar → «Mac'ni ulash» → «Kod olish» (10 daqiqa amal qiladi, faqat birinchi ulanish uchun).

`HISOB_DEVICE_SECRET` Render tomonidan avtomatik yaratiladi. Savol, ma'lumot va javoblar log'ga yozilmaydi.
