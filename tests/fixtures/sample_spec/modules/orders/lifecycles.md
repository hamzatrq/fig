# orders: lifecycles

## L-1  Order lifecycle
Uses: EN-1
States: draft, placed, cancelled
Otherwise: refuse INVALID_STATE

| From | Event | Condition | To | Effect |
|---|---|---|---|---|
| draft | place | - | placed | the fee is fixed |
| placed | cancel | within one hour of placing | cancelled | the payment is returned |
| placed | cancel | later than one hour after placing | refuse TOO_LATE | - |
