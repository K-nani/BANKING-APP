# JMeter Performance & Bottleneck Root-Cause Analysis (`TC-05`)
## FinLedger360 — 15-User Load vs. 40-User Stress Step-Up on ParaBank REST API

**Test Plan:** `finledger_stress.jmx` (with `data.csv` parameterization + `${customerId}`, `${accountId}`, `${toAccountId}` JSON correlation)  
**HTML Dashboard:** `perf-jmeter/report/index.html`  
**Raw Sample Log:** `perf-jmeter/results/results.jtl`  
**Execution Mode:** Apache JMeter `5.6.3` Non-GUI CLI (`jmeter -n -t finledger_stress.jmx -j results\jmeter.log -l results\results.jtl -e -o report`)

---

## 1. Observed Metrics Summary (`report/statistics.json`)

| Transaction Label | Thread Group | Samples | Errors | Error % | Mean (ms) | Median (ms) | p90 (ms) | p95 (ms) | Max (ms) | Throughput (req/s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `01_Login_Customer` | `TG1_Load_15Users` | 30 | 5 | 16.67% | 389.87 | 303.50 | 751.90 | 921.15 | 1057 | 6.18 |
| `02_Get_Customer_Accounts` | `TG1_Load_15Users` | 30 | 7 | 23.33% | 213.47 | 246.50 | 261.00 | 453.80 | 676 | 7.93 |
| `03_Get_Account_By_Id` | `TG1_Load_15Users` | 30 | 8 | 26.67% | 190.03 | 242.00 | 256.90 | 258.35 | 260 | 8.41 |
| `04_Post_Transfer` | `TG1_Load_15Users` | 30 | 10 | 33.33% | 181.00 | 244.50 | 264.90 | 272.75 | 281 | 8.93 |
| `01_Login_Customer_Stress` | `TG2_Stress_StepUp_40Users` | 80 | 80 | 100.00% | 99.51 | 73.50 | 182.60 | 195.00 | 1145 | 10.02 |
| `02_Get_Customer_Accounts_Stress` | `TG2_Stress_StepUp_40Users` | 80 | 80 | 100.00% | 40.86 | 38.00 | 51.80 | 76.90 | 114 | 10.14 |
| `03_Get_Account_By_Id_Stress` | `TG2_Stress_StepUp_40Users` | 80 | 80 | 100.00% | 38.43 | 38.00 | 48.90 | 54.90 | 64 | 10.13 |
| `04_Post_Transfer_Stress` | `TG2_Stress_StepUp_40Users` | 80 | 80 | 100.00% | 40.88 | 38.00 | 55.90 | 59.00 | 128 | 10.13 |
| **Total (Combined)** | **All** | **440** | **350** | **79.55%** | **106.38** | **42.00** | **253.00** | **265.95** | **1145** | **33.30** |

**HTTP Response Code Distribution (`results.jtl`):**
- `HTTP 200 OK`: **90** samples
- `HTTP 429 Too Many Requests`: **350** samples

---

## 2. Bottleneck Root-Cause Analysis
1. **Primary Saturation Gate — Edge WAF / Cloudflare Rate Limiting (`HTTP 429`)**:
   - Under `TG1_Load_15Users`, the initial 90 requests succeeded with `200 OK` and healthy origin latency (`230–265 ms` median for `/accounts/{id}` and `/transfer`, well within the `1,500 ms` SLA).
   - Once sustained burst throughput crossed ~33 req/s toward the end of `TG1` and into `TG2_Stress_StepUp_40Users` (40 concurrent threads, 8s ramp-up), Cloudflare's edge rate limiter short-circuited requests with `HTTP 429` in `~38–42 ms` (explaining why Stress mean latency dropped to `~40 ms` while Error % rose to `100%`).
2. **Origin-Tier Contention Risks (ParaBank Tomcat + HSQLDB)**:
   - On unthrottled staging/on-prem banking instances lacking edge rate limiting, 40 concurrent `POST /transfer` threads serialize on HSQLDB table/row locks and lack optimistic concurrency control (`@Version`), leading to negative balances (`FIN-101`) or connection pool exhaustion (`FIN-103`).

---

## 3. Recommended Remediation & Tuning
1. **Performance Test Environment Isolation**: Execute high-concurrency (`>= 40` threads) stress runs against a dedicated internal staging ParaBank / Spring Boot instance (`-Jhost=<staging-host>`) rather than the public Cloudflare-throttled demo endpoint.
2. **Banking Origin Hardening**:
   - Configure HikariCP `maximumPoolSize >= 50` with `connectionTimeout = 3000ms` and `leakDetectionThreshold`.
   - Enforce pessimistic row locking (`SELECT ... FOR UPDATE`) or optimistic `@Version` locking plus `CHECK (balance >= 0)` on debit transfers.
   - Add per-client token-bucket rate limiting with `Retry-After` headers and idempotency keys (`X-Idempotency-Key`) on `POST /transfer`.
