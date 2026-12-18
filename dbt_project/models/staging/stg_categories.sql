select category_id, initcap(trim(category_name)) as category_name, description, updated_at
from {{ source('staging', 'categories') }}
