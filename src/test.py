"""
Test script to debug SHA-256 hash cracking issue
"""

import hashlib
import sys
import os

# Add current directory to path to import utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_basic_hashing():
    """Test basic SHA-256 hashing"""
    print("=" * 70)
    print("TEST 1: Basic SHA-256 Hashing")
    print("=" * 70)
    
    password = "123"
    expected_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
    
    print(f"Password: '{password}'")
    print(f"Expected SHA-256 hash: {expected_hash}")
    print()
    
    return expected_hash

def test_utils_hashing(target_hash):
    """Test hashing with utils.hash_password"""
    print("=" * 70)
    print("TEST 2: Utils.hash_password Function")
    print("=" * 70)
    
    try:
        import utils
        
        # Test different algorithm name variations
        test_names = ["SHA-256", "sha-256", "SHA256", "sha256", "SHA_256"]
        
        for algo_name in test_names:
            result = utils.hash_password("123", algo_name)
            matches = result and result.lower() == target_hash.lower()
            print(f"Algorithm '{algo_name}': {result[:32] if result else 'None'}... | Match: {matches}")
        
        print()
        return True
        
    except ImportError as e:
        print(f"ERROR: Could not import utils: {e}")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def test_hash_detection(target_hash):
    """Test hash algorithm detection"""
    print("=" * 70)
    print("TEST 3: Hash Algorithm Detection")
    print("=" * 70)
    
    try:
        import utils
        
        def noop(*args, **kwargs):
            pass
        
        detected = utils.detect_hash_type(target_hash, noop)
        print(f"Target hash: {target_hash[:32]}...")
        print(f"Detected algorithm: {detected}")
        print()
        
        # Now test if the detected algorithm works
        if detected:
            test_result = utils.hash_password("123", detected)
            matches = test_result and test_result.lower() == target_hash.lower()
            print(f"Testing with detected algorithm '{detected}':")
            print(f"  Result: {test_result[:32] if test_result else 'None'}...")
            print(f"  Match: {matches}")
            print()
            
            if not matches:
                print("WARNING: Detected algorithm doesn't produce matching hash!")
                print("This is the problem - auto-detection is giving wrong algorithm")
        
        return detected
        
    except Exception as e:
        print(f"ERROR: {e}")
        return None

def test_bruteforce_simulation(target_hash, algo_name):
    """Simulate brute-force to find where 123 appears"""
    print("=" * 70)
    print("TEST 4: Brute-Force Simulation")
    print("=" * 70)
    
    try:
        import utils
        import itertools
        
        charset = "0123456789"
        found = False
        attempt = 0
        
        print(f"Searching for '123' using algorithm '{algo_name}'")
        print(f"Charset: {charset}")
        print()
        
        for length in range(1, 5):
            if found:
                break
            print(f"Trying length {length}...")
            
            for candidate_tuple in itertools.product(charset, repeat=length):
                attempt += 1
                candidate = "".join(candidate_tuple)
                
                # Show progress
                if attempt <= 10 or candidate in ["120", "121", "122", "123", "124"]:
                    hashed = utils.hash_password(candidate, algo_name)
                    matches = hashed and hashed.lower() == target_hash.lower()
                    print(f"  Attempt {attempt}: '{candidate}' -> {hashed[:16] if hashed else 'ERROR'}... | Match: {matches}")
                    
                    if matches:
                        print()
                        print("*" * 70)
                        print(f"SUCCESS! Found password '{candidate}' at attempt {attempt}")
                        print("*" * 70)
                        found = True
                        break
        
        if not found:
            print()
            print(f"Password '123' NOT FOUND after {attempt} attempts")
            print("This confirms the algorithm or hashing is incorrect")
        
        print()
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

def main():
    print("\n" + "=" * 70)
    print("SHA-256 HASH CRACKING DEBUG SCRIPT")
    print("=" * 70)
    print()
    
    # Test 1: Basic hashing
    target_hash = test_basic_hashing()
    
    # Test 2: Utils hashing
    test_utils_hashing(target_hash)
    
    # Test 3: Algorithm detection
    detected_algo = test_hash_detection(target_hash)
    
    # Test 4: Brute-force simulation
    if detected_algo:
        test_bruteforce_simulation(target_hash, detected_algo)
    else:
        print("Skipping brute-force test - no algorithm detected")
    
    print()
    print("=" * 70)
    print("DIAGNOSIS COMPLETE")
    print("=" * 70)
    print()
    print("If you see 'Match: False' for all tests, the problem is:")
    print("1. Algorithm name mismatch (SHA-256 vs sha256)")
    print("2. Hash function implementation issue")
    print("3. Case sensitivity problem")
    print()
    print("The fix will depend on what we find above.")
    print()

if __name__ == "__main__":
    main()