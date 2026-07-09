"""
RestauranteGenerator — "Sabores de la Abuela S.A.S."
Restaurante colombiano de tamaño mediano, Bogotá, 2025.

Ingresos base:  $45 000 000 COP/mes  (~$11 250 USD)
Gastos base:    $30 000 000 COP/mes  (margen bruto objetivo ~33 %)

Canales de ingreso y su comportamiento individual:
  Ventas en restaurante (60%) — estacionalidad general, crece 7 % anual
  Domicilios           (30%) — picos en temporada lluviosa, crece 15 % anual
  Eventos y reservas   (10%) — muy estacional (dic ×2.25, ene ×0.30), crece 5 %

Gastos:
  Nómina       35 %  — cuasi-fija; prima junio + prima navideña diciembre
  Proveedores  38 %  — volátil, crece con la temporada, stock-up en picos
  Arriendo     12 %  — fijo por contrato
  Servicios     8 %  — gas Bogotá sube en frío (jun-ago); luz sube en temporada alta
  Otros         7 %  — admin, marketing, consumibles; pico en nov-dic

Garantías de realismo:
  • Anomalía NEGATIVA garantizada (cierre temporal / quincena sin ventas)
    en un mes de temporada baja.
  • 60 % de probabilidad de un choque adicional de costos en otro mes.
  • Bogotá colombiana: dos temporadas de lluvia, frío jun-ago, Semana Santa
    en abril, Día de la Madre en mayo, Feria de Bogotá en julio.
"""

from .base import _Anomalia, MockFinancialGenerator


class RestauranteGenerator(MockFinancialGenerator):

    tipo = "restaurante"

    # ------------------------------------------------------------------
    # Estacionalidad general del salón (aplica también a la base de gastos)
    # ------------------------------------------------------------------
    # Referencia: calendario colombiano 2025
    #   Semana Santa: 13-20 abril (+25 % sobre base)
    #   Día de la Madre: 11 mayo (mayor día de ventas en restaurantes col.)
    #   Feria de Bogotá: julio
    #   Prima de mitad de año: junio (impacta nómina)
    #   Temporadas de lluvia: mar-may y sep-nov
    #   Diciembre: cierre de año corporativo y familiar (+40 %)
    _ESTACIONALIDAD: dict[int, float] = {
        1:  0.78,   # resaca de diciembre, ahorro post-navideño
        2:  0.83,   # recuperación lenta
        3:  0.96,   # preventa Semana Santa
        4:  1.24,   # Semana Santa (+25 % sobre base de 0.99)
        5:  1.16,   # Día de la Madre — pico de ventas más alto del año
        6:  1.04,   # inicio vacaciones escolares
        7:  1.09,   # vacaciones plenas + Feria de Bogotá
        8:  0.95,   # regreso clases
        9:  0.97,   # quieto antes del último trimestre
        10: 1.06,   # reactivación Q4
        11: 1.14,   # pre-temporada navideña
        12: 1.40,   # diciembre: pico máximo
    }

    # ------------------------------------------------------------------
    # Estacionalidad específica de domicilios
    # Picos: lluvia (abr-may, sep-nov) + frío Bogotá (jun-ago)
    # ------------------------------------------------------------------
    _ESTAC_DOMICILIOS: dict[int, float] = {
        1:  0.88,
        2:  0.90,
        3:  1.05,   # primera lluvia comienza
        4:  1.10,   # lluvia + Semana Santa (familias piden a domicilio)
        5:  1.14,   # lluvia pico + Día de la Madre delivery
        6:  1.09,   # frío → prefieren no salir
        7:  1.11,   # frío + vacaciones
        8:  1.06,   # frío todavía
        9:  1.10,   # segunda temporada de lluvia
        10: 1.13,   # lluvia pico
        11: 1.08,   # lluvia cediendo, pre-navidad
        12: 1.19,   # reuniones caseras + diciembre
    }

    # ------------------------------------------------------------------
    # Estacionalidad de eventos y reservas
    # Extremos: diciembre (×2.25) vs. enero (×0.30)
    # ------------------------------------------------------------------
    _ESTAC_EVENTOS: dict[int, float] = {
        1:  0.30,   # casi sin eventos corporativos
        2:  0.40,   # San Valentín salva algo
        3:  0.65,   # reservas Semana Santa
        4:  0.82,   # Semana Santa
        5:  0.94,   # celebraciones
        6:  1.00,
        7:  1.15,   # vacaciones: cumpleaños, reuniones familiares
        8:  0.78,   # regreso a clases cancela eventos
        9:  0.88,
        10: 1.10,   # eventos corporativos Q4 comienzan
        11: 1.38,   # posadas, eventos fin de año anticipados
        12: 2.25,   # cenas navideñas, fin de año corporativo y familiar
    }

    # ------------------------------------------------------------------
    # Tasas de crecimiento anual por canal
    # ------------------------------------------------------------------
    _CRECIMIENTO_ANUAL:       float = 0.07   # salón
    _CRECIMIENTO_DOMICILIOS:  float = 0.15   # tendencia delivery
    _CRECIMIENTO_EVENTOS:     float = 0.05

    # ------------------------------------------------------------------
    # Proporción de cada canal sobre ingreso total (mes base)
    # ------------------------------------------------------------------
    _PROP_SALON      = 0.60
    _PROP_DOMICILIOS = 0.30
    _PROP_EVENTOS    = 0.10

    # ------------------------------------------------------------------
    # Proporciones de gasto como fracción del ingreso mensual
    # Derivadas de: gasto_base = $30M, ingreso_base = $45M → ratio = 2/3
    # Fórmula: pct_sobre_gasto × (30 / 45)
    # ------------------------------------------------------------------
    _RATIO_GASTOS = 30 / 45

    _GASTOS_PROPORCIONES: dict[str, float] = {
        "nomina":      round(0.35 * _RATIO_GASTOS, 4),   # 0.2333
        "proveedores": round(0.38 * _RATIO_GASTOS, 4),   # 0.2533
        "arriendo":    round(0.12 * _RATIO_GASTOS, 4),   # 0.0800  (fijo)
        "servicios":   round(0.08 * _RATIO_GASTOS, 4),   # 0.0533
        "otros":       round(0.07 * _RATIO_GASTOS, 4),   # 0.0467
    }

    # ------------------------------------------------------------------
    # Vocabulario de anomalías específico del sector restaurantes Colombia
    # ------------------------------------------------------------------
    _MESES_ELEGIBLES_CIERRE = [2, 3, 5, 6, 8, 9]   # fuera de picos duros

    _CAUSAS_CIERRE = [
        "Cierre temporal por visita de inspección sanitaria (INVIMA)",
        "Quincena sin ventas: obras de la Alcaldía bloquearon el acceso",
        "Período de liquidación de inventario; sin operación normal",
        "Suspensión parcial por remodelación urgente de cocina",
        "Baja demanda prolongada: competencia nueva en el mismo bloque",
        "Paro de transporte afectó llegada de proveedores y clientes",
    ]

    _CAUSAS_GASTO_EXTRA = [
        "Reparación urgente de horno combinado y campana extractora",
        "Sanción DIAN por inconsistencia en facturación electrónica",
        "Pérdida de inventario refrigerado por daño en compresor",
        "Honorarios contador + renovación Registro Mercantil y permiso SAYCO",
        "Reposición de vajilla, cristalería y menaje tras evento con daños",
        "Adecuación locativa exigida por bomberos para renovar concepto",
    ]

    # ------------------------------------------------------------------
    # Constructor — empresa fija, solo varía seed y año
    # ------------------------------------------------------------------

    def __init__(self, seed: int = 42, año_base: int = 2025) -> None:
        super().__init__(
            nombre_empresa="Sabores de la Abuela S.A.S.",
            nit="901.234.567-1",
            ciudad="Bogotá",
            sector="restaurantes_colombia",
            año_base=año_base,
            ingreso_base_mensual=45_000_000.0,
            seed=seed,
        )

    # ------------------------------------------------------------------
    # Anomalía garantizada: siempre hay un cierre / quincena negativa
    # ------------------------------------------------------------------

    def _sortear_anomalias(self) -> list[_Anomalia]:
        """
        Garantiza exactamente una anomalía negativa en temporada baja
        (simula cierre temporal o quincena sin ventas). Con probabilidad
        60 % agrega un segundo choque de costos en un mes distinto.
        """
        mes_cierre = int(self.rng.choice(self._MESES_ELEGIBLES_CIERRE))
        causa_cierre = str(self.rng.choice(self._CAUSAS_CIERRE))
        # Caída de 32–48 % del ingreso ese mes
        magnitud_cierre = float(self.rng.uniform(0.32, 0.48))

        anomalias: list[_Anomalia] = [
            _Anomalia(
                mes=mes_cierre,
                tipo="ingreso_bajo",
                magnitud=magnitud_cierre,
                descripcion=causa_cierre,
            )
        ]

        if float(self.rng.random()) < 0.60:
            otros_meses = [m for m in range(1, 13) if m != mes_cierre]
            mes_gasto = int(self.rng.choice(otros_meses))
            anomalias.append(
                _Anomalia(
                    mes=mes_gasto,
                    tipo="gasto_extra",
                    magnitud=float(self.rng.uniform(0.06, 0.14)),
                    descripcion=str(self.rng.choice(self._CAUSAS_GASTO_EXTRA)),
                )
            )

        return anomalias

    # ------------------------------------------------------------------
    # Ingresos: cada canal con su propia curva de estacionalidad y tendencia
    # ------------------------------------------------------------------

    def _ingresos_mes(self, mes: int) -> dict:
        base = self.ingreso_base_mensual

        # Salón: estacionalidad general + 7 % crecimiento anual
        salon = self.aplicar_tendencia(mes, base * self._PROP_SALON,
                                       self._CRECIMIENTO_ANUAL)
        salon = self.aplicar_estacionalidad(mes, salon)
        salon = self.agregar_ruido(salon, varianza_pct=0.04)

        # Domicilios: lluvias y frío de Bogotá + 15 % crecimiento (tendencia delivery)
        dom = self.aplicar_tendencia(mes, base * self._PROP_DOMICILIOS,
                                     self._CRECIMIENTO_DOMICILIOS)
        dom *= self._ESTAC_DOMICILIOS[mes]
        dom = self.agregar_ruido(dom, varianza_pct=0.07)

        # Eventos: muy volátil, altísima varianza por naturaleza discreta
        evt = self.aplicar_tendencia(mes, base * self._PROP_EVENTOS,
                                     self._CRECIMIENTO_EVENTOS)
        evt *= self._ESTAC_EVENTOS[mes]
        evt = self.agregar_ruido(evt, varianza_pct=0.13)

        total_bruto = salon + dom + evt

        # Anomalía de ingreso: escalar todos los canales proporcionalmente
        anomalia = self._anomalia_del_mes(mes)
        if anomalia and anomalia.tipo == "ingreso_bajo":
            factor = 1.0 - anomalia.magnitud
        elif anomalia and anomalia.tipo == "ingreso_alto":
            factor = 1.0 + anomalia.magnitud
        else:
            factor = 1.0

        salon *= factor
        dom   *= factor
        evt   *= factor
        total  = salon + dom + evt

        return {
            "categorias": [
                {"nombre": "Ventas en restaurante", "valor": round(salon, 2)},
                {"nombre": "Domicilios",             "valor": round(dom,   2)},
                {"nombre": "Eventos y reservas",     "valor": round(evt,   2)},
            ],
            "total": round(total, 2),
        }

    # ------------------------------------------------------------------
    # Gastos: específicos para restaurante bogotano
    # ------------------------------------------------------------------

    def _gastos_mes(self, mes: int, total_ingresos: float) -> dict:
        p = self._GASTOS_PROPORCIONES

        # --- Nómina ---
        # Junio: prima de servicios (obligatoria, Colombia)
        # Diciembre: prima navideña + ajuste salarial fin de año
        nomina_base = total_ingresos * p["nomina"]
        if mes == 12:
            nomina_base *= 1.22
        elif mes == 6:
            nomina_base *= 1.08
        nomina = self.agregar_ruido(nomina_base, varianza_pct=0.02)

        # --- Proveedores / insumos ---
        # Compras anticipadas antes de picos (abr y dic); menor compra en ene-feb
        prov_base = total_ingresos * p["proveedores"]
        if mes in (4, 12):
            prov_base *= 1.12   # stock-up previo al pico
        elif mes in (1, 2):
            prov_base *= 0.88   # baja demanda → menos compras
        proveedores = self.agregar_ruido(prov_base, varianza_pct=0.08)

        # --- Arriendo ---
        arriendo = self._arriendo_fijo   # 3 600 000 COP/mes (fijo)

        # --- Servicios públicos ---
        # Gas: Bogotá es frío todo el año pero especialmente jun-ago → más consumo
        # Electricidad y agua: suben en temporada alta (abr-may, dic)
        svc_base = total_ingresos * p["servicios"]
        if mes in (6, 7, 8):          # temporada fría → más gas
            svc_base *= 1.26
        elif mes in (4, 5, 12):       # temporada alta → más electricidad y agua
            svc_base *= 1.18
        elif mes in (1, 2):           # baja ocupación → menos consumo
            svc_base *= 0.84
        servicios = self.agregar_ruido(svc_base, varianza_pct=0.06)

        # --- Otros (admin, marketing, consumibles, imprevistos menores) ---
        otros_base = total_ingresos * p["otros"]
        if mes in (11, 12):
            otros_base *= 1.22   # publicidad navideña + material decorativo
        otros = self.agregar_ruido(otros_base, varianza_pct=0.11)

        # Choque de costos (anomalía tipo gasto_extra) → engrosa "otros"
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
