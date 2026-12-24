# Alias review: Milestone 1

Yeh sirf **tajweez** hai. Aap ki manzoori ke baghair koi naam merge nahi hoga aur koi stop ID nahi banegi. Naam `data/raw/karachi_local_buses.csv` se hain; coordinates istemal nahi hue.

**Faisla** column mein likhein: `haan` (sab ek hi stop), `nahi` (alag stops), ya kaun se naam ek hain. Kisi group mein canonical naam alag chahiye to woh bhi likhein; warna pehla naam canonical hoga.

"Ek hi route par?" mein route ho to woh naam ek hi route par alag stops hain, is liye merge ka matlab hoga route par stop do dafa aana.

## A. Sirf spelling ka farq lagta hai (tajweez: haan)

| # | Naam (routes) | Ek hi route par? | Faisla |
|---|---|---|---|
| A1 | Saddar (SL, Mashriq, 4-L, 11-C)<br>Sadar (C-1, G-3, H, X-10, Z-2, 16, 20) | nahi | |
| A2 | Sher Shah (A-3, G-3, G-7, N-4, N-5, 7-C)<br>Shershah (X-8, X-10, Z-18, Ilyas, Abdullah) | nahi | |
| A3 | Malir Halt (W-18, Marwat, Masood, Muslim, 51 (Thatta), 55)<br>Maleer Halt (D-1, D-7, D-11, 16) | nahi | |
| A4 | Malir 15 (Marwat, Masood, Muslim, 51 (Thatta), 55)<br>Maleer 15 (D-1, D-7, D-11, 16) | nahi | |
| A5 | Bhens Colony (F-11)<br>Bhains Colony (Masood, New Afridi) | nahi | |
| A6 | Bhens Colony Mor (C-1, 16)<br>Bhains Colony Mor (51 (Thatta)) | nahi | |
| A7 | Qayoomabad (C-1, D-11, F-11, H, N-4, N-5, SL, W-22, X-8, X-23, Bilal, Ilyas, Mashriq, Abdullah)<br>Qayumabad (Marwat) | nahi | |
| A8 | Fazal Mil (G-11)<br>Fazal Mill (G-27) | nahi | |
| A9 | Teen Hatti (4-L, 4-Q)<br>Teen Hati (W-11, AL-Qadri)<br>3 Hatti (X-10) | nahi | |
| A10 | Allah Wali Chorangi (Marwat)<br>Allah Waali Chorangi (W-22) | nahi | |
| A11 | Shereen Jinnah Colony (Muslim, Super Hasanzai, 20)<br>Sherin Jinnah Colony (X-8)<br>Shireen Jinnah Colony (Marwat) | nahi | |
| A12 | 19-D (D-11, Abdullah)<br>19/D (A-25) | nahi | |
| A13 | Keamari (W-11)<br>Keemari (N-4, X-8) | nahi | |
| A14 | Agra Taj (Marwat)<br>Agrah Taj (A-3, G-3, G-7, Sheraz, Abdullah) | nahi | |
| A15 | Aisha Manzil (W-11)<br>Ayesha Manzil (A-25, G-11) | nahi | |
| A16 | Bolton Market (Marwat, 4-L, 4-Q)<br>Boulton Market (G-3, W-11, Ilyas, Muslim, Sheraz, MashAllah) | nahi | |
| A17 | Chiragh Hotel (SL)<br>Chirgh Hotel (Abdullah) | nahi | |
| A18 | Guromandar (G-3)<br>Guru Mandar (W-11, X-10, 4-L, 4-Q, 11-C) | nahi | |
| A19 | Haidri (W-55)<br>Hyderi (Khan)<br>Hydri (G-17, W-25) | nahi | |
| A20 | Khaibar Chowk (D-11)<br>Khyber Chowk (W-25) | nahi | |
| A21 | Mansehra Colony (Bilal, Mashriq, New Afridi)<br>Mensehra Colony (D-11) | nahi | |
| A22 | Metrovill (Mashriq)<br>Metrovils (D-1)<br>Metrowel (N-4)<br>Merroville (New Afridi) | nahi | |
| A23 | Mosamiyat (11-C)<br>Mosmiat (G-3, G-7, G-19, Sheraz) | nahi | |
| A24 | Natha Khan (W-18, 16, 7 Star, 9-C, 51 (Thatta), 55)<br>Natta Khan (D-1, D-7, D-11) | nahi | |
| A25 | Regent Plaza (Muslim)<br>Rejant Plaza (H)<br>Reejant Plaza (C-1) | nahi | |
| A26 | Safoora Goth (11-C)<br>Safora Goth (G-3)<br>Saforah Goth (G-17, Sheraz) | nahi | |
| A27 | Shafiq Mor (W-11)<br>Shafique Mor (G-17, G-27) | nahi | |
| A28 | Gulshan Ghazi (G-7, Z-2, Z-18)<br>Gulshan-e-Ghazi (New Afridi) | nahi | |
| A29 | 2 Talwar (Khan)<br>Do Talwar (Super Hasanzai) | nahi | |
| A30 | 7th Day Hospital (11-C)<br>Seven Day Hospital (W-11) | nahi | |
| A31 | Korangi 6 (Ilyas, Abdullah)<br>Korangi No.6 (F-11) | nahi | |

## B. Yaqeen nahi (local maloomat chahiye)

| # | Naam (routes) | Ek hi route par? | Faisla |
|---|---|---|---|
| B1 | NIPA (G-11, G-19, W-18, Sheraz, 11-C)<br>NIPA Chorangi (A-3, D-7, F-11, G-3, G-7, G-27, Gulistan, Masood, Super Hasanzai) | nahi | |
| B2 | Sherin Jinnah (N-4)<br>Sherin Jinnah Colony (X-8) | nahi | |
| B3 | Khaibarabad (W-55)<br>Khairabad (MashAllah) | nahi | |
| B4 | Site Thana (A-25)<br>Site Police Station (D-11, G-11, N-4) | nahi | |
| B5 | Saudi Embassy (Gulistan)<br>Saudi Sifaratkhana (N-4) | nahi | |
| B6 | Baloch Pul (Muslim)<br>Baloch Colony Pull (Marwat)<br>Baloch Colony (16, Bilal, 9-C) | nahi | |
| B7 | Cantt Station (N-5, X-10, Z-2, Muslim, 9-C, 20)<br>Railway Cantt Station (Super Hasanzai) | nahi | |
| B8 | National Stadium (D-1, D-11, 7 Star, AL-Qadri)<br>National Cricket Stadium (51 (Thatta), 55) | nahi | |
| B9 | Abdullah Shah (N-4)<br>Abdullah Shah Ghazi (X-8, Marwat, Gulistan, Khan, 9-C) | nahi | |
| B10 | Aladeen (D-7, G-19)<br>Aladeen Park (W-18) | nahi | |
| B11 | Lucky One (Masood, Super Hasanzai)<br>Fazal Mil/Lucky One (D-7, F-11)<br>Fazal Mil (G-11) | nahi | |
| B12 | Fine House (9-C)<br>Habitt/Fine House (Marwat) | nahi | |
| B13 | Roobi Cinema (A-25)<br>Rubi Mor (G-17, 20) | nahi | |
| B14 | Jama Cloth (W-11, Marwat, Sheraz, MashAllah, 4-Q)<br>Jama Cloth Plaza (G-7) | nahi | |
| B15 | Jamia DarulUloom (Marwat)<br>Darul-Uloom (C-1, X-8) | nahi | |
| B16 | Khoja Jamat Khana (G-3, Z-18)<br>Jamat Khana (AL-Qadri) | nahi | |
| B17 | 26th Street (X-8, Marwat)<br>DHA 26th Street (9-C) | nahi | |
| B18 | 2 Minute (W-55)<br>2 Minute Chorangi (Masood, Khan) | nahi | |
| B19 | 5 Number (W-25)<br>5 Number Stop (W-11) | nahi | |
| B20 | Sher Shah (A-3, G-3, G-7, N-4, N-5, 7-C)<br>Sher Shah Chowk (New Afridi) | nahi | |
| B21 | Gulbai (G-3, G-7, N-4, N-5, X-8, Marwat, Ilyas, Sheraz, Abdullah, AL-Qadri)<br>Gulbai Chowk (A-3, Z-18) | nahi | |
| B22 | Golimar (G-19, 7-C)<br>Golimar Chorangi (Khan) | nahi | |
| B23 | Habib Bank (A-3, A-25, D-1, D-11, G-19, N-5, X-10, X-23, Z-2, Z-18, Bilal, Mashriq, 7 Star, MashAllah, 7-C, 20)<br>Habib Bank Chorangi (New Afridi)<br>Habib Chorangi (D-1) | **Habib Bank + Habib Chorangi: D-1** | |
| B24 | Power House (W-55)<br>Power House Chorangi (Masood, Khan) | nahi | |
| B25 | Sohrab Goth (A-25, D-7, G-17, G-27, W-11, W-18, Super Hasanzai, 4-L, 4-Q)<br>Sohrab Goth Chorangi (Masood) | nahi | |
| B26 | Surjani KDA (W-55, Khan)<br>Surjani KDA Chorangi (Masood)<br>KDA (G-11, G-27, W-55) | **Surjani KDA + KDA: W-55** | |
| B27 | Safoora Goth (11-C)<br>Safoora Chorangi (G-27, Masood) | nahi | |
| B28 | Drigh Road (D-1, D-7, D-11, W-18, 16, Marwat, Muslim, 7 Star, AL-Qadri, 9-C)<br>Drigh Road Stop (51 (Thatta), 55) | nahi | |
| B29 | Gul Ahmed (F-11, Bilal, Mashriq)<br>Gul Ahmed Textile (D-7) | nahi | |
| B30 | New Town (G-3, G-7, Gulistan)<br>New Town Chowk (51 (Thatta), 55)<br>New Town Police Station (11-C) | nahi | |
| B31 | Truck Adda Maripur (Marwat)<br>Truck Adda Mauripur Graks (Sheraz) | nahi | |
| B32 | Mauripur (AL-Qadri)<br>Mauripur Village (Sheraz)<br>Mauripur Road (X-8) | nahi | |
| B33 | Race Course (X-10, Sheraz, 9-C)<br>Race Course Road (Masood) | nahi | |
| B34 | Karsaz (D-1, D-11, 16, Muslim, 7 Star, 9-C)<br>Karsaz Mor (Marwat)<br>Karsaz Market (Marwat) | **Karsaz Mor + Karsaz Market: Marwat** | |
| B35 | Hawksbay (AL-Qadri)<br>Hawksbay Beach (Marwat) | nahi | |
| B36 | Defence (Ilyas)<br>Defence Mor (C-1, F-11, H, N-4, N-5, SL, W-22, Marwat, Mashriq, Abdullah) | nahi | |
| B37 | Frontier (X-23)<br>Frontier Mor (D-1, G-11)<br>Frontier Colony (D-1, N-4) | **Frontier Mor + Frontier Colony: D-1** | |
| B38 | Johar Mor (D-7, G-19, Gulistan)<br>Johar Chorangi (G-11, G-19, G-27, Gulistan) | **Johar Mor + Johar Chorangi: G-19, Gulistan** | |
| B39 | Gulshan Ghazi (G-7, Z-2, Z-18)<br>Gulshan Ghazi Mor (Abdullah) | nahi | |
| B40 | Bufferzone (G-27)<br>Bufferzone Gulzar-e-Madina Masjid (7-C) | nahi | |
| B41 | Allah Wali Chorangi (Marwat)<br>New Karachi Allah Wali Chorangi (W-11) | nahi | |
| B42 | Sabzi Mandi (11-C)<br>New Sabzi Mandi (A-3, A-25, D-7, Super Hasanzai)<br>Old Sabzi Mandi (Super Hasanzai) | **New Sabzi Mandi + Old Sabzi Mandi: Super Hasanzai** | |
| B43 | Jail Road (AL-Qadri)<br>Jail Chorangi (F-11, G-3, G-7, W-22, Bilal, Gulistan, Super Hasanzai, Sheraz, 11-C) | nahi | |
| B44 | Crossing (F-11, H, Ilyas)<br>Korangi Crossing (N-4, SL, Abdullah) | nahi | |
| B45 | University (G-3, G-7, G-17, Sheraz)<br>Karachi University (Masood, 11-C) | nahi | |
| B46 | High Court (H)<br>Malir High Court (51 (Thatta)) | nahi | |
| B47 | Orangi 11½ (Z-18)<br>Orangi Zahoor Chowk 11½ (7 Star) | nahi | |
| B48 | Liaquat Medical Hospital (AL-Qadri)<br>Liaquat National Hospital (51 (Thatta), 55) | nahi | |
| B49 | Rehri Goth (W-18)<br>Rohri Goth (X-8) | nahi | |

## C. Mubham naam: kya har route par yeh ek hi jagah hai?

Agar alag jagah hain to alag stop IDs banengi. Agar "Dak Khana" aur "Dakhana" ek hi jagah hain to yahin likhein.

| # | Naam | Route: pichla stop → agla stop | Faisla |
|---|---|---|---|
| C1 | No.3 | 20: Swat Colony 2 → Rasheedabad | |
| C2 | No.4 | A-3: Liaqatabad 10 → Petrol Pump<br>A-25: Liaqatabad 10 → Petrol Pump<br>D-1: Liaqatabad 10 → Petrol Pump<br>D-11: Liaqatabad 10 → Petrol Pump<br>X-23: Orangi 10 → Mominabad | |
| C3 | No.5 | Bilal: Orangi 10 → Banaras<br>7 Star: Orangi Zahoor Chowk 11½ → Banaras | |
| C4 | No.10 | Bilal: Liaqatabad 4 → Ghareebabad<br>7 Star: Liaqatabad 4 → Ghareebabad | |
| C5 | 5 Number | W-25: Sindhi Hotel → Saba Cinema | |
| C6 | Sector 8 | 20: Baldia Town Sector 9-E → Saeedabad | |
| C7 | Petrol Pump | A-3: No.4 → Nazimabad 2<br>A-25: No.4 → Nazimabad 2<br>D-1: No.4 → Nazimabad 2<br>D-11: No.4 → Nazimabad 2<br>W-22: Nazimabad 7 → Liaqatabad 4<br>X-10: Nazimabad 2 → Liaqatabad 4<br>X-23: Nazimabad 2 → Liaqatabad 4<br>7 Star: Nazimabad 2 → Liaqatabad 4 | |
| C8 | Petrol Pump Chorangi | Bilal: Nazimabad 2 → Liaqatabad 4 | |
| C9 | Police Station | 20: Labour Square → Valika | |
| C10 | Plaza | Sheraz: Taj Complex → Jama Cloth<br>MashAllah: Jama Cloth → Maki Masjid | |
| C11 | Dak Khana | G-19: Khamosh Colony → Liaqatabad 10<br>W-11: Liaqatabad 10 → Teen Hati | |
| C12 | Dakhana | X-10: Liaqatabad 10 → 3 Hatti<br>7-C: Liaqatabad 10 → Khamosh Colony | |
| C13 | Metro | G-11: Orangi 5 → Banaras<br>N-5: Orangi 5 → Banaras<br>W-25: Banaras → Orangi 5<br>MashAllah: Banaras → Orangi 5 | |
| C14 | Tanki | 7 Star: Lal Masjid → Saoodabad | |
| C15 | Colony Gate | D-1: Star Gate → Natta Khan<br>D-7: Star Gate → Natta Khan<br>D-11: Star Gate → Natta Khan<br>16: Natha Khan → Star Gate<br>9-C: Star Gate → Natha Khan | |
| C16 | College Mor | D-11: Site Police Station → Labour Square | |
| C17 | Nayi Abadi | G-7: Gulshan Ghazi → Muhajir Camp 7<br>Abdullah: Bismillah Chowk → Jangal School | |
