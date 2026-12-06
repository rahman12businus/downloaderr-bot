# راهنمای استقرار بات روی Render.com

این راهنما قدم‌به‌قدم نحوه‌ی استقرار بات دانلودر روی Render رو توضیح می‌ده.
Render کاملاً رایگانه، فقط با جیمیل/گیت‌هاب ثبت‌نام می‌کنید، بدون کارت بانکی.

---

## چرا Render؟

| ویژگی | Daytona (قبلی) | Render (جدید) |
|--------|---------------|----------------|
| قیمت | رایگان | رایگان |
| محدودیت شبکه | فقط essential services | **بدون محدودیت** |
| یوتیوب/اینستاگرام | ❌ بلاک | ✅ کار می‌کنه |
| کارت بانکی | لازم نبود | **لازم نیست** |
| RAM | ۸GB | ۵۱۲MB (کافی برای ۲ دانلود همزمان) |
| ساعات رایگان | نامحدود | ۷۵۰ ساعت/ماه (~۳۱ روز = ۲۴/۷) |
| بیدار ماندن | خودکار | با UptimeRobot (رایگان) |
| دیتابیس پایدار | خودکار | با HF Dataset repo |

---

## قدم ۱: حساب GitHub بسازید

Render از GitHub برای دریافت کد استفاده می‌کنه. اگه GitHub ندارید:

1. به سایت [github.com](https://github.com) برید.
2. روی **Sign up** کلیک کنید.
3. با جیمیل ثبت‌نام کنید (بدون کارت بانکی).
4. ایمیل تأیید رو باز کنید.

---

## قدم ۲: یک Repository جدید روی GitHub بسازید

1. بعد از لاگین، روی دکمه‌ی **+** در بالا-راست کلیک کنید → **New repository**.
2. تنظیمات:
   - **Repository name**: `downloaderr-bot`
   - **Visibility**: **Private** (مهم — کسی نباید کد باتتون رو ببینه)
   - **Initialize this repository with**: تیک **Add a README file** رو بزنید
3. روی **Create repository** کلیک کنید.

---

## قدم ۳: فایل‌ها رو آپلود کنید

### روش ساده: آپلود از طریق وب

1. در صفحه‌ی repo، روی دکمه‌ی **Add file** → **Upload files** کلیک کنید.
2. تمام فایل‌های پوشه‌ی `render-bot` رو در اینجا drag-and-drop کنید:
   - `Dockerfile`
   - `README.md`
   - `entry.py`
   - `requirements.txt`
   - `render.yaml`
   - `.env.example`
   - `.dockerignore`
   - تمام فایل‌های پوشه‌ی `bot/` (۱۲ فایل پایتون)
3. در پایین صفحه، روی **Commit changes** کلیک کنید.

**نکته:** GitHub وب، فایل‌های مخفی (مثل `.env.example` و `.dockerignore`) رو نمی‌گیره.
برای آپلود این فایل‌ها، باید از روش git استفاده کنید (پایین‌تر).

### روش حرفه‌ای: آپلود با Git

اگه git روی کامپیوترتون نصبه:

```bash
# ۱. repo رو clone کنید (URL رو از صفحه‌ی GitHub بردارید)
git clone https://github.com/USERNAME/downloaderr-bot.git
cd downloaderr-bot

# ۲. تمام فایل‌های پوشه render-bot رو اینجا کپی کنید
# (شامل پوشه bot/ و همه فایل‌های مخفی)

# ۳. commit و push
git add .
git commit -m "initial bot upload"
git push origin main
```

---

## قدم ۴: حساب Render بسازید

1. به سایت [render.com](https://render.com) برید.
2. روی **Get Started** کلیک کنید.
3. روی **Sign up with GitHub** کلیک کنید (با همون اکانت GitHub قبلی).
4. به Render اجازه‌ی دسترسی به GitHub رو بدید.

**نکته:** Render هیچ کارت بانکی برای free tier نمی‌خواد.

---

## قدم ۵: یک Web Service جدید بسازید

1. در داشبورد Render، روی **New +** → **Web Service** کلیک کنید.
2. repo رو انتخاب کنید: `downloaderr-bot`
3. تنظیمات:
   - **Name**: `downloaderr-bot` (یا هر اسمی)
   - **Region**: نزدیک‌ترین منطقه (Frankfurt برای اروپا)
   - **Branch**: `main`
   - **Runtime**: **Docker** (Render خودش Dockerfile رو پیدا می‌کنه)
   - **Instance Type**: **Free** ($0/month)
4. روی **Advanced** کلیک کنید و Environment Variables رو اضافه کنید (قدم بعدی).
5. روی **Create Web Service** کلیک کنید.

---

## قدم ۶: Environment Variables رو ست کنید

در همون صفحه‌ی ساخت Web Service، بخش **Environment Variables**:

### ضروری (بدون این‌ها بات کار نمی‌کنه):

| Key | Value |
|-----|-------|
| `BOT_TOKEN` | `8908918461:AAHEhA0Q7ShDg8pBUYZ5etZN11NpKZxxlHg` |
| `ADMIN_IDS` | `5636352593` |

### برای پایداری دیتابیس (توصیه‌شده):

| Key | Value |
|-----|-------|
| `HF_TOKEN` | `hf_YOUR_HF_TOKEN_HERE` |
| `DB_REPO_ID` | `Taha124d/db-downloaderr-bot` |

### اختیاری (پیش‌فرض‌ها خوب هستند):

| Key | Value |
|-----|-------|
| `BOT_TZ` | `Asia/Tehran` |
| `JALALI_DATES` | `1` |
| `MAX_CONCURRENT` | `2` |
| `USER_MAX_ACTIVE` | `2` |

---

## قدم ۷: صبر کنید برای Build

1. بعد از کلیک روی **Create Web Service**، Render شروع به build می‌کنه.
2. در صفحه‌ی سرویس، تب **Logs** رو باز کنید.
3. صبر کنید تا این پیام رو دیدید:
   ```
   ✅ HTTP server listening on http://0.0.0.0:10000
   bot started
   ```
4. این حدود ۳-۵ دقیقه طول می‌کشه (بار اول).

---

## قدم ۸: URL سرویس رو پیدا کنید

1. در صفحه‌ی سرویس، در بالا، URL سرویس رو می‌بینید:
   ```
   https://downloaderr-bot-xxxx.onrender.com
   ```
2. این URL رو در مرورگر باز کنید. باید ببینید:
   ```
   ✅ بات در حال اجراست
   ```
3. همین URL با `/health` رو برای UptimeRobot نگه دارید:
   ```
   https://downloaderr-bot-xxxx.onrender.com/health
   ```

---

## قدم ۹: UptimeRobot رو تنظیم کنید (مهم!)

Render سرویس‌های رایگان رو بعد از ۱۵ دقیقه بدون ترافیک به خواب می‌بره.
برای جلوگیری:

1. به سایت [uptimerobot.com](https://uptimerobot.com) برید.
2. با جیمیل ثبت‌نام کنید.
3. روی **Add New Monitor** کلیک کنید.
4. تنظیمات:
   - **Monitor Type**: HTTP(s)
   - **Friendly Name**: `bot-keepalive`
   - **URL**: `https://downloaderr-bot-xxxx.onrender.com/health`
   - **Monitoring Interval**: `5 minutes`
5. روی **Create Monitor** کلیک کنید.

این کار هر ۵ دقیقه یک بار به Render پینگ می‌زنه و جلوی خواب رفتن رو می‌گیره.

---

## قدم ۱۰: بات رو stop کنید روی Daytona

اگه بات هنوز روی Daytona اجرا می‌شه، حتماً stop کنید — وگرنه تداخل preUpdates پیش میاد.

---

## قدم ۱۱: تست بات

1. در تلگرام، بات خودتون رو پیدا کنید: `@TahaDownloaderrbot`
2. `/start` بفرستید.
3. اگه بات جواب داد، یعنی همه چیز کار می‌کنه! 🎉
4. یک لینک یوتیوب یا اینستاگرام بفرستید و تست کنید دانلود کار می‌کنه.

---

## عیب‌یابی

### بات جواب نمی‌ده
- تب **Logs** در Render رو چک کنید. دنبال `bot started` بگردید.
- اگه `BOT_TOKEN تنظیم نشده` دیدید، در Environment Variables، `BOT_TOKEN` رو چک کنید.
- اگه `Conflict: terminated by other getUpdates` دیدید، یعنی بات جای دیگه هم در حال اجراست. بات قبلی (روی Daytona) رو stop کنید.

### سرویس به خواب می‌ره
- UptimeRobot رو چک کنید — مطمئن بشید monitor فعال و URL درسته.
- آدرس `/health` رو در مرورگر باز کنید. باید `{"status":"ok"}` برگردونه.

### دیتابیس ریست شد
- در تب Logs، دنبال `[db-sync]` بگردید.
- اگه `upload failed` دیدید، `HF_TOKEN` و `DB_REPO_ID` رو در Environment Variables چک کنید.
- اگه `restored DB from` دیدید، یعنی دیتابیس از HF Dataset repo بازیابی شده.

### Build ناموفق
- تب **Events** یا **Logs** رو چک کنید.
- شایع‌ترین خطاها:
  - `requirements.txt` پیدا نشد → مطمئن بشید در repo هست
  - `Dockerfile` پیدا نشد → مطمئن بشید در root repo هست (نه در زیرپوشه)

### دانلود کار نمی‌کنه
- تب Logs رو چک کنید. اگه `403 Forbidden` دیدید، یعنی یوتیوب درخواست bot-like تشخیص داده.
- باید کوکی لاگین‌شده آپلود کنید (از پنل ادمین بات).
- اگه `SSL` یا `Connection` خطا دیدید، صبر کنید — شاید موقتاً.

---

## سوالات متداول

**س: آیا واقعاً رایگانه؟**
بله. Render free tier هفته‌ای ۷۵۰ ساعت رایگان میده که برای ۲۴/۷ یک سرویس کافیه. کارت بانکی نمی‌خواد.

**س: آیا سرویس من بسته می‌شه؟**
خیر. مگه اینکه ۳ ماه没有任何 فعالیت داشته باشه. با UptimeRobot هیچوقت بسته نمی‌شه.

**س: محدودیت RAM چیه؟**
۵۱۲ مگابایت. برای بات دانلودر کافیه (yt-dlp معمولاً ۱۰۰-۲۰۰MB RAM می‌خواد).

**س: اگه ۵۱۲MB کافی نبود چی؟**
مثلاً اگه همزمان ۳-۴ دانلود بزرگ داشته باشید، ممکنهOOM بزنه. راه‌حل:
- `MAX_CONCURRENT=1` در Environment Variables (دانلود یکی‌یکی)
- `USER_MAX_ACTIVE=1` (هر کاربر فقط یک دانلود همزمان)

**س: آیا کاربران می‌تونن کد بات رو ببینن؟**
اگه repo رو Private گذاشتید (توصیه‌شده)، نه. Render فقط به خودتون نشان میده.

**س: اگه سرویس ری‌استارت بشه چی می‌شه؟**
بات موقتاً قطع می‌شه (چند ثانیه). دیتابیس از HF Dataset repo بازیابی می‌شه. کاربران چیزی متوجه نمی‌شن.

**س: می‌تونم چندتا بات رو یک اکانت Render اجرا کنم؟**
بله، ولی مجموع ساعات نباید از ۷۵۰ ساعت در ماه بیشتر بشه. یعنی یک بات ۲۴/۷، یا دو بات نصفه‌نصفه.

---

## مقایسه نهایی

| مرحله | Daytona | Render |
|-------|---------|--------|
| ثبت‌نام | Daytona account | GitHub + Render (با جیمیل) |
| آپلود کد | روی sandbox | push به GitHub |
| اجرای بات | خودکار | خودکار (build از Dockerfile) |
| محدودیت شبکه | ❌ شدید | ✅ بدون محدودیت |
| پروکسی/VLESS | لازم ولی کار نمی‌کنه | **لازم نیست** |
| بیدار ماندن | خودکار | با UptimeRobot (رایگان) |
| دیتابیس | خودکار | با HF Dataset sync |

---

## اگه به مشکل خوردید

متن خطا رو از تب Logs کپی کنید و بفرستید تا کمکتون کنم.
