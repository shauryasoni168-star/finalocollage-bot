import os
import math
import time
from PIL import Image
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# ================= CONFIG =================
BOT_TOKEN = "8424225497:AAHm9wwZRM5grCHlaBmOmeqmER-JzYPgup0"

# { uid: {"photos": [], "limit": 12, "quality_mb": 17, "started": False, "notified": False} }
user_data = {}

# ================= COLLAGE ENGINE =================

def make_collage(image_paths, target_mb=17, border_width=10, bg_color=(255, 255, 255)):
    images = [Image.open(p).convert("RGB") for p in image_paths]
    n = len(images)

    # ✅ SPECIAL CASE — EXACTLY 2 IMAGES (HORIZONTAL)
    if n == 2:
        img1, img2 = images

        base_height = 2200
        r1 = img1.width / img1.height
        r2 = img2.width / img2.height

        img1 = img1.resize((int(base_height * r1), base_height), Image.LANCZOS)
        img2 = img2.resize((int(base_height * r2), base_height), Image.LANCZOS)

        final_w = img1.width + img2.width + 3 * border_width
        final_h = base_height + 2 * border_width

        canvas = Image.new("RGB", (final_w, final_h), bg_color)
        canvas.paste(img1, (border_width, border_width))
        canvas.paste(img2, (img1.width + 2 * border_width, border_width))

        out_path = f"collage_{int(time.time())}.jpg"
        quality = 95
        canvas.save(out_path, "JPEG", quality=quality, subsampling=0)

        while os.path.getsize(out_path) > target_mb * 1024 * 1024 and quality > 10:
            quality -= 5
            canvas.save(out_path, "JPEG", quality=quality, subsampling=0)

        return out_path

    # 🔁 EXISTING CODE CONTINUES (UNCHANGED)
    if n == 1:
        return image_paths[0]

    # rest of your collage engine stays exactly the same


    top_count = math.ceil(n / 2)
    top_imgs = images[:top_count]
    bottom_imgs = images[top_count:]

    base_height = 2200

    def resize_row(row):
        out = []
        for img in row:
            ratio = img.width / img.height
            out.append(img.resize((int(base_height * ratio), base_height), Image.LANCZOS))
        return out

    top_row = resize_row(top_imgs)
    bottom_row = resize_row(bottom_imgs) if bottom_imgs else []

    top_w = sum(i.width for i in top_row)
    bottom_w = sum(i.width for i in bottom_row) if bottom_row else top_w
    canvas_w = max(top_w, bottom_w)

    def normalize(row, row_w):
        scale = canvas_w / row_w
        final = []
        for img in row:
            final.append(img.resize(
                (int(img.width * scale), int(img.height * scale)),
                Image.LANCZOS
            ))
        return final, final[0].height

    final_top, top_h = normalize(top_row, top_w)
    final_bottom, bottom_h = normalize(bottom_row, bottom_w) if bottom_row else ([], 0)

    final_w = canvas_w + (len(final_top) + 1) * border_width
    final_h = top_h + bottom_h + (3 if bottom_h else 2) * border_width

    canvas = Image.new("RGB", (final_w, final_h), bg_color)

    x = border_width
    for img in final_top:
        canvas.paste(img, (x, border_width))
        x += img.width + border_width

    if final_bottom:
        x = border_width
        y = top_h + border_width * 2
        for img in final_bottom:
            canvas.paste(img, (x, y))
            x += img.width + border_width

    out_path = f"collage_{int(time.time())}.jpg"
    quality = 95
    canvas.save(out_path, "JPEG", quality=quality, subsampling=0)

    while os.path.getsize(out_path) > target_mb * 1024 * 1024 and quality > 10:
        quality -= 5
        canvas.save(out_path, "JPEG", quality=quality, subsampling=0)

    return out_path

# ================= COMMANDS =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name

    if uid not in user_data:
        user_data[uid] = {
            "photos": [],
            "limit": 12,
            "quality_mb": 17,
            "started": True,
            "notified": False
        }
        msg = (
            f"Hey there {name} 😄\n\n"
            "I'm a **High Quality Collage Maker Bot** made by my Master @DarkBhai69\n\n"
            "Send me **2–12 images** 📸\n"
            "When you are done, use /done to create your collage."
        )
    else:
        msg = (
            "Send me **2–12 images** 📸\n"
            "When you are done, use /done to create your collage."
        )

    await update.message.reply_text(msg, parse_mode="Markdown")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 **Help Menu**\n\n"
        "🔹 Send **2–12 images**\n"
        "🔹 Use /done to make collage\n\n"
        "**Commands:**\n"
        "/LimitImg <number> — images per collage\n"
        "/LimitQly <MB> — max file size\n"
        "/start — restart\n",
        parse_mode="Markdown"
    )

async def limit_img(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        val = int(context.args[0])
        if 2 <= val <= 20:
            user_data.setdefault(uid, {
                "photos": [], "limit": 12, "quality_mb": 17, "started": True, "notified": False
            })["limit"] = val
            await update.message.reply_text(f"✅ Image limit set to {val}")
        else:
            await update.message.reply_text("❌ Choose between 2 and 20")
    except:
        await update.message.reply_text("❌ Usage: /LimitImg 8")

async def limit_qly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        val = int(context.args[0])
        user_data.setdefault(uid, {
            "photos": [], "limit": 12, "quality_mb": 17, "started": True, "notified": False
        })["quality_mb"] = val
        await update.message.reply_text(f"✅ Quality limit set to {val} MB")
    except:
        await update.message.reply_text("❌ Usage: /LimitQly 5")

# ================= IMAGE HANDLER =================

async def image_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = update.effective_user.first_name

    data = user_data.setdefault(uid, {
        "photos": [],
        "limit": 12,
        "quality_mb": 17,
        "started": True,
        "notified": False
    })

    photo = await update.message.photo[-1].get_file()
    path = f"{uid}_{len(data['photos'])}.jpg"
    await photo.download_to_drive(path)
    data["photos"].append(path)

    # Notify only once
    if len(data["photos"]) == 2 and not data["notified"]:
        await update.message.reply_text(
            f"{name} Sir 😄\nif you are done sending images, use /done to create your collage." )
        data["notified"] = True

    # 🔥 AUTO MAKE COLLAGE WHEN LIMIT IS REACHED
    if len(data["photos"]) == data["limit"]:
        batch = data["photos"][:data["limit"]]
        collage = make_collage(batch, data["quality_mb"])

        with open(collage, "rb") as f:
            await update.message.reply_document(f)

        os.remove(collage)

        # remove used images, keep remaining
        for p in batch:
            if os.path.exists(p):
                os.remove(p)

        data["photos"] = data["photos"][data["limit"]:]

# ================= DONE =================

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    data = user_data.get(uid)

    if not data or len(data["photos"]) < 2:
        return await update.message.reply_text("❌ Send at least 2 images")

    photos = data["photos"]
    limit = data["limit"]
    q_mb = data["quality_mb"]

    batches = [photos[i:i + limit] for i in range(0, len(photos), limit)]

    for batch in batches:
        if len(batch) >= 2:
            collage = make_collage(batch, q_mb)
            with open(collage, "rb") as f:
                await update.message.reply_document(f)
            os.remove(collage)

    if len(photos) % limit == 1:
        await update.message.reply_text(
            f"You sent me total {len(photos)} images.\n"
            f"I made collage of {limit}. Please send more images 😊"
        )

    for p in photos:
        if os.path.exists(p):
            os.remove(p)

    data["photos"] = []
    data["notified"] = False

# ================= MAIN =================

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_cmd))
app.add_handler(CommandHandler("LimitImg", limit_img))
app.add_handler(CommandHandler("LimitQly", limit_qly))
app.add_handler(CommandHandler("done", done))
app.add_handler(MessageHandler(filters.PHOTO, image_handler))

print("Bot started...")
app.run_polling()