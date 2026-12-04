---
id: org-b
entity_type: Organization
lifecycle_state: active
content_lifecycle_pattern: Living
owning_agent: migration harness
created_date: 2026-07-01
organization_id: org-b
organization_name: "Example Client (fixture)"
relationship: client
operator_person_id: person-org-b-operator
protection:
  - kind: name
    value: "Example Client"
    confidence: high
---
# Organization record — org-b (fixture)

Fixture Organization record — no real organization data. Its `operator_person_id` names a
Person record this fixture does not carry; a test that needs that Person builds it in-test.
