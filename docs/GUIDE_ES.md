# 📘 Guía de Usuario — Mercado TI Español (`sim`)

Guía práctica y en lenguaje claro para instalar **Mercado TI Español (`sim`)**, descargar capturas estadísticas oficiales, verificar sus sumas de comprobación SHA-256 e interpretar con rigor los indicadores laborales TI de España frente a Europa.

> **Versión en inglés:** [docs/GUIDE_EN.md](GUIDE_EN.md) · **Catálogo de fuentes:** [docs/SOURCES.md](SOURCES.md)

---

## 1. Resumen y Principios de Veracidad

`sim` analiza los **últimos 5 años de evolución del mercado laboral TI en España frente a Europa** empleando únicamente datos públicos oficiales e inalterados de:

- **INE** (*Instituto Nacional de Estadística*) — Encuesta de Población Activa (EPA) trimestral, tabla `65134` (ocupaciones TIC CNO-11 `27` y `38` en cualquier sector).
- **SEPE** (*Servicio Público de Empleo Estatal*) — Libros estadísticos `.xls` de 5 años (paro registrado Hoja `1.3` y contratos acumulados Hoja `2.3A`, CNO-11 `27` y `38` en cualquier sector).
- **Eurostat** — Especialistas TIC anuales en la UE (`isoc_sks_itspt`), por sexo (`isoc_sks_itsps`), empleo en la Sección J de NACE Rev.2 (`lfsa_egan2`) y coste laboral nominal por hora (`lc_lci_lev`, junto a INE ETCL `6036` bajo `it_sector_nace_j62`).

Cada cifra, punto de gráfico, celda de tabla y conclusión en consola o HTML cumple tres reglas estrictas:
1. **Cero fabricación o imputación:** Los datos ausentes o secretos permanecen como `null` / `—`.
2. **Capturas originales inmutables:** Las descargas intactas se guardan en `.input/<fuente>/` y se indexan en `.input/manifest.json` (SHA-256, marca temporal UTC y URL oficial).
3. **Separación taxonómica estricta:** Los datos por ocupación (`ict_specialists_isco`) nunca se mezclan con los datos por sector económico (`it_sector_nace_j62`).

---

## 2. Instalación y Estructura del Espacio de Trabajo

### Requisitos
- **Python 3.14+** (se recomienda entorno virtual).
- Solo se requiere conexión a internet al ejecutar `sim fetch`; `sim doctor`, `sim report` y `pytest` funcionan al 100 % sin conexión.

### Configuración inicial
```bash
git clone https://github.com/marcosDLCS/spanish-it-market.git
cd spanish-it-market
python3.14 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Directorios de Ejecución (Excluidos de Git)
| Carpeta / Archivo | Propósito | ¿Versionado en Git? |
| :--- | :--- | :--- |
| `.sim_config.json` | Configuración local persistente (idioma, ventana temporal, ajuste INE MCP opcional) | No |
| `.input/` | Capturas oficiales sin modificar (`ine/`, `sepe/`, `eurostat/`) y `manifest.json` | No |
| `.curated/` | Métricas JSON y CSVs separados (`ict_specialists_isco.csv`, `it_sector_nace_j62.csv`) | No |
| `.output/` | Informe HTML bilingüe autónomo (`sim_it_market_report.html`) | No |

---

## 3. Referencia de Comandos CLI

Ejecute `sim` sin argumentos para ver el panel resumen de 80 columnas y la tabla de comandos.

| Comando | Opciones principales | Qué hace |
| :--- | :--- | :--- |
| `sim fetch` | `-s/--source`, `--ine-table`, `--fresh`, `--ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd`, `--sepe-url`, `-y/--years`, `-l/--lang` | Actualiza la(s) fuente(s) elegida(s) (conservando el resto de `.input/` salvo con `--fresh`) y actualiza `.input/manifest.json`. |
| `sim doctor` | `--stale-days`, `-l/--lang` | Audita sumas SHA-256, esquemas, antigüedad y periodos provisionales/incompletos sin alterar `.input/`. |
| `sim report` | `-l/--lang`, `-o/--output-dir`, `--no-html`, `-y/--years` | Verifica `.input/`, genera `.curated/`, elimina informes previos en `.output/`, muestra el resumen en consola (80 col.) y exporta `.output/sim_it_market_report.html`. |
| `sim config` | `-l/--lang`, `-y/--years`, `--ine-mcp/--no-ine-mcp`, `--ine-mcp-url`, `--ine-mcp-cmd` | Consulta o guarda preferencias en `.sim_config.json`. |
| `sim clean` | `--all`, `-y/--yes` | Elimina archivos generados en `.output/` y `.curated/` (y `.input/` si se añade `--all`). |

Opciones globales: `-V`/`--version`, `-h`/`--help`, `--plain` (ASCII puro sin colores ANSI) y `--no-color` (también respeta `NO_COLOR`).

### Flujo habitual completo
```bash
sim config --lang es --years 5
sim fetch
sim doctor
sim report
```

---

## 4. API Directa INE Tempus3 vs. Adaptador Opcional `--ine-mcp`

Por defecto, `sim fetch` consulta directamente la **API JSON Tempus3 del INE** mediante HTTPS (`https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134` — serie EPA trimestral de 5 años para ocupaciones TIC CNO-11 `27` y `38` en todos los sectores; cambie de tabla explícitamente con `--ine-table 65123` para CNAE-2009 o `--ine-table 79281` para CNAE-2025), sin necesitar servidores adicionales ni claves.

Si prefiere consultar al INE mediante el servidor oficial [`es-ine/mcp`](https://github.com/es-ine/mcp), añada `--ine-mcp`:

- **Transporte local `stdio` (comando por defecto `uvx ine-mcp`):**
  ```bash
  sim fetch --source ine --ine-mcp --ine-mcp-cmd "uvx ine-mcp"
  ```
- **Transporte Streamable HTTP (HTTPS o bucle local `127.0.0.1` / `localhost`):**
  ```bash
  sim fetch --source ine --ine-mcp --ine-mcp-url "http://127.0.0.1:8000/mcp"
  ```

También puede dejarlo configurado con `sim config --ine-mcp`. En ambos casos, `sim` valida las URLs oficiales y registra `"transport": "ine-mcp"` en `.input/manifest.json`.

---

## 5. Ingesta de Datos del Paro (SEPE)

El SEPE publica libros estadísticos mensuales (`.xls` BIFF8) en `www.sepe.es` y ficheros CSV/XLSX en su Sede Electrónica. Cuando no se indican URLs ni archivos locales, `sim fetch` descubre automáticamente los últimos 5 cierres completos de diciembre más el último mes acumulado publicado para:

- **Paro registrado** (`ESTADISTICA-DE-EMPLEO.xls` / `ESTAD-STICA_DE_EMPLEO.xls`, Hoja `1.3`, columna `PARADOS`, CNO-11 `27` y `38`).
- **Contratos registrados acumulados** (`ESTADISTICA_DE_CONTRATOS_ACUM.xls`, Hoja `2.3A`, columna `TOTAL`, CNO-11 `27` y `38`).

También puede aportarlos manualmente:

1. **Descarga directa HTTPS desde dominio oficial permitido:**
   ```bash
   sim fetch --source sepe --sepe-url "https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos/<ARCHIVO>.csv"
   ```
   Solo se permiten URLs HTTPS en dominios oficiales (`sede.sepe.gob.es`, `www.sepe.es`, `datos.gob.es`).
2. **Archivo oficial local:** Copie los archivos `.xls`/`.xlsx`/`.csv` oficiales en `.input/sepe/` y ejecute `sim fetch --source sepe`. Las descargas selectivas conservan los archivos locales de SEPE y el resto de `.input/<fuente>/`, fusionando `.input/manifest.json` (añada `--fresh` para limpiar todo `.input/` antes). `sim` lee BIFF8 `.xls` de forma nativa (solo stdlib) y detecta automáticamente codificación y delimitador en CSV, registrando el SHA-256 en `.input/manifest.json`.

Si no hay URL ni archivo local, `sim fetch` marca SEPE como `SKIP` (`OMIT`) sin inventar valores.

---

## 6. Interpretación Rigurosa de los Indicadores

### Especialistas TIC vs. Sector TI
- **`ict_specialists_isco` (ISCO-08 / CNO-11):** Cuenta personas que trabajan en *ocupaciones TIC en cualquier sector* (por ejemplo, una ingeniera de software en un banco, comercio u hospital).
  - **CNO-11 `27` (Profesionales de las tecnologías de la información, ISCO-08 `25`):** Perfiles TI de nivel superior — analistas y diseñadores de software y multimedia (`271`) y especialistas en bases de datos, sistemas y redes informáticas (`272`).
  - **CNO-11 `38` (Técnicos de las tecnologías de la información y las comunicaciones (TIC), ISCO-08 `35`):** Perfiles técnicos y de soporte — técnicos en operaciones TI y asistencia al usuario (`381`), técnicos en programación informática (`382`) y técnicos audiovisuales, de radiodifusión y telecomunicaciones (`383`).
  - Los CSV heredados permiten filtrar los prefijos `271`, `272`, `381` y `382`; la tabla oficial INE EPA `65134` y las hojas ocupacionales `.xls` del SEPE (`1.3` y `2.3A`) publican los subgrupos completos de 2 dígitos `27` y `38`.
- **`it_sector_nace_j62` (NACE Rev.2 / CNAE-09 Sección J y `62–63`):** Cuenta *todo el empleo dentro de empresas de Información y Comunicaciones* (incluyendo RR. HH., finanzas o ventas de esas empresas). En SEPE se filtran las divisiones CNAE-09 `62` y `63`.

### Periodos Provisionales, Incompletos y Ausentes
- **Provisionales (`p` / `FK_TipoDato`):** Se marcan con `*` en consola y **marcadores huecos** en los gráficos SVG del informe HTML. Quedan excluidos de las variaciones interanuales completas (YoY `%`) y de la CAGR.
- **Años incompletos (`< 12` meses en SEPE):** Se etiquetan como `incomplete` y no entran en totales anuales completos.
- **Celdas ausentes o secretas (`Secreto: true`):** Se muestran como `—` y dejan un hueco real en las líneas SVG (nunca se interpolan).

### Comparativa Europea y Ranking UE-27
- **`ES` vs. `EU27_2020`:** Muestra la brecha de España en puntos porcentuales (`pp`) frente a la media UE-27.
- **Países pares:** `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`.
- **Ranking exacto UE-27 (`#1`–`#27`):** Calculado únicamente entre los 27 Estados miembros (incluyendo `EL` para Grecia y **excluyendo** el agregado `EU27_2020`).

---

## 7. Verificación y Auditoría Paso a Paso

Siga estos cuatro pasos para auditar cualquier dato mostrado en la consola o en el informe HTML:

1. **Ejecute el auditor de integridad:**
   ```bash
   sim doctor
   ```
   Compruebe que cada fila muestre `SHA: OK`, `Esquema: OK` y revise posibles avisos de antigüedad o `Prov/Inc`.
2. **Consulte `.input/manifest.json`:**
   Localice la entrada deseada (por ejemplo `eurostat` / `isoc_sks_itspt`) y anote `sha256`, `retrieved_at`, `local_path` y `official_url`.
3. **Recalcule localmente la suma SHA-256 del archivo:**
   ```bash
   shasum -a 256 .input/eurostat/eurostat_isoc_sks_itspt.json
   ```
   El hash debe coincidir tanto con `.input/manifest.json` como con el **Apéndice de procedencia y verificación SHA-256** de `.output/sim_it_market_report.html`.
4. **Contraste directamente en el portal oficial:**
   Abra el enlace `official_url` situado bajo cada gráfico, tabla o fila del apéndice para comprobar los datos en INE, SEPE o Eurostat.

---

## 8. Solución de problemas

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| **Error de certificado TLS / SSL** | Almacén CA desactualizado o proxy corporativo | Asegúrese de tener `certifi` actualizado en `.venv` (`pip install -U certifi`) y reintente `sim fetch`. |
| **Aviso de captura antigua en `sim doctor`** | Captura más antigua que `--stale-days` (por defecto `35`) | Ejecute `sim fetch` (o `--source <nombre>` para un proveedor) o ajuste `--stale-days` si audita un archivo histórico. |
| **Asterisco `*` / barra rayada en el último periodo** | Dato oficial provisional (`p`) o acumulado incompleto (`month < 12`) | Marcador de veracidad esperado: se muestra por transparencia y se excluye de las tasas interanuales completas y CAGR. |
| **SEPE muestra `SKIP` (`OMIT`)** | Sin URL descubierta, ejecución sin red o `.input/sepe/` vacío | Pase `--sepe-url <HTTPS_URL>` de un dominio permitido o copie los `.xls`/`.xlsx`/`.csv` oficiales en `.input/sepe/` y ejecute `sim fetch --source sepe`. |
| **Error de conexión o comando en `--ine-mcp`** | Ejecutable ausente, metacaracteres de shell, credenciales en URL o HTTP no local | Compruebe `uvx ine-mcp`, evite operadores de shell (`;`, `|`, `&`, `$(...)`) y use HTTPS o bucle local (`127.0.0.1` / `localhost`) para `--ine-mcp-url`. |
| **Las preferencias del informe HTML no persisten** | El navegador bloquea `localStorage` en orígenes `file://` | Respaldo seguro integrado: los botones siguen funcionando durante la sesión sin errores y el tema inicial respeta `prefers-color-scheme: dark`. |
