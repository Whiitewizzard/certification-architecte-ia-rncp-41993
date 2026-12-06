# Module `dynamodb`

Fraud feature store — single-table design, On-Demand billing.

## Design

- **Composite key** `entity_id` (customer / card hash) + `feature_window` (`7d`, `30d`, `90d`)
- **On-Demand** billing — unpredictable traffic (Black Friday 10× spikes), no capacity planning needed
- **Streams** `NEW_AND_OLD_IMAGES` — downstream Lambda can propagate changes to Redshift / S3
- **PITR** continuous backup last 35 days
- **TTL** on `expires_at` for automatic aging-out
- **CMK encryption** at-rest + deletion protection

## Access pattern

```python
# Example read (fraud scoring Lambda)
response = table.get_item(
    Key={"entity_id": card_hash, "feature_window": "7d"}
)
features = response.get("Item")  # < 1 ms with partition key
```

## Cost

~ $1 100-1 300 / month at 10 Mrd reads + 500M writes. DynamoDB Reserved Capacity cuts this in half for predictable baseline traffic.
