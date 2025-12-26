import socket
import time
import math
import random
import sys

# --- Configuration ---
HOST = 'host1.dreamhack.games'
PORT = 24185

# --- Helpers ---
def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def modinv(a, m):
    return pow(a, -1, m)

class Remote:
    def __init__(self, host, port):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.s.connect((host, port))
        self.buf = b""

    def read_until(self, delim):
        while delim not in self.buf:
            data = self.s.recv(4096)
            if not data:
                break
            self.buf += data
        pos = self.buf.find(delim)
        ret = self.buf[:pos+len(delim)]
        self.buf = self.buf[pos+len(delim):]
        return ret

    def sendline(self, line):
        self.s.sendall(line + b"\n")

    def recvline(self):
        return self.read_until(b"\n")
    
    def interactive(self):
        import telnetlib
        t = telnetlib.Telnet()
        t.sock = self.s
        t.interact()

def get_enc(r, val):
    r.read_until(b"> ")
    r.sendline(b"1")
    r.read_until(b"pt > ")
    r.sendline(str(val).encode())
    line = r.recvline().decode()
    # output: "enc(val) = 12345..."
    return int(line.split(" = ")[1])

def get_dec(r, val):
    r.read_until(b"> ")
    r.sendline(b"2")
    r.read_until(b"ct > ")
    r.sendline(str(val).encode())
    line = r.recvline().decode()
    return int(line.split(" = ")[1])

# --- Attack ---
def solve():
    print("[*] connecting...")
    rem = Remote(HOST, PORT)

    def recover_modulus(is_n4):
        # is_n4=True: recover n4 using diff = x - enc(dec(x))
        # is_n4=False: recover n1 using diff = dec(enc(m)) - m
        
        diffs = []
        # Need enough samples to get at least 2 valid ones. 12% success prob.
        # 50 samples -> exp 6 valid.
        print(f"[*] collecting samples for {'n4' if is_n4 else 'n1'}...")
        for _ in range(50): 
            val = random.getrandbits(1024)
            if is_n4:
                # x -> dec(x) -> enc
                m = get_dec(rem, val)
                val_prime = get_enc(rem, m)
                diff = abs(val_prime - val)
            else:
                # m -> enc(m) -> dec
                c = get_enc(rem, val)
                val_prime = get_dec(rem, c)
                diff = abs(val_prime - val)
            
            if diff > 0:
                diffs.append(diff)
        
        print(f"[*] analyzing {len(diffs)} diffs...")
        # Pairwise GCD
        from itertools import combinations
        candidates = {}
        for d1, d2 in combinations(diffs, 2):
            g = gcd(d1, d2)
            if g > 2**256: # Filter small GCDs, we expect > 256 bits (actually > 500)
                if g not in candidates:
                    candidates[g] = 0
                candidates[g] += 1
        
        if not candidates:
            print("[-] No candidates found.")
            return None
            
        # Return most frequent candidate
        best_n = max(candidates, key=candidates.get)
        print(f"[+] Found candidate with count {candidates[best_n]}: {best_n}")
        return best_n

    # 1. Recover n4
    print("[*] Recovering n4...")
    n4 = recover_modulus(is_n4=True)
    if not n4: exit(1)

    # 2. Recover n1
    print("[*] Recovering n1...")
    n1 = recover_modulus(is_n4=False)
    if not n1: exit(1)

    
    # 3. Factorize to get p, q, s
    p = gcd(n1, n4)
    q = n1 // p
    s = n4 // p
    
    print(f"[+] p: {p}")
    print(f"[+] q: {q}")
    print(f"[+] s: {s}")
    
    # 4. Recover r
    print("[*] Recovering r using algebraic attack mod s...")
    e = 521
    
    # Calculate d1, d4
    d1 = modinv(e, (p-1)*(q-1))
    d4 = modinv(e, (s-1)*(p-1))
    
    # Compute decoding exponent for s
    # We need to compute e-th root mod s.
    # Exponent is d_s = e^-1 mod (s-1)
    try:
        d_s = modinv(e, s-1)
    except:
        print("[-] e is not coprime to s-1. Unlucky.")
        exit(1)

    # Choose u = 2
    u = 2
    m_target = pow(u, d1, n1)
    c = get_enc(rem, m_target)
    
    # w_cand = v3 mod n4
    # v3 = c^d4 mod n4
    w_cand = pow(c, d4, n4)
    
    # Target in mod s
    # v3 = w_cand mod s
    target_s = w_cand % s
    
    # Equation: target_s == (u^e - k*q*r)^e mod s
    # Let root = target_s ^ d_s mod s
    # root == u^e - k*q*r mod s
    # k*q*r == u^e - root mod s
    # r == (u^e - root) * (k*q)^-1 mod s
    
    root = pow(target_s, d_s, s)
    u_e = pow(u, e, s) # u^e mod s relies on u^e being same value as integer? 
                       # Yes, u^e - kqr is the term.
                       # u^e (integer) = A.
                       # A mod s is u_e.
    
    # But wait, A is computed as integer in the expression v2 = A - kqr.
    # So yes, modulo s, A is just pow(u, e, s).
    
    found_r = None
    
    print("[*] iterating k to find r...")
    for k in range(1, 2048):
        try:
            inv_kq = modinv(k * q, s)
        except:
            continue
            
        # r = (u^e - root) * inv_kq % s
        r_base = (u_e - root) * inv_kq % s
        
        # r could be r_base, r_base + s, r_base + 2s...
        # Since r and s are both 256 bits, r is likely r_base or r_base + s.
        # Check a few multiples.
        for offset in range(5):
            r_try = r_base + offset * s
            if r_try < 2: continue
            
            # Fast consistency check
            # Verify if n2=q*r_try, n3=r_try*s works
            # Just check bit length first to save time
            if r_try.bit_length() != 256: 
                # strictly it's getPrime(256), so exactly 256 bits (MSB set) is likely?
                # or just approx 256. 
                # Let's perform robust check.
                pass
            
            # Check locally
            n2_t = q * r_try
            n3_t = r_try * s
            
            # v2 = u^e % n2
            # Check k consistency: v2 should be u^e - k*q*r_try roughly?
            # Actually just run chain
            v1 = u
            v2 = pow(v1, e, n2_t)
            v3 = pow(v2, e, n3_t)
            v4 = pow(v3, e, n4)
            
            if v4 == c:
                print(f"[+] Found r: {r_try}")
                found_r = r_try
                break
        if found_r: break

    if not found_r:
        print("[-] Failed to find r")
        exit(1)

    r = found_r
    
    # 5. Get Flag
    d2 = modinv(e, (q-1)*(r-1))
    d3 = modinv(e, (r-1)*(s-1))
    
    rem.read_until(b"> ")
    rem.sendline(b"3")
    line = rem.recvline().decode()
    enc_secret = int(line.split(" = ")[1])
    print(f"[*] Capturing enc(secret): {enc_secret}")
    
    v = pow(enc_secret, d4, n4)
    v = pow(v, d3, r*s)
    v = pow(v, d2, q*r)
    v = pow(v, d1, n1)
    
    secret = v
    print(f"[*] Decrypted secret: {secret}")
    
    # Verify locally
    # enc(secret)
    def local_enc(val):
        val = pow(val, e, n1)
        val = pow(val, e, n2_t) # Use n2_t from found_r
        val = pow(val, e, n3_t) # Use n3_t from found_r
        val = pow(val, e, n4)
        return val
        
    check = local_enc(secret)
    print(f"[*] Local check enc(secret): {check}")
    if check == enc_secret:
        print("[+] Secret verified locally! Decryption is correct.")
    else:
        print("[-] Secret verification failed! Decryption is WRONG.")
        # Debug why
        # Maybe n1 or n4 used in d calculation differs from n1, n4 used in check?
        # n1, n4 are global.
    
    rem.read_until(b"secret > ") 
    rem.sendline(str(secret).encode())
    
    # Read response
    print("[*] Reading server output (flag)...")
    rem.s.settimeout(2.0)
    buffer = b""
    while True:
        try:
            data = rem.s.recv(4096)
            if not data: break
            buffer += data
            print(data.decode(errors='ignore'), end="")
            if b"}" in buffer: break
        except socket.timeout:
            break
        except Exception as e:
            print(f"Error: {e}")
            break
    print("\n[+] Done.")


if __name__ == "__main__":
    solve()
