"""
DistribuidoraGenerator — "Distribuidora El Progreso S.A.S."
Distribuidora colombiana de tamaño mediano, Medellín, 2025.

Ingresos mensuales base: $82 000 000 COP (~$20 500 USD)
Gastos mensuales base:   $54 000 000 COP  → margen bruto objetivo ~34 %

═══════════════════════════════════════════════════════════════════
ALERTA ESTRUCTURAL (detectable por IA)
─────────────────────────────────────────────────────────────────
La nómina representa 40 % del gasto total.
Benchmark sectorial distribución Colombia: 28-32 % de gastos.
En distribuidoras eficientes los proveedores/COGS dominan el costo
(45-55 %); aquí solo representan 23 % → modelo semi-servicios o
sobredotación de personal operativo.

MES TRAMPA: en octubre o noviembre la nómina sube 60-82 % por
contratación masiva temporal. La ratio nómina/gastos_total cruza
el 50 %, muy por encima de cualquier benchmark sectorial.
═══════════════════════════════════════════════════════════════════

Canales de ingreso y tendencias:
  Ventas al por mayor  (58 %)  — estacionalidad moderada, +4 % anual
  Ventas al detal      (26 %)  — canal legacy en contracción, -3 % anual
  Servicios logísticos (14 %)  — línea estrella, +22 % anual
  Otros ingresos        (2 %)  — residual, +2 % anual

Particularidades de Medellín:
  Feria de las Flores (ago), Amor y Amistad (sep), acumulación
  navideña (oct-nov-dic) como mayores picos del año.
"""

from typing import Any

from .base import _Anomalia, MockFinancialGenerator


class DistribuidoraGenerator(MockFinancialGenerator):

    tipo = "distribuidora"

    # ------------------------------------------------------------------
    # Benchmarks sectoriales — usados en exportar_json para análisis de IA
    # ------------------------------------------------------------------
    BENCHMARK = {
        "nomina_pct_gastos":       {"min": 0.28, "max": 0.32,
                                    "nota": "distribuidoras Colombia"},
        "proveedores_pct_gastos":  {"min": 0.45, "max": 0.55,
                                    "nota": "COGS domina en distribución tradicional"},
        "margen_neto_pct":         {"min": 0.30, "max": 0.40,
                                    "nota": "margen saludable distribuidora mediana"},
    }

    # ------------------------------------------------------------------
    # Estacionalidad general (moderada vs restaurante)
    # Hitos colombianos: Día de la Madre (may), Amor y Amistad (sep),
    # Feria de las Flores (ago), ramp navideño oct-dic
    # ------------------------------------------------------------------
    _ESTACIONALIDAD: dict[int, float] = {
        1:  0.82,   # enero: B2B reactivación lenta post-navidad
        2:  0.88,   # febrero: recuperación
        3:  0.96,   # marzo: órdenes Q1
        4:  1.00,   # abril: base
        5:  1.08,   # mayo: Día de la Madre — retailers solicitan stock
        6:  1.05,   # junio: Día del Padre
        7:  1.02,   # julio: vacaciones moderadas
        8:  1.07,   # agosto: Feria de las Flores Medellín
        9:  1.12,   # septiembre: Amor y Amistad — mayor evento retail col.
        10: 1.17,   # octubre: inicio stock-up navideño
        11: 1.21,   # noviembre: pico de pedidos navideños
        12: 1.28,   # diciembre: entregas + cierres de año
    }

    # Por mayor: lideranza 1 mes antes del consumo final
    _ESTAC_PORMAYOROR: dict[int, float] = {
        1:  0.80, 2:  0.86, 3:  0.97, 4:  1.00, 5:  1.06,
        6:  1.05, 7:  1.02, 8:  1.07, 9:  1.15, 10: 1.21,
        11: 1.25, 12: 1.30,
    }

    # Detal: picos consumidor directo (más rezagado que el mayoreo)
    _ESTAC_DETAL: dict[int, float] = {
        1:  0.78, 2:  0.84, 3:  0.94, 4:  1.00, 5:  1.15,
        6:  1.06, 7:  1.00, 8:  1.04, 9:  1.18, 10: 1.12,
        11: 1.10, 12: 1.25,
    }

    # Logística: más estable (contratos de volumen), sube con temporada alta
    _ESTAC_LOGISTICA: dict[int, float] = {
        1:  0.90, 2:  0.92, 3:  0.97, 4:  1.00, 5:  1.03,
        6:  1.02, 7:  1.03, 8:  1.05, 9:  1.07, 10: 1.13,
        11: 1.18, 12: 1.24,
    }

    # ------------------------------------------------------------------
    # Tasas de crecimiento anual por canal
    # ------------------------------------------------------------------
    _CRECIMIENTO_PORMAYOROR: float =  0.04
    _CRECIMIENTO_DETAL:       float = -0.03   # contracción deliberada
    _CRECIMIENTO_LOGISTICA:   float =  0.22   # línea estrella
    _CRECIMIENTO_OTROS:       float =  0.02
    _CRECIMIENTO_ANUAL:       float =  0.06   # promedio ponderado

    # ------------------------------------------------------------------
    # Proporciones de cada canal sobre ingreso total (mes base)
    # ------------------------------------------------------------------
    _PROP_PORMAYOROR = 0.58
    _PROP_DETAL       = 0.26
    _PROP_LOGISTICA   = 0.14
    _PROP_OTROS       = 0.02

    # ------------------------------------------------------------------
    # Proporciones de gasto como fracción del ingreso mensual
    # gastos_base $54M / ingresos_base $82M = 0.6585
    #
    # Estructura anómala para el sector:
    #   nómina      40 % gastos → 26.3 % ingresos  (benchmark: 28-32 % gastos)
    #   proveedores 23 % gastos → 15.1 % ingresos  (benchmark: 45-55 % gastos)
    # La empresa opera más como operador logístico que como distribuidora
    # tradicional, pero aún no ha rebalanceado su estructura de personal.
    # ------------------------------------------------------------------
    _RATIO_GASTOS = 54 / 82   # ≈ 0.6585

    _GASTOS_PROPORCIONES: dict[str, float] = {
        "nomina":      round(0.40 * _RATIO_GASTOS, 4),   # 0.2634 — ELEVADO
        "proveedores": round(0.23 * _RATIO_GASTOS, 4),   # 0.1515 — BAJO vs sector
        "arriendo":    round(0.14 * _RATIO_GASTOS, 4),   # 0.0922 (fijo bodegas)
        "servicios":   round(0.12 * _RATIO_GASTOS, 4),   # 0.0790
        "otros":       round(0.11 * _RATIO_GASTOS, 4),   # 0.0725
    }

    # ------------------------------------------------------------------
    # Configuración de la anomalía de contratación temporal
    # Ocurre en octubre O noviembre; empuja nómina a >50 % de gastos
    # ------------------------------------------------------------------
    _MESES_CONTRATACION = [10, 11]
    _FACTOR_CONTRATACION = (0.60, 0.82)   # incremento sobre nómina base

    _DESCRIPCIONES_CONTRATACION = [
        "Incorporación de 30 operarios temporales para temporada navideña — "
        "nómina operativa +68 %",
        "Refuerzo de 25 conductores y bodegueros vía ETT para pico oct-ene — "
        "nómina +73 % sobre base",
        "Contratación directa de personal logístico estacional: "
        "nómina supera benchmark sectorial en mes pico",
        "Outsourcing cargue/descargue más equipo fijo: "
        "costo nómina duplicado respecto a mes base",
    ]
    _DESCRIPCIONES_INGRESO_EXTRA = [
        "Licitación logística regional ganada: primer mes de contrato fuera del ciclo normal",
        "Pedido corporativo excepcional — cliente nuevo B2B ingresa al portafolio",
        "Convenio de distribución exclusiva zona antioqueña: ingresos atípicos mes 1",
    ]

    # ------------------------------------------------------------------
    # Constructor
    # ------------------------------------------------------------------

    def __init__(self, seed: int = 42, año_base: int = 2025) -> None:
        super().__init__(
            nombre_empresa="Distribuidora El Progreso S.A.S.",
            nit="900.123.456-7",
            ciudad="Medellín",
            sector="distribucion_colombia",
            año_base=año_base,
            ingreso_base_mensual=82_000_000.0,
            seed=seed,
        )

    # ------------------------------------------------------------------
    # Anomalías: contratación temporal garantizada (alerta de IA)
    # ------------------------------------------------------------------

    def _sortear_anomalias(self) -> list[_Anomalia]:
        """
        Garantiza una anomalía tipo 'contratacion_temporal' en octubre o
        noviembre. La nómina de ese mes sube 60-82 %, llevando la ratio
        nómina/gastos_total al rango 50-57 % — claramente detectable.

        Con 55 % de probabilidad agrega un ingreso excepcional en otro mes
        (nuevo contrato, licitación) para mayor varianza en los datos.
        """
        mes_ct = int(self.rng.choice(self._MESES_CONTRATACION))
        descripcion = str(self.rng.choice(self._DESCRIPCIONES_CONTRATACION))
        magnitud = float(self.rng.uniform(*self._FACTOR_CONTRATACION))

        anomalias: list[_Anomalia] = [
            _Anomalia(
                mes=mes_ct,
                tipo="contratacion_temporal",
                magnitud=magnitud,
                descripcion=descripcion,
            )
        ]

        # Ingreso atípico opcional en mes diferente (nuevo contrato o licitación)
        if float(self.rng.random()) < 0.55:
            elegibles = [m for m in range(1, 13) if m != mes_ct]
            mes_bonus = int(self.rng.choice(elegibles))
            anomalias.append(
                _Anomalia(
                    mes=mes_bonus,
                    tipo="ingreso_alto",
                    magnitud=float(self.rng.uniform(0.12, 0.22)),
                    descripcion=str(self.rng.choice(self._DESCRIPCIONES_INGRESO_EXTRA)),
                )
            )

        return anomalias

    # ------------------------------------------------------------------
    # Ingresos: cuatro canales con trayectorias divergentes
    # ------------------------------------------------------------------

    def _ingresos_mes(self, mes: int) -> dict[str, Any]:
        base = self.ingreso_base_mensual

        # Por mayor: B2B tradicional, lideranza en la cadena
        mayor = self.aplicar_tendencia(mes, base * self._PROP_PORMAYOROR,
                                       self._CRECIMIENTO_PORMAYOROR)
        mayor *= self._ESTAC_PORMAYOROR[mes]
        mayor  = self.agregar_ruido(mayor, varianza_pct=0.04)

        # Detal: contracción deliberada (-3 % anual), curva consumer
        detal = self.aplicar_tendencia(mes, base * self._PROP_DETAL,
                                       self._CRECIMIENTO_DETAL)
        detal *= self._ESTAC_DETAL[mes]
        detal  = self.agregar_ruido(detal, varianza_pct=0.05)

        # Logística: +22 % anual, menos sensible a temporadas; contratos de volumen
        logistica = self.aplicar_tendencia(mes, base * self._PROP_LOGISTICA,
                                           self._CRECIMIENTO_LOGISTICA)
        logistica *= self._ESTAC_LOGISTICA[mes]
        logistica  = self.agregar_ruido(logistica, varianza_pct=0.06)

        # Otros: residual plano
        otros = self.aplicar_tendencia(mes, base * self._PROP_OTROS,
                                       self._CRECIMIENTO_OTROS)
        otros = self.agregar_ruido(otros, varianza_pct=0.10)

        total_bruto = mayor + detal + logistica + otros

        # Solo "ingreso_alto" / "ingreso_bajo" afectan el ingreso
        # "contratacion_temporal" es una anomalía de costo → no toca ingresos
        anomalia = self._anomalia_del_mes(mes)
        if anomalia and anomalia.tipo == "ingreso_alto":
            factor = 1.0 + anomalia.magnitud
        elif anomalia and anomalia.tipo == "ingreso_bajo":
            factor = 1.0 - anomalia.magnitud
        else:
            factor = 1.0

        mayor     *= factor
        detal     *= factor
        logistica *= factor
        otros     *= factor
        total      = mayor + detal + logistica + otros

        return {
            "categorias": [
                {"nombre": "Ventas al por mayor",  "valor": round(mayor,     2)},
                {"nombre": "Ventas al detal",       "valor": round(detal,     2)},
                {"nombre": "Servicios logísticos",  "valor": round(logistica, 2)},
                {"nombre": "Otros ingresos",        "valor": round(otros,     2)},
            ],
            "total": round(total, 2),
        }

    # ------------------------------------------------------------------
    # Gastos: nómina anómala + pico de contratación temporal visible
    # ------------------------------------------------------------------

    def _gastos_mes(self, mes: int, total_ingresos: float) -> dict[str, Any]:
        p = self._GASTOS_PROPORCIONES
        anomalia = self._anomalia_del_mes(mes)

        # ── Nómina ────────────────────────────────────────────────────
        # Base ya es alta (40 % gastos, 26 % ingresos) frente al sector.
        # Junio: prima de servicios obligatoria Colombia.
        # Diciembre: bonificación fin de año.
        # Mes de contratación temporal: nómina sube 60-82 % — ALERTA.
        nomina_base = total_ingresos * p["nomina"]
        if mes == 12:
            nomina_base *= 1.20   # bonificación dic
        elif mes == 6:
            nomina_base *= 1.08   # prima de mitad de año

        if anomalia and anomalia.tipo == "contratacion_temporal":
            nomina_base *= (1.0 + anomalia.magnitud)   # +60-82 % → cruza benchmark

        nomina = self.agregar_ruido(nomina_base, varianza_pct=0.02)

        # ── Proveedores / mercancía ────────────────────────────────────
        # Solo 23 % de gastos (bajo): la empresa mueve más servicios que producto.
        # Sube en temporada alta; cae en enero-febrero.
        prov_base = total_ingresos * p["proveedores"]
        if mes in (9, 10, 11):
            prov_base *= 1.12   # reposición stock navideño
        elif mes in (1, 2):
            prov_base *= 0.87
        proveedores = self.agregar_ruido(prov_base, varianza_pct=0.07)

        # ── Arriendo bodegas ───────────────────────────────────────────
        arriendo = self._arriendo_fijo   # ~$7 561 000 COP/mes

        # ── Servicios (energía, telecom, mantenimiento flota, seguros) ─
        # Sube en temporada alta por mayor movimiento de bodega y flota.
        svc_base = total_ingresos * p["servicios"]
        if mes in (10, 11, 12):
            svc_base *= 1.14   # más horas extras equipos + combustible
        elif mes in (1, 2):
            svc_base *= 0.88
        servicios = self.agregar_ruido(svc_base, varianza_pct=0.06)

        # ── Otros (admin, papelería, dotación, ARL, imprevistos) ───────
        # En el mes de contratación temporal sube también: dotaciones,
        # exámenes médicos, inducción para el personal nuevo.
        otros_base = total_ingresos * p["otros"]
        if anomalia and anomalia.tipo == "contratacion_temporal":
            otros_base *= 1.22   # costos asociados a la contratación masiva
        elif mes in (11, 12):
            otros_base *= 1.10
        otros = self.agregar_ruido(otros_base, varianza_pct=0.09)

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
    # Export enriquecido: agrega benchmarks sectoriales al JSON
    # ------------------------------------------------------------------

    def exportar_json(self, path) -> Any:
        """
        Extiende el JSON base con un bloque 'alertas_ia' que incluye
        benchmarks sectoriales para facilitar la detección automática
        de desviaciones en nómina y estructura de costos.
        """
        import json
        from datetime import datetime
        from pathlib import Path

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        meses = self.generar_meses()

        # Calcular ratios reales para comparar con benchmarks
        alertas = []
        for m in meses:
            g = m["gastos"]
            gt = g["total"]
            if gt > 0:
                ratio_nom = g["nomina"] / gt
                ratio_pro = g["proveedores"] / gt
                bnom = self.BENCHMARK["nomina_pct_gastos"]
                bpro = self.BENCHMARK["proveedores_pct_gastos"]

                if ratio_nom > bnom["max"]:
                    alertas.append({
                        "periodo":     m["periodo"],
                        "tipo_alerta": "NOMINA_SOBRE_BENCHMARK",
                        "valor_real":  round(ratio_nom * 100, 1),
                        "benchmark":   f"{bnom['min']*100:.0f}-{bnom['max']*100:.0f} %",
                        "descripcion": (
                            f"Nómina representa {ratio_nom*100:.1f} % del gasto total; "
                            f"benchmark sectorial {bnom['min']*100:.0f}-"
                            f"{bnom['max']*100:.0f} %. "
                            + (m["_anomalia"]["descripcion"]
                               if "_anomalia" in m else "")
                        ),
                    })
                if ratio_pro < bpro["min"]:
                    alertas.append({
                        "periodo":     m["periodo"],
                        "tipo_alerta": "PROVEEDORES_BAJO_BENCHMARK",
                        "valor_real":  round(ratio_pro * 100, 1),
                        "benchmark":   f"{bpro['min']*100:.0f}-{bpro['max']*100:.0f} %",
                        "descripcion": (
                            f"Proveedores solo representan {ratio_pro*100:.1f} % del "
                            f"gasto; esperado {bpro['min']*100:.0f}-"
                            f"{bpro['max']*100:.0f} % en distribución tradicional."
                        ),
                    })

        payload = {
            "empresa": {
                "nombre": self.nombre_empresa,
                "nit":    self.nit,
                "ciudad": self.ciudad,
                "sector": self.sector,
            },
            "año_base":    self.año_base,
            "generado_en": datetime.now().isoformat(timespec="seconds"),
            "anomalias_año": [
                {
                    "mes":          a.mes,
                    "tipo":         a.tipo,
                    "magnitud_pct": round(a.magnitud * 100, 1),
                    "descripcion":  a.descripcion,
                }
                for a in self._anomalias
            ],
            "benchmarks_sectoriales": self.BENCHMARK,
            "alertas_ia":  alertas,
            "meses":       meses,
        }

        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        return path
