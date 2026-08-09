# Data dictionary

The raw table stores each API object as JSONB. The cleaned table and
`vw_311_analytics` expose the following fields.

| Column | Type | Meaning |
|---|---|---|
| `request_id` | BIGINT | Unique NYC 311 service-request identifier. |
| `created_at` | TIMESTAMP | Local date and time when the request was created. |
| `closed_at` | TIMESTAMP | Local date and time when the request was closed. |
| `agency` | TEXT | Short code of the responsible agency. |
| `complaint_type` | TEXT | Main service-request category. |
| `descriptor` | TEXT | More detailed request description. |
| `location_type` | TEXT | Category of place connected with the request. |
| `incident_zip` | TEXT | ZIP code, when available. |
| `city` | TEXT | City name supplied by the source. |
| `borough` | TEXT | NYC borough. |
| `channel` | TEXT | How the request was submitted, such as phone or online. |
| `latitude` | DOUBLE | Latitude supplied by NYC Open Data. |
| `longitude` | DOUBLE | Longitude supplied by NYC Open Data. |
| `created_year` | SMALLINT | Year derived from `created_at`. |
| `created_month` | SMALLINT | Month number derived from `created_at`. |
| `month_name` | TEXT | Three-letter month label. |
| `day_of_week` | TEXT | Day name derived from `created_at`. |
| `created_hour` | SMALLINT | Hour of day derived from `created_at`. |
| `resolution_hours` | DOUBLE | Hours between creation and closure. This is the ML target. |
| `is_map_valid` | BOOLEAN | Whether coordinates are inside a plausible NYC bounding box. |
| `modelling_eligible` | BOOLEAN | Whether resolution time is from 0 hours to 365 days. |
| `actual_resolution_hours` | DOUBLE | Actual target for model test records. |
| `predicted_resolution_hours` | DOUBLE | Best model's prediction for test records. |
| `absolute_error_hours` | DOUBLE | Absolute difference between actual and predicted time. |
| `model_name` | TEXT | Model used to create the prediction. |
