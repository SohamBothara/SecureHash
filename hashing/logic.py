import hashlib
import csv
import os
from datetime import datetime

class PasswordHasher:
    def __init__(self, csv_file='password_hashes.csv'):
        self.csv_file = csv_file
        self.initialize_csv()
    
    def initialize_csv(self):
        """Create CSV file with headers if it doesn't exist"""
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, 'w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([
                    'Timestamp', 
                    'Plain Text', 
                    'MD5', 
                    'SHA256', 
                    'SHA512', 
                    'SHA1', 
                    'SHA3-256',
                    'SHA3-512',
                    'BLAKE2b',
                    'NTLM'
                ])
    
    def get_available_algorithms(self):
        """Return list of available hashing algorithms"""
        return [
            'MD5',
            'SHA256',
            'SHA512',
            'SHA1',
            'SHA3-256',
            'SHA3-512',
            'BLAKE2b',
            'NTLM'
        ]
    
    def compute_hash(self, plain_text, algorithm):
        """Compute hash based on selected algorithm"""
        plain_text_bytes = plain_text.encode('utf-8')
        
        if algorithm == 'MD5':
            return hashlib.md5(plain_text_bytes).hexdigest()
        elif algorithm == 'SHA256':
            return hashlib.sha256(plain_text_bytes).hexdigest()
        elif algorithm == 'SHA512':
            return hashlib.sha512(plain_text_bytes).hexdigest()
        elif algorithm == 'SHA1':
            return hashlib.sha1(plain_text_bytes).hexdigest()
        elif algorithm == 'SHA3-256':
            return hashlib.sha3_256(plain_text_bytes).hexdigest()
        elif algorithm == 'SHA3-512':
            return hashlib.sha3_512(plain_text_bytes).hexdigest()
        elif algorithm == 'BLAKE2b':
            return hashlib.blake2b(plain_text_bytes).hexdigest()
        elif algorithm == 'NTLM':
            try:
                # Try to create MD4 hash
                return hashlib.new('md4', plain_text.encode('utf-16le')).hexdigest()
            except (ValueError, AttributeError):
                # If MD4 is not available, skip NTLM
                return "NTLM_NOT_SUPPORTED"
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
    
    def compute_all_hashes(self, plain_text):
        """Compute hashes for all available algorithms"""
        hashes = {}
        for algo in self.get_available_algorithms():
            hashes[algo] = self.compute_hash(plain_text, algo)
        return hashes
    
    def save_to_csv(self, plain_text, selected_algorithms=None):
        """Save plain text and selected hashes to CSV file"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        if selected_algorithms is None:
            selected_algorithms = self.get_available_algorithms()
        
        # Compute all hashes first
        all_hashes = self.compute_all_hashes(plain_text)
        
        # Prepare row data
        row = [timestamp, plain_text]
        for algo in self.get_available_algorithms():
            if algo in selected_algorithms:
                row.append(all_hashes[algo])
            else:
                row.append('')  # Empty for unselected algorithms
        
        # Append to CSV
        with open(self.csv_file, 'a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(row)
        
        return all_hashes
    
    def read_csv_data(self):
        """Read all data from CSV file"""
        data = []
        if os.path.exists(self.csv_file):
            with open(self.csv_file, 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    data.append(row)
        return data