---
id: proj-b-rollup
entity_type: Project Rollup (composed)
owning_agent: ppm-agent
content_lifecycle_pattern: Living
project_id: proj-b
portfolio_id: port-b
last_published: 2026-07-15
status: red
top_risks:
  - risk: "Data migration reconciliation fails on ~3% of rows"
    owner: "DataLead-B"
    mitigation: "Root-cause the mismatch; add a reconciliation gate before go-live"
key_dependencies:
  - from: proj-b
    to: proj-a
    state: broken
  - from: proj-b
    to: billing-gateway
    state: open
  - from: proj-b
    to: proj-a-golive
    state: open
capacity_signal: {utilization: 0.62, gap_rag: red}
milestone_delta:
  next_milestone: "Go-Live readiness review"
  target: 2026-07-20
  actual: ""
  state: at-risk
cross_project_conflicts:
  - conflict: "Contended integration-test window with Alpha"
    projects_affected: [proj-a, proj-b]
    owner: "DBA-Lead"
    mitigation: "Split the shared window; Beta takes mornings"
  - conflict: "Release-train slot shared with the sibling project"
    projects_affected: proj-a, proj-b
    owner: "RTE-B"
    mitigation: "Alternate slots by sprint"
---
# Project Rollup — Project Beta (fixture)

Fixture rollup entity — no real project data. Its `last_published` equals the
other rollup's, so both read 0 business days old at the `--self-test` anchor. `capacity_signal` is authored in INLINE FLOW style
and `projects_affected` as an inline flow list, to exercise those parse paths.
