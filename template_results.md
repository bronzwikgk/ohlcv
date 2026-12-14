# Volatility Template Matching Results

We scanned all historical 3-month blocks for DIXON, KPITTECH, and POLYCAB, extracting their Volatility Signatures (Mean Amplitude, Mean Duration, and Number of Legs). We then matched them against 3 idealized templates using Euclidean Distance.

### Template: Choppy Noise (Mean-Reverting)
**Target Profile** -> Duration: `2.0 days` | Amplitude: `1.5%` | Total Legs: `30`

**Match #1: POLYCAB** (2025-10-01 to 2026-01-01)
* Actual Profile: Duration: 2.1 days | Amplitude: 2.4% | Total Legs: 31
* Distance Score: 0.73 *(lower is better)*

**Match #2: KPITTECH** (2025-10-01 to 2026-01-01)
* Actual Profile: Duration: 2.1 days | Amplitude: 2.6% | Total Legs: 31
* Distance Score: 0.80 *(lower is better)*

**Match #3: DIXON** (2026-07-07 to 2026-10-01)
* Actual Profile: Duration: 2.0 days | Amplitude: 2.7% | Total Legs: 30
* Distance Score: 0.81 *(lower is better)*

---

### Template: Clean Trending (Smooth)
**Target Profile** -> Duration: `10.0 days` | Amplitude: `12.0%` | Total Legs: `6`

**Match #1: KPITTECH** (2020-02-26 to 2020-06-02)
* Actual Profile: Duration: 3.6 days | Amplitude: 13.0% | Total Legs: 18
* Distance Score: 20.79 *(lower is better)*

**Match #2: DIXON** (2020-11-27 to 2021-02-26)
* Actual Profile: Duration: 3.5 days | Amplitude: 8.9% | Total Legs: 20
* Distance Score: 21.15 *(lower is better)*

**Match #3: KPITTECH** (2020-06-03 to 2020-08-28)
* Actual Profile: Duration: 2.8 days | Amplitude: 7.2% | Total Legs: 26
* Distance Score: 23.88 *(lower is better)*

---

### Template: Violent Chop (High Volatility)
**Target Profile** -> Duration: `3.0 days` | Amplitude: `6.0%` | Total Legs: `20`

**Match #1: DIXON** (2018-08-07 to 2018-11-12)
* Actual Profile: Duration: 2.7 days | Amplitude: 4.8% | Total Legs: 25
* Distance Score: 1.89 *(lower is better)*

**Match #2: KPITTECH** (2020-06-03 to 2020-08-28)
* Actual Profile: Duration: 2.8 days | Amplitude: 7.2% | Total Legs: 26
* Distance Score: 1.99 *(lower is better)*

**Match #3: POLYCAB** (2021-06-04 to 2021-09-02)
* Actual Profile: Duration: 2.7 days | Amplitude: 4.1% | Total Legs: 25
* Distance Score: 2.08 *(lower is better)*

---

