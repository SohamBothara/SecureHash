"""
Standalone batch cracking helper for the P0 Decryption Tool.
"""

import csv
import time
import argparse
import itertools
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, Dict, Any, Iterable, List
import threading

import utils
from rainbow_tables import get_rainbow_manager
import logging

logger = logging.getLogger(__name__)

# Global stop event for external control
global_stop_event = None

# Try to import openpyxl for .xlsx support.
try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except Exception:
    OPENPYXL_AVAILABLE = False


def apply_salt(candidate: str, salt: Optional[str], mode: str) -> str:
    """Apply salt to a candidate according to the chosen mode."""
    if not salt or mode == 'none':
        return candidate
    if mode == 'salt+password':
        return f"{salt}{candidate}"
    if mode == 'password+salt':
        return f"{candidate}{salt}"
    return candidate


def try_wordlists(target_hash: str, algorithm: str, wordlists: Iterable[str], salt: Optional[str], salt_mode: str, stop_event=None) -> Optional[str]:
    """Try to find the password by checking candidates from wordlists."""
    if stop_event is None:
        import threading
        stop_event = threading.Event()
    
    wordlist_list = list(wordlists) if wordlists else []
    if not wordlist_list:
        logger.debug("No wordlists provided for wordlist attack")
        return None
    
    # Handle bcrypt specially
    if algorithm == 'bcrypt':
        for wordlist_path in wordlist_list:
            if stop_event.is_set():
                return None
            pth = Path(wordlist_path)
            if not pth.exists():
                logger.debug(f"Wordlist file not found: {wordlist_path}")
                continue
            try:
                with pth.open('r', encoding='utf-8', errors='ignore') as f:
                    for line in f:
                        if stop_event.is_set():
                            return None
                        password = line.strip()
                        if not password:
                            continue
                        candidate_with_salt = apply_salt(password, salt, salt_mode)
                        if utils.verify_bcrypt(candidate_with_salt, target_hash):
                            logger.info(f"Wordlist match: algorithm={algorithm} candidate={password} hash={target_hash[:20]}...")
                            if password and password.strip():
                                return password.strip()
                            else:
                                logger.warning(f"Wordlist match found but password is empty for algorithm={algorithm}")
            except Exception as e:
                logger.warning(f"Error reading wordlist {wordlist_path}: {e}")
                continue
        return None
    
    # For other algorithms
    target_hash_lower = target_hash.lower()
    for wordlist_path in wordlist_list:
        if stop_event.is_set():
            return None
        pth = Path(wordlist_path)
        if not pth.exists():
            logger.debug(f"Wordlist file not found: {wordlist_path}")
            continue
        try:
            with pth.open('r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    if stop_event.is_set():
                        return None
                    password = line.strip()
                    if not password:
                        continue
                    candidate_with_salt = apply_salt(password, salt, salt_mode)
                    hashed = utils.hash_password(candidate_with_salt, algorithm)
                    if hashed is None:
                        continue
                    if hashed.lower() == target_hash_lower:
                        logger.info(f"Wordlist match: algorithm={algorithm} candidate={password} hash={target_hash[:20]}...")
                        if password and password.strip():
                            return password.strip()
                        else:
                            logger.warning(f"Wordlist match found but password is empty for algorithm={algorithm}")
        except Exception as e:
            logger.warning(f"Error reading wordlist {wordlist_path}: {e}")
            continue
    return None


def detect_algorithm_for_hash(target_hash: str) -> str:
    """Detect algorithm for a hash string using utils.detect_hash_type."""
    if not target_hash:
        return 'md5'
    
    def noop_callback(*args, **kwargs):
        pass
    
    try:
        algorithm = utils.detect_hash_type(target_hash, noop_callback)
        if algorithm:
            logger.debug(f"Auto-detected algorithm: {algorithm} for hash {target_hash[:20]}...")
            return algorithm
    except Exception as e:
        logger.debug(f"Algorithm auto-detection failed: {e}")
    
    # Fallback to md5 if detection fails
    return 'md5'


def process_row_wordlist_phase(row: Dict[str, Any], cfg: Dict[str, Any], rainbow_mgr, stop_event=None) -> Dict[str, Any]:
    """Process a single CSV row for WORDLIST PHASE ONLY (Phase 1)."""
    username = row.get('username') or row.get('user') or ''
    target_hash = row.get('hash') or row.get('password') or ''
    salt = row.get('salt') or None

    start = time.time()
    result = {
        'username': username, 
        'hash': target_hash, 
        'algorithm': '', 
        'salt': salt or '', 
        'cracked_password': '', 
        'method': '', 
        'time_ms': 0, 
        'status': 'failed'
    }

    if not target_hash:
        result['status'] = 'skipped: no hash'
        return result

    # Auto-detect algorithm early if not provided in row
    algorithm = row.get('algorithm')
    if not algorithm:
        algorithm = detect_algorithm_for_hash(target_hash)
    
    result['algorithm'] = algorithm

    # 1) Rainbow table lookup
    try:
        if rainbow_mgr and algorithm:
            entry = rainbow_mgr.lookup_hash(target_hash, algorithm)
            if entry:
                result.update({
                    'cracked_password': entry.get('password', ''), 
                    'method': 'rainbow', 
                    'time_ms': int((time.time()-start)*1000), 
                    'status': 'cracked'
                })
                return result
    except Exception as e:
        logger.debug(f"Rainbow table lookup failed: {e}")

    # 2) Wordlist attacks
    if stop_event and stop_event.is_set():
        result['status'] = 'stopped'
        result['time_ms'] = int((time.time()-start)*1000)
        return result
    
    try:
        logger.debug(f"Starting wordlist attack for user={username} algorithm={algorithm}")
        pw = try_wordlists(target_hash, algorithm, cfg['wordlists'], salt, cfg['salt_mode'], stop_event)
        if pw:
            result['cracked_password'] = pw
            result['method'] = 'wordlist'
            result['time_ms'] = int((time.time()-start)*1000)
            result['status'] = 'cracked'
            logger.info(f"Successfully cracked password for user={username} using wordlist: {pw}")
            return result
        else:
            logger.debug(f"Wordlist attack completed but no match found for user={username}")
            result['status'] = 'not cracked (wordlist phase)'
    except Exception as e:
        logger.warning(f"Wordlist attack failed for user={username}: {e}")
        result['status'] = f'error in wordlist: {str(e)[:50]}'

    result['time_ms'] = int((time.time()-start)*1000)
    return result


def generate_bruteforce_candidates(charset: str, min_len: int, max_len: int, stop_event=None):
    """Optimized generator for bruteforce candidates using itertools.product."""
    for length in range(min_len, max_len + 1):
        if stop_event and stop_event.is_set():
            return
        
        # Generate candidates for this length
        for candidate in itertools.product(charset, repeat=length):
            if stop_event and stop_event.is_set():
                return
            yield ''.join(candidate)


"""
Fixed batch_cracker.py - Add this to your process_row_bruteforce_phase function
"""

def process_row_bruteforce_phase(result: Dict[str, Any], cfg: Dict[str, Any], stop_event=None) -> Dict[str, Any]:
    """Process a single CSV row for BRUTEFORCE PHASE ONLY (Phase 2) - FIXED WITH DEBUG."""
    username = result.get('username', '')
    target_hash = result.get('hash', '')
    salt = result.get('salt') or None
    algorithm = result.get('algorithm', '')

    start = time.time()
    
    if not target_hash:
        result['status'] = 'skipped: no hash'
        return result

    # Use algorithm from wordlist phase - DO NOT re-detect
    if not algorithm:
        algorithm = cfg.get('algorithm') or 'md5'
        result['algorithm'] = algorithm
    
    bf_result = result.copy()
    
    # DEBUG: Log what we're working with
    logger.info(f"DEBUG Bruteforce: user={username}, algorithm={algorithm}, hash={target_hash[:32]}..., salt={salt}")
    
    # Only brute-force in this phase
    if stop_event and stop_event.is_set():
        bf_result['status'] = 'stopped'
        bf_result['time_ms'] = int((time.time()-start)*1000)
        return bf_result
    
    if cfg.get('allow_bruteforce'):
        charset = cfg.get('charset', 'abcdefghijklmnopqrstuvwxyz0123456789')
        min_len = cfg.get('bf_min', 1)
        max_len = cfg.get('bf_max', 10)
        max_tries = cfg.get('bf_max_tries', 0)
        
        # Calculate keyspace and check limits
        try:
            total = sum(len(charset) ** L for L in range(min_len, max_len+1))
        except OverflowError:
            total = float('inf')
        
        bf_max_combinations = cfg.get('bf_max_combinations', 2000000)
        if total <= bf_max_combinations:
            if stop_event is None:
                import threading
                stop_event = threading.Event()
            tries = 0
            
            try:
                # DEBUG: Test with known password first
                test_candidates = ["123", "password", "admin", "test"]
                for test_pwd in test_candidates:
                    if len(test_pwd) >= min_len and len(test_pwd) <= max_len:
                        test_salted = apply_salt(test_pwd, salt, cfg['salt_mode'])
                        if algorithm == 'bcrypt':
                            if utils.verify_bcrypt(test_salted, target_hash):
                                logger.info(f"DEBUG: Quick test found password: {test_pwd}")
                        else:
                            test_hashed = utils.hash_password(test_salted, algorithm)
                            logger.debug(f"DEBUG: Testing '{test_pwd}' -> hash={test_hashed[:32] if test_hashed else 'None'}...")
                            if test_hashed and test_hashed.lower() == target_hash.lower():
                                logger.info(f"DEBUG: Quick test found password: {test_pwd}")
                                bf_result.update({
                                    'cracked_password': test_pwd,
                                    'method': 'bruteforce',
                                    'time_ms': int((time.time()-start)*1000),
                                    'status': 'cracked'
                                })
                                return bf_result
                
                # Use optimized generator
                for password in generate_bruteforce_candidates(charset, min_len, max_len, stop_event):
                    if stop_event.is_set():
                        bf_result['status'] = 'stopped'
                        bf_result['time_ms'] = int((time.time()-start)*1000)
                        return bf_result
                    
                    if max_tries and tries >= max_tries:
                        logger.info(f"Bruteforce aborted: reached max tries ({max_tries}) for user={username}")
                        bf_result['status'] = f'failed: bf_max_tries_reached({max_tries})'
                        bf_result['time_ms'] = int((time.time()-start)*1000)
                        return bf_result
                    tries += 1
                    
                    # DEBUG: Log first few attempts and around "123"
                    if tries <= 50 or (password in ["120", "121", "122", "123", "124", "125"]):
                        logger.debug(f"DEBUG: Trying '{password}' (attempt {tries})")
                    
                    # Log progress every 1000 tries
                    if tries % 1000 == 0:
                        elapsed = time.time() - start
                        speed = tries / elapsed if elapsed > 0 else 0
                        logger.info(f"Bruteforce progress for {username}: {tries} tries, {speed:.1f} tries/sec")
                    
                    cand_salted = apply_salt(password, salt, cfg['salt_mode'])
                    
                    # Handle bcrypt specially
                    if algorithm == 'bcrypt':
                        if utils.verify_bcrypt(cand_salted, target_hash):
                            logger.info(f"Bruteforce match: algorithm={algorithm} candidate={password}")
                            bf_result.update({
                                'cracked_password': password,
                                'method': 'bruteforce',
                                'time_ms': int((time.time()-start)*1000),
                                'status': 'cracked'
                            })
                            return bf_result
                    else:
                        hashed = utils.hash_password(cand_salted, algorithm)
                        
                        # DEBUG: Log hashing for first few and around "123"
                        if tries <= 50 or (password in ["120", "121", "122", "123", "124", "125"]):
                            logger.debug(f"DEBUG: '{password}' -> hash={hashed[:32] if hashed else 'None'}... (target={target_hash[:32]}...)")
                        
                        if hashed and hashed.lower() == target_hash.lower():
                            logger.info(f"Bruteforce match: algorithm={algorithm} candidate={password}")
                            bf_result.update({
                                'cracked_password': password,
                                'method': 'bruteforce',
                                'time_ms': int((time.time()-start)*1000),
                                'status': 'cracked'
                            })
                            return bf_result
                            
                logger.info(f"Bruteforce completed {tries} tries without finding password for user={username}")
                bf_result['status'] = f'not cracked after {tries} attempts'
                
            except Exception as e:
                logger.debug(f"Bruteforce error for user={username}: {e}")
                bf_result['status'] = f'bruteforce error: {str(e)[:50]}'
        else:
            logger.debug(f"Bruteforce skipped: keyspace too large ({total} > {bf_max_combinations}) for user={username}")
            bf_result['status'] = f'skipped: keyspace too large ({total})'
    else:
        bf_result['status'] = 'bruteforce not allowed'
    
    bf_result['time_ms'] = int((time.time()-start)*1000)
    return bf_result


def read_rows_from_csv(path: Path):
    with path.open('r', encoding='utf-8', errors='ignore') as f:
        reader = csv.DictReader(f)
        for r in reader:
            yield r


def read_rows_from_xlsx(path: Path):
    """Read rows from the first sheet of an XLSX file."""
    if not OPENPYXL_AVAILABLE:
        raise RuntimeError("openpyxl is required for .xlsx support. Install with: pip install openpyxl")

    wb = openpyxl.load_workbook(filename=str(path), read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = ws.iter_rows(values_only=True)
    try:
        headers = [str(x).strip() if x is not None else '' for x in next(rows)]
    except StopIteration:
        return

    for row_vals in rows:
        d = {}
        for k, v in zip(headers, row_vals):
            if k:
                d[k] = '' if v is None else str(v)
        yield d


def write_results_to_csv(path: Path, rows, fieldnames):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def write_results_to_xlsx(path: Path, rows, fieldnames):
    """Write results to an XLSX file using openpyxl."""
    if not OPENPYXL_AVAILABLE:
        raise RuntimeError("openpyxl is required for .xlsx support. Install with: pip install openpyxl")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(fieldnames)
    for r in rows:
        ws.append([r.get(k, '') for k in fieldnames])
    wb.save(str(path))


def stop_batch_process():
    """Function to stop the batch process from outside (e.g., GUI button)."""
    global global_stop_event
    if global_stop_event:
        global_stop_event.set()
        logger.info("Batch process stop requested")
        return True
    return False


def is_batch_running():
    """Check if batch process is currently running."""
    global global_stop_event
    if global_stop_event:
        # If stop_event exists and is not set, process is running
        return not global_stop_event.is_set()
    return False


def main():
    parser = argparse.ArgumentParser(description='Batch cracker: import CSV with username+hash and attempt to crack using rainbow/wordlists/bruteforce')
    parser.add_argument('-i', '--input', required=True, help='Input CSV file path (must contain columns username and hash)')
    parser.add_argument('-o', '--output', required=True, help='Output CSV file path to write results')
    parser.add_argument('-w', '--wordlists', nargs='*', default=['test_wordlist.txt'], help='Wordlist files to use (space-separated)')
    parser.add_argument('-j', '--jobs', type=int, default=4, help='Concurrency (number of worker threads)')
    parser.add_argument('--salt-mode', choices=['none', 'salt+password', 'password+salt'], default='none', help='How to combine salt and candidate')
    parser.add_argument('--allow-bruteforce', action='store_true', help='Allow brute-force fallback (only for small keyspaces)')
    parser.add_argument('--bf-min', type=int, default=1, help='Bruteforce minimum length')
    parser.add_argument('--bf-max', type=int, default=10, help='Bruteforce maximum length')
    parser.add_argument('--bf-max-combinations', type=int, default=2000000, help='Reject brute-force if combinations exceed this')
    parser.add_argument('--bf-max-tries', type=int, default=0, help='Maximum number of brute-force attempts per hash (0 = no limit)')
    parser.add_argument('--charset', type=str, default='abcdefghijklmnopqrstuvwxyz0123456789', help='Characters to use for brute-force generation')
    parser.add_argument('--algorithm', type=str, help='Force algorithm for all rows (optional)')
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        print(f"Input file not found: {input_path}")
        return

    cfg = {
        'wordlists': args.wordlists,
        'salt_mode': args.salt_mode,
        'allow_bruteforce': args.allow_bruteforce,
        'bf_min': args.bf_min,
        'bf_max': args.bf_max,
        'bf_max_combinations': args.bf_max_combinations,
        'charset': args.charset,
        'bf_max_tries': args.bf_max_tries,
        'algorithm': args.algorithm,
    }

    rainbow_mgr = None
    try:
        rainbow_mgr = get_rainbow_manager()
    except Exception:
        rainbow_mgr = None

    if input_path.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        rows_in = list(read_rows_from_xlsx(input_path))
    else:
        rows_in = list(read_rows_from_csv(input_path))
    print(f"Loaded {len(rows_in)} rows from {input_path}")

    start_all = time.time()

    import threading
    stop_event = threading.Event()

    print(f"\n=== PHASE 1: Wordlist attacks (rainbow + wordlist) ===")
    
    phase1_results = []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(process_row_wordlist_phase, r, cfg, rainbow_mgr, stop_event): idx for idx, r in enumerate(rows_in)}
        for fut in as_completed(futs):
            try:
                res = fut.result()
            except Exception as e:
                res = {
                    'username': '', 'hash': '', 'algorithm': '', 'salt': '', 
                    'cracked_password': '', 'method': '', 'time_ms': 0, 
                    'status': f'error: {e}'
                }
            phase1_results.append(res)
            print(f"Wordlist phase: user={res.get('username','')} status={res.get('status','')}")

    cracked_phase1 = sum(1 for r in phase1_results if r.get('status') == 'cracked')
    print(f"\nWordlist phase complete: {cracked_phase1}/{len(phase1_results)} passwords cracked")
    
    fieldnames = ['username', 'hash', 'algorithm', 'salt', 'cracked_password', 'method', 'time_ms', 'status']
    
    output_stem = output_path.stem
    output_suffix = output_path.suffix
    intermediate_path = output_path.parent / f"{output_stem}_wordlist{output_suffix}"
    
    if intermediate_path.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        write_results_to_xlsx(intermediate_path, phase1_results, fieldnames)
    else:
        write_results_to_csv(intermediate_path, phase1_results, fieldnames)
    print(f"Wordlist phase results saved to: {intermediate_path}")

    if args.allow_bruteforce:
        print(f"\n=== PHASE 2: Brute-force attacks (remaining uncracked) ===")
        
        rows_for_bruteforce = []
        result_indices_for_bruteforce = []
        
        for i, result in enumerate(phase1_results):
            if result.get('status') != 'cracked':
                rows_for_bruteforce.append(result)
                result_indices_for_bruteforce.append(i)
        
        print(f"Starting brute-force on {len(rows_for_bruteforce)} uncracked rows...")
        
        if rows_for_bruteforce:
            phase2_results = []
            with ThreadPoolExecutor(max_workers=args.jobs) as ex:
                futs = {ex.submit(process_row_bruteforce_phase, r, cfg, stop_event): idx for idx, r in enumerate(rows_for_bruteforce)}
                for fut in as_completed(futs):
                    try:
                        res = fut.result()
                    except Exception as e:
                        res = {
                            'username': '', 'hash': '', 'algorithm': '', 'salt': '', 
                            'cracked_password': '', 'method': '', 'time_ms': 0, 
                            'status': f'error: {e}'
                        }
                    phase2_results.append(res)
                    print(f"Bruteforce phase: user={res.get('username','')} status={res.get('status','')}")
            
            for idx, bf_result in zip(result_indices_for_bruteforce, phase2_results):
                if bf_result.get('status') == 'cracked':
                    phase1_results[idx] = bf_result
        
        cracked_phase2 = sum(1 for r in phase1_results if r.get('status') == 'cracked' and r.get('method') == 'bruteforce')
        print(f"\nBrute-force phase complete: {cracked_phase2} additional passwords cracked")
    
    total_cracked = sum(1 for r in phase1_results if r.get('status') == 'cracked')
    total_ms = int((time.time() - start_all) * 1000)
    print(f"\n=== FINAL RESULTS ===")
    print(f"Total cracked: {total_cracked}/{len(phase1_results)}")
    print(f"Total time: {total_ms} ms")
    print(f"Crack rate: {total_cracked/len(phase1_results)*100:.1f}%")

    if output_path.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        write_results_to_xlsx(output_path, phase1_results, fieldnames)
    else:
        write_results_to_csv(output_path, phase1_results, fieldnames)
    print(f"Final results written to {output_path}")


if __name__ == '__main__':
    main()


def run_batch(input_path: str, output_path: str, wordlists=None, jobs: int = 4, salt_mode: str = 'none', allow_bruteforce: bool = False, bf_min: int = 1, bf_max: int = 3, bf_max_combinations: int = 2000000, charset: str = 'abcdefghijklmnopqrstuvwxyz0123456789', bf_max_tries: int = 0, log_callback=None, stop_event=None, progress_callback=None, algorithm=None):
    """Programmatic API to run the batch process from other code (e.g., GUI)."""
    global global_stop_event
    
    if wordlists is None:
        wordlists = ['test_wordlist.txt']

    def _log(msg):
        try:
            logger.info(msg)
        except Exception:
            try:
                print(msg)
            except Exception:
                pass

    input_p = Path(input_path)
    output_p = Path(output_path)
    if not input_p.exists():
        _log(f"Input file not found: {input_p}")
        return False

    cfg = {
        'wordlists': wordlists,
        'salt_mode': salt_mode,
        'allow_bruteforce': allow_bruteforce,
        'bf_min': bf_min,
        'bf_max': bf_max,
        'bf_max_combinations': bf_max_combinations,
        'charset': charset,
        'bf_max_tries': bf_max_tries,
        'algorithm': algorithm,
    }

    rainbow_mgr = None
    try:
        rainbow_mgr = get_rainbow_manager()
    except Exception:
        rainbow_mgr = None

    callback_handler = None
    prev_logger_level = None
    if log_callback:
        class CallbackHandler(logging.Handler):
            def emit(self, record):
                try:
                    msg = self.format(record)
                    levelname = record.levelname
                    msg_type = 'INFO'
                    if levelname == 'ERROR' or levelname == 'CRITICAL':
                        msg_type = 'ERROR'
                    elif levelname == 'WARNING':
                        msg_type = 'WARNING'
                    elif levelname == 'DEBUG':
                        msg_type = 'INFO'
                    try:
                        log_callback(msg, msg_type)
                    except Exception:
                        pass
                except Exception:
                    pass

        callback_handler = CallbackHandler()
        callback_handler.setLevel(logging.DEBUG)
        callback_handler.setFormatter(logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%H:%M:%S'))
        try:
            prev_logger_level = logger.level
            logger.setLevel(logging.DEBUG)
            logger.addHandler(callback_handler)
        except Exception:
            callback_handler = None

    if input_p.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        rows_in = list(read_rows_from_xlsx(input_p))
    else:
        rows_in = list(read_rows_from_csv(input_p))
    _log(f"Loaded {len(rows_in)} rows from {input_p}")

    start_all = time.time()

    # Create or use provided stop_event
    if stop_event is None:
        stop_event = threading.Event()
    
    # Set global stop event for external control
    global_stop_event = stop_event

    _log(f"\n=== PHASE 1: Wordlist attacks (rainbow + wordlist) ===")
    
    phase1_results = []
    total_rows = len(rows_in)
    completed_phase1 = 0
    
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(process_row_wordlist_phase, r, cfg, rainbow_mgr, stop_event): idx for idx, r in enumerate(rows_in)}
        for fut in as_completed(futs):
            if stop_event.is_set():
                for f in futs:
                    f.cancel()
                _log("Wordlist phase stopped by user")
                break
                
            try:
                res = fut.result()
            except Exception as e:
                res = {
                    'username': '', 'hash': '', 'algorithm': '', 'salt': '', 
                    'cracked_password': '', 'method': '', 'time_ms': 0, 
                    'status': f'error: {e}'
                }
            phase1_results.append(res)
            completed_phase1 += 1
            
            if progress_callback:
                try:
                    progress_callback(completed_phase1, total_rows, f"Wordlist phase: {completed_phase1}/{total_rows}")
                except Exception:
                    pass
            
            _log(f"Wordlist phase: user={res.get('username','')} status={res.get('status','')}")

    cracked_phase1 = sum(1 for r in phase1_results if r.get('status') == 'cracked')
    _log(f"\nWordlist phase complete: {cracked_phase1}/{len(phase1_results)} passwords cracked")
    
    fieldnames = ['username', 'hash', 'algorithm', 'salt', 'cracked_password', 'method', 'time_ms', 'status']
    
    output_stem = output_p.stem
    output_suffix = output_p.suffix
    intermediate_path = output_p.parent / f"{output_stem}_wordlist{output_suffix}"
    
    if intermediate_path.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        write_results_to_xlsx(intermediate_path, phase1_results, fieldnames)
    else:
        write_results_to_csv(intermediate_path, phase1_results, fieldnames)
    _log(f"Wordlist phase results saved to: {intermediate_path}")

    if allow_bruteforce and not stop_event.is_set():
        _log(f"\n=== PHASE 2: Brute-force attacks (remaining uncracked) ===")
        
        rows_for_bruteforce = []
        result_indices_for_bruteforce = []
        
        for i, result in enumerate(phase1_results):
            if result.get('status') != 'cracked':
                rows_for_bruteforce.append(result)
                result_indices_for_bruteforce.append(i)
        
        _log(f"Starting brute-force on {len(rows_for_bruteforce)} uncracked rows...")
        
        if rows_for_bruteforce:
            phase2_results = []
            completed_phase2 = 0
            
            with ThreadPoolExecutor(max_workers=jobs) as ex:
                futs = {ex.submit(process_row_bruteforce_phase, r, cfg, stop_event): idx for idx, r in enumerate(rows_for_bruteforce)}
                for fut in as_completed(futs):
                    if stop_event.is_set():
                        for f in futs:
                            f.cancel()
                        _log("Brute-force phase stopped by user")
                        break
                        
                    try:
                        res = fut.result()
                    except Exception as e:
                        res = {
                            'username': '', 'hash': '', 'algorithm': '', 'salt': '', 
                            'cracked_password': '', 'method': '', 'time_ms': 0, 
                            'status': f'error: {e}'
                        }
                    phase2_results.append(res)
                    completed_phase2 += 1
                    
                    if progress_callback:
                        try:
                            total_phase2 = len(rows_for_bruteforce)
                            progress_callback(completed_phase2, total_phase2, f"Brute-force phase: {completed_phase2}/{total_phase2}")
                        except Exception:
                            pass
                    
                    _log(f"Brute-force phase: user={res.get('username','')} status={res.get('status','')}")
            
            for idx, bf_result in zip(result_indices_for_bruteforce, phase2_results):
                if bf_result.get('status') == 'cracked':
                    phase1_results[idx] = bf_result
        
        cracked_phase2 = sum(1 for r in phase1_results if r.get('status') == 'cracked' and r.get('method') == 'bruteforce')
        _log(f"\nBrute-force phase complete: {cracked_phase2} additional passwords cracked")
    
    total_cracked = sum(1 for r in phase1_results if r.get('status') == 'cracked')
    total_ms = int((time.time() - start_all) * 1000)
    _log(f"\n=== FINAL RESULTS ===")
    _log(f"Total cracked: {total_cracked}/{len(phase1_results)}")
    _log(f"Total time: {total_ms} ms")
    _log(f"Crack rate: {total_cracked/len(phase1_results)*100:.1f}%")

    if output_p.suffix.lower() in ('.xlsx', '.xlsm', '.xltx', '.xltm'):
        write_results_to_xlsx(output_p, phase1_results, fieldnames)
    else:
        write_results_to_csv(output_p, phase1_results, fieldnames)
    _log(f"Final results written to {output_p}")
    
    if callback_handler:
        try:
            logger.removeHandler(callback_handler)
        except Exception:
            pass
        try:
            if prev_logger_level is not None:
                logger.setLevel(prev_logger_level)
        except Exception:
            pass
    
    # Clear global stop event
    global_stop_event = None
    
    return True