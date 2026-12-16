# راه‌اندازی روی VPS

این راهنما برای سرور **Ubuntu 24.04** است. همه دستورها روی سرور اجرا می‌شوند، مگر جایی که
نوشته شده «روی کامپیوتر خودت».

## پیش از شروع

- IP سرور و رمز یا کلید SSH را داشته باش.
- دامنه باید با یک رکورد **A** به IP سرور اشاره کند. با این دستور (روی کامپیوتر خودت) بررسی کن:

```powershell
nslookup rental.yourdomain.ir
```

اگر IP سرور را نشان نداد، **هنوز مرحله ۶ را اجرا نکن**. تا DNS درست نشود گواهی HTTPS گرفته نمی‌شود.

## ۱. ورود به سرور

```bash
ssh root@SERVER_IP
```

## ۲. به‌روزرسانی، swap و فایروال

Swap برای ساخت (build) فرانت لازم است، چون رم ۲ گیگ است.

```bash
apt update && apt upgrade -y

fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab

ufw allow OpenSSH
ufw allow 80
ufw allow 443
ufw --force enable
```

## ۳. نصب Docker و Git

```bash
apt install -y docker.io docker-compose-v2 git
docker --version
docker compose version
```

## ۴. دریافت پروژه

```bash
git clone https://github.com/Omid05a/rental.git
cd rental
```

## ۵. تنظیم فایل `.env`

```bash
cp .env.production.example .env
nano .env
```

این سه مقدار را عوض کن: `DOMAIN` (بدون `https://`)، `POSTGRES_PASSWORD` و `DJANGO_SECRET_KEY`.
برای ساخت مقدار تصادفی:

```bash
openssl rand -hex 16   # for POSTGRES_PASSWORD
openssl rand -hex 32   # for DJANGO_SECRET_KEY
```

ذخیره در nano: `Ctrl+O` و `Enter`، خروج: `Ctrl+X`.

## ۶. اجرا

```bash
docker compose up -d --build
docker compose logs -f
```

ساخت اول چند دقیقه طول می‌کشد. با `Ctrl+C` از نمایش لاگ خارج شو (سرویس‌ها باز هم کار می‌کنند).

## ۷. ساخت ادمین و داده دمو

```bash
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py seed_demo --reset
```

رمز ادمین را قوی بگذار، چون پنل `/admin/` روی اینترنت باز است.

## ۸. بررسی

- `https://DOMAIN/api/health/` باید `{"status": "ok"}` بدهد.
- `https://DOMAIN` اپ را نشان می‌دهد.
- `https://DOMAIN/admin/` پنل ادمین است.

در حالت دمو کد ورود روی صفحه نمایش داده می‌شود، پس **هیچ داده یا مدرک واقعی** روی این سرور نگذار.

## دستورهای روزمره

```bash
docker compose ps                 # status of services
docker compose logs -f backend    # backend logs
docker compose restart backend
git pull && docker compose up -d --build   # deploy a new version
docker system prune -f            # free disk space (removes unused images)
```

## عیب‌یابی

- **گواهی HTTPS گرفته نمی‌شود:** `docker compose logs caddy` را ببین. معمولاً DNS هنوز درست نیست
  یا پورت‌های 80 و 443 بسته‌اند.
- **ساخت فرانت وسط کار قطع می‌شود (`Killed`):** رم تمام شده. بررسی کن swap فعال است (`swapon --show`).
- **دانلود imageها خطای `403 Forbidden` می‌دهد:** Docker Hub از IP ایران را رد می‌کند. Docker را روی
  چند mirror تنظیم کن (قبل از `docker compose up`):

```bash
cat > /etc/docker/daemon.json <<'JSON'
{
  "registry-mirrors": [
    "https://docker-mirror.liara.ir",
    "https://docker.arvancloud.ir",
    "https://registry.docker.ir",
    "https://docker.iranserver.com",
    "https://docker.dockerme.ir"
  ]
}
JSON
systemctl restart docker
docker pull alpine
```

  اگر فایل `daemon.json` از قبل وجود دارد، فقط کلید `registry-mirrors` را به آن اضافه کن.
- **ساخت خطای `ETIMEDOUT` یا `Read timed out` می‌دهد:** سرعت سرور پایین است (مثلاً به‌دلیل اتمام سهمیه
  ترافیک پلن). همان دستور `docker compose up -d --build` را دوباره بزن؛ بسته‌های دانلودشده cache می‌شوند و
  ساخت از همان‌جا ادامه پیدا می‌کند. اگر سرعت همیشه خیلی کم است، وضعیت ترافیک را در پنل سرور بررسی کن.
- **`Invalid host header` (۴۰۰):** مقدار `DOMAIN` در `.env` را بررسی کن.
- **عکس‌های وسایل نمی‌آیند:** `docker compose logs caddy` را ببین و مطمئن شو
  `docker compose exec backend python manage.py seed_demo --reset` اجرا شده است.
