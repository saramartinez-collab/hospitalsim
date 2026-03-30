# HOSPITALSIM

**Hospital Swarm Intelligence Simulation Engine**

> Fork of [666ghj/MiroFish](https://github.com/666ghj/MiroFish) (AGPL-3.0) adapted for hospital management simulation.
> Maintained by **Milobionic SL** — Sara Martinez.

---

## What is HOSPITALSIM?

HOSPITALSIM is a multi-agent simulation engine that models a complete hospital as a high-fidelity digital world. It uses swarm intelligence to simulate clinical staff, patients, beds, and resources interacting under realistic scenarios (ER saturation, surgical scheduling, outbreaks, staff burnout, etc.).

The system coordinates 6 specialized sub-agents through a central orchestrator:

```
[IngestAgent]  →  parse & pseudonymize hospital data (GDPR/RGPD)
[GraphAgent]   →  build knowledge graph: Patient → Doctor → Bed → Resource
[PersonaAgent] →  generate agents with personality, cognitive biases, fatigue
[ScenarioAgent]→  load clinical scenario with events, KPIs, crisis thresholds
[SimulationAgent] → run tick-based multi-agent simulation (OASIS/CAMEL-AI)
[ReportAgent]  →  produce predictions, executive reports, interactive world
```

## Disclaimer

**HOSPITALSIM is a research and demonstration tool for decision support. It is NOT certified medical software.** Simulation results are not clinical diagnoses, prescriptions, or validated medical recommendations. Do not use this system for real clinical decision-making without proper medical oversight and regulatory approval. All patient data used in simulations must be pseudonymized in compliance with GDPR/RGPD.

## Available scenarios

| ID | Scenario | Output |
|----|----------|--------|
| `urg_saturation` | ER saturation | Alert + reassignment |
| `qx_scheduling` | Surgical scheduling | Optimized plan |
| `outbreak_sim` | In-hospital outbreak (MRSA) | Risk map |
| `burnout_risk` | Staff burnout | Maslach risk index |
| `safe_discharge` | Safe discharge | 30-day readmission score |
| `waitlist_opt` | Surgical wait list | Target weeks |

## Quick start (demo mode)

Demo mode runs entirely offline with synthetic data — no API keys required.

```bash
cd E:/HOSPITALSIM
python scripts/demo_urg_saturation.py
```

Output goes to `./output/{run_id}/` with:
- `seed.json` — pseudonymized entities
- `graph_summary.json` — hospital knowledge graph
- `agent_profiles.json` — agent profiles with personality and biases
- `scenario_config.json` — scenario configuration
- `simulation_stream.jsonl` — tick-by-tick simulation stream
- `simulation_final_state.json` — final state + alerts + near-misses
- `predictions.json` — T+4h/8h/24h predictions
- `executive_report.md` — 1-page report for hospital management
- `clinical_report.md` — detailed clinical report

## Full deployment (with LLM + Zep)

```bash
cp .env.example .env
# Edit .env with your API keys

npm run setup:all
npm run dev
```

### Required environment variables

```env
LLM_API_KEY=           # Anthropic or OpenAI-compatible
LLM_BASE_URL=          # https://api.anthropic.com
LLM_MODEL_NAME=        # claude-sonnet-4-20250514
ZEP_API_KEY=           # https://app.getzep.com/
HOSPITAL_NAME=         # Hospital name for reports
RGPD_MODE=true
```

### Docker

```bash
cp .env.example .env
docker compose up -d
# Frontend: http://localhost:3000
# Backend:  http://localhost:5001
```

## Tech stack

- **Backend**: Python 3.11 + Flask (inherited from MiroFish)
- **Graph**: Zep Cloud (knowledge graph + vector memory) or in-memory
- **Simulation**: OASIS (CAMEL-AI) adapted to hospital environments
- **Frontend**: Vue 3 + Vite + D3
- **Agent orchestration**: Claude Code sub-agents (`agents/*/CLAUDE.md`)

## Project structure

```
HOSPITALSIM/
├── CLAUDE.md                     ← Orchestrator (agent instructions)
├── agents/
│   ├── ingest/CLAUDE.md          ← IngestAgent
│   ├── graph/CLAUDE.md           ← GraphAgent
│   ├── personas/CLAUDE.md        ← PersonaAgent
│   ├── scenarios/CLAUDE.md       ← ScenarioAgent
│   ├── simulation/CLAUDE.md      ← SimulationAgent
│   └── report/CLAUDE.md          ← ReportAgent
├── backend/                      ← Flask API + services
├── frontend/                     ← Vue 3 + Vite
├── scripts/                      ← Demo runners
└── output/                       ← Simulation outputs (gitignored)
```

## License

**AGPL-3.0** — inherited from [MiroFish](https://github.com/666ghj/MiroFish).

See [LICENSE](./LICENSE) for details.

## Acknowledgments

- **[MiroFish](https://github.com/666ghj/MiroFish)** by 666ghj — the swarm intelligence engine this project is forked from
- **[OASIS](https://github.com/camel-ai/oasis)** by CAMEL-AI — the multi-agent simulation framework
- **[Zep](https://www.getzep.com/)** — long-term memory and knowledge graph backend
