import os
import yt_dlp
import lyricsgenius
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
)

# --- Tokens embedded (keep this file secret) ---
TELEGRAM_TOKEN = "7213353505:AAFE0ySSRB05lqWyUzO3MrDxaHuEe8iUiXc"
ADMIN_ID = "5925757661"
GENIUS_TOKEN = "LMNGnnCAcJLHa45DacaVnpNNRFT9H0SkqXezEn1qf0GZPpULi9bd_mWixpYct0oe"

# Initialize Genius client
genius = lyricsgenius.Genius(GENIUS_TOKEN, skip_non_songs=True, excluded_terms=["(Remix)", "(Live)"], remove_section_headers=True)

SUPPORTED = ["youtube.com", "youtu.be", "instagram.com", "tiktok.com", "facebook.com", "fb.watch"]

def safe_filename(info):
    title = info.get('title') or "video"
    return "".join(c for c in title if c.isalnum() or c in " ._-").strip()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Salom! Menga YouTube, TikTok yoki Instagram link yuboring.\nMen videoni (MP4), audio (MP3) va qo\'shiq so\'zlarini (agar topilsa) jo\'nataman."
    )

async def download_and_send(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    if not any(s in url for s in SUPPORTED):
        await update.message.reply_text("❌ Iltimos, YouTube, TikTok yoki Instagram link yuboring.")
        return

    msg = await update.message.reply_text("⏳ Yuklanmoqda... Iltimos sabr qiling (katta fayllar uchun cheklov bor).")

    ydl_opts_info = {"skip_download": True, "quiet": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts_info) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        await msg.edit_text(f"❌ Ma'lumotni olishda xatolik: {e}")
        return

    title = info.get("title", "Unknown Title")
    uploader = info.get("uploader") or info.get("uploader_id") or ""
    safe_name = safe_filename(info)

    video_filename = f"{safe_name}.mp4"
    ydl_video_opts = {
        "outtmpl": video_filename,
        "format": "mp4[ext=mp4]/best",
        "noplaylist": True,
        "quiet": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_video_opts) as ydl:
            ydl.download([url])
    except Exception as e:
        await msg.edit_text(f"⚠️ Videoni yuklashda xatolik: {e}\nMen audioni sinab ko'raman.")
        video_filename = None

    audio_filename = f"{safe_name}.mp3"
    ydl_audio_opts = {
        "outtmpl": audio_filename,
        "format": "bestaudio/best",
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "noplaylist": True,
        "quiet": True,
    }

    audio_ok = False
    try:
        with yt_dlp.YoutubeDL(ydl_audio_opts) as ydl:
            ydl.download([url])
        audio_ok = os.path.exists(audio_filename)
    except Exception as e:
        audio_ok = False

    try:
        if video_filename and os.path.exists(video_filename):
            size = os.path.getsize(video_filename)
            if size <= 48 * 1024 * 1024:
                await update.message.reply_video(open(video_filename, "rb"), caption=f"{title}")
                os.remove(video_filename)
            else:
                await update.message.reply_text("📹 Video juda katta — Telegram orqali yuborolmayman. Sizga audio yuboraman.")
                if os.path.exists(video_filename):
                    os.remove(video_filename)
        if audio_ok:
            size = os.path.getsize(audio_filename)
            if size <= 48 * 1024 * 1024:
                await update.message.reply_audio(open(audio_filename, "rb"), caption=f"{title}")
                os.remove(audio_filename)
            else:
                await update.message.reply_text("🎧 Audio fayl juda katta — yuborolmayman.")
                if os.path.exists(audio_filename):
                    os.remove(audio_filename)
        if not (video_filename and os.path.exists(video_filename)) and not audio_ok:
            await update.message.reply_text("⚠️ Hech qanday fayl topilmadi yoki yuklab bo'lmadi.")
    except Exception as e:
        await update.message.reply_text(f"❌ Faylni yuborishda xatolik: {e}")

    try:
        clean_title = title.split("(")[0].split("-")[0].strip()
        song = genius.search_song(clean_title, max_songs=1)
        if song and song.lyrics:
            text = song.lyrics
            if len(text) > 3000:
                fname = f"{safe_name}_lyrics.txt"
                with open(fname, "w", encoding="utf-8") as f:
                    f.write(f"Title: {title}\nUploader: {uploader}\n\n")
                    f.write(text)
                await update.message.reply_document(open(fname, "rb"), caption=f"Lyrics for: {title}")
                os.remove(fname)
            else:
                await update.message.reply_text(f"📝 Lyrics for {title}:\n\n{text}")
        else:
            await update.message.reply_text("ℹ️ Lyrics topilmadi.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ Lyrics olinmadi: {e}")

    await msg.delete()

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Use /start to begin.")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_and_send))
    print("Bot ishga tushdi. Send a link (YouTube / TikTok / Instagram).")
    app.run_polling()

if __name__ == "__main__":
    main()
