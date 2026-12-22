# Security checklist (tested before release: 35/35 checks passed)

Login: OTP stored hashed | 5 wrong OTP guesses kill the OTP | OTP resend limit (30 s per contact, 40/hour per IP) | OTP never sent to the browser in production | sessions stored hashed, HttpOnly + SameSite (+ Secure on HTTPS) | logout and staff removal end sessions.
Access: owner / manager / waiter / kitchen permissions enforced on the server | one restaurant can never read or change another's data | order links use unguessable tokens | customers cannot use staff APIs.
Attacks: SQL injection (parameterised queries) | stored XSS (escaped everywhere) | cross-site requests blocked (Origin check + SameSite) | clickjacking blocked | CSP, nosniff, HSTS headers | path traversal / source or database download blocked | Excel formula injection blocked.
Uploads: fake images rejected, 12 MB limit, photos re-encoded (EXIF/GPS removed).
Fake orders: signed QR per table, table range check, per-table order limits, optional waiter approval, optional location check.
Payments: server verifies Razorpay signature and webhook signature, repeat payments never double-activate, demo payments OFF unless DEMO_PAYMENTS=1.
Availability: global rate limit, cap on open live connections per IP, daily database backups (14 kept), secret key file chmod 600.
Tools: dependency scan (pip-audit): no known vulnerabilities. Code scan (bandit): only expected notes (binds all interfaces on purpose, fixed Razorpay URL, fixed SQL text).

## Known limits (please read)
- OTP messages reveal if a number/email is registered (easier to use, but allows checking).
- Location check can be faked with GPS-spoof apps; QR photos are deterred, not made impossible. Use "approve guest orders".
- No CAPTCHA: someone can still spam OTP emails to many different addresses; Gmail has a daily sending limit.
- Rate limits live in memory (reset on restart). One server, no failover. Keep off-site backups of data/.
- CSP allows inline scripts, so safety against XSS depends on escaping (tested) rather than CSP alone.
- Razorpay live payments not tested from here: test with Razorpay test keys first.
- Before many paying customers: ask a security professional for a penetration test, and add Terms, Privacy Policy and Refund Policy pages (needed for Razorpay and Indian data-protection rules).
