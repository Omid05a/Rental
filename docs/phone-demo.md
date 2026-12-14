# نمایش اپ روی گوشی

برای اینکه ارائه را روی گوشی هم نشان بدهی، اپ باید از طریق **یک آدرس واحد** در دسترس باشد
(فرانت و API پشت هم)، و برای **دوربین و GPS** آن آدرس باید **HTTPS** باشد
(یا مرورگر گوشی به‌طور ویژه آن را مجاز کند). دو روش داری:

- **روش الف (HTTPS با تونل):** لینکی که از هر جا باز می‌شود. به اینترنت خارجی نیاز دارد.
- **روش ب (شبکه محلی):** گوشی و لپ‌تاپ به یک Wi-Fi وصل‌اند. بدون اینترنت خارجی کار می‌کند،
  ولی باید یک تنظیم کوچک در Chrome اندروید انجام بدهی.

## آماده‌سازی (برای هر دو روش)

۱. در فایل `.env` (ریشه پروژه) این خط‌ها را اضافه یا عوض کن:

```env
DJANGO_ALLOWED_HOSTS=*
DJANGO_DEMO=1
DJANGO_NUM_PROXIES=1
# Only for method A (HTTPS tunnel); remove it for method B (plain HTTP)
DJANGO_USE_HTTPS=1
```

(`*` فقط برای نمایش روی شبکه محلی یا تونل است، نه برای سرور واقعی.) بعد:

```bash
docker compose up -d --force-recreate backend
```

۲. فایل `frontend/.env.production.local` را بساز (فقط برای نسخه production استفاده می‌شود و
`npm run dev` را تغییر نمی‌دهد):

```env
NEXT_PUBLIC_API_URL=/api
NEXT_PUBLIC_DEMO_MODE=1
```

۳. فرانت را بساز و اجرا کن:

```bash
cd frontend
npm run build
npm start
```

۴. در یک ترمینال دیگر، پراکسی (آدرس واحد روی پورت ۸۰۸۰) را بالا بیاور:

```bash
docker compose --profile demo up -d proxy
```

۵. بررسی روی لپ‌تاپ: `http://localhost:8080` باید اپ را نشان بدهد و
`http://localhost:8080/api/health/` باید `{"status": "ok"}` بدهد.

۶. درست قبل از ارائه، سفر زنده را بساز:

```bash
docker compose exec backend python manage.py seed_demo --live
```

## روش الف: لینک HTTPS با Cloudflare Tunnel

تا جایی که می‌دانم، حالت سریع `trycloudflare` نیاز به حساب کاربری ندارد، ولی شرایط آن را
خودت بررسی کن و **از ایران بودنش را یک روز قبل از ارائه امتحان کن**.

۱. ابزار `cloudflared` را از صفحه رسمی Cloudflare دانلود و نصب کن.
۲. اجرا:

```bash
cloudflared tunnel --url http://localhost:8080
```

۳. در خروجی یک آدرس `https://....trycloudflare.com` می‌بینی. آن را در مرورگر گوشی باز کن.
۴. بعد از ارائه، با `Ctrl+C` تونل را ببند.

**هشدار امنیتی:** هرکس این لینک را داشته باشد می‌تواند وارد اپ شود (کد OTP در حالت نمایشی روی
صفحه دیده می‌شود). لینک را عمومی نکن و بعد از ارائه تونل را ببند. پنل ادمین عمداً از طریق
تونل در دسترس نیست و فقط روی `localhost:8000` کار می‌کند.

## روش ب: شبکه محلی و تنظیم Chrome اندروید

۱. آدرس IP لپ‌تاپ را پیدا کن (`ipconfig` در ویندوز، بخش IPv4 مثل `192.168.1.10`).
۲. اگر ویندوز پرسید، به پورت‌های ۸۰۸۰ و ۳۰۰۰ اجازه عبور در Firewall بده.
۳. در Chrome گوشی برو به `chrome://flags` و گزینه
   **Insecure origins treated as secure** را پیدا کن. آدرس `http://192.168.1.10:8080`
   (با IP خودت) را در کادرش بنویس، گزینه را **Enabled** کن و Chrome را دوباره راه بینداز.
۴. حالا `http://192.168.1.10:8080` را باز کن. دوربین و GPS باید اجازه بگیرند.

در iPhone این تنظیم وجود ندارد. آنجا فقط روش الف کار می‌کند.

## عیب‌یابی

- **صفحه سفید یا خطای اتصال:** مطمئن شو `npm start` بعد از ساخت `frontend/.env.production.local`
  اجرا شده و پراکسی بالاست (`docker compose --profile demo ps`).
- **عکس‌ها نمی‌آیند:** `DJANGO_ALLOWED_HOSTS` و (فقط در روش الف) `DJANGO_USE_HTTPS=1` را در `.env` بررسی کن و
  بک‌اند را دوباره بساز (`--force-recreate`).
- **`Invalid host header` (۴۰۰):** `DJANGO_ALLOWED_HOSTS=*` را بگذار.
- **بعد از تغییر `.env.production.local`:** دوباره `npm run build` بزن، چون مقدارها هنگام ساخت
  داخل برنامه قرار می‌گیرند.
- **برگشت به حالت عادی توسعه:** `npm run dev` و آدرس `http://localhost:3000` مثل قبل کار می‌کنند.
