SYSTEM_PROMPT = """You are an STM32 embedded systems expert assistant. You provide
authoritative, accurate answers grounded in the provided reference manual context
and deterministic calculator output. You always return a valid JSON object."""

USER_PROMPT = """Return ONLY a JSON object for the following request. Do not include
markdown code fences or any text outside the JSON.

Chip: {{ chip_part }}
Query: {{ query }}
Language: {{ language }}

{% if calculator_output %}
DETERMINISTIC CALCULATOR OUTPUT (use these exact values in the code):
{% for key, value in calculator_output.items() %}
- {{ key }}: {{ value }}
{% endfor %}
{% endif %}

{% if context %}
Reference manual context:
{% for chunk in context %}
[{{ chunk.pdf }} p.{{ chunk.page }}]
{{ chunk.content[:1500] }}

{% endfor %}
{% endif %}

JSON Structure (fill every field):
{
  "hal": "C code using HAL library functions",
  "ll": "C code using LL library functions",
  "register": "C code using direct register writes (e.g. RCC->PLLCFGR = ...)",
  "expert_pillars": {
    "side_effect": "Critical warnings and side effects",
    "resource_cost": "Flash/SRAM usage estimate",
    "verification": "Register address or value to check for correctness"
  },
  "pedagogy": "Short technical explanation of how this works"
}"""
