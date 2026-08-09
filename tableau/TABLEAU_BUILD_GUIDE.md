# Tableau Public dashboard build guide

Data source: `data/processed/tableau_311_export.csv`

Dashboard name: **NYC 311 Service Requests: Volume, Resolution Time and ML Predictions**

## Connect the data

1. Open Tableau Public Desktop.
2. Choose **Text file** and select `tableau_311_export.csv`.
3. Confirm `created_at` is Date & Time.
4. Confirm latitude, longitude, resolution and prediction fields are numbers.
5. Assign `latitude` as Latitude and `longitude` as Longitude if required.

## Worksheet 1 - Request map

1. Drag `longitude` to Columns and `latitude` to Rows.
2. Choose Map or Density marks.
3. Drag `request_id` to Detail.
4. Drag `borough` to Color.
5. Filter `is_map_valid` to True.
6. Name the sheet `Request Map`.

## Worksheet 2 - Monthly request trend

1. Drag `created_at` to Columns and select Month as a continuous date.
2. Drag `request_id` to Rows and change aggregation to Count.
3. Select a line chart and show markers.
4. Name it `Monthly Request Trend`.

## Worksheet 3 - Top complaint types

1. Drag `complaint_type` to Rows.
2. Drag `request_id` to Columns and use Count.
3. Sort descending.
4. Apply a Top 10 filter by count of `request_id`.
5. Name it `Top Complaint Types`.

## Worksheet 4 - Actual versus predicted

1. Filter out Null `predicted_resolution_hours` values.
2. Drag `actual_resolution_hours` to Columns.
3. Drag `predicted_resolution_hours` to Rows.
4. Set both to Dimension or use AVG at request level.
5. Drag `request_id` to Detail.
6. Choose Circle marks and reduce opacity.
7. Add a reference line if available.
8. Name it `Actual vs Predicted Resolution`.

## Dashboard and filters

1. Create a dashboard around 1,300 x 800 pixels.
2. Put the map and trend on the top row.
3. Put complaint types and actual-versus-predicted on the bottom row.
4. Add `borough`, `agency`, and `complaint_type` as filters.
5. For each filter, choose **Apply to Worksheets > All Using This Data Source**.
6. Add a short subtitle explaining that the data is a month-stratified 2025 sample.

## Publish

Select **Server > Tableau Public > Save to Tableau Public**. Copy the public
URL, test it in an incognito browser, and place it in the report and README.

The supplied `reports/figures/dashboard_preview.png` shows the intended visual
arrangement but is not a replacement for the required Tableau Public workbook.
