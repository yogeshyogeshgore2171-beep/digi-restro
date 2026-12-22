# TableQR - Setup (Marathi)

## A) Aaplya PC var (test)
1. Python install kara (python.org, "Add python.exe to PATH" tick kara). 2. **start.bat** double-click. Browser ughdel. 3. Register -> OTP (test mode: screen var disto).
Phone same WiFi var: start.bat madhil IPv4 ne `http://192.168.x.x:3000` ughda, mag Tables madhun QR print kara.
(Location check ani "Add to Home Screen" fakt HTTPS/online site var chalta, local WiFi var nahi.)

## B) Real online SaaS
1. VPS (Hetzner/DigitalOcean/Contabo ~Rs 400-600/mahina) kiva Render/Railway **paid + persistent disk**. 2. Docker deploy (`Dockerfile`) kiva `pip install -r requirements.txt && python app.py`.
3. Domain + HTTPS (Caddy/Render automatic). 4. Environment variables (khali).

| Variable | Kay |
|---|---|
| `BASE_URL` | https://tujhadomain.com (QR madhe jato) |
| `SMTP_USER`, `SMTP_PASS` | Gmail OTP (App Password) |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Subscription payment (Razorpay account lagto) |
| `RAZORPAY_WEBHOOK_SECRET` | Razorpay Dashboard > Webhooks: URL `https://tujhadomain.com/api/billing/webhook`, event `payment.captured` |
| `ADMIN_CONTACTS` | Tuza email (SaaS owner). Admin tab dist-o: sagle restaurants, +30 days, Suspend |
| `PRICE_STARTER`, `PRICE_PRO` | Default 499 (15 tables paryant), 599 (16-100 tables) |
| `TRIAL_DAYS` | Free trial, default 7 |
| `SECRET_KEY` | (optional) QR signing key. Nasel tar `secret.key` file banate. **Ticha backup thev**, nahitar sagle printed QR band hotil |
**Live karnyaadhi `DEMO_PAYMENTS` kadhun taka** (start.bat madhe aahe; fakt test sathi).

## Subscription
Trial -> Billing tab madhun Starter (Rs 499, 15 tables paryant) kiva Pro (Rs 599, 16-100 tables). Payment Razorpay checkout ne; server signature verify karto. Mudat sampli tar 3 divas grace, mag customer orders thambtat (owner la Billing ani Reports disto).

## Fake order protection (Settings > Order security + Tables)
- QR signed aahe (har table cha vegla). Table count baher chya numbers nakarle jatat.
- Ek table var 4 peksha jast chalu orders nahit; ek ch table var spam limit.
- Approval: "Only guests who have not logged in" kiva "Every order" nivda. Waiter/owner Accept kela tarach kitchen la jato.
- Location check: restaurant madhe ubha rahun "Use my current location" daba, distance 100-150 m thev. (HTTPS lagto.)
- Tip: QR chya khali "Order karnyasathi table var basun scan kara" lihi.

## Security (automatic)
Security headers + CSP, cross-site request block, rate limits, OTP limit + 5 chukichya prayatna, session tokens hashed, photo re-encode (fake files reject), daily backup (`backups/` madhe 14 divas), data.db + secret.key + uploads/ cha baher backup thev.
