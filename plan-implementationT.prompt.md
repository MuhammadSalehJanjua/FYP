## Plan: implementationT.md Execution Blueprint

Create a strict requirements-and-execution plan in implementationT.md that fixes agent onboarding/auth flow, professionalizes UI/logging by removing emojis, and enables PostgreSQL-backed user persistence. The recommended approach is security-first: lock agent startup behind verified credentials, enforce API auth on all metrics access, switch production agent packaging to enhanced_agent.py, then complete UI/professional cleanup and PostgreSQL rollout with validation.

**Steps**
1. Phase 1 - Baseline and scope lock: confirm implementationT.md is created at project root and treated as the single source of truth for required behavior and acceptance checks.
2. Phase 2 - Agent onboarding/auth hardening: make enhanced_agent.py the only production agent, ensure first-run credential capture (System ID + API key), verify against backend before collection starts, and block collection/sending until verification succeeds.
3. Phase 3 - Build pipeline correction: update monitoring agent packaging so generated EXE uses enhanced_agent.py entrypoint only; deprecate old agent.py from production path.
4. Phase 4 - Backend API security completion: enforce verify_api_key on all metrics endpoints (including read endpoints), validate system ownership by authenticated user, and reject cross-system access.
5. Phase 5 - Connectivity and metrics-flow visibility: keep MonitoredSystem status updates on metric ingest, add explicit stale/active flow logic from last_seen timestamps, and expose this state cleanly to dashboard pages.
6. Phase 6 - Professionalization cleanup: remove all emojis from frontend components, backend logs, and agent console output; replace with professional text labels, CSS indicators, and consistent severity prefixes.
7. Phase 7 - PostgreSQL implementation: switch backend DB configuration to env-driven DATABASE_URL, support PostgreSQL as primary target (with SQLite fallback for local/dev best practice), verify table creation and user persistence lifecycle.
8. Phase 8 - End-to-end validation: test register -> receive credentials -> download EXE -> first-run credential entry -> verified connection -> online status -> metrics flow visible -> persistence confirmed after service restart.
9. Phase 9 - Delivery governance: document remaining work, risks, and optional enhancements at end of implementationT.md as mandatory follow-up checklist.

**Detailed Execution Requirements for implementationT.md**
1. Registration and credentials: after registration, user must receive System ID and API key once, with clear warning that agent cannot start data collection without both.
2. Agent startup behavior: EXE must always prompt/configure credentials on first run; no fallback default system IDs; no metric collection loop allowed before successful backend verification.
3. Identity binding: backend must validate API key -> user and system mapping; agent must only send for authorized system tied to that user.
4. Metrics transport: every metrics request must include auth header and fail closed on missing/invalid credentials.
5. Online/offline and flow state: dashboard must show at least Online, Offline, and Stale/No recent metrics using timestamp thresholds.
6. Professional presentation: remove emoji decorations from UI and logs; use formal project language suitable for academic/professional demo.
7. Database persistence: user registration/login data must persist in PostgreSQL in production configuration and remain available after restart.
8. Security acceptance: unauthorized metrics reads/writes must fail; cross-tenant reads must fail; agent with invalid key must not collect/send.
9. Documentation acceptance: implementationT.md must include objective, in-scope/out-of-scope, phased tasks, file targets, test checklist, and residual backlog.

**Dependencies and Parallelism**
1. Blocking sequence: agent production switch depends on build entrypoint verification; API auth completion depends on endpoint inventory; dashboard flow indicator depends on reliable last_seen updates.
2. Parallelizable work: emoji/professional-text cleanup can run in parallel with PostgreSQL configuration once security fixes are scoped.
3. High-priority blockers: unresolved production entrypoint (agent.py vs enhanced_agent.py) and unauthenticated metrics read endpoints.

**Relevant files**
- [monitoring_agent/enhanced_agent.py](monitoring_agent/enhanced_agent.py) - primary secure agent flow (credential setup, verification, guarded run loop).
- [monitoring_agent/agent.py](monitoring_agent/agent.py) - legacy behavior causing pre-auth collection; deprecate from production path.
- [monitoring_agent/build_exe.py](monitoring_agent/build_exe.py) - EXE entrypoint selection and packaging behavior.
- [backend/routes/auth.py](backend/routes/auth.py) - API-key verification logic and user association.
- [backend/routes/metrics.py](backend/routes/metrics.py) - ingest endpoint, online status updates, and missing auth on read endpoints.
- [backend/database.py](backend/database.py) - env-driven PostgreSQL/SQLite configuration handling.
- [backend/models/user.py](backend/models/user.py) - user persistence schema.
- [backend/models/system.py](backend/models/system.py) - system ownership, status, and last_seen state.
- [src/components/auth/Register.js](src/components/auth/Register.js) - credential display and professional copy cleanup.
- [src/components/auth/Login.js](src/components/auth/Login.js) - professional text cleanup.
- [src/components/dashboard/UserDashboard.js](src/components/dashboard/UserDashboard.js) - online/flow status visibility.
- [src/components/dashboard/SystemCard.js](src/components/dashboard/SystemCard.js) - replace emoji status indicators with CSS/text indicators.
- [src/components/monitoring/SystemMonitoring.js](src/components/monitoring/SystemMonitoring.js) - add/standardize metrics flow indicator.
- [src/components/reports/ReportsPage.js](src/components/reports/ReportsPage.js) - professional text/icon cleanup.

**Verification**
1. Security tests: unauthenticated metrics GET/POST requests return 401; invalid API key returns 401; wrong user-system mapping returns forbidden.
2. Agent tests: fresh EXE launch prompts credentials; invalid credentials block collection loop; valid credentials start collection and authenticated send.
3. Status tests: after first valid batch, system shows online; when no metrics in threshold window, UI shows stale/offline as defined.
4. PostgreSQL tests: register/login persists across backend restart; system and metrics rows present in PostgreSQL tables.
5. Professionalization tests: no emoji characters remain in user-facing frontend text, backend log output, and agent console output.
6. E2E acceptance: complete demo path from registration to live dashboard metrics works with secure gating and professional UI copy.

**Decisions**
- File name decision: exactly implementationT.md at repository root.
- Agent decision: enhanced_agent.py is sole production agent path.
- Database decision: best-practice default is PostgreSQL primary with SQLite fallback for local development only.

**Scope boundaries**
- Included: onboarding/auth fixes, endpoint auth completion, status visibility improvements, professional text cleanup, PostgreSQL persistence configuration, verification checklist.
- Excluded for this cycle: advanced DB migrations tooling, websocket real-time streaming, long-term retention/archival policy automation.

**Further considerations**
1. Define stale threshold explicitly (example: stale after 60 seconds without metrics) and keep consistent backend/frontend.
2. Add a short operational runbook section in implementationT.md for professor demo steps.
3. Add a post-implementation backlog section ranking next priorities by impact and demo risk.