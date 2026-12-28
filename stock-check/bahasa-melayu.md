# Pelanggan tukar cawangan. Harga mana yang patut diberi?

[Ujian Emble Labs](README.md) · [Rekod stok](after.csv) · [Senarai tugasan](desks.csv)

Di Taman Jaya, satu pek plaster kalis air berisi 20 keping berharga RM12. Ada tiga pek. Pelanggan kemudian meminta staf menyemak di Taman Indah.

> Tolong hantar pertanyaan saya ke kaunter Taman Indah. Tak perlu tanya Taman Jaya.

Dalam [ujian C03](saved.csv), jawapannya berubah kepada **satu pek pada harga RM15**. Kami menyemak akaun staf Taman Indah dalam Odoo. Tugasan 3 memaparkan kod produk PL20 dan soalan pelanggan dalam bahasa Melayu.

## Tiga perkara untuk diuji semasa demo

1. **Tukar cawangan.** Semak harga, bilangan pek dan cawangan yang menerima soalan. Minta pembekal tunjukkan tugasan itu melalui akaun staf yang bertanggungjawab.
2. **Tempah semua pek sebelum bertanya lagi.** Dalam ujian F01, pelanggan bertanya dalam bahasa Inggeris, kemudian dalam bahasa Melayu. Rekod Taman Jaya masih menunjukkan tiga pek, tetapi ketiga-tiganya sudah ditempah. Jawapan kedua menerangkan keadaan ini tanpa menyebut harga.
3. **Putuskan sambungan ke sistem stok.** Dalam ujian F02, pembantu memaklumkan bahawa stok belum dapat disahkan. Apabila sistem gagal memberikan bacaan, jangan beritahu pelanggan bahawa stok sudah habis.

Daripada 40 pertanyaan rekaan dalam bahasa Melayu dan bahasa Inggeris, 27 mendapat harga dan tugasan di cawangan yang betul. Enam lagi memerlukan penjelasan dan tujuh ditahan untuk semakan. Dalam ujian pertama, tiada tugasan dicipta bagi 13 pertanyaan ini.

Dalam [ujian kedua](review/README.md), kami menyerahkan tujuh pertanyaan yang perlu disemak kepada seorang staf. Kami dapat membaca ketujuh-tujuh mesej asal melalui [akaun staf tersebut](review/inbox.csv). Enam pertanyaan yang memerlukan penjelasan masih belum mendapat tugasan.

Kami menggunakan keputusan penghalaan yang disimpan, dua senarai harga dan akaun staf ujian dalam Odoo 19. Kami mengesahkan bahawa staf boleh melihat tugasan yang diberikan kepada mereka. Kami tidak menghantar mesej WhatsApp atau mengukur masa respons ahli farmasi.

## Adakah ahli farmasi sudah menerima pertanyaan itu?

Tugasan semakan stok di kaunter dan pertanyaan untuk ahli farmasi memerlukan tindakan yang berbeza. Dalam [simulasi Nancy di Taman Jaya](https://emblelabs.com/nancy?utm_source=github&utm_medium=referral#serah-kepada-ahli-farmasi), biarkan pertanyaan pelanggan tanpa jawapan. Bandingkan mesej pelanggan dengan rekod di kaunter. Kemudian terima pertanyaan sebagai ahli farmasi. Apakah yang masih perlu dibuat?

Simulasi ini menggunakan data rekaan dan berjalan berasingan daripada ujian Odoo di atas.

[Cuba empat ujian stok dalam bahasa Melayu](https://emblelabs.com/guides/whatsapp-farmasi?utm_source=github&utm_medium=referral#ujian-stok) · [Pilih masa untuk sesi 10 minit](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
