typedef unsigned U;
_Static_assert(sizeof(U) == 4, "32-bit words");

// Modular sequence number comparison. Exclude equality and half a turn.
U ahead(U x, U y) { return x != y && x - y < 0x80000000u; }

// Floor midpoint of two unsigned fixed-point samples, without overflow.
U mid(U x, U y) { return (x >> 1) + (y >> 1) + (x & y & 1); }
U wide(U x, U y) { return ((unsigned long long)x + y) >> 1; }

// Busy low slots before the first free slot. All busy returns all ones.
U busy(U x) { return (~x & (x + 1)) - 1; }

// Clamp unsigned sample to one byte.
U clip(U x) { return x < 255 ? x : 255; }

// One reflected CRC-8/MAXIM bit step for a byte (extended to any word).
U crc(U x) { return (x >> 1) ^ ((0u - (x & 1)) & 140); }

// Control: same sequence predicate after spelling out the signed trick.
// Uses this target's unsigned-to-signed conversion for out-of-range values.
U signed_delta(U x, U y) { return (int)(x - y) > 0; }
U prefix(U x) { return x & ~(x + 1); }
