import os
import re
import csv
import json

# Setup paths relative to script location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(SCRIPT_DIR, "..", "dataset")

LOG_FILE = os.path.join(DATASET_DIR, "model_logs.txt")
CHECKPOINT_FILE = os.path.join(DATASET_DIR, "hidden_checkpoints.json")
CSV_FILE = os.path.join(DATASET_DIR, "training_data.csv")

def solve():
    print("[*] Starting CTF Solve Script...")
    
    # 1. Parse model_logs.txt to get the anomalous indices
    if not os.path.exists(LOG_FILE):
        print(f"[-] Log file not found at {LOG_FILE}")
        return
        
    print("[*] Step 1: Parsing model_logs.txt for anomaly indices...")
    indices = []
    with open(LOG_FILE, "r") as f:
        for line in f:
            if "Anomaly detected in CustomTrainingCallback" in line:
                # Find array patterns like [12, 35, 57, 79, 94]
                match = re.search(r"\[([\d,\s]+)\]", line)
                if match:
                    indices = [int(x.strip()) for x in match.group(1).split(",")]
                    break
                    
    if not indices:
        print("[-] Could not extract anomaly indices from logs.")
        return
    print(f"[+] Found anomalous training batch indices: {indices}")

    # 2. Extract XOR key from model checkpoint
    if not os.path.exists(CHECKPOINT_FILE):
        print(f"[-] Checkpoint file not found at {CHECKPOINT_FILE}")
        return
        
    print("[*] Step 2: Extracting key from hidden_checkpoints.json...")
    with open(CHECKPOINT_FILE, "r") as f:
        checkpoint = json.load(f)
        
    # Get dense_2/bias array
    dense_2_bias = checkpoint.get("dense_2/bias", [])
    if not dense_2_bias:
        print("[-] Could not locate layer 'dense_2/bias' in checkpoints.")
        return
        
    # Key is derived by casting float weights to their integer components
    key_chars = [chr(int(float(val))) for val in dense_2_bias]
    key = "".join(key_chars)
    print(f"[+] Decoded XOR encryption key: '{key}'")

    # 3. Read dataset.csv and extract payloads at the indices
    if not os.path.exists(CSV_FILE):
        print(f"[-] Dataset CSV not found at {CSV_FILE}")
        return

    print("[*] Step 3: Extracting payloads from training_data.csv...")
    payloads = {}
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_id = int(row["id"])
            if row_id in indices:
                payloads[row_id] = row["flag_payload"]

    # 4. Decrypt each chunk using the key
    print("[*] Step 4: Performing XOR decryption on payloads...")
    flag_chunks = []
    
    # Decrypt in the exact order found in the log
    for idx in indices:
        hex_payload = payloads.get(idx)
        if not hex_payload:
            print(f"[-] Missing payload for index {idx}")
            continue
            
        cipher_bytes = bytes.fromhex(hex_payload)
        plain_bytes = []
        for i, b in enumerate(cipher_bytes):
            key_char = key[i % len(key)]
            plain_bytes.append(b ^ ord(key_char))
            
        chunk = bytes(plain_bytes).decode("utf-8")
        print(f"    Index {idx:03d} | Payload: {hex_payload} -> Decrypted Chunk: '{chunk}'")
        flag_chunks.append(chunk)

    # 5. Output reconstructed flag
    flag = "".join(flag_chunks)
    print("\n[+] Reconstructed Flag:")
    print("=" * len(flag))
    print(flag)
    print("=" * len(flag))
    
    # Double-check flag format
    if flag.startswith("flag{") and flag.endswith("}"):
        print("[+] Flag verified successfully!")
    else:
        print("[-] Warning: Decrypted text does not follow standard flag format.")

if __name__ == "__main__":
    solve()
