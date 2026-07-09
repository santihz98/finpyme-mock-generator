# finpyme-mock-generator

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 🇨🇴 Español

### Descripción

Generador de datos financieros simulados para PyMEs colombianas. Produce 12 meses de
registros mensuales realistas —con estacionalidad, tendencias, anomalías y alertas
detectables por IA— listos para análisis, demos y entrenamiento de modelos.

### Stack técnico

| Componente | Versión |
|---|---|
| Python | 3.11 + |
| pandas | ≥ 2.1 |
| numpy | ≥ 1.26 |
| faker | ≥ 24.0 |

### Instalación

```bash
git clone <repo-url>
cd finpyme-mock-generator
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Uso

```bash
# Genera las tres empresas (JSON + CSV + archivo combinado)
python main.py

# Solo una empresa
python main.py --empresa restaurante
python main.py --empresa distribuidora
python main.py --empresa clinica

# Año y semilla personalizados
python main.py --año 2026 --seed 7

# Directorio de salida propio
python main.py --output mis_datos/
```

Los archivos se guardan en `output/` (excluido del repo).
Ver `data/` para muestras de datos incluidas en el repositorio.

---

## 🇺🇸 English

### Description

Mock financial data generator for Colombian SMEs. Produces 12 months of realistic
monthly records —with seasonality, growth trends, anomalies, and AI-detectable
alerts— ready for analysis, demos, and model training.

### Tech Stack

| Component | Version |
|---|---|
| Python | 3.11 + |
| pandas | ≥ 2.1 |
| numpy | ≥ 1.26 |
| faker | ≥ 24.0 |

### Installation

```bash
git clone <repo-url>
cd finpyme-mock-generator
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Usage

```bash
# Generate all three companies (JSON + CSV + combined file)
python main.py

# Single company
python main.py --empresa restaurante
python main.py --empresa distribuidora
python main.py --empresa clinica

# Custom year and seed
python main.py --año 2026 --seed 7

# Custom output directory
python main.py --output my_data/
```

Files are saved to `output/` (gitignored).
See `data/` for repo-included samples.

---

## Estructura de Carpetas / Folder Structure

```
finpyme-mock-generator/
├── generators/
│   ├── __init__.py            # Registry + public exports
│   ├── base.py                # MockFinancialGenerator — clase base + validación de calidad
│   ├── restaurante.py         # Sabores de la Abuela S.A.S. — Bogotá
│   ├── distribuidora.py       # Distribuidora El Progreso S.A.S. — Medellín
│   └── clinica.py             # Clínica Estética Vitalia S.A.S. — Cali
├── data/
│   └── sample_restaurante.json   # Muestra de 3 meses (incluida en el repo)
├── output/                    # Archivos generados — excluidos del repo (.gitignore)
│   ├── restaurante_2025.json
│   ├── restaurante_resumen.csv
│   ├── distribuidora_2025.json
│   ├── distribuidora_resumen.csv
│   ├── clinica_2025.json
│   ├── clinica_resumen.csv
│   └── todas_las_empresas.json
├── main.py                    # Orquestador CLI + generador de prompts IA
├── requirements.txt
└── README.md
```

### Empresas simuladas / Simulated Companies

| Tipo | Empresa | Ciudad | Ingresos base/mes |
|---|---|---|---|
| `restaurante` | Sabores de la Abuela S.A.S. | Bogotá | $45 000 000 COP |
| `distribuidora` | Distribuidora El Progreso S.A.S. | Medellín | $82 000 000 COP |
| `clinica` | Clínica Estética Vitalia S.A.S. | Cali | $28 000 000 COP |

---

## Output de ejemplo / Sample Output

Un registro mensual típico — A typical monthly record:

```json
{
  "periodo": "2025-01",
  "ingresos": {
    "categorias": [
      { "nombre": "Ventas en restaurante", "valor": 21852331.72 },
      { "nombre": "Domicilios",            "valor": 10257519.14 },
      { "nombre": "Eventos y reservas",    "valor":  1121467.50 }
    ],
    "total": 33231318.35
  },
  "gastos": {
    "nomina":      7772689.16,
    "proveedores": 7219991.11,
    "arriendo":    3600000.00,
    "servicios":   1486332.75,
    "otros":       1406280.05,
    "total":      21485293.07
  },
  "utilidad_neta": 11746025.28,
  "margen_pct":    35.35
}
```

Cuando hay una anomalía simulada, el mes incluye el campo `_anomalia`:

```json
{
  "periodo": "2025-02",
  "ingresos": { "total": 23241075.56, "categorias": ["..."] },
  "gastos":   { "total": 16634952.96 },
  "utilidad_neta": 6606122.60,
  "margen_pct":    28.42,
  "_anomalia": {
    "tipo":         "ingreso_bajo",
    "magnitud_pct": 39.0,
    "descripcion":  "Baja demanda prolongada: competencia nueva en el mismo bloque"
  }
}
```

Ver [`data/sample_restaurante.json`](data/sample_restaurante.json) para 3 meses completos
incluyendo la anomalía de febrero y la recuperación de marzo.

---

## Part of FinPyme — AI Financial Dashboard for Latin American SMEs

**FinPyme** es un dashboard financiero con IA diseñado para pequeñas y medianas empresas
latinoamericanas. Este generador es la capa de datos sintéticos que alimenta demos,
pruebas y el motor de análisis basado en Claude.

**FinPyme** is an AI-powered financial dashboard built for Latin American SMEs.
This generator is the synthetic data layer that powers demos, testing, and the
Claude-based advisory engine.

The generator is specifically designed so the output is **AI-detectable**: each company
embeds sector-specific anomaly patterns, seasonal curves, and benchmark deviations that
Claude can identify and explain to business owners in plain language via the
`generar_analisis_ia()` function in `main.py`.

```
Restaurante   → guaranteed negative anomaly (closure / low-demand quarter)
Distribuidora → AI-flagged payroll spike (contratacion_temporal > sector benchmark)
Clínica       → anti-cyclical marketing spend + bimodal season (Jun & Nov–Dec)
```
