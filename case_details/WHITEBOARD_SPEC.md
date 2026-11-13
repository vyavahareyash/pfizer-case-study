# Project Sankalp — Visual Whiteboard Specification

> **Workflow Rule (Model 1 Contract)**:
> - **Agent owns**: This document (`case_details/WHITEBOARD_SPEC.md`). The agent updates facts, numbers, card copy, and structural alignment against `FACT_BOOK.md` and `data/`.
> - **Human owns**: Visual layout, card positioning, sizing, and styling inside `whiteboard.excalidraw` using the GUI editor.
> - **Renderer**: `scripts/export_whiteboard_png.py` renders `whiteboard.excalidraw` to `case_details/whiteboard.png` for review and verification.

---

## Canvas Architecture

- **Canvas Size**: ~1800 × 1350 px (centered, padding 50px)
- **Background**: `#ffffff`
- **Sections**:
  1. **Top Header**: Title & Scope Banner
  2. **Section 1**: The Client's Distribution Channel (Forward & Reverse Supply Flow)
  3. **Section 2**: Project Sankalp — Executive Governance & Functional Operating Matrix (3×3 Grid)

---

## 1. Top Header Banner

- **Container**: Rounded rectangle (`#f8fafc`, stroke `#1e293b`, 2px)
- **Title**: `Pfizer Channel Engagement — Client Distribution Channel` (24px, `#0f172a`)
- **Subtitle**: `End-to-End Pharma Distribution & Claims Return Architecture | 6 CFAs | 156 Stockists | ~Rs 200 Cr Primary Sales` (13px, `#475569`)

---

## 2. Section 1: The Client's Distribution Channel

- **Container**: Dashed rounded rectangle (`#cbd5e1`, 1px)
- **Header**: `The Client's Channel: How a strip of tablets reaches a patient` (18px)
- **Subheader**: `Forward Supply Flow (Left to Right) | Reverse Expiry & Breakage Flow (Right to Left)` (13px)

### 2.1 Forward Supply Nodes (Left to Right)

| Node | Title & Content | Badge / Arrow to Next | Theme Color |
|---|---|---|---|
| **Node 1** | **Plant / Contract Site**<br>• 3 manufacturing plants<br>• 18 loan license partners | Arrow: `Batch released` | Slate (`#334155`, `#f8fafc`) |
| **Node 2** | **Central Distribution Centre (CDC Bhiwandi)**<br>• Central national warehouse hub | Arrow: `Monthly allocation` | Slate (`#334155`, `#f8fafc`) |
| **Node 3** | **C&F Agent (Depot)** *(Depot in scope)*<br>• 6 CFA depots in scope<br>• Pfizer stock custodian<br>• Receives & verifies claims | Arrow: `Pfizer invoice` | Blue (`#2563eb`, `#eff6ff`) |
| **Node 4** | **Stockist (Wholesale)** *(Distributor in scope)*<br>• 156 stockists in scope<br>• Commercial buyer<br>• Submits claims & physical goods | Arrow: `Stockist invoice` | Slate (`#334155`, `#f8fafc`) |
| **Node 5** | **Chemist & Hospitals** *(Retail POS)*<br>• 500,000 points of sale<br>• Dispenses to Patient<br>• Returns expired goods upstream | End of forward flow | Slate (`#334155`, `#f8fafc`) |

### 2.2 Reverse Flow (Claims & Returns)
- **Return Path**: Node 4 (Stockist) → Node 3 (C&F Agent Depot)
- **Badge**: `Reverse Flow: Expiry & Breakage Claims (Stockist -> CFA)` (Red outline `#dc2626`, text `#b91c1c`)

### 2.3 Visibility Banners
- **Primary Sales Bar**: `PRIMARY SALES: Visible to Pfizer (~Rs 200 Cr/yr, ~94k rows in primary_sales.csv + CFA inventory snapshot)` (Solid blue `#3b82f6`, bg `#eff6ff`)
- **Secondary Sales Bar**: `SECONDARY SALES: Invisible to Pfizer (Absence of live distributor management system)` (Dashed gray `#94a3b8`, bg `#f8fafc`)

---

## 3. Section 2: Project Sankalp — Governance & Stakeholder Matrix

- **Container**: Dashed rounded rectangle (`#cbd5e1`, 1px)
- **Title**: `Project Sankalp — Executive Governance & Functional Operating Matrix` (20px)
- **Subtitle**: `Cross-Functional Decision Rights, Operational Mandates & Field Ground Truth Across the 7 Named Owners (§4)` (12px)
- **Legend Badges (Top Right)**:
  - `ROW 1: SPONSORSHIP` (Blue)
  - `ROW 2: TRADE ENGINE` (Emerald)
  - `ROW 3: PLANNING & FIELD` (Rose)

---

### Row 1: Executive Sponsorship & Strategy

#### Card 1.1: Rohan Mehta — Chief Financial Officer
- **Role Tag**: `[CFO & SPONSOR]`
- **Domain**: `SteerCo Chair · Finance, Returns Governance & P&L`
- **Theme**: Blue (Stroke: `#0284c7`, Background: `#f0f9ff`, Tag: `#dbeafe`)
- **Key Responsibilities & Operational Mandate**:
  - Overall project sponsor; mandated Sankalp to arrest 3% returns
  - Final sign-off on inventory write-offs, provisions & P&L impact
  - Escalation threshold: all claim settlements ≥₹2 Cr require CFO sign-off
  - Core target: eliminate unbacked credit notes & restore capital health
- **Decision Rights**: `Decision Rights: Write-off approvals · Policy caps · Provision sign-off`

#### Card 1.2: Anita Desai — Head, Commercial Excellence
- **Role Tag**: `[ENGAGEMENT LEAD]`
- **Domain**: `Commercial Operations · Diagnostic Baselines & Pilot Scope`
- **Theme**: Purple (Stroke: `#9333ea`, Background: `#faf5ff`, Tag: `#f3e8ff`)
- **Key Responsibilities & Operational Mandate**:
  - Direct mandate: diagnose root cause of NE/expiry drivers & fill rates
  - Scope: 36 General Medicines SKUs, 6 regional CFAs, 156 stockists
  - Leads weekly working group & synthesizes bi-weekly SteerCo reviews
  - Enforces project governance: analytical baselines & pilot scale criteria
- **Decision Rights**: `Decision Rights: Pilot scope definition · Diagnostic baselines · KPI sign-off`

#### Card 1.3: Project SteerCo — Steering Committee
- **Role Tag**: `[STEERCO CHARTER]`
- **Domain**: `Tripartite Council · Decision Authority (Charter §6)`
- **Theme**: Amber (Stroke: `#d97706`, Background: `#fffbeb`, Tag: `#fef3c7`)
- **Key Responsibilities & Operational Mandate**:
  - Tripartite Council: Rohan Mehta (CFO) · Kavita Rao (SC) · Arjun Sethi (NSM)
  - Bi-weekly cadence to resolve sales incentives vs supply chain reality
  - Enforces hard read-only boundary on production ERP and invoicing
  - Charter agreed 20 Oct 2026: arbitrates policy caps & stockist escalations
- **Decision Rights**: `Decision Rights: Trade policy caps · Pilot go/no-go · Commercial sign-off`

---

### Row 2: Operational Governance & Trade Engine

#### Card 2.1: Arjun Sethi — National Sales Manager
- **Role Tag**: `[FIELD SALES LEAD]`
- **Domain**: `General Medicines Primary Care · SteerCo Member`
- **Theme**: Amber (Stroke: `#d97706`, Background: `#fffbeb`, Tag: `#fef3c7`)
- **Key Responsibilities & Operational Mandate**:
  - Owns ~₹200 Cr primary sales revenue across 156 buying stockists
  - Pushes Quarter-End Schemes (10+1 / 10+2 FOC) causing channel stuffing
  - Incentive cliff-edge: 100% primary target = full payout; 96% = zero payout
  - Core tension: pushing stock without visibility on secondary depletion
- **Decision Rights**: `Decision Rights: Scheme rollout calendar · MOQ exceptions · Target quotas`

#### Card 2.2: Kavita Rao — Head, Supply Chain
- **Role Tag**: `[SUPPLY CHAIN LEAD]`
- **Domain**: `CDC Bhiwandi & Regional CFA Depots · SteerCo Member`
- **Theme**: Emerald (Stroke: `#059669`, Background: `#ecfdf5`, Tag: `#d1fae5`)
- **Key Responsibilities & Operational Mandate**:
  - Operates CDC Bhiwandi warehouse and oversees 6 regional CFAs
  - Enforces 60% Remaining Shelf Life (RSL) rule on outward dispatches
  - Oversees plant QA batch releases, stock transfer orders & buffers
  - Manages CFA service contracts, transit logistics & cold chain SLAs
- **Decision Rights**: `Decision Rights: CFA replenishment limits · IDT approvals · Service SLAs`

#### Card 2.3: Neha Bansal — Controller
- **Role Tag**: `[CONTROLLER & CN]`
- **Domain**: `Commercial Finance · Claims Accounting & Statutory IRP`
- **Theme**: Indigo (Stroke: `#4f46e5`, Background: `#eef2ff`, Tag: `#e0e7ff`)
- **Key Responsibilities & Operational Mandate**:
  - Owner: Credit Note (CN) issuance, claims audit & reconciliation
  - Enforces CO-POL-014 §5.7 returns policy & reports CNs to IRP portal
  - Validates scheme accruals & FOC spend against primary billing data
  - Friction: stockists withholding invoice payments over delayed CNs
- **Decision Rights**: `Decision Rights: Credit note clearance · Ledger postings · IRP reporting`

---

### Row 3: Demand Planning, Depot Ops & Ground Field Signals

#### Card 3.1: Vaishali Kapoor — Lead, Demand Planning
- **Role Tag**: `[DEMAND PLANNER]`
- **Domain**: `Forecast Models · Allocation Quotas & Buffer STOs`
- **Theme**: Rose (Stroke: `#e11d48`, Background: `#fff1f2`, Tag: `#ffe4e6`)
- **Key Responsibilities & Operational Mandate**:
  - Owns national baseline statistical forecast model; MAPE sits at ~14%
  - Sets monthly CFA stock allocation shares and depot stock levels
  - Manages buffer top-up STOs (e.g. Amox-Clav & Azithro for stockouts)
  - Friction: delayed sales overlay submissions force static FY25 split
- **Decision Rights**: `Decision Rights: Monthly CFA allocation quotas · Buffer STO top-ups`

#### Card 3.2: Subhajit Banerjee — Regional Dist. Manager
- **Role Tag**: `[DEPOT OPS EAST]`
- **Domain**: `Distribution Operations East · CFA Operational Audits`
- **Theme**: Teal (Stroke: `#0d9488`, Background: `#f0fdfa`, Tag: `#ccfbf1`)
- **Key Responsibilities & Operational Mandate**:
  - Supervises CF-E01 (Hooghly CFA, Kolkata) and regional carriers
  - Ground reality: godown at 95% capacity; WMS bin bug traps old lots
  - Aisle 14 old Cardio & Pain lots unmoved since Feb/Mar near expiry
  - Coordinates State Pollution Control Board (SPCB) destruction audits
- **Decision Rights**: `Decision Rights: CFA operational audits · Physical write-off counts · SLAs`

#### Card 3.3: Field Ground Signals — Voice Intelligence
- **Role Tag**: `[FIELD AUDIT]`
- **Domain**: `Empirical Ground Truth from Stockists & CFA Godowns`
- **Theme**: Slate (Stroke: `#475569`, Background: `#f8fafc`, Tag: `#e2e8f0`)
- **Key Responsibilities & Operational Mandate**:
  - Ludhiana (Ganesh Pharma): 150 Monte-LC dumped; zero Amox-Clav
  - Deccan CFA: push billing drove ₹8L scheme order; party holding stock
  - Hooghly Godown: pickers only take front racks; old stock rotting
  - Vijayawada (Matrix Medicos): ₹68k CN pending; withholding payments
- **Decision Rights**: `Empirical Ground Truth: Misaligned incentives · Systemic channel stuffing`
