# Final real-world test (Marathi)

## Tayari
start.bat chalav. PC var `http://localhost:3000`. Phone same WiFi: `http://<PC-IP>:3000`, mag Tables madhun QR print kara (QR PC-IP ne banto).

## Screens (PC + 2 phone, kiva normal + incognito)
Owner = Register; Waiter ani Kitchen = Staff madhe add + OTP login; Customer = phone var QR scan.

## Checklist
1. Customer: menu, search, veg filter, photo var tap = motha.
2. Customer: "Login with OTP" -> points. Order kara.
3. **Real-time:** Kitchen/Waiter screen var order 1 second madhe yeto (refresh nako), beep vajto.
4. Call waiter / Water / Bill -> Waiter chya Calls madhe turant.
5. Settings > Order security: "Every order" -> customer order "Waiting for staff" dakhavto; Waiter Accept kela tarach Kitchen la jato; Reject = stock parat yeto.
6. Fake test: QR chya URL madhun `&k=...` kadha kiva table number badla -> "Invalid table QR". Ek table var 5 vyanda order kara -> thambto.
7. Kitchen: Mark complete -> customer la invoice + points + "Rate us on Google" (Settings madhe review link taka).
8. Stock: stock 1 thev, 2 order kara -> "not available in that quantity". Waiter/Kitchen la stock disat nahi.
9. Owner: Overview graph, Reports + Excel, Customers.
10. Billing: Test mode madhe "Pay" -> 30 divas vadhtat. Tables 16 kele tar Starter var block, Pro var allowed.
11. Admin (ADMIN_CONTACTS set kelyas): Admin tab, +30 days / Suspend -> expired restaurant var customer ordering thambte.
12. start.bat band karun parat chalav -> data tasa rahto.

## Live honyaadhi
Razorpay test keys ne ekda payment test kara (Test mode). DEMO_PAYMENTS kadha. HTTPS + BASE_URL. SMTP OTP. data.db + secret.key + uploads/ backup.
