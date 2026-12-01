# | X | Trade Levels — Telegram bot + Mini App
Asoschi: Sh. Shukhratovich

Papka tarkibi:
- bot.py, gann.py — chat boti (Python)
- webapp/index.html — Mini App (HTTPS manzilga joylanadi)
- .env.example — sozlama namunasi

## 1. Bot yaratish
Telegramda @BotFather ga /newbot yozing, nom va username bering, token oling.

## 2. Mini App ni joylash (HTTPS kerak)
Eng oson yoʻl, Netlify Drop: app.netlify.com/drop sahifasiga `webapp` papkasini tashlang, u https manzil beradi.
Muqobil: GitHub Pages (repozitoriyaga index.html yuklab, Settings → Pages ni yoqing).

## 3. Sozlash (Zorin / Ubuntu)
    sudo apt install -y python3-venv
    cd xtl-bot
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    nano .env        # BOT_TOKEN va WEBAPP_URL ni yozing

## 4. Ishga tushirish
    python bot.py

Botga /start yozing. Narx yuboring (1.0850), natija chiqadi. «Ilovani ochish» tugmasi va chap pastdagi «Ilova» tugmasi Mini App ni ochadi.

## 5. 24 soat ishlashi uchun (ixtiyoriy)
Kompyuter oʻchsa bot ham oʻchadi. Doimiy ishlashi uchun VPS ga qoʻying va systemd xizmati yarating:

    sudo nano /etc/systemd/system/xtl-bot.service

    [Unit]
    Description=X Trade Levels bot
    After=network-online.target
    [Service]
    WorkingDirectory=/home/FOYDALANUVCHI/xtl-bot
    ExecStart=/home/FOYDALANUVCHI/xtl-bot/venv/bin/python bot.py
    Restart=always
    User=FOYDALANUVCHI
    [Install]
    WantedBy=multi-user.target

    sudo systemctl enable --now xtl-bot
    sudo systemctl status xtl-bot

Tokenni hech kimga bermang. Fayl `.env` ni GitHub ga yuklamang.
