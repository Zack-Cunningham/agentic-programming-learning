## Goal

## Input contract

- Model.xml contains a model elemnet with asset elements carrying unique ID and type attributes
- settings.json contains allwed_asset_types as an array
- mappings.json contains a required default_type
- assets.csv contains asset_id and typoe columns
- lookup.csv contains type and description columns

## Validation rules

### RULE001
- valid input passes
    
### RULE002
- malformed xml fails
    - severity: high
### RULE003
- malformed json fails
    - severity: high
### RULE004
- missing assets.csv column fails
    - severity: medium
### RULE005
- duplicate asset_id fails
    - severity: medium
### RULE006
- blank asset_id fails
    - severity: medium
### RULE007
- unknown asset type fails
    - severity: medium
### RULE008
- invalid mapping default_type fails
    - severity: medium
### RULE009
- xml/csv ID mismatch fails
    - severity: high
### RULE010
- duplicate lookup type fails
    - severity: medium
### RULE011
- path outside sample-data is rejected
    - severity: low
### RULE012
- missing input file produces a controlled finding
    - severity: low

## Output schema

## Security boundaries

## Acceptance Criteria
