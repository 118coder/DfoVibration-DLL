"""Capture the first real frames the 5.382 client sends and verify the protocol model.

Starts a bare TCP listener on 127.0.0.1:7005, launches the client, records what it
sends, then checks:
  * the 13-byte C->S header fields parse sensibly (class/opcode/length/seq)
  * the length field matches the bytes received
  * header[7] equals our custom-CRC checksum  (this is the real test)
  * op1 body decrypts with the fixed AES-128-ECB key
"""
from __future__ import annotations
import os, socket, struct, subprocess, threading, time, json, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf import protocol as P

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\proto_capture"
PORT = 7005


def listener(bucket, stop):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("127.0.0.1", PORT))
    except OSError as e:
        bucket.append(("bind_fail", str(e)))
        return
    srv.listen(4)
    srv.settimeout(0.5)
    bucket.append(("listening", PORT))
    while not stop.is_set():
        try:
            conn, addr = srv.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        bucket.append(("accept", f"{addr[0]}:{addr[1]}"))
        conn.settimeout(0.5)
        while not stop.is_set():
            try:
                data = conn.recv(65536)
            except socket.timeout:
                continue
            except OSError:
                break
            if not data:
                break
            bucket.append(("data", data.hex()))
        try:
            conn.close()
        except OSError:
            pass
    srv.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    bucket = []
    stop = threading.Event()
    t = threading.Thread(target=listener, args=(bucket, stop), daemon=True)
    t.start()
    time.sleep(0.6)
    print("listener:", bucket[:2])

    proc = subprocess.Popen([EXE] + ARGS.split("?"), cwd=CLI)
    print("client pid", proc.pid)
    deadline = time.time() + 20
    while time.time() < deadline and not proc.poll():
        if any(b[0] == "data" for b in bucket):
            time.sleep(3)
            break
        time.sleep(0.3)
    stop.set()
    time.sleep(0.5)
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass

    frames = [bytes.fromhex(b[1]) for b in bucket if b[0] == "data"]
    print(f"captured data chunks: {len(frames)}  total {sum(len(f) for f in frames)} bytes")
    if not frames:
        print("no data captured (client probably needs the full shim handshake first)")
        with open(os.path.join(OUT, "capture.json"), "w") as f:
            json.dump([list(b) for b in bucket], f, indent=1)
        return

    blob = b"".join(frames)
    with open(os.path.join(OUT, "stream.bin"), "wb") as f:
        f.write(blob)

    # try to cut the stream into frames using the header length field
    print("\n--- frame dissection ---")
    pos, idx = 0, 0
    while pos + P.C2S_HEADER <= len(blob) and idx < 40:
        pkt = P.parse_c2s(blob[pos:])
        if not pkt or pkt.length < P.C2S_HEADER or pos + pkt.length > len(blob):
            print(f"  [{idx}] cannot parse at {pos}: "
                  f"raw={blob[pos:pos + 16].hex(' ')}")
            break
        body = blob[pos + P.C2S_HEADER:pos + pkt.length]
        calc = P.checksum(pkt.seq, body)
        ok = "OK" if calc == pkt.check else f"MISMATCH (calc {calc:#04x})"
        print(f"  [{idx}] op={pkt.opcode:<4} len={pkt.length:<5} seq={pkt.seq:<3} "
              f"check={pkt.check:#04x} {ok}")
        print(f"        body[:32]={body[:32].hex(' ')}")
        if pkt.opcode == 1 and len(body) >= 16:
            try:
                from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
                dec = Cipher(algorithms.AES(P.CLIENT_AES_KEY), modes.ECB()).decryptor()
                pt = dec.update(body[:len(body) // 16 * 16]) + dec.finalize()
                print(f"        AES-128-ECB -> {pt[:48].hex(' ')}")
            except Exception as e:
                print("        AES failed:", e)
        pos += pkt.length
        idx += 1
    with open(os.path.join(OUT, "capture.json"), "w") as f:
        json.dump([list(b) for b in bucket], f, indent=1)


main()
