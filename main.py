"""
finpyme-mock-generator — orquestador principal
══════════════════════════════════════════════
Genera 12 meses de datos financieros simulados para tres PyMEs colombianas
y los exporta en JSON individual, CSV resumen y archivo consolidado.

Empresas disponibles
    restaurante   → Sabores de la Abuela S.A.S. (Bogotá)
    distribuidora → Distribuidora El Progreso S.A.S. (Medellín)
    clinica       → Clínica Estética Vitalia S.A.S. (Cali)

Uso
    python main.py                           # todas las empresas, año 2025
    python main.py --empresa restaurante     # solo una empresa
    python main.py --año 2026 --seed 7       # año / semilla distintos
    python main.py --output datos/           # directorio de salida propio
"""

import argparse
import json
import time
import unicodedata
from datetime import datetime
from pathlib import Path

import pandas as pd

from generators.restaurante import RestauranteGenerator
from generators.distribuidora import DistribuidoraGenerator
from generators.clinica import ClinicaGenerator

# ── Registro de generadores ───────────────────────────────────────────────────
GENERADORES: dict[str, type] = {
    "restaurante":   RestauranteGenerator,
    "distribuidora": DistribuidoraGenerator,
    "clinica":       ClinicaGenerator,
}

# Anchura del cuadro de resumen en consola
_W = 68


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Genera datos financieros simulados para PyMEs colombianas.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "--empresa",
        choices=list(GENERADORES),
        default=None,
        metavar="TIPO",
        help=(
            f"Generar solo una empresa "
            f"({' | '.join(GENERADORES)}). "
            "Omitir para generarlas todas."
        ),
    )
    p.add_argument(
        "--año",  type=int, default=2025,
        help="Año fiscal a simular (default: 2025)",
    )
    p.add_argument(
        "--seed", type=int, default=42,
        help="Semilla aleatoria (default: 42)",
    )
    p.add_argument(
        "--output", type=Path, default=Path("output"),
        help="Directorio de salida (default: output/)",
    )
    return p.parse_args()


# ─────────────────────────────────────────────────────────────────────────────
# Exportación CSV (desde meses ya calculados — misma fuente que el JSON)
# ─────────────────────────────────────────────────────────────────────────────

def _slug(texto: str) -> str:
    """Convierte texto con tildes/espacios en clave snake_case ASCII."""
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return sin_tildes.lower().replace(" ", "_").replace("-", "_")


def _exportar_csv(gen, meses: list[dict], path: Path) -> Path:
    """
    Genera el CSV de resumen mensual a partir de `meses` ya calculados.
    Usando los mismos datos que el JSON se garantiza coherencia total
    entre ambos archivos de salida.
    """
    rows = []
    for m in meses:
        row: dict = {
            "periodo":        m["periodo"],
            "nombre_empresa": gen.nombre_empresa,
            "nit":            gen.nit,
            "ciudad":         gen.ciudad,
            "sector":         gen.sector,
        }

        # Ingresos por categoría (nombres normalizados a ASCII snake_case)
        for cat in m["ingresos"]["categorias"]:
            row[f"ingreso_{_slug(cat['nombre'])}"] = cat["valor"]
        row["ingresos_total"] = m["ingresos"]["total"]

        # Gastos (ya tienen claves tipo snake_case desde el generador)
        for k, v in m["gastos"].items():
            row[f"gasto_{k}"] = v

        row["utilidad_neta"] = m["utilidad_neta"]
        row["margen_pct"]    = m["margen_pct"]

        # Marcar meses con anomalía
        a = m.get("_anomalia")
        row["anomalia_tipo"]        = a["tipo"]            if a else ""
        row["anomalia_magnitud_pct"] = a["magnitud_pct"]   if a else ""
        row["anomalia_descripcion"]  = a["descripcion"]    if a else ""

        rows.append(row)

    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
    return path


# ─────────────────────────────────────────────────────────────────────────────
# Resumen en consola
# ─────────────────────────────────────────────────────────────────────────────

def _fila(label: str, valor: str, w: int = _W) -> str:
    contenido = f"  {label:<27}{valor}"
    return f"│{contenido:<{w}}│"


def _imprimir_resumen(gen, meses: list[dict]) -> None:
    total_ing  = sum(m["ingresos"]["total"] for m in meses)
    total_gas  = sum(m["gastos"]["total"]   for m in meses)
    total_util = sum(m["utilidad_neta"]      for m in meses)
    margen_a   = total_util / total_ing * 100 if total_ing else 0.0
    margen_pm  = sum(m["margen_pct"] for m in meses) / len(meses)

    mes_max = max(meses, key=lambda m: m["utilidad_neta"])
    mes_min = min(meses, key=lambda m: m["utilidad_neta"])

    W = _W
    hdr_empresa = f"  {gen.nombre_empresa}  ·  {gen.ciudad}  ·  NIT {gen.nit}"

    print(f"\n┌{'─'*W}┐")
    print(f"│  {gen.tipo.upper():<{W-2}}│")

    # La línea de empresa puede ser larga — recortamos si excede W
    if len(hdr_empresa) > W:
        hdr_empresa = hdr_empresa[:W-3] + "..."
    print(f"│{hdr_empresa:<{W}}│")

    print(f"├{'─'*W}┤")
    print(_fila("Ingresos anuales:",    f"${total_ing:>21,.0f} COP"))
    print(_fila("Gastos anuales:",      f"${total_gas:>21,.0f} COP"))
    print(_fila("Utilidad anual:",      f"${total_util:>21,.0f} COP"))
    print(_fila("Margen neto anual:",   f"{margen_a:>21.1f} %"))
    print(_fila("Margen mensual prom:", f"{margen_pm:>21.1f} %"))

    print(f"├{'─'*W}┤")

    # Mejor mes
    bm = mes_max
    print(_fila(
        f"  Mejor  {bm['periodo']}:",
        f"${bm['utilidad_neta']:>14,.0f} COP  ({bm['margen_pct']:.1f}%)",
    ))

    # Peor mes
    pm = mes_min
    print(_fila(
        f"  Peor   {pm['periodo']}:",
        f"${pm['utilidad_neta']:>14,.0f} COP  ({pm['margen_pct']:.1f}%)",
    ))

    # Anomalías
    anomalias = [m for m in meses if "_anomalia" in m]
    if anomalias:
        print(f"├{'─'*W}┤")
        print(f"│  {'Eventos simulados:':<{W-2}}│")
        for m in anomalias:
            a   = m["_anomalia"]
            sgn = "+" if a["tipo"] in ("ingreso_alto", "contratacion_temporal") else "-"
            tag = f"  {m['periodo']}  {a['tipo']}  ({sgn}{a['magnitud_pct']:.0f}%)"
            espacio = W - len(tag) - 3
            desc = a["descripcion"][:espacio] if espacio > 0 else ""
            print(f"│{tag}  {desc:<{max(0, espacio)}}│")

    print(f"└{'─'*W}┘")


# ─────────────────────────────────────────────────────────────────────────────
# Análisis IA — construcción del prompt para Claude API
# ─────────────────────────────────────────────────────────────────────────────

def _mes_mas_interesante(meses: list[dict]) -> int:
    """Elige el índice del mes más relevante para el análisis IA.
    Prioridad: primer mes con anomalía → mes de menor margen.
    """
    for i, m in enumerate(meses):
        if "_anomalia" in m:
            return i
    return min(range(len(meses)), key=lambda i: meses[i]["margen_pct"])


def _preparar_datos_mes(gen, meses: list[dict], mes_idx: int) -> dict:
    """Construye el diccionario datos_empresa para generar_analisis_ia."""
    inicio = max(0, mes_idx - 2)
    return {
        "empresa": {
            "nombre": gen.nombre_empresa,
            "nit":    gen.nit,
            "ciudad": gen.ciudad,
            "sector": gen.sector,
        },
        "mes_actual":   meses[mes_idx],
        "mes_anterior": meses[mes_idx - 1] if mes_idx > 0 else None,
        "tendencia":    meses[inicio : mes_idx + 1],
    }


def generar_analisis_ia(datos_empresa: dict) -> str:
    """
    Construye el prompt para análisis con Claude API.

    Incluye:
      - KPIs del mes actual y comparativo con el mes anterior
      - Composición detallada de gastos
      - Tendencia de los últimos 3 meses
      - Evento / anomalía detectado en el mes analizado (si existe)
      - Instrucción JSON estructurada con criterios de alerta

    No realiza ninguna llamada a la API.
    Temperatura recomendada: 0.3
    """
    emp  = datos_empresa["empresa"]
    act  = datos_empresa["mes_actual"]
    ant  = datos_empresa["mes_anterior"]
    tend = datos_empresa["tendencia"]

    SEP  = "═" * 56
    LINE = "─" * 56

    # ── Rol / sistema ────────────────────────────────────────────────
    bloque_rol = (
        "Eres un asesor financiero para pequeñas y medianas empresas colombianas.\n"
        "Analiza los datos financieros del mes indicado y genera un diagnóstico\n"
        "en español sencillo, orientado al dueño del negocio (no a un contador)."
    )

    # ── Empresa ──────────────────────────────────────────────────────
    bloque_empresa = (
        f"EMPRESA\n{LINE}\n"
        f"Nombre:  {emp['nombre']}\n"
        f"Ciudad:  {emp['ciudad']}\n"
        f"Sector:  {emp['sector']}\n"
        f"NIT:     {emp['nit']}"
    )

    # ── Ingresos del mes actual ───────────────────────────────────────
    ing      = act["ingresos"]
    cats_txt = "\n".join(
        f"    · {c['nombre']:<34} ${c['valor']:>13,.0f} COP"
        for c in ing["categorias"]
    )
    bloque_mes = (
        f"MES ACTUAL — {act['periodo']}\n{LINE}\n"
        f"Ingresos totales:  ${ing['total']:>15,.0f} COP\n"
        f"{cats_txt}\n"
        f"Gastos totales:    ${act['gastos']['total']:>15,.0f} COP\n"
        f"Utilidad neta:     ${act['utilidad_neta']:>15,.0f} COP\n"
        f"Margen neto:       {act['margen_pct']:>13.1f} %"
    )

    # ── Composición de gastos ────────────────────────────────────────
    gt          = act["gastos"]["total"]
    gasto_items = {
        k: v for k, v in act["gastos"].items()
        if k != "total" and isinstance(v, (int, float))
    }
    gas_txt = "\n".join(
        f"  {k.replace('_', ' ').capitalize():<36} "
        f"${v:>13,.0f} COP  ({v / gt * 100:>5.1f} %)"
        for k, v in gasto_items.items()
    )
    bloque_gastos = f"COMPOSICIÓN DE GASTOS — {act['periodo']}\n{LINE}\n{gas_txt}"

    # ── Comparativo mes anterior ─────────────────────────────────────
    if ant:
        def _var(a: float, b: float) -> float:
            return (b - a) / abs(a) * 100 if a else 0.0

        vi = _var(ant["ingresos"]["total"], ing["total"])
        vg = _var(ant["gastos"]["total"],   act["gastos"]["total"])
        vu = _var(ant["utilidad_neta"],      act["utilidad_neta"])
        dm = act["margen_pct"] - ant["margen_pct"]

        bloque_ant = (
            f"COMPARATIVO CON MES ANTERIOR — {ant['periodo']}\n{LINE}\n"
            f"  Ingresos:  {vi:+.1f} %"
            f"  (${ant['ingresos']['total']:,.0f} → ${ing['total']:,.0f} COP)\n"
            f"  Gastos:    {vg:+.1f} %"
            f"  (${ant['gastos']['total']:,.0f} → ${act['gastos']['total']:,.0f} COP)\n"
            f"  Utilidad:  {vu:+.1f} %\n"
            f"  Margen:    {ant['margen_pct']:.1f} % → {act['margen_pct']:.1f} %"
            f"  ({dm:+.1f} pp)"
        )
    else:
        bloque_ant = (
            f"COMPARATIVO CON MES ANTERIOR\n{LINE}\n"
            "  No disponible (primer mes del período)"
        )

    # ── Tendencia últimos N meses ────────────────────────────────────
    tend_lines = []
    for i, m in enumerate(tend):
        flecha = (
            " " if i == 0
            else "↑" if m["ingresos"]["total"] >= tend[i - 1]["ingresos"]["total"]
            else "↓"
        )
        tend_lines.append(
            f"  {m['periodo']}  "
            f"Ingresos ${m['ingresos']['total']:>13,.0f} COP  "
            f"Margen {m['margen_pct']:>5.1f} %  {flecha}"
        )
    bloque_tend = (
        f"TENDENCIA — ÚLTIMOS {len(tend)} MESES\n{LINE}\n"
        + "\n".join(tend_lines)
    )

    # ── Evento / anomalía ────────────────────────────────────────────
    anomalia = act.get("_anomalia")
    if anomalia:
        sgn = "+" if anomalia["tipo"] in ("ingreso_alto", "contratacion_temporal") else "−"
        bloque_evento = (
            f"EVENTO DETECTADO EN ESTE MES\n{LINE}\n"
            f"  Tipo:        {anomalia['tipo']}\n"
            f"  Magnitud:    {sgn}{anomalia['magnitud_pct']:.0f} %\n"
            f"  Descripción: {anomalia['descripcion']}"
        )
    else:
        bloque_evento = None

    # ── Instrucción ──────────────────────────────────────────────────
    json_schema = (
        "{\n"
        '  "resumen": "2-3 oraciones en español simple para el dueño",\n'
        '  "alertas": [\n'
        '    { "tipo": "warning|danger|success", "mensaje": "descripción corta" }\n'
        "  ],\n"
        '  "recomendacion_principal": "1 oración accionable y específica"\n'
        "}"
    )
    bloque_instruccion = (
        f"INSTRUCCIÓN\n{LINE}\n"
        "Responde ÚNICAMENTE con el siguiente JSON válido\n"
        "(sin texto adicional, sin bloques ```json, sin explicaciones):\n\n"
        f"{json_schema}\n\n"
        "Criterios para las alertas:\n"
        '  "danger"  → situación crítica  (margen < 20 % o gastos > 80 % ingresos)\n'
        '  "warning" → requiere atención  (margen 20-30 % o variación > 20 % MoM)\n'
        '  "success" → resultado positivo a destacar\n\n'
        "Temperatura recomendada: 0.3"
    )

    # ── Ensamblar ────────────────────────────────────────────────────
    bloques = [
        bloque_rol,
        bloque_empresa,
        bloque_mes,
        bloque_gastos,
        bloque_ant,
        bloque_tend,
    ]
    if bloque_evento:
        bloques.append(bloque_evento)
    bloques.append(bloque_instruccion)

    return f"\n{SEP}\n".join(bloques)


# ─────────────────────────────────────────────────────────────────────────────
# Archivo consolidado
# ─────────────────────────────────────────────────────────────────────────────

def _exportar_combinado(
    resultados: list[tuple],
    output_dir: Path,
    año: int,
) -> Path:
    """
    Consolida las tres empresas en output/todas_las_empresas.json.
    Incluye una sección de comparativa cross-empresa para facilitar
    el análisis por modelos de IA o dashboards.
    """
    bloques = []
    for gen, meses in resultados:
        total_ing  = sum(m["ingresos"]["total"] for m in meses)
        total_gas  = sum(m["gastos"]["total"]   for m in meses)
        total_util = sum(m["utilidad_neta"]      for m in meses)
        bloques.append({
            "empresa": {
                "nombre": gen.nombre_empresa,
                "nit":    gen.nit,
                "ciudad": gen.ciudad,
                "sector": gen.sector,
                "tipo":   gen.tipo,
            },
            "resumen_anual": {
                "total_ingresos":  round(total_ing,  2),
                "total_gastos":    round(total_gas,  2),
                "utilidad_anual":  round(total_util, 2),
                "margen_neto_pct": round(
                    total_util / total_ing * 100, 2
                ) if total_ing else 0.0,
            },
            "anomalias_año": [
                {
                    "mes":          a.mes,
                    "tipo":         a.tipo,
                    "magnitud_pct": round(a.magnitud * 100, 1),
                    "descripcion":  a.descripcion,
                }
                for a in gen._anomalias
            ],
            "meses": meses,
        })

    # Comparativa rápida (útil como contexto para LLMs o análisis automatizado)
    ingresos = {b["empresa"]["tipo"]: b["resumen_anual"]["total_ingresos"]
                for b in bloques}
    margenes  = {b["empresa"]["tipo"]: b["resumen_anual"]["margen_neto_pct"]
                 for b in bloques}

    payload = {
        "generado_en":    datetime.now().isoformat(timespec="seconds"),
        "año_base":       año,
        "total_empresas": len(bloques),
        "comparativa": {
            "empresa_mayor_ingreso":  max(ingresos, key=ingresos.get),
            "empresa_mayor_margen":   max(margenes, key=margenes.get),
            "empresa_menor_margen":   min(margenes, key=margenes.get),
            "ingresos_combinados":    round(sum(ingresos.values()), 2),
            "por_empresa": {
                tipo: {
                    "ingresos_anuales":  round(ingresos[tipo], 2),
                    "margen_neto_pct":   round(margenes[tipo], 2),
                }
                for tipo in ingresos
            },
        },
        "empresas": bloques,
    }

    path = output_dir / "todas_las_empresas.json"
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    return path


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline por empresa
# ─────────────────────────────────────────────────────────────────────────────

def _pipeline(
    tipo: str,
    año: int,
    seed: int,
    output_dir: Path,
) -> tuple:
    """
    Instancia el generador, genera los 12 meses UNA sola vez y exporta
    JSON + CSV usando exactamente los mismos datos.

    Estrategia de coherencia:
        1. exportar_json() genera los datos internamente y guarda el JSON.
        2. Se lee el JSON guardado para obtener `meses` (fuente única de verdad).
        3. El CSV se construye desde esos mismos `meses` → JSON ≡ CSV.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    gen = GENERADORES[tipo](seed=seed, año_base=año)

    # 1 ── JSON individual (genera datos + guarda)
    p_json = gen.exportar_json(output_dir / f"{tipo}_2025.json")

    # 2 ── Leer meses desde el JSON guardado (fuente única)
    raw   = json.loads(p_json.read_text(encoding="utf-8"))
    meses = raw["meses"]

    # 3 ── CSV desde los mismos meses
    p_csv = _exportar_csv(gen, meses, output_dir / f"{tipo}_resumen.csv")

    print(f"  ✓ JSON  → {p_json}")
    print(f"  ✓ CSV   → {p_csv}")

    return gen, meses


# ─────────────────────────────────────────────────────────────────────────────
# Punto de entrada
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    args  = _parse_args()
    tipos = [args.empresa] if args.empresa else list(GENERADORES)
    t0    = time.perf_counter()

    print(f"\n{'═'*(_W+2)}")
    print(f"  finpyme-mock-generator")
    print(f"  Año {args.año}  ·  seed {args.seed}  ·  empresas: {', '.join(tipos)}")
    print(f"  Salida: {args.output.resolve()}")
    print(f"{'═'*(_W+2)}\n")

    resultados: list[tuple] = []

    for tipo in tipos:
        print(f"[{tipo}] Generando...")
        gen, meses = _pipeline(tipo, args.año, args.seed, args.output)
        resultados.append((gen, meses))
        _imprimir_resumen(gen, meses)

        # Prompt de análisis IA para el mes más representativo de esta empresa
        mes_idx = _mes_mas_interesante(meses)
        prompt  = generar_analisis_ia(_preparar_datos_mes(gen, meses, mes_idx))
        periodo = meses[mes_idx]["periodo"]
        print(f"\n{'─' * (_W + 2)}")
        print(f"  Prompt IA — {gen.nombre_empresa}  ·  {periodo}")
        print(f"{'─' * (_W + 2)}")
        print(prompt)

    # ── Archivo consolidado y comparativa solo cuando se generan todas ──
    todas = len(resultados) == len(GENERADORES)
    if todas:
        p_comb = _exportar_combinado(resultados, args.output, args.año)
        print(f"\n  ✓ COMBINADO → {p_comb}")

        # Comparativa en consola
        print(f"\n{'─'*(_W+2)}")
        print(f"  Comparativa {args.año}")
        print(f"{'─'*(_W+2)}")
        print(f"  {'Empresa':<34}  {'Ingresos anuales':>17}  "
              f"{'Utilidad':>14}  {'Margen':>7}")
        print(f"  {'─'*33}  {'─'*17}  {'─'*14}  {'─'*7}")
        for gen, meses in resultados:
            ti = sum(m["ingresos"]["total"] for m in meses)
            tu = sum(m["utilidad_neta"]      for m in meses)
            mg = tu / ti * 100 if ti else 0.0
            nombre = gen.nombre_empresa
            if len(nombre) > 33:
                nombre = nombre[:30] + "..."
            print(f"  {nombre:<34}  ${ti:>16,.0f}  "
                  f"${tu:>12,.0f}  {mg:>6.1f}%")

    elapsed = time.perf_counter() - t0
    n_arch  = len(resultados) * 2 + (1 if todas else 0)

    print(f"\n{'═'*(_W+2)}")
    print(f"  {len(resultados)} empresa(s)  ·  {n_arch} archivo(s)  ·  {elapsed:.2f}s")
    print(f"  Directorio: {args.output.resolve()}")
    print(f"{'═'*(_W+2)}\n")


if __name__ == "__main__":
    main()
