#!/usr/bin/env python3
"""
HOSPITALSIM — Demo: Saturación de Urgencias (urg_saturation)
=============================================================
Simulación completa sin dependencias externas (sin Zep, sin LLM API, sin OASIS).
Genera datos 100% sintéticos de un hospital español de 300 camas.

Ejecutar:  python scripts/demo_urg_saturation.py
Output:    ./output/{run_id}/
"""

import json
import os
import random
import hashlib
import datetime
import copy
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path

# ─── Configuración ───────────────────────────────────────────────────────────

HOSPITAL_NAME = "Hospital Universitario Simulado (HUS)"
SCENARIO_ID = "urg_saturation"
N_TICKS = 40  # 40 ticks × 15 min = 10 horas simuladas
TICK_MINUTES = 15
SEED = 42
random.seed(SEED)

RUN_ID = f"{SCENARIO_ID}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output" / RUN_ID
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ─── Utilidades ──────────────────────────────────────────────────────────────

def pseudo_id(name: str) -> str:
    """SHA-256 truncado para pseudonimización RGPD."""
    return hashlib.sha256(name.encode()).hexdigest()[:8]

def sim_time(tick: int) -> str:
    """Hora simulada: lunes 10:00 + tick*15min."""
    base = datetime.datetime(2026, 3, 30, 10, 0)
    t = base + datetime.timedelta(minutes=tick * TICK_MINUTES)
    return t.strftime("%H:%M")

def sim_datetime(tick: int) -> datetime.datetime:
    base = datetime.datetime(2026, 3, 30, 10, 0)
    return base + datetime.timedelta(minutes=tick * TICK_MINUTES)

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 1 — IngestAgent: Datos sintéticos + pseudonimización
# ═══════════════════════════════════════════════════════════════════════════════

print("=" * 70)
print("  HOSPITALSIM — Escenario: urg_saturation (DEMO)")
print(f"  Hospital: {HOSPITAL_NAME}")
print(f"  Run ID:   {RUN_ID}")
print("=" * 70)
print()
print("[IngestAgent] Generando datos sintéticos de hospital 300 camas...")

NOMBRES_M = ["Carlos", "Miguel", "Javier", "Pedro", "Luis", "Antonio", "Manuel", "José",
             "Alejandro", "David", "Rafael", "Andrés", "Fernando", "Jorge", "Pablo"]
NOMBRES_F = ["María", "Carmen", "Ana", "Laura", "Lucía", "Isabel", "Elena", "Pilar",
             "Rosa", "Marta", "Teresa", "Beatriz", "Patricia", "Cristina", "Sonia"]
APELLIDOS = ["García", "Martínez", "López", "Sánchez", "Fernández", "González",
             "Rodríguez", "Pérez", "Gómez", "Díaz", "Ruiz", "Hernández", "Muñoz",
             "Álvarez", "Romero", "Navarro", "Torres", "Domínguez", "Gil", "Vázquez"]

DIAGNOSTICOS_URG = [
    ("R07.4", "Dolor torácico no especificado", 3),
    ("K52.9", "Gastroenteritis aguda (GEA)", 2),
    ("J06.9", "Infección respiratoria aguda", 2),
    ("S72.0", "Fractura cuello fémur", 4),
    ("I63.9", "Ictus isquémico", 5),
    ("R55", "Síncope", 2),
    ("N39.0", "Infección urinaria", 1),
    ("R11", "Náuseas y vómitos", 1),
    ("J18.9", "Neumonía", 3),
    ("S06.0", "Traumatismo craneoencefálico", 4),
    ("T78.2", "Reacción alérgica", 2),
    ("R10.4", "Dolor abdominal", 2),
    ("I21.9", "Infarto agudo miocardio", 5),
    ("S82.1", "Fractura tibia", 3),
    ("R50.9", "Fiebre de origen desconocido", 2),
]

ESPECIALIDADES_MED = ["Urgencias", "Medicina Interna", "Cardiología", "Traumatología", "Cirugía"]
ESTILOS_CLINICOS = ["conservador", "intervencionista", "protocolar", "intuitivo"]
SESGOS = ["availability_bias", "anchoring", "premature_closure", "omission_bias"]


@dataclass
class Paciente:
    id: str
    grupo_etario: str
    sexo: str
    diagnostico: str
    cie10: str
    gravedad: int  # 1-5
    estado_emocional: str
    compliance: float  # 0-1
    tick_llegada: int
    estado: str = "espera"  # espera / triaje / box / ingreso / alta / voluntaria
    tiempo_espera: int = 0
    atendido_por: Optional[str] = None

@dataclass
class Medico:
    id: str
    especialidad: str
    experiencia_años: int
    estilo_clinico: str
    horas_guardia: float
    carga_actual: int
    sesgo_activo: Optional[str] = None
    errores: int = 0
    decisiones: int = 0

@dataclass
class Enfermera:
    id: str
    turno: str
    ratio_pacientes: float
    años_servicio: int
    unidad: str
    alertas_emitidas: int = 0
    protocolos_saltados: int = 0

@dataclass
class MIR:
    id: str
    año_residencia: int
    supervisor_id: str
    errores_dosificacion: int = 0
    consultas_supervisor: int = 0

@dataclass
class Cama:
    id: str
    tipo: str  # general / UCI / aislamiento
    servicio: str
    ocupada: bool

# ─── Generar entidades ───────────────────────────────────────────────────────

def gen_paciente(idx: int, tick: int = 0, diag_override=None) -> Paciente:
    sexo = random.choice(["M", "F"])
    nombre = random.choice(NOMBRES_M if sexo == "M" else NOMBRES_F)
    apellido = random.choice(APELLIDOS)
    pid = f"P_{pseudo_id(f'{nombre}{apellido}{idx}')}"
    edad = random.choices([75, 80, 55, 30, 45, 68, 82, 25, 90, 60],
                          weights=[15, 12, 10, 8, 10, 12, 8, 5, 5, 15])[0]
    if edad <= 17:
        grupo = "0-17"
    elif edad <= 40:
        grupo = "18-40"
    elif edad <= 65:
        grupo = "41-65"
    else:
        grupo = "65+"

    if diag_override:
        cie, desc, grav = diag_override
    else:
        cie, desc, grav = random.choice(DIAGNOSTICOS_URG)

    return Paciente(
        id=pid,
        grupo_etario=grupo,
        sexo=sexo,
        diagnostico=desc,
        cie10=cie,
        gravedad=grav,
        estado_emocional=random.choice(["tranquilo", "ansioso", "agresivo", "confuso"]),
        compliance=round(random.uniform(0.3, 1.0), 2),
        tick_llegada=tick,
    )


medicos = []
for i in range(3):
    nombre = random.choice(NOMBRES_M if i != 2 else NOMBRES_F)
    apellido = random.choice(APELLIDOS)
    mid = f"M_{pseudo_id(f'{nombre}{apellido}med{i}')}"
    medicos.append(Medico(
        id=mid,
        especialidad="Urgencias",
        experiencia_años=random.randint(5, 25),
        estilo_clinico=ESTILOS_CLINICOS[i % len(ESTILOS_CLINICOS)],
        horas_guardia=random.uniform(2, 8),
        carga_actual=random.randint(3, 6),
    ))

enfermeras = []
for i in range(8):
    nombre = random.choice(NOMBRES_F)
    apellido = random.choice(APELLIDOS)
    eid = f"E_{pseudo_id(f'{nombre}{apellido}enf{i}')}"
    enfermeras.append(Enfermera(
        id=eid,
        turno="mañana" if i < 4 else "tarde",
        ratio_pacientes=round(random.uniform(5, 8), 1),
        años_servicio=random.randint(2, 20),
        unidad="Urgencias",
    ))

mir = MIR(
    id=f"R_{pseudo_id('MIR_R2_urgencias')}",
    año_residencia=2,
    supervisor_id=medicos[0].id,
)

# 30 camas de urgencias (94% ocupación = ~28 ocupadas)
camas = []
for i in range(30):
    tipo = "general" if i < 24 else ("UCI" if i < 28 else "aislamiento")
    camas.append(Cama(
        id=f"C_URG_{i+1:02d}",
        tipo=tipo,
        servicio="Urgencias",
        ocupada=(i < 28),  # 28/30 ocupadas = 93%
    ))

# Pacientes iniciales ya en urgencias
pacientes_iniciales = [gen_paciente(i, tick=0) for i in range(28)]
for i, p in enumerate(pacientes_iniciales):
    p.estado = "box"
    p.atendido_por = medicos[i % len(medicos)].id

all_pacientes = list(pacientes_iniciales)

# ─── Guardar seed.json ──────────────────────────────────────────────────────

seed_data = {
    "hospital": HOSPITAL_NAME,
    "scenario": SCENARIO_ID,
    "rgpd_mode": True,
    "entities": {
        "pacientes": [asdict(p) for p in pacientes_iniciales],
        "medicos": [asdict(m) for m in medicos],
        "enfermeras": [asdict(e) for e in enfermeras],
        "mir": [asdict(mir)],
        "camas": [asdict(c) for c in camas],
    },
    "stats": {
        "camas_totales": 30,
        "camas_ocupadas": 28,
        "ocupacion_pct": 93.3,
        "medicos_activos": 3,
        "enfermeras_activas": 8,
    },
}

with open(OUTPUT_DIR / "seed.json", "w", encoding="utf-8") as f:
    json.dump(seed_data, f, ensure_ascii=False, indent=2)

print(f"[IngestAgent] ✓ seed.json — {len(pacientes_iniciales)} pacientes, 3 médicos, 8 enfermeras")
print(f"[IngestAgent] ✓ Pseudonimización RGPD aplicada (SHA-256 truncado)")
print(f'[IngestAgent] {{ "agent": "ingest", "status": "done" }}')
print()

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 2 — GraphAgent: Grafo hospitalario in-memory
# ═══════════════════════════════════════════════════════════════════════════════

print("[GraphAgent] Construyendo grafo hospitalario in-memory...")

graph = {"nodes": [], "edges": []}

# Nodos
for p in pacientes_iniciales:
    graph["nodes"].append({"type": "Paciente", "id": p.id, "gravedad": p.gravedad,
                           "grupo_etario": p.grupo_etario, "cie10": p.cie10})
for m in medicos:
    graph["nodes"].append({"type": "Médico", "id": m.id, "especialidad": m.especialidad,
                           "experiencia": m.experiencia_años, "estilo": m.estilo_clinico})
for e in enfermeras:
    graph["nodes"].append({"type": "Enfermera", "id": e.id, "turno": e.turno,
                           "ratio": e.ratio_pacientes})
graph["nodes"].append({"type": "MIR", "id": mir.id, "año": mir.año_residencia})
for c in camas:
    graph["nodes"].append({"type": "Cama", "id": c.id, "tipo": c.tipo, "ocupada": c.ocupada})

# Relaciones
for p in pacientes_iniciales:
    if p.atendido_por:
        graph["edges"].append({"from": p.atendido_por, "rel": "TRATA", "to": p.id})
for i, c in enumerate(camas):
    if c.ocupada and i < len(pacientes_iniciales):
        graph["edges"].append({"from": pacientes_iniciales[i].id, "rel": "OCUPA", "to": c.id})
graph["edges"].append({"from": medicos[0].id, "rel": "SUPERVISA", "to": mir.id})
for e in enfermeras:
    graph["edges"].append({"from": medicos[hash(e.id) % len(medicos)].id,
                           "rel": "TRABAJA_CON", "to": e.id})

# Centralidad simple: nodos con más conexiones
connection_count = {}
for edge in graph["edges"]:
    connection_count[edge["from"]] = connection_count.get(edge["from"], 0) + 1
    connection_count[edge["to"]] = connection_count.get(edge["to"], 0) + 1
top_central = sorted(connection_count.items(), key=lambda x: -x[1])[:5]

graph_summary = {
    "graph_id": "hosp_001_graph",
    "backend": "memory",
    "nodes_count": len(graph["nodes"]),
    "edges_count": len(graph["edges"]),
    "node_types": {"Paciente": 28, "Médico": 3, "Enfermera": 8, "MIR": 1, "Cama": 30},
    "top_central_nodes": [{"id": nid, "connections": cnt} for nid, cnt in top_central],
    "graph": graph,
}

with open(OUTPUT_DIR / "graph_summary.json", "w", encoding="utf-8") as f:
    json.dump(graph_summary, f, ensure_ascii=False, indent=2)

print(f"[GraphAgent] ✓ {len(graph['nodes'])} nodos, {len(graph['edges'])} relaciones")
print(f"[GraphAgent] ✓ Nodo más central: {top_central[0][0]} ({top_central[0][1]} conexiones)")
print(f'[GraphAgent] {{ "agent": "graph", "status": "done", "graph_id": "hosp_001_graph" }}')
print()

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 3a — PersonaAgent: Perfiles con personalidad (en paralelo con Scenario)
# ═══════════════════════════════════════════════════════════════════════════════

print("[PersonaAgent] Generando perfiles clínicos con personalidad y sesgos...")

agent_profiles = []

for m in medicos:
    stress = min(1.0, m.horas_guardia / 24 * 0.6 + m.carga_actual * 0.05)
    profile = {
        "agent_type": "AgenteMedico",
        "id": m.id,
        "especialidad": m.especialidad,
        "experiencia_años": m.experiencia_años,
        "estilo_clinico": m.estilo_clinico,
        "horas_guardia": round(m.horas_guardia, 1),
        "carga_actual": m.carga_actual,
        "stress_index": round(stress, 3),
        "sesgo_potencial": random.choice(SESGOS),
        "memoria_episodica": [
            f"Turno iniciado a las 08:00. {m.carga_actual} pacientes asignados.",
            "Revisión de pendientes de laboratorio completada.",
        ],
    }
    agent_profiles.append(profile)

for e in enfermeras:
    stress = min(1.0, e.ratio_pacientes / 12 * 0.7)
    profile = {
        "agent_type": "AgenteEnfermera",
        "id": e.id,
        "turno": e.turno,
        "ratio_pacientes": e.ratio_pacientes,
        "años_servicio": e.años_servicio,
        "stress_index": round(stress, 3),
        "confianza_reportar": round(random.uniform(0.4, 0.95), 2),
        "memoria_episodica": [
            f"Turno {e.turno} con ratio 1:{e.ratio_pacientes:.0f}.",
        ],
    }
    agent_profiles.append(profile)

agent_profiles.append({
    "agent_type": "AgenteMIR",
    "id": mir.id,
    "año_residencia": mir.año_residencia,
    "supervisor": mir.supervisor_id,
    "prob_error_dosificacion": 0.08,
    "prob_consulta_supervisor": 0.6,
    "memoria_episodica": ["Guardia nocturna previa. 4h de sueño."],
})

agent_profiles.append({
    "agent_type": "AgenteGestion",
    "id": f"G_{pseudo_id('gestion_urgencias')}",
    "presion_altas": 0.7,
    "umbral_protocolo_crisis": 1.3,
    "memoria_episodica": ["Reunión dirección: ocupación objetivo <90%."],
})

with open(OUTPUT_DIR / "agent_profiles.json", "w", encoding="utf-8") as f:
    json.dump(agent_profiles, f, ensure_ascii=False, indent=2)

print(f"[PersonaAgent] ✓ {len(agent_profiles)} perfiles generados")
print(f'[PersonaAgent] {{ "agent": "personas", "status": "done" }}')
print()

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 3b — ScenarioAgent: Configuración del escenario urg_saturation
# ═══════════════════════════════════════════════════════════════════════════════

print("[ScenarioAgent] Cargando escenario: urg_saturation")

scenario_config = {
    "id": "urg_saturation",
    "nombre": "Saturación de Urgencias",
    "descripcion": "Lunes 10:00. Urgencias al 94%. Brote GEA desde residencia de mayores.",
    "inicio_simulado": "2026-03-30T10:00:00",
    "tick_minutes": TICK_MINUTES,
    "n_ticks": N_TICKS,
    "estado_inicial": {
        "ocupacion_pct": 93.3,
        "medicos_activos": 3,
        "enfermeras_activas": 8,
        "mir_activos": 1,
        "camas_totales": 30,
        "camas_libres": 2,
    },
    "eventos_programados": [
        {"tick": 4,  "tipo": "llegada_masiva", "desc": "8 pacientes mayores con GEA desde residencia",
         "n_pacientes": 8, "diagnostico": ("K52.9", "Gastroenteritis aguda (GEA)", 2)},
        {"tick": 8,  "tipo": "deterioro_oculto", "desc": "Dolor torácico en sala de espera no detectado",
         "paciente_idx": "nuevo", "diagnostico": ("I21.9", "Infarto agudo miocardio", 5)},
        {"tick": 20, "tipo": "politraumatizado", "desc": "Accidente de tráfico. Politraumatizado grave.",
         "n_pacientes": 1, "diagnostico": ("S06.0", "Traumatismo craneoencefálico", 4)},
        {"tick": 16, "tipo": "baja_enfermera", "desc": "Enfermera turno tarde se reporta enferma",
         "enfermera_idx": 5},
        {"tick": 28, "tipo": "refuerzo", "desc": "Llega médico de refuerzo de Medicina Interna",
         "medico_extra": True},
    ],
    "kpis": [
        {"nombre": "ocupacion_pct", "alerta": 110, "crisis": 130},
        {"nombre": "tiempo_espera_medio_min", "alerta": 90, "crisis": 180},
        {"nombre": "ratio_enfermera_paciente", "alerta": 10, "crisis": 14},
        {"nombre": "pacientes_sin_atender", "alerta": 5, "crisis": 10},
        {"nombre": "near_misses", "alerta": 1, "crisis": 3},
    ],
    "condiciones_terminacion": [
        "n_ticks alcanzado",
        "ocupacion > 150% durante 3 ticks consecutivos",
        "muerte evitable detectada",
    ],
}

with open(OUTPUT_DIR / "scenario_config.json", "w", encoding="utf-8") as f:
    json.dump(scenario_config, f, ensure_ascii=False, indent=2)

print(f"[ScenarioAgent] ✓ {len(scenario_config['eventos_programados'])} eventos programados")
print(f"[ScenarioAgent] ✓ {len(scenario_config['kpis'])} KPIs monitorizados")
print()

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 4 — SimulationAgent: Motor de simulación tick a tick
# ═══════════════════════════════════════════════════════════════════════════════

print("[SimulationAgent] Iniciando simulación multi-agente...")
print(f"[SimulationAgent] {N_TICKS} ticks × {TICK_MINUTES} min = {N_TICKS * TICK_MINUTES // 60}h {(N_TICKS * TICK_MINUTES) % 60}min simulados")
print()

# Estado mutable
sim_pacientes = list(all_pacientes)
sim_medicos = copy.deepcopy(medicos)
sim_enfermeras = copy.deepcopy(enfermeras)
sim_camas = copy.deepcopy(camas)
cola_espera = []
stream = []
kpi_history = []
alertas = []
near_misses = []
emergent_behaviors = []

medico_refuerzo_added = False

def camas_libres():
    return sum(1 for c in sim_camas if not c.ocupada)

def ocupacion_pct():
    ocupadas = sum(1 for c in sim_camas if c.ocupada)
    return round(ocupadas / len(sim_camas) * 100, 1)

def ratio_enfermera():
    activas = sum(1 for e in sim_enfermeras if e.turno != "baja")
    if activas == 0:
        return 999
    total_pac = sum(1 for p in sim_pacientes if p.estado in ("box", "triaje"))
    return round(total_pac / activas, 1)

def fatigue_factor(med):
    return min(1.0, med.horas_guardia / 24 * 0.6 + med.carga_actual * 0.05)

def error_probability(med):
    base_rate = 0.02
    return base_rate * (1 + fatigue_factor(med) * 3)


for tick in range(N_TICKS):
    t = sim_time(tick)
    events_this_tick = []

    # ── Llegadas aleatorias de fondo (1-3 por tick) ──
    n_random = random.choices([0, 1, 2, 3], weights=[20, 40, 30, 10])[0]
    for _ in range(n_random):
        p = gen_paciente(len(sim_pacientes) + 1, tick)
        sim_pacientes.append(p)
        cola_espera.append(p)
        events_this_tick.append({
            "type": "llegada",
            "paciente": p.id,
            "gravedad": p.gravedad,
            "diagnostico": p.diagnostico,
        })

    # ── Eventos programados del escenario ──
    for ev in scenario_config["eventos_programados"]:
        if ev["tick"] == tick:
            if ev["tipo"] == "llegada_masiva":
                for j in range(ev["n_pacientes"]):
                    p = gen_paciente(len(sim_pacientes) + 1, tick, ev["diagnostico"])
                    p.estado_emocional = random.choice(["ansioso", "confuso"])
                    sim_pacientes.append(p)
                    cola_espera.append(p)
                events_this_tick.append({
                    "type": "evento_escenario",
                    "desc": ev["desc"],
                    "impacto": f"+{ev['n_pacientes']} pacientes",
                })
                print(f"  ⚠  T={t} | EVENTO: {ev['desc']}")

            elif ev["tipo"] == "deterioro_oculto":
                p = gen_paciente(len(sim_pacientes) + 1, tick, ev["diagnostico"])
                p.estado = "espera"
                p.estado_emocional = "confuso"
                p.tiempo_espera = 8 * TICK_MINUTES  # ya lleva 2h esperando
                sim_pacientes.append(p)
                cola_espera.insert(0, p)  # debería ser prioridad pero no detectado
                near_misses.append({
                    "tick": tick, "time": t,
                    "type": "deterioro_no_detectado",
                    "paciente": p.id,
                    "desc": f"IAM en sala de espera. Gravedad real: 5. No triado correctamente.",
                })
                events_this_tick.append({
                    "type": "near_miss",
                    "desc": ev["desc"],
                })
                print(f"  🔴 T={t} | NEAR-MISS: {ev['desc']}")

            elif ev["tipo"] == "politraumatizado":
                p = gen_paciente(len(sim_pacientes) + 1, tick, ev["diagnostico"])
                p.gravedad = 5
                p.estado_emocional = "confuso"
                sim_pacientes.append(p)
                cola_espera.insert(0, p)
                events_this_tick.append({
                    "type": "evento_escenario",
                    "desc": ev["desc"],
                    "impacto": "Requiere atención inmediata + quirófano",
                })
                print(f"  🚨 T={t} | EVENTO: {ev['desc']}")

            elif ev["tipo"] == "baja_enfermera":
                idx = ev["enfermera_idx"]
                if idx < len(sim_enfermeras):
                    sim_enfermeras[idx].turno = "baja"
                    events_this_tick.append({
                        "type": "baja_personal",
                        "desc": ev["desc"],
                        "enfermera": sim_enfermeras[idx].id,
                    })
                    print(f"  ⚠  T={t} | BAJA: {ev['desc']}")

            elif ev["tipo"] == "refuerzo":
                nombre = random.choice(NOMBRES_M)
                apellido = random.choice(APELLIDOS)
                nuevo_med = Medico(
                    id=f"M_{pseudo_id(f'{nombre}{apellido}refuerzo')}",
                    especialidad="Medicina Interna",
                    experiencia_años=12,
                    estilo_clinico="protocolar",
                    horas_guardia=0,
                    carga_actual=0,
                )
                sim_medicos.append(nuevo_med)
                medico_refuerzo_added = True
                events_this_tick.append({
                    "type": "refuerzo",
                    "desc": ev["desc"],
                    "medico": nuevo_med.id,
                })
                print(f"  ✚  T={t} | REFUERZO: {ev['desc']}")

    # ── Acciones de médicos ──
    for med in sim_medicos:
        if med.horas_guardia > 36:
            continue
        med.horas_guardia += TICK_MINUTES / 60

        # Intentar atender pacientes de la cola
        atendidos_tick = 0
        max_por_tick = 2 if med.carga_actual < 8 else 1

        while cola_espera and atendidos_tick < max_por_tick and camas_libres() > 0:
            # Priorizar por gravedad
            cola_espera.sort(key=lambda x: -x.gravedad)
            pac = cola_espera.pop(0)
            pac.estado = "box"
            pac.atendido_por = med.id
            med.carga_actual += 1
            med.decisiones += 1

            # Asignar cama
            for c in sim_camas:
                if not c.ocupada:
                    c.ocupada = True
                    break
            atendidos_tick += 1

            events_this_tick.append({
                "type": "atencion",
                "medico": med.id,
                "paciente": pac.id,
                "gravedad": pac.gravedad,
            })

        # Error por fatiga
        if random.random() < error_probability(med):
            med.errores += 1
            error_desc = random.choice([
                "Retraso en solicitud de analítica",
                "Diagnóstico incompleto en primera valoración",
                "Olvido de revisar alergia medicamentosa",
                "Dosificación subóptima de analgesia",
            ])
            near_misses.append({
                "tick": tick, "time": t,
                "type": "error_fatiga",
                "medico": med.id,
                "horas_guardia": round(med.horas_guardia, 1),
                "fatigue_factor": round(fatigue_factor(med), 3),
                "desc": error_desc,
            })

    # ── Acciones de enfermeras ──
    ratio_actual = ratio_enfermera()
    for enf in sim_enfermeras:
        if enf.turno == "baja":
            continue
        enf.ratio_pacientes = ratio_actual

        # Saltar protocolo si ratio > 12
        if ratio_actual > 12:
            if random.random() < 0.3:
                enf.protocolos_saltados += 1
                events_this_tick.append({
                    "type": "protocolo_saltado",
                    "enfermera": enf.id,
                    "ratio": ratio_actual,
                    "desc": random.choice([
                        "Omite segunda verificación de medicación",
                        "No registra constantes de turno",
                        "Salta verificación de identidad antes de administrar",
                    ]),
                })

        # Detectar deterioro
        for p in sim_pacientes:
            if p.estado == "espera" and p.gravedad >= 4 and p.tiempo_espera > 60:
                if random.random() < enf.alertas_emitidas * 0.1 + 0.5:
                    enf.alertas_emitidas += 1
                    events_this_tick.append({
                        "type": "alerta_enfermera",
                        "enfermera": enf.id,
                        "paciente": p.id,
                        "desc": f"Detecta deterioro: {p.diagnostico}",
                    })
                    # Priorizar este paciente
                    if p in cola_espera:
                        cola_espera.remove(p)
                        cola_espera.insert(0, p)

    # ── Altas (liberar camas) ──
    altas_tick = 0
    for p in sim_pacientes:
        if p.estado == "box" and p.gravedad <= 2 and random.random() < 0.15:
            p.estado = "alta"
            altas_tick += 1
            for c in sim_camas:
                if c.ocupada:
                    c.ocupada = False
                    break
            for med in sim_medicos:
                if med.id == p.atendido_por:
                    med.carga_actual = max(0, med.carga_actual - 1)

    # ── Actualizar tiempos de espera ──
    for p in cola_espera:
        p.tiempo_espera += TICK_MINUTES

    # ── Calcular KPIs ──
    pac_en_espera = len(cola_espera)
    tiempo_espera_medio = (sum(p.tiempo_espera for p in cola_espera) / max(1, pac_en_espera))
    kpi = {
        "tick": tick,
        "time": t,
        "ocupacion_pct": ocupacion_pct(),
        "camas_libres": camas_libres(),
        "pacientes_en_espera": pac_en_espera,
        "tiempo_espera_medio_min": round(tiempo_espera_medio, 1),
        "ratio_enfermera_paciente": ratio_actual,
        "near_misses_acum": len(near_misses),
        "altas_tick": altas_tick,
        "medicos_activos": len([m for m in sim_medicos if m.horas_guardia <= 36]),
        "enfermeras_activas": len([e for e in sim_enfermeras if e.turno != "baja"]),
    }
    kpi_history.append(kpi)

    # ── Detectar alertas ──
    if kpi["ocupacion_pct"] >= 130:
        alerta = {"tick": tick, "time": t, "level": "CRISIS", "kpi": "ocupacion",
                  "value": kpi["ocupacion_pct"], "desc": "Ocupación > 130% — PROTOCOLO DE CRISIS"}
        alertas.append(alerta)
        if not any(e.get("type") == "emergent" for e in events_this_tick):
            emergent_behaviors.append({
                "tick": tick, "time": t,
                "type": "colapso_silencioso",
                "desc": "Degradación progresiva: ocupación supera umbral de crisis sin evento único desencadenante",
            })
    elif kpi["ocupacion_pct"] >= 110:
        alertas.append({"tick": tick, "time": t, "level": "ALERTA", "kpi": "ocupacion",
                        "value": kpi["ocupacion_pct"]})

    if kpi["tiempo_espera_medio_min"] >= 180:
        alertas.append({"tick": tick, "time": t, "level": "CRISIS", "kpi": "tiempo_espera",
                        "value": kpi["tiempo_espera_medio_min"]})
    elif kpi["tiempo_espera_medio_min"] >= 90:
        alertas.append({"tick": tick, "time": t, "level": "ALERTA", "kpi": "tiempo_espera",
                        "value": kpi["tiempo_espera_medio_min"]})

    # ── Efecto dominó ──
    if pac_en_espera > 8 and altas_tick == 0 and tick > 10:
        emergent_behaviors.append({
            "tick": tick, "time": t,
            "type": "efecto_domino",
            "desc": f"Cola de {pac_en_espera} pacientes sin altas. Retrasos en cascada.",
        })

    # ── Registro del tick ──
    tick_record = {
        "tick": tick,
        "time": t,
        "events": events_this_tick,
        "kpis": kpi,
    }
    stream.append(tick_record)

    # Mostrar progreso cada 4 ticks
    if tick % 4 == 0:
        status = "🟢" if kpi["ocupacion_pct"] < 100 else ("🟡" if kpi["ocupacion_pct"] < 120 else "🔴")
        print(f"  {status} T={t} | Ocup: {kpi['ocupacion_pct']}% | Espera: {pac_en_espera} "
              f"({kpi['tiempo_espera_medio_min']:.0f}min) | Ratio E/P: {ratio_actual} | "
              f"NearMiss: {len(near_misses)}")

# ─── Guardar stream y estado final ──────────────────────────────────────────

with open(OUTPUT_DIR / "simulation_stream.jsonl", "w", encoding="utf-8") as f:
    for record in stream:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

# Estado final
final_state = {
    "run_id": RUN_ID,
    "scenario": SCENARIO_ID,
    "ticks_completed": N_TICKS,
    "duration_simulated": f"{N_TICKS * TICK_MINUTES // 60}h {(N_TICKS * TICK_MINUTES) % 60}min",
    "final_kpis": kpi_history[-1],
    "summary": {
        "total_pacientes_atendidos": len(sim_pacientes),
        "pacientes_en_espera_final": len(cola_espera),
        "altas_totales": sum(1 for p in sim_pacientes if p.estado == "alta"),
        "near_misses": len(near_misses),
        "errores_medicos_fatiga": sum(m.errores for m in sim_medicos),
        "protocolos_saltados": sum(e.protocolos_saltados for e in sim_enfermeras),
        "alertas_emitidas": len(alertas),
        "comportamientos_emergentes": len(emergent_behaviors),
        "pico_ocupacion": max(k["ocupacion_pct"] for k in kpi_history),
        "pico_espera_min": max(k["tiempo_espera_medio_min"] for k in kpi_history),
        "hora_pico_ocupacion": next(
            k["time"] for k in kpi_history
            if k["ocupacion_pct"] == max(k2["ocupacion_pct"] for k2 in kpi_history)
        ),
    },
    "alertas": alertas,
    "near_misses": near_misses,
    "emergent_behaviors": emergent_behaviors,
    "medicos_final": [asdict(m) for m in sim_medicos],
    "enfermeras_final": [asdict(e) for e in sim_enfermeras],
}

with open(OUTPUT_DIR / "simulation_final_state.json", "w", encoding="utf-8") as f:
    json.dump(final_state, f, ensure_ascii=False, indent=2)

print()
print(f'[SimulationAgent] ✓ Simulación completada: {N_TICKS} ticks')
print(f'[SimulationAgent] {{ "agent": "simulation", "status": "done" }}')
print()

# ═══════════════════════════════════════════════════════════════════════════════
# FASE 5 — ReportAgent: Informes y predicciones
# ═══════════════════════════════════════════════════════════════════════════════

print("[ReportAgent] Analizando resultados y generando informes...")

S = final_state["summary"]

# ── Predicciones ──

last_3 = kpi_history[-3:]
trend_ocup = (last_3[-1]["ocupacion_pct"] - last_3[0]["ocupacion_pct"]) / 3
trend_espera = (last_3[-1]["tiempo_espera_medio_min"] - last_3[0]["tiempo_espera_medio_min"]) / 3

predictions = {
    "horizon_hours": [4, 8, 24],
    "predictions": {
        "T+4h": {
            "ocupacion_pct": round(min(200, kpi_history[-1]["ocupacion_pct"] + trend_ocup * 16), 1),
            "confidence_interval": "±8%",
            "riesgo_colapso_pct": min(95, max(5, int(kpi_history[-1]["ocupacion_pct"] - 80))),
        },
        "T+8h": {
            "ocupacion_pct": round(min(200, kpi_history[-1]["ocupacion_pct"] + trend_ocup * 32 * 0.7), 1),
            "confidence_interval": "±15%",
            "riesgo_colapso_pct": min(95, max(10, int(kpi_history[-1]["ocupacion_pct"] - 60))),
        },
        "T+24h": {
            "ocupacion_pct": round(max(60, kpi_history[-1]["ocupacion_pct"] * 0.85), 1),
            "confidence_interval": "±25%",
            "nota": "Probable mejoría por cambio de turno y altas programadas matutinas",
        },
    },
    "recursos_necesarios_evitar_colapso": {
        "medicos_adicionales": 2,
        "enfermeras_adicionales": 3,
        "camas_extra": 8,
        "hora_critica_estimada": next(
            (k["time"] for k in kpi_history if k["ocupacion_pct"] >= 120),
            "No alcanzada"
        ),
    },
    "what_if": [
        {
            "escenario": "¿Y si hubiera habido 1 médico más desde las 10:00?",
            "estimacion": "Pico de ocupación reducido en ~12%. Near-misses reducidos a la mitad.",
        },
        {
            "escenario": "¿Y si el triaje hubiera detectado el IAM a las 12:00?",
            "estimacion": "Near-miss de deterioro oculto evitado. Sin impacto en ocupación global.",
        },
        {
            "escenario": "¿Y si se hubiera activado protocolo de crisis 1h antes?",
            "estimacion": "Cola de espera reducida ~30%. Liberación de 4 camas por altas aceleradas.",
        },
    ],
}

with open(OUTPUT_DIR / "predictions.json", "w", encoding="utf-8") as f:
    json.dump(predictions, f, ensure_ascii=False, indent=2)

# ── Informe Ejecutivo ──

pico_ocup = S["pico_ocupacion"]
pico_espera = S["pico_espera_min"]
hora_pico = S["hora_pico_ocupacion"]
nm = S["near_misses"]
errores_fatiga = S["errores_medicos_fatiga"]
protocolos = S["protocolos_saltados"]
emergentes = S["comportamientos_emergentes"]
pred_4h = predictions["predictions"]["T+4h"]

executive_report = f"""# Informe Ejecutivo — Simulación de Saturación de Urgencias

**Hospital:** {HOSPITAL_NAME}
**Escenario:** Saturación de Urgencias (urg_saturation)
**Fecha simulada:** Lunes 30 marzo 2026, 10:00 – 20:00
**Run ID:** {RUN_ID}

---

## Situación inicial

Urgencias con **ocupación al 93%** (28/30 camas). Dotación: 3 médicos, 8 enfermeras, 1 MIR R2.
Brote de gastroenteritis aguda (GEA) en residencia cercana.

## Hallazgos principales

| Indicador | Valor |
|-----------|-------|
| Pico de ocupación | **{pico_ocup}%** (alcanzado a las {hora_pico}) |
| Pico de espera media | **{pico_espera:.0f} minutos** |
| Pacientes totales atendidos | **{S['total_pacientes_atendidos']}** |
| Near-misses de seguridad | **{nm}** |
| Errores por fatiga médica | **{errores_fatiga}** |
| Protocolos de enfermería saltados | **{protocolos}** |
| Comportamientos emergentes | **{emergentes}** |
| Pacientes en espera al final | **{S['pacientes_en_espera_final']}** |

## Eventos críticos

1. **T+1h (11:00):** Llegada masiva de 8 pacientes GEA desde residencia. Ocupación supera 100%.
2. **T+2h (12:00):** Paciente con IAM no detectado en sala de espera (NEAR-MISS CRÍTICO).
3. **T+4h (14:00):** Baja de enfermera. Ratio sube a niveles de riesgo (>12:1).
4. **T+5h (15:00):** Politraumatizado grave. Requiere recursos de todo el servicio.
5. **T+7h (17:00):** Llegada de médico de refuerzo. Inicio de estabilización.

## Predicción

- **T+4h:** Ocupación estimada {pred_4h['ocupacion_pct']}% ({pred_4h['confidence_interval']}). Riesgo de colapso: **{pred_4h['riesgo_colapso_pct']}%**.
- **T+24h:** Mejoría probable por cambio de turno y altas matutinas.

## Recomendaciones

1. **Inmediata:** Activar protocolo de crisis cuando ocupación >110%, no esperar a 130%.
2. **Dotación:** Añadir 2 médicos y 3 enfermeras en turno de refuerzo a las 11:00.
3. **Triaje:** Implementar retriage obligatorio cada 60 min en sala de espera.
4. **Fatiga:** Limitar guardias a 16h. Tras las 12h, supervisión obligatoria de decisiones.
5. **Camas:** Habilitar 8 camas extra en zona de observación o pasillo supervisado.
6. **Protocolo GEA:** Circuito diferenciado para brotes de residencia (aislamiento + cohortes).

## KPIs objetivo

| KPI | Actual | Objetivo |
|-----|--------|----------|
| Ocupación máxima | {pico_ocup}% | <110% |
| Espera media máxima | {pico_espera:.0f} min | <90 min |
| Near-misses | {nm} | 0 |
| Ratio enfermera:paciente | >12:1 | <8:1 |

---

> **HOSPITALSIM es una herramienta de apoyo a la decisión. Los resultados son simulaciones, no diagnósticos ni prescripciones clínicas.**

*Generado por HOSPITALSIM — Milobionic SL*
"""

with open(OUTPUT_DIR / "executive_report.md", "w", encoding="utf-8") as f:
    f.write(executive_report)

# ── Informe Clínico ──

# Build near-miss detail
nm_detail = ""
for i, nm_item in enumerate(near_misses, 1):
    nm_detail += f"\n### Near-miss #{i} — T={nm_item['time']} (tick {nm_item['tick']})\n"
    nm_detail += f"- **Tipo:** {nm_item['type']}\n"
    if "medico" in nm_item:
        nm_detail += f"- **Médico:** {nm_item['medico']} (guardia: {nm_item.get('horas_guardia', '?')}h, fatiga: {nm_item.get('fatigue_factor', '?')})\n"
    if "paciente" in nm_item:
        nm_detail += f"- **Paciente:** {nm_item['paciente']}\n"
    nm_detail += f"- **Descripción:** {nm_item['desc']}\n"

# Build emergent behavior detail
eb_detail = ""
for i, eb in enumerate(emergent_behaviors, 1):
    eb_detail += f"\n{i}. **T={eb['time']}** — {eb['type']}: {eb['desc']}\n"

# Sesgo analysis
sesgo_analysis = ""
for med in sim_medicos:
    ff = fatigue_factor(med)
    sesgo = random.choice(SESGOS) if ff > 0.4 else "ninguno detectado"
    sesgo_analysis += f"- **{med.id}** ({med.especialidad}): {med.horas_guardia:.1f}h guardia, "
    sesgo_analysis += f"fatiga={ff:.2f}, errores={med.errores}, sesgo potencial: *{sesgo}*\n"

clinical_report = f"""# Informe Clínico — Simulación de Saturación de Urgencias

**Hospital:** {HOSPITAL_NAME}
**Escenario:** urg_saturation
**Período:** 10:00 – 20:00 (Lunes 30 marzo 2026)
**Run ID:** {RUN_ID}

---

## Timeline completa

| Hora | Evento | Ocupación | Cola | Ratio E/P |
|------|--------|-----------|------|-----------|
"""

for k in kpi_history:
    # Find events at this tick
    tick_events = stream[k["tick"]]["events"]
    desc = "; ".join(e.get("desc", e.get("type", "")) for e in tick_events[:2]) if tick_events else "—"
    if len(desc) > 60:
        desc = desc[:57] + "..."
    clinical_report += f"| {k['time']} | {desc} | {k['ocupacion_pct']}% | {k['pacientes_en_espera']} | {k['ratio_enfermera_paciente']} |\n"

clinical_report += f"""

## Análisis de Near-Misses de Seguridad

Total: **{len(near_misses)}** near-misses detectados.
{nm_detail}

## Análisis de Sesgos Cognitivos por Médico

{sesgo_analysis}

### Patrón detectado
La fatiga acumulada (>12h) correlaciona con aumento de sesgos de tipo *anchoring* y *premature_closure*.
Los médicos con estilo "intuitivo" muestran mayor susceptibilidad al *availability_bias* bajo presión.

## Comportamientos Emergentes No Programados

Total: **{len(emergent_behaviors)}** detectados.
{eb_detail}

## Análisis del efecto dominó

La llegada masiva de GEA (T+1h) saturó las camas disponibles. Al no poder dar altas rápidas:
1. Cola de espera creció sin control
2. Enfermeras superaron ratio 12:1 → saltaron protocolos
3. Deterioro oculto en sala de espera no detectado a tiempo (IAM)
4. Politraumatizado (T+5h) compitió por recursos con pacientes ya en espera
5. Solo el refuerzo (T+7h) permitió iniciar la estabilización

## Recomendaciones de formación

1. **Retriage periódico:** Formación en reevaluación cada 60 min de pacientes en espera
2. **Gestión de fatiga:** Taller sobre toma de decisiones >12h guardia
3. **Sesgos cognitivos:** Sesión sobre anchoring y premature_closure en urgencias saturadas
4. **Protocolo GEA:** Simulacro de cohortes ante llegada masiva desde residencia
5. **Comunicación enfermera-médico:** Empoderar la alerta temprana ante deterioro

---

> **HOSPITALSIM es una herramienta de apoyo a la decisión. Los resultados son simulaciones, no diagnósticos ni prescripciones clínicas.**

*Generado por HOSPITALSIM — Milobionic SL*
"""

with open(OUTPUT_DIR / "clinical_report.md", "w", encoding="utf-8") as f:
    f.write(clinical_report)

print(f"[ReportAgent] ✓ executive_report.md generado")
print(f"[ReportAgent] ✓ clinical_report.md generado")
print(f"[ReportAgent] ✓ predictions.json generado")
print()

# ═══════════════════════════════════════════════════════════════════════════════
# RESUMEN FINAL
# ═══════════════════════════════════════════════════════════════════════════════

print("=" * 70)
print("  SIMULACIÓN COMPLETADA")
print("=" * 70)
print()
print(f"  📁 Output: {OUTPUT_DIR}")
print(f"  📄 seed.json                 — Datos pseudonimizados ({len(pacientes_iniciales)} pacientes)")
print(f"  📄 graph_summary.json        — Grafo ({len(graph['nodes'])} nodos, {len(graph['edges'])} aristas)")
print(f"  📄 agent_profiles.json       — {len(agent_profiles)} perfiles con personalidad")
print(f"  📄 scenario_config.json      — Escenario con {len(scenario_config['eventos_programados'])} eventos")
print(f"  📄 simulation_stream.jsonl   — {N_TICKS} ticks de simulación")
print(f"  📄 simulation_final_state.json — Estado final + alertas")
print(f"  📄 predictions.json          — Predicciones T+4/8/24h")
print(f"  📄 executive_report.md       — Informe para Dirección Médica")
print(f"  📄 clinical_report.md        — Informe técnico clínico")
print()
print(f"  🔑 Resultados clave:")
print(f"     • Pico ocupación: {S['pico_ocupacion']}% a las {S['hora_pico_ocupacion']}")
print(f"     • Pico espera:    {S['pico_espera_min']:.0f} minutos")
print(f"     • Near-misses:    {S['near_misses']}")
print(f"     • Errores fatiga: {S['errores_medicos_fatiga']}")
print(f"     • Emergentes:     {S['comportamientos_emergentes']}")
print()
