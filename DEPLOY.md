# Online karaycha (Marathi) - VPS + Docker + automatic HTTPS

1. **VPS ghya:** Ubuntu 24.04, 2 GB RAM, India/Singapore region (Hetzner, DigitalOcean, Contabo, AWS Lightsail). Aajchi kimmat tapasa (~Rs 500-1000/mahina).
2. **Domain ghya** (GoDaddy/Namecheap/Hostinger). DNS madhe A record: `menu.tujhadomain.com` -> VPS cha IP.
3. **PC var:** Windows Terminal/PowerShell ughda: `ssh root@VPS-IP`
4. **Docker install (VPS var):** `curl -fsSL https://get.docker.com | sh`
5. **Project upload (PC var, navin PowerShell):** `scp -r C:\path\tableqr root@VPS-IP:/opt/`
6. **VPS var:** `cd /opt/tableqr && cp .env.example .env && nano .env` -> DOMAIN, BASE_URL, SMTP_USER, SMTP_PASS (Gmail App Password), ADMIN_CONTACTS bhara. (Save: Ctrl+O, Enter, Ctrl+X)
7. **Suru kara:** `docker compose up -d --build` -> 2-3 minute -> `https://menu.tujhadomain.com` ughda. HTTPS Caddy aapoaap karto.
8. **Firewall:** `ufw allow 22 && ufw allow 80 && ufw allow 443 && ufw enable`
9. **Razorpay:** account + KYC (business details) -> Test keys `.env` madhe -> `docker compose up -d` -> Billing madhun test payment -> Webhook: `https://menu.tujhadomain.com/api/billing/webhook` (event `payment.captured`, secret = RAZORPAY_WEBHOOK_SECRET) -> mag Live keys.
10. **Update karayla:** navin files scp kara, mag `docker compose up -d --build`. Data `data/` folder madhe surakshit rahto.
11. **Backup:** `/opt/tableqr/data` (data.db, uploads, secret.key, backups) -> aaThavdyala PC var ghya: `scp -r root@VPS-IP:/opt/tableqr/data C:\backup\` (kiva Google Drive/rclone).
12. **Test:** TESTING.md chya checklist ne tya domain var test kara, iPhone var "Add to Home Screen" pan.

Note: OTP screen var disat nahi (SHOW_OTP set karu naka). Capacity: ek 2 GB server var live updates sathi ~10-30 chalu restaurants; jast zalyavar bigger server kiva `THREADS` vadhva.
