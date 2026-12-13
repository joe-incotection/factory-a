# Factory-A production v1 — one MCP, every platform

## The specification is the product blueprint

**The specification is the product blueprint; code is built from that blueprint.**

Read applicable standards and the current specs of related systems. Design the
Master Spec and detailed module P-SPECs before coding. Align producer/consumer
I/O, identities, units, states, errors, and dependencies before wiring code.
Use configured Workers for bounded modules, and verify actual behavior through
Factory-A. Keep the approved Master stable, reuse valid review, and version
affected contracts when requirements change. Keep module quality and native
receipts separate from integration evidence; Worker completion is not PASS.
Structural schema validation alone does not prove semantic completeness.
Implement and test modules in phases on the shared design.

Canonical MCP entry remains `<installation-folder>/mcp_server/server.py`.
Before bulk authoring, call `worker_list`. If an enabled Worker is ready, use
`worker_write` or `worker_run`; verify its output with the project gates.
If unavailable, explain the returned setup/skip choices once. The user enters
keys locally through the masked setup CLI. Read `WORKER_SETUP.md` for all desktop
clients, including those outside VS Code. Continue with supported host delegation
or the orchestrator when the user skips external API setup.

For work authorized only inside a new project folder, create its local
`.factory-a/` marker before authoring. Save meaningful evidence with
`memory_map_save(workspace=<that project folder>)`, then validate it. This keeps
the memory write inside the authorized scope. Run the Stop check from that
project directory. Existing projects keep their established marker and memory.
If a Stop check reports a missing node, save the evidence in that same project
and rerun the check. Never change gate mode to hide a missing record.
This working agreement is for every AI client that supports MCP. Read this guide
as a local file. The Owner and Orchestrator work together on real workspace files;
MCP verifies work and records evidence. MCP is not a replacement spec editor.

## Orchestrator working standard — Owner direction 2026-11-29
Read the real workspace design before producing code. Write a design detailed
enough that a Worker need not invent externally observable behavior. One module
is valid; split by coherent responsibilities and testable contracts, not size
targets. For multiple modules, specify their connections before production.

- State purpose/non-goals, exact entry points, file responsibilities and processing
  sequence. Each stage identifies inputs, outputs, rules and preserved boundaries.
- Define nested I/O types, units, bounds, missing/invalid values and defaults.
  For stateful work define state + event + condition -> next state + side effects,
  including timeout, retry/duplicate, cancellation and restart where applicable.
- Define hard failure versus degradation, reason-code mappings, invariants and
  evidence outputs. Bind each requirement to concrete inputs/expected outcomes
  and executable acceptance tests; a scenario list is not executed evidence.
- DNA describes the nature of the work and its design principles. KAMI states
  coding and verification conventions. Keep both names and preserve their useful
  content; neither is an extra permission system.
- Give the Worker an explicit handoff: exact spec paths/version, inputs to read,
  scope, files/responsibilities, behavior that must not change, complete runnable
  deliverables, and verification commands/tools. No placeholders or invented PASS.
- AI performs authorized implementation, test execution and Factory-A submission
  itself. Historical "human-run only" rules in reference packs are superseded
  for this workflow. Do not add tokens, logins or Owner approval rounds unless
  explicitly requested. Raise actual unresolved design conflicts, not routine edits.
- Use Factory-A for real verification -> Vault -> wiring/integration verification.
  Report verified X/N with spec/receipt paths and wiring status separately.
  Missing tools or unsupported checks mean BLOCKED/unverified, never self-certified.

These are authoring requirements, not a claim that the current structural validator
can prove prose completeness. Before submission, the Orchestrator checks the design
for missing behavior and cross-file contradictions; automated checks verify only
their implemented scope. Do not weaken requirements to fit a narrower adapter.

## Spec pack and examples
Use the project's existing layout. Preserve distinct roles: SMART_SPEC/P-SPEC,
GOLDEN_IO, REASON_CODES, INVARIANTS, executable GOLDEN_TESTS, DNA, KAMI and module
handoff prompt. A document may combine explanatory roles, but machine-consumed
contracts must remain in the paths/formats selected by SPEC_PACK and the engine.
Verification currently requires the first five roles plus runtime profile/cases
for full observed AIEL-T. Authoring additionally checks master/module prompts,
KAMI and DNA. Do not count files or force seven tests to judge completeness.
Keep requirement -> contract/invariant -> test/case -> evidence links in existing
spec files; do not create a second tracking system.

Local reference root:
`<optional-reference-pack>/`
- `A_standard/`: shared principles; adapt domain-specific rules, not trading defaults.
- `B_modules/trinity_m1/`: worked module design and executable golden tests.
- `prompts/Master_prompt_trinity_m1.txt`: explicit stage/file/behavior handoff example.
For first-time authoring or an incomplete handoff, read these concrete examples,
not just their filenames. They illustrate detail, not universal 11-file/7-test/
line-count requirements. Existing project-specific examples may supply the same
detail. Never execute historical integration commands merely because an example
contains them. Missing examples must be reported, not claimed as read.

## Start with the real workspace (no extra Owner steps)
1. Identify the active project root from the task and its README/instructions.
   Read its current Master Spec/Smart Spec, module inventory and versioned P-SPECs,
   I/O/wiring contracts and any existing progress/evidence files directly from disk.
   Follow paths declared in that project; names/layout may differ. The nearest
   `.factory-a` marker selects memory, not necessarily the project root.
2. State the actual spec paths/version, module count and current work. For a new
   project, draft the design in its existing workspace and discuss substantive
   ambiguities with the Owner before production. If files conflict or are missing,
   identify the exact gap; do not invent a spec from chat or require an export.
3. Continue with existing valid approval and work inside the module contract.
   Keep human review available through the real files. A material spec change
   needs review/versioning; routine implementation inside that approved scope
   does not need another conversation approval on every edit. Never weaken tests
   or silently change the approved design. The owner-authorized local workspace mode does not require signed capabilities.
4. Use Factory-A MCP for spec validation, job submission, verification and durable
   status. `factory_a_production_guide` is an optional API reference, not a mandatory
   first call. `job_brief` can recover/cross-check a job but never replaces reading
   the current source files. If local files and the approved job hash disagree,
   report the mismatch and use the reviewed revision process before certification.
5. Report progress from the actual inventory and current verification evidence.
   Keep the existing project layout. No extra form, status database, manual Worker
   launch, login per edit, or mandatory duplicate status file is introduced.

## Progress report for every client
At start/resume, module completion or failure, and handoff, report:
`Modules: verified X/N | working: <IDs> | remaining/blocked: <IDs + reason> | wiring: <status>`
Include the current spec version/path and receipt/report paths; include job ID
when one exists. Count each current module once. Distinguish written/submitted,
verified, stale and blocked: QUEUED or worker-done is not verified. Reused modules
count only with matching current spec/code/engine evidence. Show wiring and
project integration separately; X/N modules does not imply project VERIFIED.
If verification evidence is unavailable, say "not yet verified" or "unknown",
not PASS. Update an existing progress file when appropriate and give a concise
chat report; the Owner is not required to maintain a second tracking system.
For example (illustration only): `verified 2/5 | working M3 | remaining M4,M5 |
wiring not yet verified`, followed by the real file/evidence links.

## Design before code
Smart Spec is a production design. Use one module when sufficient. Multi-module
work requires a Master Spec, explicit module inventory, versioned P-SPEC per
module, and wiring before implementation. No inferred or optional wiring.
`production/specification.py` defines the structural contract. Declare purpose,
state, timing, error behavior, invariants, reason codes, acceptance tests, allowed
write paths and typed ports (direction, unit, access, condition, source).
Golden I/O type must match each port. Unit bindings live in Golden I/O top-level
`port_units` (`input.value`, `output.value`), not unsupported schema keywords.

Structural validity does not prove semantic correctness. Review the design and
fixtures, then confirm its exact digest through job_approve; this records the reviewed design, not an extra permission request. Module contract_files
hashes include SMART_SPEC, Golden I/O, invariants, reason codes, golden tests,
verification profile and approved runtime cases. Workers may change only their
declared package write_scope. Changing a contract requires a new reviewed spec.

Recommended authoring after design: AIEL0 complete implementation from spec ->
AIEL1 structural refinement without behavior change -> AIEL2 performance and
robustness within the contract -> AIEL3 documentation and verified delivery.
These are guidance, not a fixed four-agent
chain. Existing code and modern agents may submit directly after design approval.
Acceptance remains G-score >= 0.99 AND all mandatory checks, never rounding up.

## Job lifecycle
1. `factory_a_job_open(workspace, request_id, spec)` persists SPEC_REVIEW.
2. `factory_a_job_approve(job_id, spec_sha256)` confirms the exact spec digest. Local workspace mode needs no token or extra Owner approval round.
3. Any authorized Worker/Orchestrator reads the actual approved workspace files,
   optionally cross-checks `factory_a_job_brief`, writes within the approved scope,
   then calls `factory_a_job_submit`.
4. Submit snapshots bytes and queues detached verification. Closing the chat does
   not terminate the runner. Fresh MCP startup resumes an interrupted queue.
5. Native four-engine observed AIEL-T + golden tests precede Gate C receipt;
   native M8/Stage2/M7 verifies each module. Exact versions enter module Vault.
6. Actual wiring runs twice on reviewed integration cases, then native downstream
   validation checks the project. Only then is a project receipt VERIFIED.
7. FAIL produces REWORK with evidence; after three attempts BLOCKED. The server
   does not spend worker tokens in an unbounded repair loop. Worker selection is
   flexible: existing DeepSeek/Kimi tools, external agent or interactive author.
8. `factory_a_job_status` returns durable state, event history, heartbeat and
   evidence freshness. Changed evidence makes the displayed result STALE.
   Success and failure are automatically published as append-only memory nodes.

The ODE reuse is the headless operation/event/report/archive pattern, not its UI
or prompt-driven audit. Micro-PAL's offline-compiled C ABI policy permits the
reviewed production actions; signed-mode deployments additionally check project/spec/action capabilities. Local workspace mode does not require those tokens. The production transaction
layer adds SQLite persistence and a runner lock. Module reuse requires matching module spec, code and engine hashes. A new
project receipt explicitly adopts reusable old module receipts; it does not
rewrite their history. A wiring failure leaves unrelated certified modules intact.

## Supported execution contract (explicit, fail closed)
This adapter executes trusted local Python packages exposing `run(dict)` with
JSON outputs and finite reviewed predicates. Wiring supports an acyclic graph of
named dictionary fields with `execution: copy_always`. Integration cases at
`integration/cases.json` specify inputs and expected outputs for every module;
their hash is approved in integration_contract_files. Other languages, arbitrary
conditional/feedback schedulers, hardware timing and untrusted uploaded code are
NOT silently certified: they need their own reviewed adapter.

The four engines prove observed predicates on the declared cases, not universal
correctness of natural-language prose. Native downstream M7 retains its original
test-result replay scope; additional module observations and wiring replay are
recorded separately. Full here means all declared supported stages ran, not all
possible behavior of a machine.

## Local workspace workflow (current installation)
The Owner selected authorization_mode=local_workspace. Omit token on job_open, job_approve, job_submit, job_status and job_brief. No key access, signer, login or extra permission round is required. job_approve confirms the reviewed exact digest; it is not certification. All Spec/contract/scope/verification/Vault/Wiring checks remain. This is a trusted local workflow, not an identity boundary.

## Optional signed deployment configuration (not required locally)
`python -m production.owner init --config <runtime>/production-config.json
--state <state-directory> --core <runtime>/stage_tests --workspace <allowed-root>
--private-key <operator-directory-outside-workspaces>/private.pem`

Only run initialization once. The MCP config contains the public key and engine
pin. Operator CLI `production.owner issue` issues time-limited capabilities for
create, approve_spec, submit, read; scope is project + exact spec digest + action.
Do not give a Worker an approve_spec capability. Delegation is explicit. Private
keys are not tool arguments and are never logged. Protect operator keys and state
with Windows account/ACL separation when enforcing against an untrusted agent.
Same-account terminal access is outside the MCP security boundary; this is not a
sandbox and must not be advertised as one. Existing FCAWriter/EVBOX contracts are
unchanged and are not prerequisites for this production API.

## Compatibility and rollback
Existing MCP endpoint and memory/PAL/ACO tools remain. Legacy run_gate is a
diagnostic route, not production acceptance; undeclared multi-module wiring is
rejected at its MCP entry. No old Vault/Frozen/main Worker files are migrated.
The adoption record and backup directory identify changed Runtime files. Rollback
restores those files and source manifest; leave the durable state for audit.
Do not replace an engine pin automatically when source changes.

## Automatic runner supervision (Windows)
The existing detached runner claims work under one exclusive lock and records a unique runner ID, PID, config/implementation digest and artifact digest. No new Windows login or icon is needed. Native verification subprocesses use a Windows Job Object, start the target only after assignment, cap each output stream at 1 MiB, and terminate descendants after completion or timeout. Cleanup must be verified; otherwise verification fails. Each native step retains a supervision JSON record, including failures. This reuses the standalone FCAWriter process supervisor with recorded source hashes; no FCAWriter campaign or account configuration is imported. This is process lifetime control, not OS privilege isolation against an Admin agent. Non-Windows still uses the prior subprocess adapter and does not claim Windows supervision.

## Compiled Micro-PAL production policy (automatic at use time)
The fixed create/approve_spec/submit/read policy is built offline with the existing
Micro-PAL .paw build_guard proof checks and JSON-to-C compiler, then MSVC produces
pal_gate.dll. Build records bind schema, .paw receipts, compiler/header/adapter,
generated C and DLL hashes; a finite cross-product checks native/.paw parity.
The C ABI binding validates exact NUL-free strings and dispatches the same values;
there is no implicit object conversion or lossy UTF-8 replacement. Native policy
acceptance alone cannot approve a project: the signed project/spec/action capability
is mandatory only in signed mode. Missing/changed native assets refuse; no Python-policy fallback.
No runtime compilation, extra tool, login or Owner step is introduced. This applies
to the production job API, not a migration of every legacy MCP tool or other products.
Compiled policy version: production/native_policy/manifest.json (Windows x64).

## Shared assets (Windows v1)
Large exact source/runtime trees can be declared once in project shared_assets and referenced by module asset_refs. See SHARED_ASSETS_GUIDE.md for the manifest, original guard adapter, scoped environment and replay route. Normal ZIP/file limits stay unchanged; shared bytes and guards are bound to receipts/reuse/freshness. No new permission or MCP tool is required.

## Multi-language quality gates and foreign bridge (v1)
Use `factory_a_language_discover(root)` for read-only bounded workspace discovery across Python/JS/TS/Go/Rust/SQL/JSON/YAML, `factory_a_language_check(root, language, options)` for fail-closed disposable-copy quality checks (`scope=LANGUAGE_QUALITY_ONLY`; never Factory-A VERIFIED), and `factory_a_language_prepare(module_dir, module_id, language, entry, options)` to generate hash-bound `json-stdio-v1` bridge contract files (`__init__.py`, `_fca_bridge.py`, `bridge.json`) before `spec_check`/`job_open`/`job_approve`/`job_submit`. See `LANGUAGE_GATES.md` and `CREATE_GATE_PLUGIN.md` for official coverage, honest limitations, and declarative custom plugin schema v1.


## Engine 0.9.6 authoring and BYOK

Use one local configuration for all IDEs running under the same Windows account.
`python mcp_server/worker_credentials.py upsert --id my-api --base-url https://gateway.example/v1 --model model-id --index 0 --key-stdin`
prompts for the secret in a terminal and stores it in Windows Credential Manager.
`--preset deepseek` (or another existing route ID) copies its endpoint and model.
`list`, `remove --id my-api` and `skip` are available. Environment-based keys
continue to work. With no explicit path, the machine setting is
`%LOCALAPPDATA%/Factory-A/workers.yaml`. An absolute `FACTORY_WORKER_CONFIG`
overrides that path. Route order is the YAML list order.

Call `factory_a_job_author` with action `enqueue` on an already approved
production job. Request fields are `job_id`, `source`, `request_id`, `targets`,
`prompt` and optional `max_external_routes` (0 to 4, 1 by default). This budgets
API calls, not tokens or currency. Provide the actual scoped implementation brief.
The scope only admits edits already authorized by the module write scope.
Existing approved golden tests and contract hashes are immutable. Test code
can be authored only at paths approved by the module's write scope. Draft golden
tests require review before promotion into the contract.

Use action `status` with `authoring_id`, and query ordinary job status after
`VERIFICATION_QUEUED`. A host with its own subagent capability can claim a
`HOST_PENDING` task using action `claim` and origin `host_subagent`. A host
without delegation can claim as `orchestrator`. The host runs the actual work
and returns exact target contents using action `complete` with its lease and
`files` map. Origin and optional model in this route are host-reported.
`cancel` revokes an authoring lease or pending item before verification commit.
An in-flight API call may still be charged. Restart sends an interrupted external
request to the host instead of paying to repeat it.
