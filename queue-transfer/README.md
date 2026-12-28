# Can one clinic ticket follow a visitor from registration to Room 5?

**A17 is already at Room 5. An old call to Desk 2 arrives late. Where would the visitor go?**

In our simulation, keeping the last update to arrive for each visit put Desk 2 back on the screen and phone. Both showed Room 5 again by the end. A final screenshot would have missed the fault.

[Kedah’s public iQMS guide](https://iqms.kdh.moh.gov.my/) describes following a visit across departments and checking a waiting room screen without a phone. Emble Labs designed the fictional exercise below. We did not test iQMS or any clinic.

## Reception worksheet · Borang ujian kaunter

[Print one A4 page · Cetak borang A4 (PDF)](https://raw.githubusercontent.com/emblelabs/support-ticket-routing/main/queue-transfer/worksheet.pdf) · [Blank sheet · Borang kosong (CSV)](supplier.csv)

Use fictional data in a test queue. Allow two calls on screen at once. Keep the original ticket and phone link. Read the full ticket, including its letter, from a waiting room seat. Record what you see.

Gunakan sistem ujian dan data rekaan. Pastikan skrin boleh memaparkan dua panggilan serentak. Kekalkan tiket dan pautan asal. Catat nombor berserta hurufnya dari ruang menunggu.

| Step · Langkah | Ask the supplier · Minta pembekal | Screen A17 | Screen B17 | Phone A17 |
|---|---|---|---|---|
| 1 | Call A17 to registration Desk 2. B17 waits for pharmacy. / Panggil A17 ke Kaunter Pendaftaran 2. B17 masih menunggu di farmasi. | ____ | ____ | ____ |
| 2 | Disconnect A17’s phone. / Putuskan sambungan internet telefon A17. | ____ | ____ | ____ |
| 3 | Transfer A17 to the next queue without calling it. / Pindahkan A17 ke barisan menunggu untuk perkhidmatan seterusnya tanpa memanggil A17. | ____ | ____ | ____ |
| 4 | Call A17 to Room 5. / Panggil A17 ke Bilik 5. | ____ | ____ | ____ |
| 5 | Call B17 to pharmacy Counter 4. / Panggil B17 ke Kaunter Farmasi 4. | ____ | ____ | ____ |
| 6 | Reconnect the phone without another call. / Sambungkan semula telefon tanpa memanggil A17 sekali lagi. | ____ | ____ | ____ |
| 7 | Replay the original Desk 2 update on the room screen only. / Hantar semula makluman asal Kaunter 2 ke skrin sahaja. | ____ | ____ | ____ |
| 8 | Deliver that old update to the phone. / Hantar makluman lama itu ke telefon pula. | ____ | ____ | ____ |
| 9 | Replay the Room 5 update on both. / Hantar semula makluman Bilik 5 ke kedua-duanya. | ____ | ____ | ____ |

For steps 7–9, resend the **same stored updates**, with their original versions. A fresh staff call would be a different test. Leave any untested cell blank.

Bagi langkah 7–9, gunakan semula makluman asal dengan nombor versi yang sama. Jika staf membuat panggilan baharu, hasil ujian berubah. Biarkan ruangan kosong jika belum diuji.

| Code | What is visible · Paparan |
|---|---|
| D2 / R5 / C4 | Desk 2 / Room 5 / Pharmacy Counter 4 · Kaunter 2 / Bilik 5 / Kaunter Farmasi 4 |
| WAIT | No active direction · Tiada arahan untuk ke kaunter atau bilik |
| OFFLINE | Stale warning with no active direction. Otherwise record the direction. · Amaran maklumat lapuk tanpa arahan aktif. Jika arahan masih aktif, catat arahan itu. |
| MULTIPLE | More than one active call for one ticket · Lebih daripada satu panggilan aktif bagi tiket yang sama |
| OTHER | Anything else, including an ambiguous “17” · Paparan lain, termasuk “17” tanpa huruf |

**Check from step 6 onward.** A17 should still point to Room 5 on both screens. B17 should still point to Counter 4 in the waiting room. If either changes, ask the supplier to show which update the device accepted.

**Mulai langkah 6**, A17 mesti kekal di Bilik 5 pada kedua-dua paparan. B17 mesti kekal di Kaunter 4 pada skrin ruang menunggu. Jika paparan berubah, minta pembekal tunjukkan makluman yang diterima oleh peranti itu.

## Check the result offline

Copy the three codes per step into [supplier.csv](supplier.csv) in order. Keep the header and step names. With Python 3.8 or later, run these commands in this folder. The first replays our example. The second grades your completed sheet.

```sh
python3 replay.py
python3 replay.py --check supplier.csv
```

The checker reports each mismatch. Exit 0 means all 27 cells matched, 1 means a mismatch, and 2 means incomplete or invalid evidence. A blank sheet cannot pass.

### What changed in the simulation

[Recorded output](observations.csv) · [Source](replay.py) · 28 December 2026

| Rule | Steps matching all three observations | First problem |
|---|---:|---|
| Keep the last update per numeric ticket | 4/9 | Calling B17 removed A17 from the room screen. |
| Keep the last update per visit | 7/9 | The old registration call replaced Room 5 on the room screen, then on the phone. |
| Keep only newer revisions per visit | 9/9 | None in this sequence. |

The last rule assumes that one system assigns increasing versions across the entire visit. If each department starts again at version one, that assumption fails. The replay supplies the current state on reconnect and models the offline warning. It does not measure connection loss detection, notification timing or how a real screen handles pagination.

[Try the two-ticket demo and reception checks](https://emblelabs.com/guides/clinic-queue-status?utm_source=github&utm_medium=referral#rehearse-heading) · [Discuss a queue integration with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
