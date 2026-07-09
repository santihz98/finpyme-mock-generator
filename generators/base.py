"""Base generators with shared financial logic and output utilities."""

from abc import ABC, abstractmethod
import copy
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from faker import Faker


class BaseGenerator(ABC):
    MONTH_NAMES = [
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
    ]

    def __init__(self, seed: int = 42, year: int = 2024) -> None:
        self.seed = seed
        self.year = year
        self.rng = np.random.default_rng(seed)
        self.fake = Faker("es_MX")
        Faker.seed(seed)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def noise(self, value: float, cv: float = 0.05) -> float:
        """Return value perturbed by Gaussian noise with coefficient of variation `cv`."""
        return float(max(0.0, value + self.rng.normal(0, abs(value) * cv)))

    def seasonal(self, month: int, factors: dict[int, float]) -> float:
        """Return the seasonal multiplier for `month` from a 1-12 keyed dict."""
        return factors[month]

    @staticmethod
    def pct(part: float, total: float) -> float:
        return round(part / total * 100, 2) if total else 0.0

    # ------------------------------------------------------------------
    # Abstract interface
    # ------------------------------------------------------------------

    @abstractmethod
    def generate(self) -> pd.DataFrame:
        """Return a DataFrame with 12 rows, one per month."""

    @property
    @abstractmethod
    def tipo(self) -> str:
        """Short identifier used in filenames (e.g. 'restaurante')."""

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def save(self, df: pd.DataFrame, output_dir: Path) -> dict[str, Path]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        stem = f"{self.tipo}_{self.year}"
        csv_path = output_dir / f"{stem}.csv"
        json_path = output_dir / f"{stem}.json"

        df.to_csv(csv_path, index=False, encoding="utf-8-sig")

        payload = {
            "tipo_empresa": self.tipo,
            "año": self.year,
            "generado_en": datetime.now().isoformat(timespec="seconds"),
            "resumen": self._summary(df),
            "datos_mensuales": df.to_dict(orient="records"),
        }
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

        return {"csv": csv_path, "json": json_path}

    def _summary(self, df: pd.DataFrame) -> dict:
        numeric = df.select_dtypes(include="number")
        return {
            col: {
                "total": round(float(numeric[col].sum()), 2),
                "promedio_mensual": round(float(numeric[col].mean()), 2),
                "min": round(float(numeric[col].min()), 2),
                "max": round(float(numeric[col].max()), 2),
            }
            for col in numeric.columns
            if col not in ("mes", "año")
        }

    # ------------------------------------------------------------------
    # Convenience: generate + save in one call
    # ------------------------------------------------------------------

    def run(self, output_dir: Path) -> pd.DataFrame:
        df = self.generate()
        paths = self.save(df, output_dir)
        print(f"[{self.tipo}] CSV  → {paths['csv']}")
        print(f"[{self.tipo}] JSON → {paths['json']}")
        return df


# ======================================================================
# MockFinancialGenerator
# ======================================================================

@dataclass
class _Anomalia:
    """A one-off event (spike, dip, extra cost) that hits a specific month."""
    mes: int
    tipo: str          # "ingreso_alto" | "ingreso_bajo" | "gasto_extra"
    magnitud: float    # additional fraction, e.g. 0.25 → ±25 %
    descripcion: str


class MockFinancialGenerator:
    """
    Standalone base class that generates 12 months of realistic financial
    data for a single company.

    Subclass it to specialise revenue categories and expense ratios for a
    specific business type (restaurante, distribuidora, clínica, etc.).
    Override:
        _CATEGORIAS_INGRESOS  — list of (nombre, proporcion) summing to 1.0
        _GASTOS_PROPORCIONES  — dict with keys nomina/proveedores/arriendo/
                                servicios/otros; values are fractions of
                                total revenue (can exceed 1.0 for loss-making
                                periods)
        _ESTACIONALIDAD       — dict mapping month 1-12 → multiplier
        _CRECIMIENTO_ANUAL    — float, default annual growth rate

    The four core transformation helpers can also be overridden.
    """

    # ------------------------------------------------------------------
    # Class-level defaults — safe to override in subclasses
    # ------------------------------------------------------------------

    # Revenue season profile (generic SME, biased toward Dec/Nov peak)
    _ESTACIONALIDAD: dict[int, float] = {
        1: 0.80,   # post-holiday hangover
        2: 0.85,
        3: 0.95,
        4: 1.00,
        5: 1.06,   # Mother's Day / spring pickup
        6: 1.02,
        7: 0.92,   # mid-year lull
        8: 0.90,
        9: 1.00,   # reactivation
        10: 1.07,
        11: 1.14,  # pre-holiday ramp
        12: 1.30,  # holiday peak
    }

    # Revenue categories as (label, share_of_total). Must sum to 1.0.
    _CATEGORIAS_INGRESOS: list[tuple[str, float]] = [
        ("Ventas productos", 0.70),
        ("Ventas servicios", 0.20),
        ("Otros ingresos",   0.10),
    ]

    # Expense ratios relative to total monthly revenue (fractions, not %)
    _GASTOS_PROPORCIONES: dict[str, float] = {
        "nomina":      0.32,
        "proveedores": 0.22,
        "arriendo":    0.06,   # treated as fixed — see _gastos_mes
        "servicios":   0.04,
        "otros":       0.05,
    }

    # Default annual growth applied by aplicar_tendencia
    _CRECIMIENTO_ANUAL: float = 0.08

    # Probability that a given year contains an anomaly month
    _PROB_ANOMALIA: float = 0.85

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    def __init__(
        self,
        nombre_empresa: str,
        nit: str,
        ciudad: str,
        sector: str,
        año_base: int = 2025,
        ingreso_base_mensual: float = 10_000_000.0,
        seed: int = 42,
    ) -> None:
        self.nombre_empresa = nombre_empresa
        self.nit = nit
        self.ciudad = ciudad
        self.sector = sector
        self.año_base = año_base
        self.ingreso_base_mensual = ingreso_base_mensual
        self._seed = seed
        self.rng = np.random.default_rng(seed)

        # Arriendo is fixed (computed once from base revenue)
        self._arriendo_fijo = round(
            ingreso_base_mensual * self._GASTOS_PROPORCIONES["arriendo"], -3
        )
        self._anomalias: list[_Anomalia] = self._sortear_anomalias()

    # ------------------------------------------------------------------
    # Core transformation helpers
    # ------------------------------------------------------------------

    def aplicar_estacionalidad(self, mes: int, valor_base: float) -> float:
        """Multiply `valor_base` by the seasonal index of `mes` (1–12)."""
        return valor_base * self._ESTACIONALIDAD[mes]

    def aplicar_tendencia(
        self,
        mes: int,
        valor_base: float,
        crecimiento_anual: float | None = None,
    ) -> float:
        """
        Apply intra-year growth so the business ramps from January to
        December, compounding monthly at crecimiento_anual / 12.
        Month 1 receives no uplift; month 12 receives the full annual rate.
        """
        tasa = crecimiento_anual if crecimiento_anual is not None else self._CRECIMIENTO_ANUAL
        # Compound factor: (1 + r)^((mes-1)/12) so Jan = 1.0, Dec ≈ 1+r
        factor = (1.0 + tasa) ** ((mes - 1) / 12.0)
        return valor_base * factor

    def agregar_ruido(self, valor: float, varianza_pct: float = 0.05) -> float:
        """
        Perturb `valor` with zero-mean Gaussian noise whose standard
        deviation is varianza_pct * |valor|.  Result is never negative.
        """
        sigma = abs(valor) * varianza_pct
        return float(max(0.0, valor + float(self.rng.normal(0.0, sigma))))

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sortear_anomalias(self) -> list[_Anomalia]:
        """
        Randomly assign 0-2 anomaly months for the year.
        Each anomaly is an event that breaks the normal trend:
          - ingreso_alto : unexpected revenue spike (big order, viral moment)
          - ingreso_bajo : revenue drop (crisis, key client lost, stock-out)
          - gasto_extra  : one-off cost (equipment failure, legal fee, penalty)
        """
        if float(self.rng.random()) > self._PROB_ANOMALIA:
            return []

        n = int(self.rng.integers(1, 3))
        meses = self.rng.choice(np.arange(1, 13), size=n, replace=False).tolist()

        tipos = ["ingreso_alto", "ingreso_bajo", "gasto_extra"]
        descripciones = {
            "ingreso_alto": ["Pedido corporativo puntual", "Campaña viral / evento especial",
                             "Contrato temporal nuevo cliente"],
            "ingreso_bajo": ["Cierre temporal por obras", "Pérdida de cliente clave",
                             "Problema de abastecimiento"],
            "gasto_extra": ["Reparación de equipos mayor", "Multa / honorarios legales",
                            "Reposición de inventario siniestrado"],
        }

        anomalias = []
        for mes in meses:
            tipo = str(self.rng.choice(tipos))
            desc = str(self.rng.choice(descripciones[tipo]))
            magnitud = float(self.rng.uniform(0.12, 0.30))
            anomalias.append(_Anomalia(mes=int(mes), tipo=tipo,
                                       magnitud=magnitud, descripcion=desc))
        return anomalias

    def _anomalia_del_mes(self, mes: int) -> _Anomalia | None:
        for a in self._anomalias:
            if a.mes == mes:
                return a
        return None

    def _ingresos_mes(self, mes: int) -> dict[str, Any]:
        """Build the ingresos block for a given month."""
        base = self.aplicar_tendencia(mes, self.ingreso_base_mensual)
        base = self.aplicar_estacionalidad(mes, base)
        base = self.agregar_ruido(base, varianza_pct=0.04)

        # Apply income anomaly if present
        anomalia = self._anomalia_del_mes(mes)
        if anomalia and anomalia.tipo == "ingreso_alto":
            base *= (1.0 + anomalia.magnitud)
        elif anomalia and anomalia.tipo == "ingreso_bajo":
            base *= (1.0 - anomalia.magnitud)

        categorias = []
        for nombre, proporcion in self._CATEGORIAS_INGRESOS:
            valor = self.agregar_ruido(base * proporcion, varianza_pct=0.03)
            categorias.append({"nombre": nombre, "valor": round(valor, 2)})

        # Normalise so categories sum exactly to total
        total_cats = sum(c["valor"] for c in categorias)
        total = round(base, 2)
        if total_cats > 0:
            factor_norm = total / total_cats
            for c in categorias:
                c["valor"] = round(c["valor"] * factor_norm, 2)

        return {"categorias": categorias, "total": total}

    def _gastos_mes(self, mes: int, total_ingresos: float) -> dict[str, Any]:
        """Build the gastos block for a given month."""
        p = self._GASTOS_PROPORCIONES

        # Nómina: mostly fixed, slight year-end bonus bump
        nomina_base = total_ingresos * p["nomina"]
        if mes == 12:
            nomina_base *= 1.18   # aguinaldo / prima navideña
        nomina = self.agregar_ruido(nomina_base, varianza_pct=0.02)

        # Proveedores: proportional to revenue with more noise
        proveedores = self.agregar_ruido(total_ingresos * p["proveedores"], varianza_pct=0.06)

        # Arriendo: truly fixed (same every month)
        arriendo = self._arriendo_fijo

        # Servicios: semi-fixed with light seasonal variation
        servicios_base = total_ingresos * p["servicios"]
        if mes in (1, 2, 7, 8):        # lower activity months → lower utilities
            servicios_base *= 0.88
        servicios = self.agregar_ruido(servicios_base, varianza_pct=0.05)

        # Otros: variable, higher in Q4
        otros_base = total_ingresos * p["otros"]
        if mes in (10, 11, 12):
            otros_base *= 1.12
        otros = self.agregar_ruido(otros_base, varianza_pct=0.10)

        # Cost anomaly bumps "otros"
        anomalia = self._anomalia_del_mes(mes)
        if anomalia and anomalia.tipo == "gasto_extra":
            otros += total_ingresos * anomalia.magnitud

        total = nomina + proveedores + arriendo + servicios + otros
        return {
            "nomina":      round(nomina, 2),
            "proveedores": round(proveedores, 2),
            "arriendo":    round(arriendo, 2),
            "servicios":   round(servicios, 2),
            "otros":       round(otros, 2),
            "total":       round(total, 2),
        }

    # ------------------------------------------------------------------
    # Validation and quality report
    # ------------------------------------------------------------------

    def validar_datos(
        self, meses: list[dict[str, Any]]
    ) -> tuple[list[dict[str, Any]], list[str]]:
        """
        Validate and auto-correct 12 months of generated data.

        Checks (in order):
          1. Category sums match declared totals (rounding correction).
          2. No month has a margin worse than -15 % (cap gastos proportionally).
          3. Month-over-month revenue variation <= 45 % unless the month
             has marked seasonality (_ESTACIONALIDAD factor > 1.25 or < 0.80)
             or an anomaly event.
          4. At least 2 months trigger the AI-alert threshold
             (gastos > 75 % of ingresos); force-adjusts 'otros' if fewer exist.

        Returns (corrected_meses, log_lines).
        """
        meses = copy.deepcopy(meses)
        log: list[str] = []

        MARGEN_MIN    = -15.0
        UMBRAL_MOM    = 0.45
        UMBRAL_ALERTA = 0.75
        MIN_ALERTAS   = 2

        def recalc(m: dict) -> None:
            ing = m["ingresos"]["total"]
            gas = m["gastos"]["total"]
            m["utilidad_neta"] = round(ing - gas, 2)
            m["margen_pct"]    = round((ing - gas) / ing * 100, 2) if ing else 0.0

        def escalar_ingresos(m: dict, factor: float) -> None:
            for c in m["ingresos"]["categorias"]:
                c["valor"] = round(c["valor"] * factor, 2)
            m["ingresos"]["total"] = round(
                sum(c["valor"] for c in m["ingresos"]["categorias"]), 2
            )
            recalc(m)

        def clave_variable(gastos: dict) -> str | None:
            for k in ("otros", "otros_gastos", "marketing_digital", "marketing"):
                if k in gastos:
                    return k
            return next(
                (k for k in gastos
                 if k not in ("total", "arriendo") and isinstance(gastos[k], (int, float))),
                None,
            )

        def ratio_gasto(m: dict) -> float:
            ing = m["ingresos"]["total"]
            return m["gastos"]["total"] / ing if ing > 0 else 0.0

        # ── V3: Category sums must equal declared totals ──────────────────
        for m in meses:
            per = m["periodo"]

            suma_cats = round(sum(c["valor"] for c in m["ingresos"]["categorias"]), 2)
            diff = abs(suma_cats - m["ingresos"]["total"])
            if diff > 0.10:
                log.append(
                    f"{per} — ingresos: suma categorías {suma_cats:,.0f} ≠ "
                    f"total {m['ingresos']['total']:,.0f} (Δ {diff:.2f}) → corregido"
                )
                m["ingresos"]["total"] = suma_cats
                recalc(m)

            suma_gas = round(
                sum(v for k, v in m["gastos"].items()
                    if k != "total" and isinstance(v, (int, float))),
                2,
            )
            diff_g = abs(suma_gas - m["gastos"]["total"])
            if diff_g > 0.10:
                log.append(
                    f"{per} — gastos: suma partidas {suma_gas:,.0f} ≠ "
                    f"total {m['gastos']['total']:,.0f} (Δ {diff_g:.2f}) → corregido"
                )
                m["gastos"]["total"] = suma_gas
                recalc(m)

        # ── V1: Margin never worse than -15 % ─────────────────────────────
        for m in meses:
            if m["margen_pct"] < MARGEN_MIN:
                per         = m["periodo"]
                margen_orig = m["margen_pct"]
                ing         = m["ingresos"]["total"]
                tope        = round(ing * (1 - MARGEN_MIN / 100), 2)   # = ing * 1.15
                arriendo    = m["gastos"].get("arriendo", 0)
                reducible   = m["gastos"]["total"] - arriendo
                nuevo_red   = tope - arriendo
                if reducible > 0:
                    f = nuevo_red / reducible
                    for k in m["gastos"]:
                        if k not in ("total", "arriendo") and isinstance(m["gastos"][k], (int, float)):
                            m["gastos"][k] = round(m["gastos"][k] * f, 2)
                m["gastos"]["total"] = tope
                recalc(m)
                log.append(
                    f"{per} — margen {margen_orig:.1f}% < −15% → "
                    f"gastos reducidos, margen ajustado a {m['margen_pct']:.1f}%"
                )

        # ── V2: MoM variation <= 45 % (except marked seasonality / anomaly) ─
        for i in range(1, 12):
            curr, prev = meses[i], meses[i - 1]
            mes_n  = int(curr["periodo"].split("-")[1])
            mes_p  = int(prev["periodo"].split("-")[1])
            p_ing  = prev["ingresos"]["total"]
            c_ing  = curr["ingresos"]["total"]
            if p_ing == 0:
                continue

            var = (c_ing - p_ing) / p_ing
            if abs(var) > UMBRAL_MOM:
                f_curr     = self._ESTACIONALIDAD.get(mes_n, 1.0)
                f_prev     = self._ESTACIONALIDAD.get(mes_p, 1.0)
                estacional = (f_curr > 1.25 or f_curr < 0.80 or
                              f_prev > 1.25 or f_prev < 0.80)
                con_anomalia = "_anomalia" in curr or "_anomalia" in prev

                if not estacional and not con_anomalia:
                    tope = round(
                        p_ing * (1 + UMBRAL_MOM if var > 0 else 1 - UMBRAL_MOM), 2
                    )
                    escalar_ingresos(curr, tope / c_ing)
                    log.append(
                        f"{curr['periodo']} — variación MoM {var*100:+.1f}% "
                        f"sin causa estacional → "
                        f"ingresos {c_ing:,.0f} → {tope:,.0f}"
                    )

        # ── V4: Minimum 2 months with AI-detectable alert ─────────────────
        alertas    = [m for m in meses if ratio_gasto(m) > UMBRAL_ALERTA]
        necesarios = MIN_ALERTAS - len(alertas)

        if necesarios > 0:
            candidatos = sorted(
                [m for m in meses if ratio_gasto(m) <= UMBRAL_ALERTA],
                key=lambda m: ("_anomalia" in m, -ratio_gasto(m)),
            )
            for m in candidatos[:necesarios]:
                ratio_antes = ratio_gasto(m)
                target      = round(m["ingresos"]["total"] * 0.76, 2)
                delta       = target - m["gastos"]["total"]
                clave       = clave_variable(m["gastos"])
                if clave:
                    m["gastos"][clave] = round(m["gastos"][clave] + delta, 2)
                m["gastos"]["total"] = target
                recalc(m)
                log.append(
                    f"{m['periodo']} — alerta IA activada: ratio "
                    f"{ratio_antes:.1%} → {ratio_gasto(m):.1%} "
                    f"(+{delta:,.0f} COP en '{clave}')"
                )

        return meses, log

    def _reporte_calidad(
        self, meses: list[dict[str, Any]], correcciones: list[str]
    ) -> None:
        """Print a quality summary box after data generation and validation."""
        margenes = [m["margen_pct"] for m in meses]
        n_alerta = sum(
            1 for m in meses
            if m["ingresos"]["total"] > 0
            and m["gastos"]["total"] / m["ingresos"]["total"] > 0.75
        )
        n_anom = sum(1 for m in meses if "_anomalia" in m)

        variaciones = [
            abs(meses[i]["ingresos"]["total"] - meses[i - 1]["ingresos"]["total"])
            / meses[i - 1]["ingresos"]["total"] * 100
            for i in range(1, 12)
            if meses[i - 1]["ingresos"]["total"] > 0
        ]
        var_max = max(variaciones) if variaciones else 0.0

        estado = (
            "✓ VÁLIDO"
            if not correcciones
            else f"⚠  {len(correcciones)} corrección(es) aplicada(s)"
        )

        W   = 64
        sep = "─" * W

        def ln(contenido: str = "") -> str:
            return f"  │{contenido:<{W}}│"

        def fila(etiqueta: str, valor: str) -> str:
            return ln(f"  {etiqueta:<22}{valor}")

        nombre_corto = self.nombre_empresa[: W - 14]
        print(f"\n  ┌{sep}┐")
        print(f"  │  Calidad — {nombre_corto:<{W - 12}}│")
        print(f"  ├{sep}┤")
        print(fila("Estado:", estado))
        print(fila("Margen (min/prom/máx):",
                   f"{min(margenes):.1f}% / {sum(margenes) / 12:.1f}% / {max(margenes):.1f}%"))
        print(fila("Alertas IA (>75%):", f"{n_alerta} de 12 meses"))
        print(fila("Variación MoM máx:", f"{var_max:.1f}%  (umbral 45%)"))
        print(fila("Anomalías:", f"{n_anom} evento(s) simulado(s)"))

        if correcciones:
            print(f"  ├{sep}┤")
            print(ln("  Correcciones automáticas:"))
            for c in correcciones:
                truncado = (c[: W - 7] + "…") if len(c) > W - 6 else c
                print(ln(f"    {truncado}"))

        print(f"  └{sep}┘")

    # ------------------------------------------------------------------
    # Main public method
    # ------------------------------------------------------------------

    def generar_meses(self) -> list[dict[str, Any]]:
        """
        Return a list of 12 monthly financial records for año_base.
        Each record follows the schema:
            {
                "periodo": "2025-01",
                "ingresos": {"categorias": [...], "total": float},
                "gastos":   {"nomina": float, "proveedores": float,
                             "arriendo": float, "servicios": float,
                             "otros": float, "total": float},
                "utilidad_neta": float,
                "margen_pct":    float,
                "_anomalia": {...} | null   ← present only when an event occurred
            }
        """
        meses = []
        for mes in range(1, 13):
            ingresos = self._ingresos_mes(mes)
            gastos = self._gastos_mes(mes, ingresos["total"])

            utilidad = round(ingresos["total"] - gastos["total"], 2)
            margen = round(utilidad / ingresos["total"] * 100, 2) if ingresos["total"] else 0.0

            registro: dict[str, Any] = {
                "periodo":       f"{self.año_base}-{mes:02d}",
                "ingresos":      ingresos,
                "gastos":        gastos,
                "utilidad_neta": utilidad,
                "margen_pct":    margen,
            }

            anomalia = self._anomalia_del_mes(mes)
            if anomalia:
                registro["_anomalia"] = {
                    "tipo":        anomalia.tipo,
                    "magnitud_pct": round(anomalia.magnitud * 100, 1),
                    "descripcion":  anomalia.descripcion,
                }

            meses.append(registro)

        meses, correcciones = self.validar_datos(meses)
        self._reporte_calidad(meses, correcciones)
        return meses

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def exportar_json(self, path: str | Path) -> Path:
        """Serialize the full financial report to a JSON file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "empresa": {
                "nombre": self.nombre_empresa,
                "nit":    self.nit,
                "ciudad": self.ciudad,
                "sector": self.sector,
            },
            "año_base":       self.año_base,
            "generado_en":    datetime.now().isoformat(timespec="seconds"),
            "anomalias_año":  [
                {"mes": a.mes, "tipo": a.tipo, "magnitud_pct": round(a.magnitud * 100, 1),
                 "descripcion": a.descripcion}
                for a in self._anomalias
            ],
            "meses": self.generar_meses(),
        }

        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        return path

    def exportar_csv(self, path: str | Path) -> Path:
        """Flatten monthly data to a single CSV file (one row per month)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        rows = []
        for m in self.generar_meses():
            row: dict[str, Any] = {
                "periodo":      m["periodo"],
                "nombre_empresa": self.nombre_empresa,
                "nit":          self.nit,
                "ciudad":       self.ciudad,
                "sector":       self.sector,
            }
            # Flatten ingresos categories
            for cat in m["ingresos"]["categorias"]:
                key = "ingreso_" + cat["nombre"].lower().replace(" ", "_")
                row[key] = cat["valor"]
            row["ingresos_total"] = m["ingresos"]["total"]
            # Flatten gastos
            for k, v in m["gastos"].items():
                row[f"gasto_{k}"] = v
            row["utilidad_neta"] = m["utilidad_neta"]
            row["margen_pct"]    = m["margen_pct"]
            # Flag anomaly months
            a = m.get("_anomalia")
            row["anomalia_tipo"] = a["tipo"] if a else ""
            rows.append(row)

        pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
        return path

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"empresa={self.nombre_empresa!r}, "
            f"sector={self.sector!r}, "
            f"año={self.año_base})"
        )
