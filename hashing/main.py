import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from tkinter import font as tkfont
import logic

class PasswordHashGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Password Hash Generator")
        self.root.geometry("800x650")
        self.root.configure(bg='#f0f0f0')
        
        # Initialize hasher
        self.hasher = logic.PasswordHasher()
        
        # Create custom fonts
        self.title_font = tkfont.Font(family="Arial", size=16, weight="bold")
        self.label_font = tkfont.Font(family="Arial", size=10)
        self.result_font = tkfont.Font(family="Courier", size=9)
        
        # Variables - Initialize all checkboxes as checked (True)
        self.selected_algorithms = {}
        for algo in self.hasher.get_available_algorithms():
            self.selected_algorithms[algo] = tk.BooleanVar(value=True)
        
        self.create_widgets()
    
    def create_widgets(self):
        # Main container
        main_frame = tk.Frame(self.root, bg='#f0f0f0', padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = tk.Label(
            main_frame,
            text="🔐 Password Hash Generator",
            font=self.title_font,
            bg='#f0f0f0',
            fg='#2c3e50'
        )
        title_label.pack(pady=(0, 20))
        
        # Input Section
        input_frame = tk.LabelFrame(
            main_frame,
            text=" Input Password ",
            font=('Arial', 10, 'bold'),
            bg='#ffffff',
            fg='#2c3e50',
            padx=15,
            pady=15,
            relief=tk.GROOVE,
            borderwidth=2
        )
        input_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Password Entry
        tk.Label(
            input_frame,
            text="Enter Plain Text Password:",
            font=self.label_font,
            bg='#ffffff',
            fg='#2c3e50'
        ).grid(row=0, column=0, sticky=tk.W, pady=(0, 10))
        
        self.password_var = tk.StringVar()
        password_entry = tk.Entry(
            input_frame,
            textvariable=self.password_var,
            font=self.label_font,
            width=40,
            show="•",
            relief=tk.SOLID,
            borderwidth=1
        )
        password_entry.grid(row=1, column=0, sticky=tk.W, pady=(0, 10))
        
        # Show/Hide Password Checkbutton - Using tk.Checkbutton for proper display
        self.show_password_var = tk.BooleanVar(value=False)
        show_password_cb = tk.Checkbutton(
            input_frame,
            text="Show Password",
            variable=self.show_password_var,
            font=self.label_font,
            bg='#ffffff',
            fg='#2c3e50',
            selectcolor='#ffffff',
            activebackground='#ffffff',
            activeforeground='#2c3e50',
            command=lambda: self.toggle_password_visibility(password_entry)
        )
        show_password_cb.grid(row=1, column=1, padx=(10, 0))
        
        # Format info (CSV only - FIXED)
        format_frame = tk.Frame(input_frame, bg='#ffffff')
        format_frame.grid(row=2, column=0, columnspan=2, pady=(10, 5), sticky=tk.W)
        
        tk.Label(
            format_frame,
            text="Export Format: ",
            font=self.label_font,
            bg='#ffffff',
            fg='#2c3e50'
        ).pack(side=tk.LEFT)
        
        # CSV indicator (green background for visual clarity)
        csv_label = tk.Label(
            format_frame,
            text="CSV (.csv)",
            font=('Arial', 10, 'bold'),
            bg='#27ae60',
            fg='#ffffff',
            relief=tk.RAISED,
            padx=10,
            pady=2,
            borderwidth=1
        )
        csv_label.pack(side=tk.LEFT, padx=(5, 0))
        
        # Algorithms Selection
        tk.Label(
            input_frame,
            text="Select Hashing Algorithms:",
            font=self.label_font,
            bg='#ffffff',
            fg='#2c3e50'
        ).grid(row=3, column=0, sticky=tk.W, pady=(10, 5))
        
        # Algorithm checkboxes - Using tk.Checkbutton for proper display
        algorithms = self.hasher.get_available_algorithms()
        
        # First row of checkboxes
        row1_frame = tk.Frame(input_frame, bg='#ffffff')
        row1_frame.grid(row=4, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # First 4 algorithms
        for i, algo in enumerate(algorithms[:4]):
            cb = tk.Checkbutton(
                row1_frame,
                text=algo,
                variable=self.selected_algorithms[algo],
                font=self.label_font,
                bg='#ffffff',
                fg='#2c3e50',
                selectcolor='#ffffff',
                activebackground='#ffffff',
                activeforeground='#2c3e50'
            )
            cb.pack(side=tk.LEFT, padx=(0, 20))
        
        # Second row of checkboxes
        row2_frame = tk.Frame(input_frame, bg='#ffffff')
        row2_frame.grid(row=5, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # Remaining algorithms
        for i, algo in enumerate(algorithms[4:]):
            cb = tk.Checkbutton(
                row2_frame,
                text=algo,
                variable=self.selected_algorithms[algo],
                font=self.label_font,
                bg='#ffffff',
                fg='#2c3e50',
                selectcolor='#ffffff',
                activebackground='#ffffff',
                activeforeground='#2c3e50'
            )
            cb.pack(side=tk.LEFT, padx=(0, 20))
        
        # Control buttons frame
        button_frame = tk.Frame(input_frame, bg='#ffffff')
        button_frame.grid(row=6, column=0, columnspan=2, pady=(15, 0))
        
        # Select All button
        select_all_btn = tk.Button(
            button_frame,
            text="Select All Algorithms",
            font=self.label_font,
            bg='#3498db',
            fg='#ffffff',
            activebackground='#2980b9',
            activeforeground='#ffffff',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            command=self.select_all_algorithms
        )
        select_all_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Deselect All button
        deselect_all_btn = tk.Button(
            button_frame,
            text="Deselect All Algorithms",
            font=self.label_font,
            bg='#e74c3c',
            fg='#ffffff',
            activebackground='#c0392b',
            activeforeground='#ffffff',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            command=self.deselect_all_algorithms
        )
        deselect_all_btn.pack(side=tk.LEFT)
        
        # Generate Button (Centered below input frame)
        generate_button = tk.Button(
            main_frame,
            text="Generate Hashes & Save to CSV",
            font=('Arial', 11, 'bold'),
            bg='#2ecc71',
            fg='#ffffff',
            activebackground='#27ae60',
            activeforeground='#ffffff',
            relief=tk.RAISED,
            borderwidth=3,
            padx=20,
            pady=10,
            command=self.generate_hashes
        )
        generate_button.pack(pady=(10, 20))
        
        # Results Section
        results_frame = tk.LabelFrame(
            main_frame,
            text=" Generated Hashes ",
            font=('Arial', 10, 'bold'),
            bg='#ffffff',
            fg='#2c3e50',
            padx=15,
            pady=15,
            relief=tk.GROOVE,
            borderwidth=2
        )
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        # Results Text Area
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            font=self.result_font,
            bg='#ecf0f1',
            fg='#2c3e50',
            height=10,
            wrap=tk.WORD,
            relief=tk.SUNKEN,
            borderwidth=1
        )
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Button to view CSV
        view_csv_btn = tk.Button(
            main_frame,
            text="View CSV File",
            font=self.label_font,
            bg='#9b59b6',
            fg='#ffffff',
            activebackground='#8e44ad',
            activeforeground='#ffffff',
            relief=tk.RAISED,
            borderwidth=2,
            padx=10,
            pady=5,
            command=self.view_csv
        )
        view_csv_btn.pack(pady=(10, 0))
    
    def toggle_password_visibility(self, entry_widget):
        if self.show_password_var.get():
            entry_widget.config(show="")
        else:
            entry_widget.config(show="•")
    
    def select_all_algorithms(self):
        for var in self.selected_algorithms.values():
            var.set(True)
    
    def deselect_all_algorithms(self):
        for var in self.selected_algorithms.values():
            var.set(False)
    
    def generate_hashes(self):
        plain_text = self.password_var.get().strip()
        
        if not plain_text:
            messagebox.showwarning("Input Error", "Please enter a password!")
            return
        
        # Get selected algorithms
        selected = [
            algo for algo, var in self.selected_algorithms.items() 
            if var.get()
        ]
        
        if not selected:
            messagebox.showwarning("Selection Error", "Please select at least one algorithm!")
            return
        
        try:
            # Save to CSV and get all hashes
            all_hashes = self.hasher.save_to_csv(plain_text, selected)
            
            # Display results
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(tk.END, f"Password: {plain_text}\n")
            self.results_text.insert(tk.END, "="*60 + "\n\n")
            
            for algo, hash_value in all_hashes.items():
                if algo in selected:
                    self.results_text.insert(tk.END, f"{algo:12}: {hash_value}\n")
            
            self.results_text.insert(tk.END, "\n" + "="*60 + "\n")
            self.results_text.insert(tk.END, f"✓ Saved to '{self.hasher.csv_file}' successfully!\n")
            
            # Clear password field (for security)
            self.password_var.set("")
            self.show_password_var.set(False)
            
        except Exception as e:
            # Handle NTLM error gracefully
            if "NTLM" in str(e):
                messagebox.showwarning(
                    "NTLM Warning", 
                    "NTLM hash requires MD4 which is not available on your system.\n"
                    "All other hashes have been computed and saved.\n"
                    "You can deselect NTLM if you don't need it."
                )
                # Continue with other algorithms
                pass
            else:
                messagebox.showerror("Error", f"An error occurred: {str(e)}")
    
    def view_csv(self):
        try:
            data = self.hasher.read_csv_data()
            
            if not data:
                messagebox.showinfo("CSV File", "CSV file is empty!")
                return
            
            # Create new window to display CSV
            csv_window = tk.Toplevel(self.root)
            csv_window.title("CSV File Contents")
            csv_window.geometry("800x500")
            csv_window.configure(bg='#f0f0f0')
            
            # Title
            title_label = tk.Label(
                csv_window,
                text=f"File: {self.hasher.csv_file}",
                font=self.label_font,
                bg='#f0f0f0',
                fg='#2c3e50'
            )
            title_label.pack(pady=(10, 5))
            
            # Text widget to display CSV
            text_widget = scrolledtext.ScrolledText(
                csv_window,
                font=self.result_font,
                bg='#ecf0f1',
                fg='#2c3e50',
                wrap=tk.NONE
            )
            text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Display headers
            headers = ['Timestamp', 'Plain Text', 'MD5', 'SHA256', 'SHA512', 
                      'SHA1', 'SHA3-256', 'SHA3-512', 'BLAKE2b', 'NTLM']
            text_widget.insert(tk.END, " | ".join(headers) + "\n")
            text_widget.insert(tk.END, "-"*150 + "\n")
            
            # Display data
            for row in data:
                row_values = [row.get(h, '') for h in headers]
                text_widget.insert(tk.END, " | ".join(row_values) + "\n")
            
            text_widget.config(state=tk.DISABLED)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read CSV: {str(e)}")

def main():
    root = tk.Tk()
    
    # Set window icon and title
    root.title("Password Hash Generator")
    
    # Make window resizable
    root.resizable(True, True)
    
    # Center the window
    window_width = 800
    window_height = 650
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    center_x = int(screen_width/2 - window_width/2)
    center_y = int(screen_height/2 - window_height/2)
    root.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
    
    app = PasswordHashGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()