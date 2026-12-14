{# Deterministic surrogate key: same business key -> same hash every run, so facts can compute it without joining. #}
{% macro surrogate_key(column) -%}
    md5(cast({{ column }} as text))
{%- endmacro %}
