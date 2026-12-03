# orders: examples

## E-1  A standard order from a non-member costs 5 to deliver
Checks: C-1

Given a draft order with standard delivery from a shopper who is not a member
When the shopper places it
Then the order is placed and its fee is 5

## E-2  An express order from a member costs 10 to deliver
Checks: C-1

Given a draft order with express delivery from a member
When the member places it
Then the order is placed and its fee is 10

## E-3  Cancelling within the hour
Checks: C-2

Given an order placed 20 minutes ago
When the shopper cancels it
Then the order is cancelled and the payment is returned

## E-4  The place button is only there for drafts
Checks: S-1

Given a placed order
When the shopper opens the order page
Then the page shows the fee and has no button "Place order"
