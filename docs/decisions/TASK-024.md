# TASK-024: LLM documentation (self hosted, intent, prompts, orchestration)
> Source: tasks/tasks.md

## Context
- Describe the self hosted setup with Ollama
- Document model choice, model version, and resource needs
- Document the LLM client adapter and timeouts
- Show the intent categories and the prompt template
- Explain fallback heuristics when JSON is invalid
- Document the chat orchestrator: inputs, facts, prompt shape, output
- Add safety notes and guardrails

## Options Considered
- Option A: Basic documentation with minimal details (Pros: Quick, Cons: Limited usefulness)
- Option B: Comprehensive documentation with examples and diagrams (Pros: Complete, maintainable, Cons: More work)
- Option C: Auto-generated documentation only (Pros: Always current, Cons: Limited context, poor readability)

## Decision
- Chosen approach: Comprehensive manual documentation with detailed examples and visual diagrams
- Created modular documentation structure covering all aspects of LLM integration
- Used Mermaid sequence diagram to visualize the complete chat flow
- Included practical examples, curl commands, and troubleshooting guides

## Impacts
- Performance: No runtime impact, documentation only
- Complexity: Increased documentation maintenance overhead
- Security/Privacy: Documentation includes comprehensive safety measures
- Compatibility: Covers both Ollama and mock LLM configurations
- Risks & Mitigations: 
  - Risk: Documentation drift - Mitigation: Regular review and updates
  - Risk: Information overload - Mitigation: Clear structure and navigation

## Implementation Notes (incremental log)
- [2024-12-19 19:00] Created docs/llm/setup_ollama.md with comprehensive Ollama setup guide
- [2024-12-19 19:20] Implemented docs/llm/intent.md with intent categories, schema, and prompt examples
- [2024-12-19 19:40] Created docs/llm/orchestrator.md showing RAG implementation and service integration
- [2024-12-19 20:00] Implemented docs/llm/safety.md with comprehensive safety measures and guardrails
- [2024-12-19 20:20] Created docs/llm/diagrams/llm_flow.mmd sequence diagram for complete chat flow

## Validation
- Test plan summary: Documentation review and completeness check
- Acceptance criteria checklist:
  - ✓ docs/llm/setup_ollama.md shows install steps, env vars, and health checks
  - ✓ docs/llm/intent.md lists categories, schema, and prompt with examples
  - ✓ docs/llm/orchestrator.md shows how services are called and facts are built
  - ✓ docs/llm/safety.md lists limits, max tokens, and blocked patterns

## Outcome
- Final state: Complete LLM documentation with setup, intent, orchestration, safety, and flow diagrams
- Follow-ups: Regular documentation updates as LLM integration evolves
- Links: 
  - Ollama Setup: docs/llm/setup_ollama.md
  - Intent Classification: docs/llm/intent.md
  - Chat Orchestration: docs/llm/orchestrator.md
  - Safety & Guardrails: docs/llm/safety.md
  - Flow Diagram: docs/llm/diagrams/llm_flow.mmd
