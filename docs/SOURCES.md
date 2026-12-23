# 📚 Official Data Sources, Methodology & Attribution

Every figure, chart point, table cell, and textual conclusion produced by **Spanish IT Market (`sim`)** traces back to an unaltered official public statistical snapshot stored in `.input/<source>/` and indexed by `.input/manifest.json` (source ID, dataset/table code, taxonomy scope, official portal URL, UTC retrieval timestamp, and SHA-256 digest).

---

## 1. Statistical Taxonomy Separation (Core Invariant)

`sim` strictly separates two commonly conflated labour-market definitions:

| Taxonomy Tag | Classification | Meaning |
| :--- | :--- | :--- |
| **`ict_specialists_isco`** | ISCO-08 (Eurostat) / CNO-11 (Spain) | Individuals working in **IT occupations across all industries** (e.g., software engineers in banks, retail, healthcare, public sector, and tech firms). |
| **`it_sector_nace_j62`** | NACE Rev.2 / CNAE-09 Section J & divisions `62–63` | Total employment or unemployment inside **Information & Communication / IT enterprises** (including non-IT staff such as sales, HR, and finance in tech companies). |

These series are never merged or summed in `.curated/`, CLI tables, or HTML charts.

---

## 2. Official Source Catalog

### 2.1 INE — Instituto Nacional de Estadística (Spain)

| Field | Value |
| :--- | :--- |
| **Dataset / Table ID** | `65123` (primary 5-year CNAE-2009 EPA table); companion CNAE-2025 table `79281` (from 2026Q1) |
| **Taxonomy Scope** | `it_sector_nace_j62` |
| **Cadence** | Quarterly (`T1`–`T4` / `FK_Periodo` `19`–`22`) |
| **Default API Endpoint** | `https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65123` |
| **Official Portal URL** | `https://www.ine.es/jaxiT3/Tabla.htm?t=65123` |
| **Optional MCP Adapter** | Compatible with [`es-ine/mcp`](https://github.com/es-ine/mcp) — Operation `EPA` (`293`, *Encuesta de Población Activa*), tool `ine_select_multiple_table_data` (`det=2`, `tip="AM"`). |
| **Filters Applied** | National total (`Ambos sexos`), Section J (*Información y comunicaciones*), CNAE-2025 IT aggregate (*Telecomunicaciones, programación informática, consultoría, infraestructura informática y otros servicios de información*), and Division `62` (*Programación, consultoría y otras actividades relacionadas con la informática*), excluding manufacturing and radio/TV broadcasting. |

**Statistical Caveats:**
- **CNAE-2009 vs. CNAE-2025:** INE transitions tables across CNAE-2009 and CNAE-2025 encodings; `sim` detects both naming styles without altering raw payloads.
- **Provisional & Secret Cells:** Observations flagged as provisional (`FK_TipoDato` `2`/`3` or provisional notes) are marked `provisional` and excluded from full-year YoY `%` deltas. Cells marked `Secreto: true` are preserved as `null`/`—` (never interpolated).

---

### 2.2 SEPE — Servicio Público de Empleo Estatal (Datos del Paro)

| Field | Value |
| :--- | :--- |
| **Datasets** | Registered unemployment (`paro_registrado`) & registered contracts (`contratos_registrados`) |
| **Official Open Data Portal** | `https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html` |
| **Automatic Catalog Discovery** | `https://datos.gob.es/apidata/catalog/dataset/publisher/EA0041513` (discovers monthly `Demandantes_empleo_por_AE_YYYYMM_csv.csv` and `Contratos_registrados_por_AE_YYYYMM_csv.csv`) |
| **National Catalogue** | `https://datos.gob.es/` |
| **Direct Resource Prefix** | `https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos` |
| **Cadence** | Monthly (`YYYY-MM`) |
| **Supported Formats** | CSV (`utf-8-sig`, `utf-8`, `latin-1`, `cp1252`; `;` / `,` / `\t`) and `.xlsx` |

**Taxonomy Filters (Strictly Separated):**
- **`ict_specialists_isco` (CNO-11 occupations):** prefixes `271`, `272`, `381`, `382`.
- **`it_sector_nace_j62` (CNAE-09 activities):** divisions `62`, `63`.

**Statistical Caveats:**
- **Registered vs. Survey Unemployment:** SEPE counts people officially registered at public employment offices (*paro registrado*), which differs methodologically from ILO/EPA survey unemployment published by INE and Eurostat.
- **Incomplete Years:** Any calendar year with fewer than 12 observed months is tagged `incomplete` and excluded from complete-year annual totals.

---

### 2.3 Eurostat — European Commission Statistical Office

| Dataset Code | Title | Taxonomy Scope | Units | Filters | Official Portal | API Endpoint |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `isoc_sks_itspt` | Employed ICT specialists | `ict_specialists_isco` | `THS`, `PC_EMP` | Annual, ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt` |
| `lfsa_egan2` | Employment by NACE Rev.2 activity | `it_sector_nace_j62` | `THS_PER` | Annual, `nace_r2=J`, `sex=T`, `age=Y15-64`, ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/lfsa_egan2/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan2` |

**European Benchmark Set:**
- **Focus country:** Spain (`ES`)
- **Aggregate benchmark:** EU-27 (`EU27_2020`) — excluded from country rankings.
- **Curated peer countries:** `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`.
- **Full ranking set (27 member states):** `AT`, `BE`, `BG`, `CY`, `CZ`, `DE`, `DK`, `EE`, `EL` *(Greece)*, `ES`, `FI`, `FR`, `HR`, `HU`, `IE`, `IT`, `LT`, `LU`, `LV`, `MT`, `NL`, `PL`, `PT`, `RO`, `SE`, `SI`, `SK`.

**Statistical Caveats:**
- Eurostat JSON-stat `status` flag `"p"` is preserved as `provisional` (rendered with hollow SVG markers in HTML and `*` in CLI, excluded from full-year YoY `%` deltas and CAGR).
- Missing country/year observations remain `null` (never imputed).

---

## 3. Verifying Provenance & Checksums Locally

1. Run `sim doctor` to verify every snapshot registered in `.input/manifest.json` exists, parses cleanly, and matches its SHA-256 digest.
2. Manually confirm any file checksum:
   ```bash
   shasum -a 256 .input/eurostat/eurostat_isoc_sks_itspt.json
   ```
3. Compare the output against the corresponding `"sha256"` entry in `.input/manifest.json` and the Provenance & Verification Appendix at the bottom of `.output/sim_it_market_report.html`.
