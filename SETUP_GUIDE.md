# ProxyBD — সম্পূর্ণ Setup Guide

## ফাইল তালিকা
```
proxypanel/
├── app.py              ← Flask web server (Admin + User panel)
├── client_app.py       ← Windows client app (EXE হবে)
├── requirements.txt    ← Python packages
├── Procfile            ← Railway deployment
└── templates/
    ├── base.html
    ├── admin_login.html
    ├── admin_dashboard.html
    ├── admin_proxy.html
    ├── admin_plans.html
    ├── admin_payments.html
    ├── admin_users.html
    ├── user_login.html
    ├── register.html
    └── user_dashboard.html
```

---

## STEP 1: Railway তে Free Deploy

1. **GitHub account** বানান (github.com)
2. **New repository** তৈরি করুন, নাম: `proxybd`
3. সব ফাইল upload করুন (proxypanel ফোল্ডারের সব কিছু)
4. **railway.app** এ যান → "Deploy from GitHub" → repo বেছে নিন
5. Deploy হলে একটি URL পাবেন যেমন: `https://proxybd-production.up.railway.app`

---

## STEP 2: Admin Panel সেটআপ

1. আপনার Railway URL তে `/admin/login` এ যান
2. Login করুন:
   - Username: `admin`
   - Password: `admin123`
3. **প্রথম কাজ:** Admin password পরিবর্তন করুন
4. **Proxy সেটিং** এ যান → আপনার premium proxy এর তথ্য দিন:
   - Host: (আপনার proxy IP)
   - Port: (port number)
   - Username: (proxy username)
   - Password: (proxy password)
5. **Plans** এ যান → দাম ঠিক করুন

---

## STEP 3: Windows EXE বানানো

### আপনার PC তে Python install করুন (python.org)

তারপর CMD তে:
```bash
pip install pyinstaller requests psutil

# client_app.py এ SERVER_URL আপনার Railway URL দিন
# তারপর:
pyinstaller --onefile --windowed --name "ProxyBD" client_app.py
```

`dist/ProxyBD.exe` ফাইলটি ইউজারদের দিন।

---

## STEP 4: bKash নম্বর সেট করুন

`templates/user_dashboard.html` ফাইলে এই লাইন খুঁজুন:
```
নম্বর: <strong style="color:var(--text)">01XXXXXXXXX</strong>
```
`01XXXXXXXXX` এর জায়গায় আপনার বিকাশ নম্বর দিন।

---

## কিভাবে ব্যবসা চলবে

```
ইউজার → ওয়েবসাইটে Register করে
ইউজার → Plan দেখে bKash করে TxID দেয়
আপনি → Admin Panel এ Payment Approve করেন
ইউজার → EXE app এ login করে Connect চাপে
সে → আপনার premium proxy ব্যবহার করে (proxy দেখতে পাবে না)
আপনি → Admin Panel থেকে সব monitor করেন
```

---

## Admin Default Login
- URL: `আপনার-railway-url/admin/login`
- Username: `admin`
- Password: `admin123`

## ⚠️ গুরুত্বপূর্ণ
- প্রথমেই admin password পরিবর্তন করুন
- Proxy credentials কখনো শেয়ার করবেন না
- Railway free tier মাসে ~500 ঘন্টা চলে
