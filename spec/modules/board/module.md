# Module: board

The one place that holds live state: which targets exist, what state each is in,
who holds it, and what is waiting for the owner. Workers, the judge and the
console all talk to it over HTTP. It never runs tests and never writes code.
