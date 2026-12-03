# orders: contracts

## C-1  Place an order
Serves: J-1
Uses: EN-1, L-1, R-1, I-1

`POST /orders/<number>/place` places a draft order and fixes its fee from the
delivery fee table.

## C-2  Cancel an order
Serves: J-2
Uses: C-1, L-1

`POST /orders/<number>/cancel` cancels a placed order within one hour of
placing it and returns the payment.

## C-3  Award loyalty points
Serves: J-3
Uses: EN-1

Adds one loyalty point to the shopper for every order placed.
