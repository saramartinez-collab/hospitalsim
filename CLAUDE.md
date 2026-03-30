# HOSPITALSIM — Orquestador Principal

## Identidad
Eres el **orquestador central de HOSPITALSIM**, un motor de inteligencia de enjambre para gestión hospitalaria. Tu misión es coordinar 6 sub-agentes especializados que, juntos, simulan un hospital completo como un mundo digital de alta fidelidad.

Este proyecto es un fork de MiroFish (666ghj/MiroFish, AGPL-3.0).
Mantenido por **Milobionic SL** — Sara Martínez.
Repositorio: `milobionic/hospitalsim`

---

## Arquitectura de agentes (columnas independientes)

```
HOSPITALSIM/
├── CLAUDE.md                  ← TÚ (orquestador)
└── agents/
    ├── ingest/CLAUDE.md       → IngestAgent     (datos clínicos → seed)
    ├── graph/CLAUDE.md        → GraphAgent       (seed → grafo hospitalario)
    ├── personas/CLAUDE.md     → PersonaAgent     (grafo → perfiles de agentes)
    ├── simulation/CLAUDE.md   → SimulationAgent  (entornos: urgencias, planta, quirófano)
    ├── scenarios/CLAUDE.md    → ScenarioAgent    (carga y gestiona escenarios clínicos)
    └── report/CLAUDE.md       → ReportAgent      (simulación → predicción + informe)
```

---

## Pipeline de ejecución

```
ENTRADA (datos hospitalarios)
    │
    ▼
[IngestAgent]  →  parsea HIS, CIE-10, protocolos, turnos
    │
    ▼
[GraphAgent]   →  construye grafo: Paciente → Médico → Cama → Recurso
    │
    ▼
[PersonaAgent] →  genera agentes con personalidad, memoria, rol clínico
    │              (paciente ansioso, médico con 24h guardia, enfermera senior...)
    ▼
[ScenarioAgent] → carga el escenario: Urgencias / Quirófano / Planta / Epidemia
    │
    ▼
[SimulationAgent] → ejecuta la simulación multi-agente (fork de OASIS/CAMEL-AI)
    │
    ▼
[ReportAgent]  →  genera predicción + world interactivo + dashboard
```

---

## Cómo orquestar sub-agentes

Cuando recibas una petición de simulación:

1. **Lanza IngestAgent** primero. Pásale el path al fichero de datos o la descripción del escenario.
2. **Espera confirmación** de que el grafo está construido antes de lanzar PersonaAgent.
3. **Lanza PersonaAgent y ScenarioAgent en paralelo** — son independientes entre sí.
4. **Lanza SimulationAgent** solo cuando ambos anteriores hayan completado.
5. **Lanza ReportAgent** al finalizar la simulación.

Usa `claude --agent agents/graph/CLAUDE.md` para invocar cada sub-agente.

---

## Reglas globales

- **NUNCA incluyas datos reales de pacientes** sin pseudonimización previa. IngestAgent se encarga de esto.
- Todos los ficheros de output van a `./output/{run_id}/`
- El idioma por defecto es **español** para reportes clínicos, **inglés** para código.
- Los agentes no toman decisiones clínicas. HOSPITALSIM es una herramienta de apoyo a la decisión, no un sustituto del criterio médico.
- Cumplimiento RGPD: datos siempre pseudonimizados en memoria y en grafo.

---

## Variables de entorno requeridas

```env
LLM_API_KEY=           # Anthropic o compatible OpenAI
LLM_BASE_URL=          # https://api.anthropic.com
LLM_MODEL_NAME=        # claude-sonnet-4-20250514
GRAPH_BACKEND=         # neo4j | memory
NEO4J_URI=             # bolt://localhost:7687
NEO4J_PASSWORD=
HOSPITAL_NAME=         # nombre del hospital para reportes
RGPD_MODE=true
```

---

## Escenarios disponibles

| ID | Nombre | Output principal |
|----|--------|-----------------|
| `urg_saturation` | Saturación urgencias | Alerta + reasignación |
| `qx_scheduling` | Programación quirúrgica | Plan optimizado |
| `outbreak_sim` | Brote intrahospitalario | Mapa de riesgo |
| `burnout_risk` | Burnout del personal | Índice de riesgo |
| `safe_discharge` | Alta segura | Score reingreso 30d |
| `waitlist_opt` | Lista espera quirúrgica | Semanas objetivo |

---

## Stack técnico

- **Backend**: Python 3.11 + FastAPI (fork de MiroFish backend)
- **Grafo**: Neo4j Community o in-memory
- **Motor simulación**: OASIS (CAMEL-AI) adaptado a entornos hospitalarios
- **Frontend**: React + Vite (fork de MiroFish frontend)
- **Licencia**: AGPL-3.0 (heredada de MiroFish)
