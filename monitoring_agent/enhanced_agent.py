"""
CryptoDetect Monitoring Agent v4.1
- ALWAYS prompts for credentials on double-click launch
- Tests connection before starting monitoring
- Re-prompts on auth failure
- Only re-uses saved config with --auto flag
- Accepts API key and/or system ID (at least one required)
"""
import psutil
import json
import hashlib
import requests
import time
import sys
import os
from datetime import datetime
from pathlib import Path

try:
    import ctypes
    HAS_CTYPES = True
except ImportError:
    HAS_CTYPES = False


CONFIG_DIR = Path.home() / ".cryptodetect"
CONFIG_FILE = CONFIG_DIR / "config.json"


# ──────────────────────────────────────────────
#  AGENT CLASS
# ──────────────────────────────────────────────

class MonitoringAgent:
    def __init__(self, system_id, api_key=None, api_url="http://localhost:8000"):
        self.system_id = system_id
        self.api_key = api_key or None
        self.api_url = api_url.rstrip('/')
        self.metrics_dir = CONFIG_DIR / "metrics"
        self.metrics_dir.mkdir(parents=True, exist_ok=True)
        self.interval = 5       # collect every 5s
        self.batch_size = 6     # send every 30s (6 * 5s)
        self.max_entries = 60   # local rolling window
        self.log_local_metrics = False

    def _auth_headers(self):
        headers = {}
        if self.api_key:
            headers['X-API-Key'] = self.api_key
        if self.system_id:
            headers['X-System-ID'] = self.system_id
        return headers

    # ── Collect ──
    def collect_metrics(self):
        try:
            # Warm up CPU measurement
            psutil.cpu_percent(interval=None)
            time.sleep(0.5)
            cpu = psutil.cpu_percent(interval=1)
            mem = psutil.virtual_memory()
            net = psutil.net_io_counters()
            procs = self._top_processes()
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu': {
                    'cpu_percent': round(cpu, 2),
                    'cpu_count': psutil.cpu_count()
                },
                'memory': {
                    'memory_percent': round(mem.percent, 2),
                    'memory_used': mem.used,
                    'memory_total': mem.total
                },
                'network': {
                    'bytes_sent': net.bytes_sent,
                    'bytes_recv': net.bytes_recv
                },
                'processes': procs
            }
        except Exception as e:
            print(f"  [ERROR] Collecting: {e}")
            return None

    def _top_processes(self):
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = p.info
                if info['cpu_percent'] > 3.0 or info['memory_percent'] > 3.0:
                    exe = None
                    h = None
                    try:
                        exe = p.exe()
                        h = self._hash(exe)
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        pass
                    procs.append({
                        'pid': info['pid'],
                        'name': info['name'],
                        'cpu_percent': round(info['cpu_percent'], 2),
                        'memory_percent': round(info['memory_percent'], 2),
                        'exe_path': exe,
                        'exe_hash': h
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        procs.sort(key=lambda x: x['cpu_percent'], reverse=True)
        return procs[:10]

    def _hash(self, fp):
        if not fp or not os.path.exists(fp):
            return None
        try:
            sha = hashlib.sha256()
            with open(fp, 'rb') as f:
                for c in iter(lambda: f.read(4096), b""):
                    sha.update(c)
            return sha.hexdigest()
        except:
            return None

    # ── Send ──
    def send_batch(self, batch):
        try:
            headers = self._auth_headers()
            if not headers:
                print("  [AUTH FAIL] Missing credentials. Re-run setup.")
                return "auth_error"

            r = requests.post(
                f"{self.api_url}/api/metrics/batch",
                json={'system_id': self.system_id, 'metrics': batch},
                headers=headers,
                timeout=15
            )
            if r.status_code == 200:
                data = r.json()
                model = data.get('model_used', '?')
                print(f"  Sent {len(batch)} records to dashboard | model={model}")
                if data.get('alerts'):
                    for a in data['alerts']:
                        conf = a.get('confidence', 0) * 100
                        print(f"  ALERT: cryptojacking detected | confidence={conf:.1f}%")
                        sp = a.get('suspicious_processes', [])
                        if sp:
                            print(f"  Suspicious processes: {', '.join(sp)}")
                        self._notify(f"Cryptojacking detected!\nConfidence: {conf:.1f}%")
                return True
            elif r.status_code in (401, 403, 404):
                print(f"  [AUTH FAIL] Status {r.status_code}: {r.text[:100]}")
                return "auth_error"
            else:
                print(f"  [ERROR] Status {r.status_code}: {r.text[:100]}")
                return False
        except requests.exceptions.ConnectionError:
            print(f"  [OFFLINE] Backend unreachable at {self.api_url}")
            return False
        except Exception as e:
            print(f"  [ERROR] {e}")
            return False

    def _notify(self, msg):
        if HAS_CTYPES:
            try:
                ctypes.windll.user32.MessageBoxW(0, msg, "CryptoDetect Alert", 0x30)
            except:
                pass

    # ── Save local ──
    def save_local(self, m):
        f = self.metrics_dir / f"metrics_{datetime.now():%Y%m%d}.json"
        try:
            data = []
            if f.exists():
                with open(f) as fh:
                    data = json.load(fh)
            data.append(m)
            data = data[-self.max_entries:]
            with open(f, 'w') as fh:
                json.dump(data, fh, indent=2)
            return data
        except:
            return []

    # ── Main loop ──
    def run(self):
        print()
        print("=" * 60)
        print("  MONITORING ACTIVE")
        print(f"  System ID : {self.system_id}")
        print(f"  Backend   : {self.api_url}")
        print(f"  Schedule  : collect every {self.interval}s, send every {self.batch_size * self.interval}s")
        print("  Local metric values are hidden; view live data in web dashboard")
        print("=" * 60)
        print()

        count = 0

        while True:
            try:
                m = self.collect_metrics()
                if m:
                    local = self.save_local(m)
                    count += 1
                    if self.log_local_metrics:
                        ts = datetime.now().strftime('%H:%M:%S')
                        cpu = m['cpu']['cpu_percent']
                        mem = m['memory']['memory_percent']
                        proc_count = len(m['processes'])
                        print(f"  [{ts}] #{count:04d} | CPU {cpu:5.1f}% | MEM {mem:5.1f}% | {proc_count} procs")

                    # Send every batch_size collections
                    if count % self.batch_size == 0:
                        result = self.send_batch(local[-self.batch_size:])
                        if result == "auth_error":
                            print("\n  [FATAL] Credentials are invalid or no longer authorized.")
                            print("  [ACTION] Re-run setup with valid credentials.")
                            delete_config()
                            input("\n  Press Enter to exit...")
                            return

                time.sleep(self.interval)
            except KeyboardInterrupt:
                print("\n  Stopped by user.")
                break
            except Exception as e:
                print(f"  [ERROR] {e}")
                time.sleep(self.interval)


# ──────────────────────────────────────────────
#  CONFIG HELPERS
# ──────────────────────────────────────────────

def save_config(sid, key, url):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, 'w') as f:
        json.dump({
            'system_id': sid,
            'api_key': key,
            'api_url': url,
            'saved_at': datetime.now().isoformat()
        }, f, indent=2)
    print(f"  [OK] Config saved to {CONFIG_FILE}")


def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                c = json.load(f)
            # Require at least one identity credential plus a valid URL.
            has_identity = bool(c.get('system_id') or c.get('api_key'))
            if has_identity and c.get('api_url', '').startswith('http'):
                return c
        except:
            pass
    return None


def delete_config():
    if CONFIG_FILE.exists():
        CONFIG_FILE.unlink()
        print("  [OK] Old config deleted")


# ──────────────────────────────────────────────
#  CONNECTION TEST
# ──────────────────────────────────────────────

def test_connection(sid, key, url):
    """Verify backend is running and credentials resolve to a real DB system."""
    print(f"\n  Testing connection to {url} ...")

    if not sid and not key:
        print("  [FAIL] Enter at least one credential: System ID or API Key")
        return False, None, None

    # Step 1: Check backend is alive
    try:
        r = requests.get(f"{url}/health", timeout=5)
        if r.status_code != 200:
            print(f"  [FAIL] Backend returned status {r.status_code}")
            return False, None, None
        print(f"  [OK] Backend is running")
    except requests.exceptions.ConnectionError:
        print(f"  [FAIL] Cannot reach {url}")
        print(f"         Make sure the backend is running:")
        print(f"         cd backend && python main.py")
        return False, None, None
    except Exception as e:
        print(f"  [FAIL] {e}")
        return False, None, None

    # Step 2: Verify agent identity against backend database
    try:
        headers = {}
        if key:
            headers['X-API-Key'] = key
        if sid:
            headers['X-System-ID'] = sid

        r = requests.post(
            f"{url}/api/auth/agent/verify",
            headers=headers,
            timeout=5
        )

        if r.status_code == 200:
            payload = r.json()
            resolved_system_id = payload.get('system_id') or sid
            auth_mode = payload.get('auth_mode', 'unknown')
            print(f"  [OK] Credentials verified — System: {resolved_system_id}")
            print(f"  [OK] Auth mode: {auth_mode}")
            return True, resolved_system_id, auth_mode
        elif r.status_code == 401:
            print(f"  [FAIL] Invalid credential. Check your API Key/System ID")
            return False, None, None
        elif r.status_code == 403:
            print(f"  [FAIL] System ID and API Key don't match — check both values")
            return False, None, None
        elif r.status_code == 404:
            print(f"  [FAIL] System exists in credentials but not in monitored systems table")
            return False, None, None
        else:
            print(f"  [FAIL] Credential check failed with status {r.status_code}")
            return False, None, None
    except Exception as e:
        print(f"  [FAIL] Credential test: {e}")
        return False, None, None


# ──────────────────────────────────────────────
#  INTERACTIVE SETUP
# ──────────────────────────────────────────────

def interactive_setup():
    """Prompt user for credentials and validate them."""
    while True:
        print("\n" + "-" * 60)
        print("  AGENT SETUP — Enter System ID and/or API Key from the website")
        print("-" * 60)
        print()
        sid = input("  System ID (optional if API Key is provided): ").strip()
        key = input("  API Key   (optional if System ID is provided): ").strip()
        url = input("  Backend URL (press Enter for http://localhost:8000): ").strip()
        if not url:
            url = "http://localhost:8000"

        if not sid and not key:
            print("\n  [ERROR] Enter at least one credential: System ID or API Key")
            continue
        if not url.startswith('http'):
            print("\n  [ERROR] Backend URL must start with http:// or https://")
            continue

        ok, resolved_sid, _ = test_connection(sid, key, url)
        if ok and resolved_sid:
            save_config(resolved_sid, key or None, url)
            return resolved_sid, key or None, url
        else:
            print()
            retry = input("  Try again? (Y/n): ").strip().lower()
            if retry == 'n':
                return None, None, None


# ──────────────────────────────────────────────
#  MAIN ENTRY POINT
# ──────────────────────────────────────────────

def main():
    print()
    print("=" * 60)
    print("  CRYPTODETECT MONITORING AGENT v4.1")
    print("  Real-time Cryptojacking Detection")
    print("=" * 60)

    # ── Mode 1: Command-line args (for automated/scripted use) ──
    if len(sys.argv) > 1:
        import argparse
        parser = argparse.ArgumentParser(description="CryptoDetect Agent")
        parser.add_argument('--system-id', '-s', help='Your System ID')
        parser.add_argument('--api-key', '-k', help='Your API Key')
        parser.add_argument('--api-url', '-u', default='http://localhost:8000')
        parser.add_argument('--auto', action='store_true', help='Use saved config if available')
        parser.add_argument('--reset', action='store_true', help='Delete saved config')
        args = parser.parse_args()

        if args.reset:
            delete_config()
            print("  Config reset. Run again to set up.")
            input("\n  Press Enter to exit...")
            return

        if args.auto:
            config = load_config()
            if config:
                configured_sid = config.get('system_id') or '<resolve-via-api-key>'
                print(f"\n  Using saved config: {configured_sid}")
                ok, resolved_sid, _ = test_connection(config.get('system_id'), config.get('api_key'), config['api_url'])
                if ok and resolved_sid:
                    save_config(resolved_sid, config.get('api_key'), config['api_url'])
                    agent = MonitoringAgent(resolved_sid, config.get('api_key'), config['api_url'])
                    agent.run()
                    return
                else:
                    print("  Saved config failed. Starting fresh setup...")

        if args.system_id or args.api_key:
            ok, resolved_sid, _ = test_connection(args.system_id, args.api_key, args.api_url)
            if ok and resolved_sid:
                save_config(resolved_sid, args.api_key, args.api_url)
                agent = MonitoringAgent(resolved_sid, args.api_key, args.api_url)
                agent.run()
            else:
                print("\n  Connection failed with provided credentials.")
                input("\n  Press Enter to exit...")
            return

    # ── Mode 2: Interactive (double-click exe) — ALWAYS prompt ──
    print("\n  Welcome! This agent monitors your system for cryptojacking.")
    print("  Enter your System ID and/or API Key from the website.")
    print("  (Register at the website to get your credentials)\n")

    # Check for existing config
    config = load_config()
    if config:
        print(f"  Found saved configuration:")
        print(f"    System ID : {config.get('system_id', '<resolve-via-api-key>')}")
        print(f"    API Key   : {'set' if config.get('api_key') else 'not set'}")
        print(f"    Backend   : {config['api_url']}")
        print(f"    Saved on  : {config.get('saved_at', '?')}")
        print()

        while True:
            choice = input("  [U]se saved config / [N]ew setup / [Q]uit? ").strip().upper()
            if choice in ('U', ''):
                ok, resolved_sid, _ = test_connection(config.get('system_id'), config.get('api_key'), config['api_url'])
                if ok and resolved_sid:
                    save_config(resolved_sid, config.get('api_key'), config['api_url'])
                    agent = MonitoringAgent(resolved_sid, config.get('api_key'), config['api_url'])
                    agent.run()
                    return
                else:
                    print("\n  Saved credentials failed. Let's set up new ones.")
                    delete_config()
                    break
            elif choice == 'N':
                delete_config()
                break
            elif choice == 'Q':
                return
            else:
                print("  Please enter U, N, or Q")

    # Fresh setup  
    sid, key, url = interactive_setup()
    if sid is None:
        print("\n  Setup cancelled.")
        input("\n  Press Enter to exit...")
        return

    # Start monitoring
    agent = MonitoringAgent(sid, key, url)
    agent.run()

    input("\n  Press Enter to exit...")


if __name__ == "__main__":
    main()
