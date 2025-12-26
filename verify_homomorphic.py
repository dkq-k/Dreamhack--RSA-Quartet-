import random
import sys

# Standard modular inverse
def modinv(a, m):
    m0, x0, x1 = m, 0, 1
    if m == 1: return 0
    while a > 1:
        q = a // m
        m, a = a % m, m
        x0, x1 = x1 - q * x0, x0
    if x1 < 0: x1 += m0
    return x1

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
        n |= (1 << (bits - 1)) | 1
        if is_prime(n):
            return n

print("Generating primes...")
p, q, r, s = getPrime(256), getPrime(256), getPrime(256), getPrime(256)
e = 521

n1, n2, n3, n4 = p * q, q * r, r * s, s * p
print(f"n1: {n1}")
print(f"n4: {n4}")

def enc(v):
    v = pow(v, e, n1)
    v = pow(v, e, n2)
    v = pow(v, e, n3)
    v = pow(v, e, n4)
    return v

def dec(v):
    try:
        d4 = modinv(e, (s-1)*(p-1))
        d3 = modinv(e, (r-1)*(s-1))
        d2 = modinv(e, (q-1)*(r-1))
        d1 = modinv(e, (p-1)*(q-1))
    except:
        print("Inverse error, restart script")
        sys.exit(1)
        
    v = pow(v, d4, n4)
    v = pow(v, d3, n3)
    v = pow(v, d2, n2)
    v = pow(v, d1, n1)
    return v

# Test Homomorphic property for enc (mod n4)
print("\nTesting ENC homomorphic property...")
a = 2
b = 3
c = 6
ea = enc(a)
eb = enc(b)
ec = enc(c)

diff = (ea * eb) - ec
print(f"Enc Diff: {diff}")
print(f"Diff % n4 == 0: {diff % n4 == 0}")

# Test Homomorphic property for dec (mod n1)
print("\nTesting DEC homomorphic property...")
da = dec(a)
db = dec(b)
dc = dec(c)

diff_dec = (da * db) - dc
print(f"Dec Diff: {diff_dec}")
print(f"Dec Diff % n1 == 0: {diff_dec % n1 == 0}")
