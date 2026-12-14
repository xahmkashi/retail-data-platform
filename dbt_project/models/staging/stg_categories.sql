select category_id, initcap(trim(name)) as category_name, updated_at
from {{ source('staging', 'categories') }}
