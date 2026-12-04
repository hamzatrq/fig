# Module: launcher

The program that starts worker sessions so nobody has to wake an agent. It asks
the board which projects have work for which vendor, starts a vendor's
command-line agent in a fresh sandbox for it, and ends the session when the
agent stops or its time is up. It never claims work itself.
