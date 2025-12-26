import random
import sys

# Simple Miller-Rabin Primality Test
def is_prime(n, k=40):
    if n == 2: return True
    if n % 2 == 0: return False
    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2
    for _ in range(k):
        a = random.randrange(2, n - 1)
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True

def getPrime(bits):
    while True:
        n = random.getrandbits(bits)
        # Ensure n is odd and has the correct bit length
        n |= (1 << (bits - 1)) | 1
        if is_prime(n):
            return n

p, q, r, s = getPrime(256), getPrime(256), getPrime(256), getPrime(256)
e = 521

def get_d(p, q):
    try:
        return pow(e, -1, (p - 1) * (q - 1))
    except ValueError:
        # If inverse doesn't exist, just retry (unlikely with prime e=521)
        return 0

n1, n2, n3, n4 = p * q, q * r, r * s, s * p
d1, d2, d3, d4 = get_d(p, q), get_d(q, r), get_d(r, s), get_d(s, p)

# If any d is 0, just restart (very lazy check simulation)
if 0 in [d1, d2, d3, d4]:
    print("Failed to generating keys (inverse error), retrying not implemented")
    sys.exit(0)


print(f"Real n1: {n1}")
print(f"Real n4: {n4}")

def enc(v):
    v = pow(v, e, n1)
    v = pow(v, e, n2)
    v = pow(v, e, n3)
    v = pow(v, e, n4)
    return v

def dec(v):
    v = pow(v, d4, n4)
    v = pow(v, d3, n3)
    v = pow(v, d2, n2)
    v = pow(v, d1, n1)
    return v

# Attack Simulation
print("Simulating estimation attack...")

# 1. Estimate n1 using dec oracle
samples = []
for _ in range(5000):
    r_val = random.getrandbits(1024) 
    res = dec(r_val)
    samples.append(res)

n1_est = max(samples)
print(f"Est n1:  {n1_est}")
print(f"Real n1: {n1}")
diff_n1 = n1 - n1_est
print(f"Diff n1: {diff_n1}")
print(f"Error ratio: {diff_n1 / n1}")

# 2. Estimate n4 using enc oracle
samples_enc = []
for _ in range(5000):
    r_val = random.getrandbits(1024)
    res = enc(r_val)
    samples_enc.append(res)

n4_est = max(samples_enc)
print(f"Est n4:  {n4_est}")
print(f"Real n4: {n4}")
diff_n4 = n4 - n4_est
print(f"Diff n4: {diff_n4}")

if diff_n1 > 0 and diff_n1 < n1 * 0.01:
    print("n1 estimation success!")
else:
    print("n1 estimation failed/poor")
