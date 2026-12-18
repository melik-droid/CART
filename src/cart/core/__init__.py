"""Protocol core: packet format, packetizer, sender and receiver (A2, A3, Alperen).

Network-agnostic: events in, actions out. No sleep, sockets or system clock here,
so the same code runs in the simulator and over UDP.
"""
