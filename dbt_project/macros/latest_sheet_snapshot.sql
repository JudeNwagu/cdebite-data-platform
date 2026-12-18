{% macro latest_sheet_snapshot(entity) -%}

    select *
    from {{ source('raw', entity) }}
    qualify dense_rank() over (
        order by _ingested_at desc, _batch_id desc
    ) = 1

{%- endmacro %}
