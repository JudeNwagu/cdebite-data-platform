{% macro sheets_serial_to_date(column_name) -%}

    dateadd(
        day,
        floor({{ column_name }})::integer,
        '1899-12-30'::date
    )

{%- endmacro %}


{% macro sheets_serial_to_timestamp(column_name) -%}

    dateadd(
        second,
        round({{ column_name }} * 86400)::number(38, 0),
        '1899-12-30 00:00:00'::timestamp_ntz
    )

{%- endmacro %}
