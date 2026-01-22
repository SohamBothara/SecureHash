# SecureHash - Test Cases for Implementation Demonstration

## Test Case 1: Wordlist Attack - Simple MD5 Hash
**Objective:** Demonstrate basic wordlist attack functionality

### Setup
- **Target Hash:** `5f4dcc3b5aa765d61d8327deb882cf99`
- **Algorithm:** MD5
- **Expected Password:** `password`

### Steps
1. Launch SecureHash
2. Enter hash: `5f4dcc3b5aa765d61d8327deb882cf99`
3. Select algorithm: `MD5`
4. Select attack mode: `Wordlist`
5. Browse and select a wordlist file (create a simple one with "password" in it, or use rockyou.txt)
6. Click "START CRACK"

### Expected Result
- ✅ Password found: `password`
- ⏱️ Time: < 5 seconds (depends on wordlist position)
- 📊 Speed: 100K - 1M attempts/sec

### Verification
```bash
# Verify the hash
python -c "import hashlib; print(hashlib.md5(b'password').hexdigest())"
# Output: 5f4dcc3b5aa765d61d8327deb882cf99
```

---

## Test Case 2: Brute-Force Attack - Short Alphanumeric Password
**Objective:** Demonstrate brute-force attack on short passwords

### Setup
- **Target Hash:** `e10adc3949ba59abbe56e057f20f883e`
- **Algorithm:** MD5
- **Expected Password:** `123456`
- **Character Set:** `0123456789`
- **Length Range:** 1-6

### Steps
1. Enter hash: `e10adc3949ba59abbe56e057f20f883e`
2. Select algorithm: `MD5`
3. Select attack mode: `Brute-Force`
4. Character set: `0123456789`
5. Minimum length: `1`
6. Maximum length: `6`
7. Click "START CRACK"

### Expected Result
- ✅ Password found: `123456`
- ⏱️ Time: 1-10 seconds
- 📊 Speed: 10K - 100K attempts/sec
- 📈 Progress: Shows real-time attempt count

### Verification
```bash
python -c "import hashlib; print(hashlib.md5(b'123456').hexdigest())"
# Output: e10adc3949ba59abbe56e057f20f883e
```

---

## Test Case 3: Rule-Based Attack - Modified Common Password
**Objective:** Demonstrate rule-based transformations

### Setup
- **Target Hash:** `482c811da5d5b4bc6d497ffa98491e38`
- **Algorithm:** MD5
- **Expected Password:** `password123`
- **Base Wordlist:** Contains word "password"
- **Rules Enabled:** 
  - ☑ Capitalize First Letter
  - ☑ Append Numbers/Symbols

### Steps
1. Create a wordlist file `test_wordlist.txt` with content:
   ```
   password
   admin
   test
   ```
2. Enter hash: `482c811da5d5b4bc6d497ffa98491e38`
3. Select algorithm: `MD5`
4. Select attack mode: `Rule-Based`
5. Select wordlist: `test_wordlist.txt`
6. Enable rules:
   - ☑ Capitalize First Letter
   - ☑ Append Numbers/Symbols
7. Maximum candidate length: `20`
8. Click "START CRACK"

### Expected Result
- ✅ Password found: `password123`
- ⏱️ Time: 5-30 seconds
- 📊 Speed: 5K - 50K attempts/sec
- 🔄 Shows rule transformations being applied

### Verification
```bash
python -c "import hashlib; print(hashlib.md5(b'password123').hexdigest())"
# Output: 482c811da5d5b4bc6d497ffa98491e38
```

---

## Test Case 4: Rainbow Table Attack - Precomputed Hash Lookup
**Objective:** Demonstrate instant hash lookup using rainbow tables

### Setup
- **Target Hash:** `098f6bcd4621d373cade4e832627b4f6`
- **Algorithm:** MD5
- **Expected Password:** `test`

### Pre-requisite: Build Rainbow Table
1. Create wordlist `test_rainbow.txt`:
   ```
   test
   password
   admin
   123456
   ```
2. Go to Rainbow Table options
3. Import wordlist: Select `test_rainbow.txt`
4. Algorithms: `MD5`
5. Click "Start Import"
6. Wait for import to complete

### Steps
1. Enter hash: `098f6bcd4621d373cade4e832627b4f6`
2. Select algorithm: `MD5`
3. Select attack mode: `Rainbow Table`
4. Click "START CRACK"

### Expected Result
- ✅ Password found: `test`
- ⏱️ Time: **< 1 millisecond** (instant)
- 📊 Speed: N/A (instant lookup)
- 💾 Shows: "Password found in rainbow table"

### Verification
```bash
python -c "import hashlib; print(hashlib.md5(b'test').hexdigest())"
# Output: 098f6bcd4621d373cade4e832627b4f6
```

---

## Test Case 5: Hash Auto-Detection - SHA-256
**Objective:** Demonstrate automatic hash type detection

### Setup
- **Target Hash:** `9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08`
- **Algorithm:** Auto-Detect (should detect SHA-256)
- **Expected Password:** `test`

### Steps
1. Enter hash: `9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08`
2. Select algorithm: `Auto-Detect`
3. Select attack mode: `Wordlist`
4. Select wordlist containing "test"
5. Click "START CRACK"

### Expected Result
- ✅ Algorithm detected: `SHA-256` (shown in log)
- ✅ Password found: `test`
- ⏱️ Time: < 5 seconds
- 📝 Log shows: "Detected hash type: SHA-256"

### Verification
```bash
python -c "import hashlib; print(hashlib.sha256(b'test').hexdigest())"
# Output: 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08
```

---

## Quick Test Wordlist Creation

Create a simple test wordlist file `test_wordlist.txt`:

```txt
password
123456
admin
test
password123
admin123
letmein
qwerty
monkey
welcome
```

Save this as `test_wordlist.txt` in your project directory for use in Test Cases 1, 3, and 5.

---

## Test Case Summary Table

| Test Case | Attack Mode | Hash Algorithm | Password | Expected Time | Key Feature Demonstrated |
|-----------|-------------|----------------|----------|---------------|-------------------------|
| 1 | Wordlist | MD5 | password | < 5s | Basic dictionary attack |
| 2 | Brute-Force | MD5 | 123456 | 1-10s | Exhaustive search |
| 3 | Rule-Based | MD5 | password123 | 5-30s | Pattern transformations |
| 4 | Rainbow Table | MD5 | test | < 1ms | Precomputed lookup |
| 5 | Wordlist + Auto-Detect | SHA-256 | test | < 5s | Hash type detection |

---

## Presentation Tips

1. **Start with Test Case 1** - Simplest, most reliable
2. **Show Test Case 4** - Most impressive (instant result)
3. **Demonstrate Test Case 3** - Shows advanced features
4. **Use Test Case 5** - Shows intelligent auto-detection
5. **Test Case 2** - Shows brute-force (can be slow, use short length)

## Notes for Demo

- Have wordlist files ready before presentation
- Pre-build rainbow table for Test Case 4
- Use shorter brute-force lengths (max 4-5) for faster results
- Enable "Save to Rainbow Table" to show caching feature
- Show the real-time progress, speed, and ETA displays

