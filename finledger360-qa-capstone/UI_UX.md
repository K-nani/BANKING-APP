# UI / UX & Report Design Specification (`UI_UX.md`)
## FinLedger360 — Classic Institutional Banking & Editorial Ledger Design System

---

## 1. Design Philosophy (Anti-AI-Slop Mandate)
Financial engineering reports, ledger reconciliation statements, and test dashboards must project **institutional authority, audit clarity, and zero visual noise**.

### Explicitly Prohibited Elements
- **NO** purple/blue neon gradients, glowing borders, or dark-mode cyber aesthetics.
- **NO** glassmorphism (`backdrop-filter: blur(...)`), drop-shadow pill badges, or floating animated cards.
- **NO** decorative emojis in headings, status cells, or section banners.
- **NO** generic SaaS card grids with rounded `16px+` corners.

### Required Institutional Aesthetic
- Inspired by classic private-banking statements, regulatory filings, and broadsheet financial ledgers.
- Crisp ivory paper surface (`#FAF9F6`) paired with pure white ledger sheets (`#FFFFFF`) and crisp `1px solid #D4D4D4` hairline borders.
- Strictly aligned tabular numbers (`font-variant-numeric: tabular-nums`) right-aligned in every currency/count column.

---

## 2. Mandatory Typography Tokens

| Token | Font Stack | Usage |
|---|---|---|
| `--font-primary` | `"Times New Roman", Times, serif` | **All** headings (`h1`–`h4`), body copy, KPI labels, ledger table headers & cells, audit summaries |
| `--font-mono` | `"Courier New", Courier, monospace` | **Strictly** for `account_id`, `txn_ref_id`, SQL expressions, HTTP endpoints, and stack traces |

```css
:root {
  --font-primary: "Times New Roman", Times, serif;
  --font-mono: "Courier New", Courier, monospace;
}

body {
  font-family: var(--font-primary);
  background-color: #FAF9F6;
  color: #1A1A1A;
  line-height: 1.55;
  max-width: 1120px;
  margin: 0 auto;
  padding: 32px 24px;
}
```

---

## 3. Color Palette Tokens

| Role | Hex Code | Contrast / Usage |
|---|---|---|
| **Page Background (Ivory)** | `#FAF9F6` | Outer report canvas |
| **Ledger Surface (Paper White)** | `#FFFFFF` | Tables, statement blocks, executive summary box |
| **Primary Ink** | `#111111` / `#1A1A1A` | Headings, primary data rows (`> 12:1` contrast) |
| **Muted Secondary Ink** | `#4A4A4A` | Footnotes, timestamps, table captions |
| **Hairline Rule** | `#D4D4D4` | `1px solid` table dividers and section rules |
| **Institutional Navy** | `#1B365D` | Report header rule, primary table header accent |
| **Slate Accent** | `#334155` | Secondary borders, subheaders |
| **Credit / Pass (Forest Green)** | `#14532D` | Positive inflows (`CREDIT`), `PASS` status indicators |
| **Debit / Fail (Crimson)** | `#7F1D1D` | Outflows (`DEBIT`), `FAIL` / `OUTLIER` flags |

---

## 4. Ledger Table & Status Badge Standards

```css
.ledger-table {
  width: 100%;
  border-collapse: collapse;
  background: #FFFFFF;
  border: 1px solid #D4D4D4;
  margin-bottom: 24px;
}

.ledger-table th {
  background-color: #F3F1EC;
  color: #1B365D;
  font-family: "Times New Roman", Times, serif;
  font-weight: 700;
  text-align: left;
  padding: 10px 12px;
  border-bottom: 2px solid #1B365D;
  border-right: 1px solid #E5E5E5;
}

.ledger-table td {
  padding: 8px 12px;
  border-bottom: 1px solid #D4D4D4;
  border-right: 1px solid #EEEEEE;
  vertical-align: middle;
}

.ledger-table th.num,
.ledger-table td.amount {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.mono-id {
  font-family: "Courier New", Courier, monospace;
  font-size: 0.92em;
}

.status-pass {
  color: #14532D;
  font-weight: 700;
  border: 1px solid #14532D;
  padding: 2px 6px;
  display: inline-block;
}

.status-fail {
  color: #7F1D1D;
  font-weight: 700;
  border: 1px solid #7F1D1D;
  padding: 2px 6px;
  display: inline-block;
}
```

---

## 5. UX Guidelines for ParaBank Test Automation Targets
1. **Explicit State Verification**: UI assertions verify both user-visible confirmation headings (`Account Opened!`, `Transfer Complete!`, `Bill Payment Complete`) and recalculated ledger balance text on `Overview`.
2. **Error Accessibility**: Negative flows (invalid account, non-numeric amount, insufficient funds) verify visible error text (`class="error"`) and ensure no silent partial state mutation occurs.
