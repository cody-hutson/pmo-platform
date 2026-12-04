---
id: org-a
entity_type: Organization
lifecycle_state: active
content_lifecycle_pattern: Living
owning_agent: migration harness
created_date: 2026-07-01
organization_id: org-a
organization_name: "Organization A (fixture)"
relationship: employer
operator_person_id: person-org-a-operator
protection:
  - kind: name
    value: "Organization A"
    confidence: high
---
# Organization record — org-a (fixture)

Fixture Organization record — no real organization data. Its `operator_person_id` names a
Person record this fixture does not carry; a test that needs that Person builds it in-test.
