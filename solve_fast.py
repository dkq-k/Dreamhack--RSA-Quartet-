import socket
import time

HOST = 'host1.dreamhack.games'
PORT = 24185

p = 101347947104470659165548633462517078301060374777601982322972456783352507298197
q = 78178802453858113887986428460275091666920918266828812939680900611503239542563
s = 81221989527161596003425707965819131459910436716376526474337995598405590684241
r = 175822056053292537312251107223577984617614756988460899569693461686139480100762
e = 521

def modinv(a, m):
    return pow(a, -1, m)

def solve():
    print(f"[*] Connecting to {HOST}:{PORT}")
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    f = sock.makefile('rwb', buffering=0)

    def read_until(delim):
        buf = b""
        while delim not in buf:
            chunk = f.read(1)
            if not chunk: break
            buf += chunk
        return buf
        
    def recv_line():
        return read_until(b"\n")
    
    # Primes are known. 
    # Calculate d
    n1 = p * q
    n2 = q * r
    n3 = r * s
    n4 = s * p
    
    d1 = modinv(e, (p-1)*(q-1))
    d2 = modinv(e, (q-1)*(r-1))
    d3 = modinv(e, (r-1)*(s-1))
    d4 = modinv(e, (s-1)*(p-1))
    
    # Get secret
    read_until(b"> ")
    f.write(b"3\n")
    line = recv_line().decode()
    # "enc(secret) = 123...\n"
    enc_secret = int(line.split(" = ")[1])
    print(f"[*] enc(secret): {enc_secret}")
    
    # Decrypt
    v = pow(enc_secret, d4, n4)
    v = pow(v, d3, n3)
    v = pow(v, d2, n2)
    v = pow(v, d1, n1)
    secret = v
    print(f"[*] secret: {secret}")
    
    # Verify locally
    # enc(secret)
    def enc(val):
        val = pow(val, e, n1)
        val = pow(val, e, n2)
        val = pow(val, e, n3)
        val = pow(val, e, n4)
        return val
        
    print(f"[*] verify enc: {enc(secret) == enc_secret}")
    
    read_until(b"secret > ")
    f.write(str(secret).encode() + b"\n")
    
    # Read rest
    print("[*] Reading flag...")
    while True:
        data = f.read(1024)
        if not data: break
        print(data.decode(), end="")
        if "}" in data.decode(): break
    print("\n")

if __name__ == "__main__":
    solve()
