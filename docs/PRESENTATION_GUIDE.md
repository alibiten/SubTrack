# Live defense guide

December 14, 2026 at 09:00, Haliç University. The Lab 3 specification allocates five minutes to the joint walkthrough and five minutes to spontaneous individual questioning.

| Time | Live action |
| --- | --- |
| 0:00–0:40 | Describe forgotten renewals, overwritten historical prices and the manual tracking choice. Give a concrete Rocket Money and PocketGuard comparison. |
| 0:40–1:25 | Open the ERD. Trace user → junction → plan → service → category. Show shared-key profile, status history and dynamic reminder schedule. |
| 1:25–2:15 | Execute Q01, Q03 and Q08 in Workbench. Point out actual vs projected spending and separate currencies. |
| 2:15–3:45 | Sign in to a synthetic account. Add a plan, confirm a duplicate subscription intentionally, and mark it unused. Confirm a Pending payment with the actual payment date and show the separate receipt issue time. Try a second date in the same billing period, then archive and show retained history. |
| 3:45–5:00 | Walk through the two-session lock and replay evidence. Show one successful confirmation, one duplicate and the retained internal receipt number. |

Before the defense start the local MySQL server and Streamlit. Pre-open Workbench on practice data and an independent disposable lock demo fixture. Open the Overview during the seed reminder window or set an active synthetic subscription's renewal a few hours ahead through the UI. Ensure each member rehearses all five segments and can explain the SQL.

## Questions and answers

| English | Türkçe |
| --- | --- |
| **Why does the junction have its own PK?** The same user can explicitly track the same plan more than once. The subscription ID gives each enrollment and its history a stable identity. | **Ara tabloda neden ayrı bir PK var?** Aynı kullanıcı, onay vererek aynı planı birden fazla kez takip edebilir. Abonelik kimliği her kaydı ve geçmişini ayrı tutar. |
| **How do you pick current status?** Choose the newest changed_at, then the highest history_id if tied. The View uses ROW_NUMBER. | **Güncel durum nasıl bulunur?** Önce en yeni changed_at seçilir. Eşitlikte history_id değeri en büyük satır alınır. View, ROW_NUMBER kullanır. |
| **Does the FK require every user to have a profile?** It requires each profile to have one user and the shared PK allows at most one profile. Registration inserts the user and profile together. | **FK her kullanıcının bir profili olmasını zorunlu kılar mı?** FK her profilin bir kullanıcıya bağlı olmasını sağlar. Ortak PK en fazla bir profile izin verir. Kayıt işlemi kullanıcıyı ve profili aynı işlemde ekler. |
| **Why use a row lock as well as UNIQUE?** Locking serializes the business operation and protects Pending updates. UNIQUE still protects the physical billing-period key. | **UNIQUE varken neden satır kilidi var?** Kilit iş adımlarını sıraya koyar ve Pending güncellemesini korur. UNIQUE dönem anahtarının tekilliğini korur. |
| **What happens to a plan started January 31?** In a leap year its next boundary is February 29, then March 31. The period uses the original day and clamps only when needed. | **31 Ocak'ta başlayan planda ne olur?** Artık yılda sonraki sınır 29 Şubat, ardından 31 Mart olur. Hesaplama başlangıç gününü kullanır ve yalnızca gerektiğinde ayın son gününe iner. |
| **Why are there two dates on a payment and receipt?** The actual payment date drives spending reports. The receipt timestamp records when SubTrack issued the internal reference. | **Ödemede ve makbuzda neden iki farklı tarih var?** Harcama raporunda gerçek ödeme tarihi kullanılır. Makbuzun zaman damgası, SubTrack'in iç referansı ne zaman verdiğini gösterir. |
| **Can cancelling erase a payment?** Cancelling appends a history event and cancels pending reminders. Existing payments and sent reminders stay available. | **İptal ödemeyi siler mi?** İptal geçmişe yeni bir durum ekler ve bekleyen hatırlatmaları iptal eder. Ödemeler ve gösterilmiş hatırlatmalar saklanır. |
| **Why group by currency?** Adding different currency units gives an uninterpretable total. Each currency has its own actual and projected amounts. | **Neden para birimine göre grupluyoruz?** Farklı para birimlerini toplamak anlamlı bir sonuç vermez. Gerçek ve tahmini tutarlar her para birimi için ayrı gösterilir. |
| **Why is Payments in BCNF?** The declared candidate keys are payment_id and the pair subscription_id, billing_period_start. Every nontrivial FD follows from those keys. | **Payments neden BCNF'de?** Aday anahtarlar payment_id ve subscription_id ile billing_period_start ikilisidir. Her önemsiz olmayan işlevsel bağımlılık bu anahtarlardan türetilir. |
| **How does numbering survive rollback?** The receipt insert and the locked counter increment are in the same transaction. Voided receipts retain their number. | **Geri alma numaralandırmayı nasıl korur?** Makbuz ekleme ve kilitli sayaç artışı aynı işlem içindedir. Geçersiz kılınan makbuzun numarası saklanır. |
| **How does ownership work?** The application supplies the authenticated session ID in every private query and checks the owner in the locking query before it writes. | **Sahiplik nasıl denetlenir?** Uygulama özel sorgulara oturumdaki kullanıcı kimliğini ekler ve yazmadan önce kilitleme sorgusunda sahipliği kontrol eder. |
