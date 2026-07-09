"""
ClinicaGenerator — "Clínica Estética Vitalia S.A.S."
Medicina estética, Cali, 2025.

Ingresos mensuales base: $28 000 000 COP  (~$7 000 USD)
Gastos mensuales base:   $18 000 000 COP  → margen objetivo ~35.7 %

═══════════════════════════════════════════════════════════════════
PATRONES DIFERENCIALES (detectables por IA)
═══════════════════════════════════════════════════════════════════
① BIMODAL: dos picos duros (junio +35 % y nov-dic +45 %) separados
  por valles claros (enero −30 %, agosto caída brusca).

② MARKETING ANTI-CÍCLICO: el gasto en publicidad digital es máximo
  en ABR-MAY (para llenar la agenda de junio) y en OCT (para nov-dic).
  En diciembre la clínica ya está saturada → marketing cercano a 0.
  La correlación marketing↔ingresos es NEGATIVA a corto plazo y
  POSITIVA con rezago de 4-6 semanas.

③ INSUMOS INDEXADOS A PROCEDIMIENTOS: bótox, ácido hialurónico,
  material desechable, etc. suben y bajan con los procedimientos,
  no con los ingresos totales. En enero los insumos de procedimiento
  son mínimos aunque las consultas sigan activas.

④ MEMBRESÍAS COMO INGRESO ANCLA: el canal más estable y el único
  que crece de forma lineal (18 % anual). En crisis de ingresos,
  las membresías caen significativamente menos que el resto.

Cali / Valle del Cauca, 2025:
  Feria de Cali (dic 25-30): pico máximo de demanda estética.
  Clima cálido todo el año → cultura "cuerpo" permanente.
  Las temporadas de playa (ene-feb y jul-ago) implican que los
  procedimientos se solicitan con 4-8 semanas de anticipación.
═══════════════════════════════════════════════════════════════════
"""

from typing import Any

from .base import _Anomalia, MockFinancialGenerator


class ClinicaGenerator(MockFinancialGenerator):

    tipo = "clinica"

    # ------------------------------------------------------------------
    # Estacionalidad general (domina consultas y sirve como fallback)
    # Bimodal: pico jun / pico nov-dic; enero el peor mes
    # ------------------------------------------------------------------
    _ESTACIONALIDAD: dict[int, float] = {
        1:  0.70,   # enero: colapso post-navideño (−30 %)
        2:  0.82,   # febrero: recuperación lenta
        3:  0.90,   # marzo: demanda naciente
        4:  0.98,   # abril: calentamiento
        5:  1.12,   # mayo: antesala del pico de junio
        6:  1.35,   # junio: PICO pre-vacaciones (+35 %)
        7:  1.18,   # julio: vacaciones activas
        8:  0.92,   # agosto: regreso brusco
        9:  0.95,   # septiembre: quieto
        10: 1.08,   # octubre: arranque pre-navideño
        11: 1.45,   # noviembre: PICO pre-Navidad (+45 %)
        12: 1.45,   # diciembre: PICO máximo — Feria de Cali (+45 %)
    }

    # Procedimientos estéticos: amplitud extrema (canal volátil)
    # Los clientes reservan 3-6 semanas antes de sus vacaciones
    _ESTAC_PROCEDIMIENTOS: dict[int, float] = {
        1:  0.52,   # mínimo absoluto — sin vacaciones próximas
        2:  0.70,   # aún bajo
        3:  0.85,   # comienza reservas anticipadas para junio
        4:  0.98,   # agendas llenándose
        5:  1.20,   # muchos procedimientos «preparatorios»
        6:  1.60,   # pico de procedimientos pre-vacaciones
        7:  1.22,   # todavía alto (turistas + locales tardíos)
        8:  0.88,   # caída brusca post-vacaciones
        9:  0.90,   # quieto
        10: 1.12,   # arranque pre-Feria de Cali
        11: 1.55,   # cuerpo lista para fin de año
        12: 1.65,   # máximo anual — Feria de Cali + Navidad
    }

    # Consultas médicas: estable, variación moderada
    _ESTAC_CONSULTAS: dict[int, float] = {
        1:  0.82, 2:  0.88, 3:  0.93, 4:  1.00, 5:  1.04,
        6:  1.10, 7:  1.05, 8:  0.97, 9:  0.98, 10: 1.05,
        11: 1.10, 12: 1.08,
    }

    # Productos y suplementos: sigue procedimientos, menor amplitud
    _ESTAC_PRODUCTOS: dict[int, float] = {
        1:  0.68, 2:  0.78, 3:  0.88, 4:  0.97, 5:  1.10,
        6:  1.35, 7:  1.15, 8:  0.90, 9:  0.93, 10: 1.08,
        11: 1.30, 12: 1.38,
    }

    # Membresías: muy plano (auto-renovación), leve spike en enero
    # ("nuevo año, nuevo tú") y en temporadas de procedimientos
    _ESTAC_MEMBRESIAS: dict[int, float] = {
        1:  1.06,   # captación "propósitos de año nuevo"
        2:  0.95, 3:  0.95, 4:  1.00, 5:  1.03,
        6:  1.09,   # clientes satisfechos por el pico de procedimientos
        7:  1.04, 8:  0.97, 9:  0.98, 10: 1.02,
        11: 1.06, 12: 1.09,
    }

    # Marketing digital: ANTI-CÍCLICO
    # Máximo en ABR-MAY (llena agenda de junio) y OCT (llena nov-dic).
    # Mínimo en DIC: la clínica ya está saturada, ads son desperdicio.
    # Los leads tardan 4-6 semanas en convertir → inversión anticipada.
    _ESTAC_MARKETING: dict[int, float] = {
        1:  1.14,   # "nuevo año, nuevo tú" — captación aspiracional
        2:  0.96,
        3:  0.88,   # pausa antes de la campaña pre-junio
        4:  1.30,   # campaña fuerte: "prepárate para las vacaciones"
        5:  1.48,   # máximo campaña pre-vacaciones (pico de conversión)
        6:  0.82,   # agenda llena — frenar gasto en ads
        7:  0.76,
        8:  0.92,   # empieza a construir awareness Q4
        9:  1.18,   # pre-Feria de Cali — primeros contenidos
        10: 1.45,   # máximo campaña pre-diciembre (pico de conversión)
        11: 0.88,   # clínica ocupada — ads reducidas
        12: 0.70,   # saturación total — sin ads necesarias
    }

    # ------------------------------------------------------------------
    # Tasas de crecimiento anual por canal
    # ------------------------------------------------------------------
    _CRECIMIENTO_PROCEDIMIENTOS: float = 0.09
    _CRECIMIENTO_CONSULTAS:       float = 0.04
    _CRECIMIENTO_PRODUCTOS:       float = 0.06
    _CRECIMIENTO_MEMBRESIAS:      float = 0.18   # línea estrella — recurrente
    _CRECIMIENTO_ANUAL:           float = 0.08

    # ------------------------------------------------------------------
    # Proporciones de canal sobre ingreso total (mes base)
    # ------------------------------------------------------------------
    _PROP_PROCEDIMIENTOS = 0.55
    _PROP_CONSULTAS       = 0.25
    _PROP_PRODUCTOS       = 0.12
    _PROP_MEMBRESIAS      = 0.08

    # ------------------------------------------------------------------
    # Proporciones de gasto como fracción del ingreso mensual
    # gastos_base $18M / ingresos_base $28M = 0.6429
    #
    # Claves internas: se mantienen estándar (nomina/proveedores/arriendo/
    # servicios/otros) para compatibilidad con MockFinancialGenerator.
    # En el output de _gastos_mes se renombran a términos de clínica.
    # ------------------------------------------------------------------
    _RATIO_GASTOS = 18 / 28   # ≈ 0.6429

    _GASTOS_PROPORCIONES: dict[str, float] = {
        "nomina":      round(0.45 * _RATIO_GASTOS, 4),   # 0.2893 → nómina médica+admin
        "proveedores": round(0.22 * _RATIO_GASTOS, 4),   # 0.1414 → insumos y materiales
        "arriendo":    round(0.18 * _RATIO_GASTOS, 4),   # 0.1157 → arriendo consultorio
        "servicios":   round(0.08 * _RATIO_GASTOS, 4),   # 0.0514 → marketing digital
        "otros":       round(0.07 * _RATIO_GASTOS, 4),   # 0.0450 → otros
    }

    # ------------------------------------------------------------------
    # Vocabulario de anomalías (sector estético: alta volatilidad bilateral)
    # ------------------------------------------------------------------
    _MESES_ELEGIBLES = [2, 3, 4, 7, 8, 9]   # evita los dos picos

    _CAUSAS_INGRESO_BAJO = [
        "Suspensión de procedimientos invasivos por alerta INVIMA — 30 días",
        "Reseña negativa viral en TikTok: 42 % de cancelaciones de citas",
        "Daño en equipo láser CO2 principal — capacidad reducida al 35 %",
        "Competidor nuevo en el mismo edificio ofrece precios 25 % menores",
        "Paro de transporte en Cali afecta asistencia presencial 3 semanas",
    ]
    _CAUSAS_INGRESO_ALTO = [
        "Video viral de influencer calena (+1.4M reproducciones) — sala de espera llena",
        "Convenio con caja de compensación: 200 nuevos pacientes ese mes",
        "Black Friday Estético — paquetes pre-pagados sold out en 48 horas",
    ]
    _CAUSAS_GASTO_EXTRA = [
        "Reparación urgente equipo láser CO2 + pieza importada de EE. UU.",
        "Auditoría + adecuaciones ICONTEC para certificación de calidad",
        "Campaña de gestión de crisis en redes + agencia de PR ($5M COP)",
        "Compra de nueva plataforma de radiofrecuencia — oportunidad de mercado",
        "Honorarios abogado + conciliación: queja de paciente por resultado",
    ]

    # ------------------------------------------------------------------
    # Constructor
    # ------------------------------------------------------------------

    def __init__(self, seed: int = 42, año_base: int = 2025) -> None:
        super().__init__(
            nombre_empresa="Clínica Estética Vitalia S.A.S.",
            nit="900.987.654-3",
            ciudad="Cali",
            sector="medicina_estetica_colombia",
            año_base=año_base,
            ingreso_base_mensual=28_000_000.0,
            seed=seed,
        )

    # ------------------------------------------------------------------
    # Anomalías: el sector estético es volátil en ambas direcciones
    # ------------------------------------------------------------------

    def _sortear_anomalias(self) -> list[_Anomalia]:
        """
        75 % de probabilidad de una anomalía de ingresos (2:1 negativa/positiva).
        40 % de probabilidad adicional de un gasto extraordinario independiente.

        Las membresías responden con amortiguación a los eventos negativos
        (son contratos firmados, no se cancelan de inmediato).
        """
        anomalias: list[_Anomalia] = []

        if float(self.rng.random()) < 0.75:
            mes = int(self.rng.choice(self._MESES_ELEGIBLES))
            # 2:1 negativo vs positivo — sector con más riesgos que sorpresas
            if float(self.rng.random()) < 0.67:
                tipo = "ingreso_bajo"
                desc = str(self.rng.choice(self._CAUSAS_INGRESO_BAJO))
                mag  = float(self.rng.uniform(0.22, 0.42))
            else:
                tipo = "ingreso_alto"
                desc = str(self.rng.choice(self._CAUSAS_INGRESO_ALTO))
                mag  = float(self.rng.uniform(0.15, 0.35))

            anomalias.append(_Anomalia(mes=mes, tipo=tipo,
                                       magnitud=mag, descripcion=desc))

        if float(self.rng.random()) < 0.40:
            meses_usados = {a.mes for a in anomalias}
            elegibles = [m for m in range(1, 13) if m not in meses_usados]
            mes_g = int(self.rng.choice(elegibles))
            anomalias.append(
                _Anomalia(
                    mes=mes_g,
                    tipo="gasto_extra",
                    magnitud=float(self.rng.uniform(0.10, 0.25)),
                    descripcion=str(self.rng.choice(self._CAUSAS_GASTO_EXTRA)),
                )
            )

        return anomalias

    # ------------------------------------------------------------------
    # Ingresos: cuatro canales con comportamientos radicalmente distintos
    # ------------------------------------------------------------------

    def _ingresos_mes(self, mes: int) -> dict[str, Any]:
        base = self.ingreso_base_mensual

        # Procedimientos: mayor amplitud estacional, más ruido (citas variables)
        proced = self.aplicar_tendencia(mes, base * self._PROP_PROCEDIMIENTOS,
                                        self._CRECIMIENTO_PROCEDIMIENTOS)
        proced *= self._ESTAC_PROCEDIMIENTOS[mes]
        proced  = self.agregar_ruido(proced, varianza_pct=0.06)

        # Consultas: estable, sigue estacionalidad general suavizada
        consultas = self.aplicar_tendencia(mes, base * self._PROP_CONSULTAS,
                                           self._CRECIMIENTO_CONSULTAS)
        consultas *= self._ESTAC_CONSULTAS[mes]
        consultas  = self.agregar_ruido(consultas, varianza_pct=0.03)

        # Productos: sigue procedimientos, menor amplitud
        productos = self.aplicar_tendencia(mes, base * self._PROP_PRODUCTOS,
                                           self._CRECIMIENTO_PRODUCTOS)
        productos *= self._ESTAC_PRODUCTOS[mes]
        productos  = self.agregar_ruido(productos, varianza_pct=0.07)

        # Membresías: el canal ancla — baja varianza, crecimiento lineal
        membresias = self.aplicar_tendencia(mes, base * self._PROP_MEMBRESIAS,
                                            self._CRECIMIENTO_MEMBRESIAS)
        membresias *= self._ESTAC_MEMBRESIAS[mes]
        membresias  = self.agregar_ruido(membresias, varianza_pct=0.02)

        # ── Aplicar anomalías con comportamiento diferenciado por canal ──
        anomalia = self._anomalia_del_mes(mes)

        if anomalia and anomalia.tipo == "ingreso_bajo":
            f = 1.0 - anomalia.magnitud
            proced    *= f
            consultas *= f
            productos *= f
            # Membresías resisten: son contratos firmados, cancelación tarda 30+ días
            membresias *= max(0.86, f + 0.14)

        elif anomalia and anomalia.tipo == "ingreso_alto":
            f = 1.0 + anomalia.magnitud
            proced    *= f                            # el spike concentra en procedimientos
            consultas *= (1.0 + anomalia.magnitud * 0.45)
            productos *= (1.0 + anomalia.magnitud * 0.65)
            # Membresías no responden al pico inmediato (conversión tarda meses)

        total = proced + consultas + productos + membresias

        return {
            "categorias": [
                {"nombre": "Procedimientos estéticos", "valor": round(proced,     2)},
                {"nombre": "Consultas médicas",         "valor": round(consultas,  2)},
                {"nombre": "Productos y suplementos",   "valor": round(productos,  2)},
                {"nombre": "Membresías mensuales",      "valor": round(membresias, 2)},
            ],
            "total": round(total, 2),
        }

    # ------------------------------------------------------------------
    # Gastos: marketing anti-cíclico + insumos indexados a procedimientos
    # ------------------------------------------------------------------

    def _gastos_mes(self, mes: int, total_ingresos: float) -> dict[str, Any]:
        p = self._GASTOS_PROPORCIONES
        anomalia = self._anomalia_del_mes(mes)

        # ── Nómina médica y administrativa ───────────────────────────
        # Estructura fija: médicos (honorarios), enfermería, recepción.
        # Jun y nov-dic: se contratan auxiliares para atender el pico.
        # Dic: bonificación fin de año + Feria de Cali (turno extendido).
        nomina_base = total_ingresos * p["nomina"]
        if mes == 12:
            nomina_base *= 1.18   # bonificación + turno Feria
        elif mes in (6, 11):
            nomina_base *= 1.10   # auxiliares de pico
        nomina = self.agregar_ruido(nomina_base, varianza_pct=0.02)

        # ── Insumos y materiales ──────────────────────────────────────
        # Correlacionados con procedimientos, no con ingresos totales:
        # bótox, ácido hialurónico, material desechable, guantes, etc.
        # Factor mixto: 70 % sigue a procedimientos, 30 % es fijo (stock mínimo).
        insumos_base = total_ingresos * p["proveedores"]
        factor_proc  = self._ESTAC_PROCEDIMIENTOS[mes] * 0.70 + 0.30
        insumos_base *= factor_proc
        insumos = self.agregar_ruido(insumos_base, varianza_pct=0.08)

        # ── Arriendo consultorio ──────────────────────────────────────
        arriendo = self._arriendo_fijo   # ~$3 241 000 COP/mes

        # ── Marketing digital — ANTI-CÍCLICO ─────────────────────────
        # La publicidad convierte 4-6 semanas DESPUÉS de ser vista.
        # Por eso el gasto es máximo en ABR-MAY (para llenar junio) y en
        # OCT (para llenar nov-dic). En dic el gasto baja al mínimo:
        # la clínica está saturada y cada peso en ads es desperdicio.
        marketing_base = total_ingresos * p["servicios"]
        marketing_base *= self._ESTAC_MARKETING[mes]
        marketing = self.agregar_ruido(marketing_base, varianza_pct=0.12)

        # ── Otros (admin, seguros, papelería, mantenimiento menor) ───
        otros_base = total_ingresos * p["otros"]
        if mes in (11, 12):
            otros_base *= 1.10
        if anomalia and anomalia.tipo == "gasto_extra":
            otros_base += total_ingresos * anomalia.magnitud
        otros = self.agregar_ruido(otros_base, varianza_pct=0.09)

        total = nomina + insumos + arriendo + marketing + otros

        # Claves con nombres del dominio clínica — el CSV las reflejará
        # como gasto_nomina_medica_admin, gasto_insumos_materiales, etc.
        return {
            "nomina_medica_admin": round(nomina,    2),
            "insumos_materiales":  round(insumos,   2),
            "arriendo":            round(arriendo,  2),
            "marketing_digital":   round(marketing, 2),
            "otros":               round(otros,     2),
            "total":               round(total,     2),
        }
