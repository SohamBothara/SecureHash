"""
Batch Cracker GUI for P0 Decryption Tool.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from pathlib import Path
import logging
import time

# Import the batch cracking module
import batch_cracker

logger = logging.getLogger(__name__)


def create_gui(stop_event):
    """Create and return the main GUI window for batch cracking."""
    root = tk.Tk()
    app = BatchCrackerGUI(root, stop_event)
    return root


class BatchCrackerGUI:
    def __init__(self, root, stop_event):
        self.root = root
        self.root.title("SecureHash - Batch Cracker")
        self.root.geometry("950x750")  # Slightly larger window
        
        # Variables
        self.stop_event = stop_event
        self.is_running = False
        self.batch_thread = None
        
        # Create GUI elements
        self.create_widgets()
        
        # Center the window
        self.center_window()
        
    def center_window(self):
        """Center the window on the screen."""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        # Main container using grid for better control
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Configure grid weights for main_frame
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(9, weight=1)  # Row for log frame to expand
        
        # Title
        title_label = tk.Label(main_frame, text="Batch Hash Cracker", 
                              font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, pady=(0, 15), sticky="w")
        
        # Input file selection
        input_frame = tk.Frame(main_frame)
        input_frame.grid(row=1, column=0, sticky="ew", pady=5)
        input_frame.grid_columnconfigure(1, weight=1)
        
        tk.Label(input_frame, text="Input File (CSV/XLSX):", 
                font=("Arial", 10)).grid(row=0, column=0, padx=(0, 10), sticky="w")
        
        self.input_path_var = tk.StringVar()
        input_entry = tk.Entry(input_frame, textvariable=self.input_path_var, 
                              font=("Arial", 10))
        input_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        
        tk.Button(input_frame, text="Browse...", command=self.browse_input_file,
                 font=("Arial", 10)).grid(row=0, column=2)
        
        # Output file selection
        output_frame = tk.Frame(main_frame)
        output_frame.grid(row=2, column=0, sticky="ew", pady=5)
        output_frame.grid_columnconfigure(1, weight=1)
        
        tk.Label(output_frame, text="Output File:", 
                font=("Arial", 10)).grid(row=0, column=0, padx=(0, 10), sticky="w")
        
        self.output_path_var = tk.StringVar()
        output_entry = tk.Entry(output_frame, textvariable=self.output_path_var, 
                               font=("Arial", 10))
        output_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10))
        
        tk.Button(output_frame, text="Browse...", command=self.browse_output_file,
                 font=("Arial", 10)).grid(row=0, column=2)
        
        # Settings frame
        settings_frame = tk.LabelFrame(main_frame, text="Batch Settings", 
                                      font=("Arial", 11, "bold"), padx=15, pady=15)
        settings_frame.grid(row=3, column=0, sticky="ew", pady=15)
        settings_frame.grid_columnconfigure(1, weight=1)
        
        # Wordlists section
        tk.Label(settings_frame, text="Wordlists:", 
                font=("Arial", 10)).grid(row=0, column=0, padx=5, pady=5, sticky="nw")
        
        # Wordlist listbox with scrollbar
        wordlist_frame = tk.Frame(settings_frame)
        wordlist_frame.grid(row=0, column=1, columnspan=3, padx=5, pady=5, sticky="ew")
        wordlist_frame.grid_columnconfigure(0, weight=1)
        
        self.wordlist_listbox = tk.Listbox(wordlist_frame, height=3, font=("Arial", 9))
        self.wordlist_listbox.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        wordlist_scrollbar = tk.Scrollbar(wordlist_frame, command=self.wordlist_listbox.yview)
        wordlist_scrollbar.grid(row=0, column=1, sticky="ns")
        self.wordlist_listbox.config(yscrollcommand=wordlist_scrollbar.set)
        
        # Wordlist buttons frame
        wordlist_btn_frame = tk.Frame(settings_frame)
        wordlist_btn_frame.grid(row=0, column=4, padx=(10, 0), sticky="n")
        
        tk.Button(wordlist_btn_frame, text="Add...", command=self.add_wordlist,
                 width=10, font=("Arial", 9)).pack(pady=2)
        tk.Button(wordlist_btn_frame, text="Remove", command=self.remove_wordlist,
                 width=10, font=("Arial", 9)).pack(pady=2)
        tk.Button(wordlist_btn_frame, text="Clear All", command=self.clear_wordlists,
                 width=10, font=("Arial", 9)).pack(pady=2)
        
        # Algorithm row
        tk.Label(settings_frame, text="Algorithm:", 
                font=("Arial", 10)).grid(row=1, column=0, padx=5, pady=10, sticky="w")
        
        self.algorithm_var = tk.StringVar(value="")
        algorithm_entry = tk.Entry(settings_frame, textvariable=self.algorithm_var, 
                                  width=25, font=("Arial", 10))
        algorithm_entry.grid(row=1, column=1, padx=5, pady=10, sticky="w")
        
        # Note about auto-detect
        note_label = tk.Label(settings_frame, text="(Leave empty for auto-detect)", 
                             font=("Arial", 9), fg="gray")
        note_label.grid(row=1, column=2, columnspan=2, padx=5, pady=10, sticky="w")
        
        # Salt mode and threads row
        tk.Label(settings_frame, text="Salt Mode:", 
                font=("Arial", 10)).grid(row=2, column=0, padx=5, pady=5, sticky="w")
        
        self.salt_mode_var = tk.StringVar(value="none")
        salt_mode_combo = ttk.Combobox(settings_frame, textvariable=self.salt_mode_var, 
                                       values=["none", "salt+password", "password+salt"], 
                                       width=15, state="readonly", font=("Arial", 10))
        salt_mode_combo.grid(row=2, column=1, padx=5, pady=5, sticky="w")
        
        tk.Label(settings_frame, text="Threads:", 
                font=("Arial", 10)).grid(row=2, column=2, padx=(20, 5), pady=5, sticky="w")
        
        self.threads_var = tk.IntVar(value=4)
        threads_spin = tk.Spinbox(settings_frame, from_=1, to=16, 
                                 textvariable=self.threads_var, width=8, 
                                 font=("Arial", 10))
        threads_spin.grid(row=2, column=3, padx=5, pady=5, sticky="w")
        
        # Bruteforce options - First row
        bf_frame1 = tk.Frame(settings_frame)
        bf_frame1.grid(row=3, column=0, columnspan=5, padx=5, pady=5, sticky="w")
        
        self.bf_enabled_var = tk.BooleanVar(value=False)
        bf_check = tk.Checkbutton(bf_frame1, text="Enable Bruteforce", 
                                 variable=self.bf_enabled_var,
                                 command=self.toggle_bruteforce,
                                 font=("Arial", 10))
        bf_check.pack(side=tk.LEFT, padx=(0, 20))
        
        tk.Label(bf_frame1, text="Min Length:", 
                font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        self.bf_min_var = tk.IntVar(value=1)
        self.bf_min_spin = tk.Spinbox(bf_frame1, from_=1, to=10, 
                                     textvariable=self.bf_min_var, width=4,
                                     font=("Arial", 10), state="disabled")
        self.bf_min_spin.pack(side=tk.LEFT, padx=(0, 20))
        
        tk.Label(bf_frame1, text="Max Length:", 
                font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        self.bf_max_var = tk.IntVar(value=6)
        self.bf_max_spin = tk.Spinbox(bf_frame1, from_=1, to=10, 
                                     textvariable=self.bf_max_var, width=4,
                                     font=("Arial", 10), state="disabled")
        self.bf_max_spin.pack(side=tk.LEFT, padx=(0, 20))
        
        # Bruteforce options - Second row (Character Set)
        bf_frame2 = tk.Frame(settings_frame)
        bf_frame2.grid(row=4, column=0, columnspan=5, padx=5, pady=(5, 10), sticky="w")
        
        tk.Label(bf_frame2, text="Character Set:", 
                font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
        
        self.charset_var = tk.StringVar(value="abcdefghijklmnopqrstuvwxyz0123456789")
        self.charset_entry = tk.Entry(bf_frame2, textvariable=self.charset_var, 
                                     width=40, font=("Arial", 10), state="disabled")
        self.charset_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        # Character set presets
        charset_preset_frame = tk.Frame(bf_frame2)
        charset_preset_frame.pack(side=tk.LEFT)
        
        tk.Button(charset_preset_frame, text="Lowercase", command=lambda: self.set_charset_preset("lowercase"),
                 width=8, font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
        tk.Button(charset_preset_frame, text="Uppercase", command=lambda: self.set_charset_preset("uppercase"),
                 width=8, font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
        tk.Button(charset_preset_frame, text="Numbers", command=lambda: self.set_charset_preset("numbers"),
                 width=8, font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
        tk.Button(charset_preset_frame, text="All", command=lambda: self.set_charset_preset("all"),
                 width=8, font=("Arial", 9)).pack(side=tk.LEFT, padx=2)
        
        # Progress section
        progress_frame = tk.LabelFrame(main_frame, text="Progress", 
                                      font=("Arial", 11, "bold"), padx=15, pady=15)
        progress_frame.grid(row=5, column=0, sticky="ew", pady=(10, 15))
        progress_frame.grid_columnconfigure(0, weight=1)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, length=400)
        self.progress_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        # Progress label
        self.progress_label = tk.Label(progress_frame, text="Ready to start", 
                                      font=("Arial", 10))
        self.progress_label.grid(row=1, column=0, sticky="w")
        
        # Control buttons frame
        control_frame = tk.Frame(main_frame)
        control_frame.grid(row=6, column=0, sticky="ew", pady=(10, 10))
        control_frame.grid_columnconfigure(0, weight=1)
        
        self.start_button = tk.Button(control_frame, text="START BATCH IMPORT", 
                                     command=self.toggle_batch_process,
                                     bg="#4CAF50", fg="white", width=25, 
                                     font=("Arial", 12, "bold"), height=2,
                                     relief=tk.RAISED, borderwidth=3)
        self.start_button.grid(row=0, column=0, pady=5)
        
        # Secondary buttons
        secondary_frame = tk.Frame(control_frame)
        secondary_frame.grid(row=1, column=0, pady=5)
        
        tk.Button(secondary_frame, text="Clear Log", command=self.clear_log,
                 width=15, font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        
        tk.Button(secondary_frame, text="View Results", command=self.view_results,
                 width=15, font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        
        # Log section
        log_frame = tk.LabelFrame(main_frame, text="Log Output", 
                                 font=("Arial", 11, "bold"), padx=15, pady=15)
        log_frame.grid(row=7, column=0, sticky="nsew", pady=(0, 15))
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(0, weight=1)
        
        # Log text area with scrollbar
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, 
                                                 font=("Courier", 9))
        self.log_text.grid(row=0, column=0, sticky="nsew")
        
        # Status bar
        self.status_bar = tk.Label(self.root, text="Ready", bd=1, relief=tk.SUNKEN, 
                                  anchor=tk.W, font=("Arial", 9))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Add test data to wordlist listbox
        self.wordlist_listbox.insert(tk.END, "C:/Users/soham/Downloads/p0-Decryption-Tool/test_wordlist.txt")
    
    def browse_input_file(self):
        """Browse for input CSV/XLSX file."""
        filename = filedialog.askopenfilename(
            title="Select input file",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx *.xls"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.input_path_var.set(filename)
            
            # Auto-set output filename if not set
            if not self.output_path_var.get():
                input_path = Path(filename)
                output_path = input_path.with_name(f"{input_path.stem}_cracked{input_path.suffix}")
                self.output_path_var.set(str(output_path))
    
    def browse_output_file(self):
        """Browse for output file location."""
        filename = filedialog.asksaveasfilename(
            title="Select output file",
            defaultextension=".csv",
            filetypes=[
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.output_path_var.set(filename)
    
    def add_wordlist(self):
        """Add a wordlist file to the list."""
        filename = filedialog.askopenfilename(
            title="Select wordlist file",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        if filename:
            self.wordlist_listbox.insert(tk.END, filename)
    
    def remove_wordlist(self):
        """Remove selected wordlist from the list."""
        selection = self.wordlist_listbox.curselection()
        if selection:
            self.wordlist_listbox.delete(selection[0])
    
    def clear_wordlists(self):
        """Clear all wordlists from the list."""
        self.wordlist_listbox.delete(0, tk.END)
    
    def set_charset_preset(self, preset):
        """Set character set based on preset."""
        if preset == "lowercase":
            self.charset_var.set("abcdefghijklmnopqrstuvwxyz")
        elif preset == "uppercase":
            self.charset_var.set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        elif preset == "numbers":
            self.charset_var.set("0123456789")
        elif preset == "all":
            self.charset_var.set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*()_+-=[]{}|;:,.<>?")
    
    def toggle_bruteforce(self):
        """Toggle bruteforce option state."""
        state = "normal" if self.bf_enabled_var.get() else "disabled"
        self.bf_min_spin.config(state=state)
        self.bf_max_spin.config(state=state)
        self.charset_entry.config(state=state)
    
    def toggle_batch_process(self):
        """Start or stop the batch process."""
        if not self.is_running:
            self.start_batch_process()
        else:
            self.stop_batch_process()
    
    def start_batch_process(self):
        """Start the batch cracking process."""
        # Validate inputs
        if not self.input_path_var.get():
            messagebox.showerror("Error", "Please select an input file")
            return
        
        if not self.output_path_var.get():
            messagebox.showerror("Error", "Please select an output file")
            return
        
        # Validate character set if bruteforce is enabled
        if self.bf_enabled_var.get() and not self.charset_var.get().strip():
            messagebox.showerror("Error", "Character set cannot be empty when bruteforce is enabled")
            return
        
        # Update UI
        self.is_running = True
        self.start_button.config(text="STOP RUNNING", bg="red")
        self.progress_var.set(0)
        self.progress_label.config(text="Starting batch process...")
        self.log_message("Starting batch process...", "INFO")
        self.update_status("Batch process running")
        
        # Get wordlists
        wordlists = list(self.wordlist_listbox.get(0, tk.END))
        if not wordlists:
            wordlists = ['test_wordlist.txt']
            self.log_message("No wordlists selected. Using default wordlist.", "WARNING")
        
        # Get charset
        charset = self.charset_var.get() if self.bf_enabled_var.get() else 'abcdefghijklmnopqrstuvwxyz0123456789'
        
        # Start batch in a separate thread
        self.batch_thread = threading.Thread(target=self.run_batch_process, args=(wordlists, charset))
        self.batch_thread.daemon = True
        self.batch_thread.start()
    
    def stop_batch_process(self):
        """Stop the batch cracking process."""
        self.is_running = False
        self.start_button.config(text="START BATCH IMPORT", bg="#4CAF50")
        self.progress_label.config(text="Stopping batch process...")
        self.update_status("Stopping batch process")
        
        # Stop the batch process
        if batch_cracker.stop_batch_process():
            self.log_message("Batch process stop requested", "INFO")
        else:
            self.log_message("No batch process to stop", "WARNING")
    
    def run_batch_process(self, wordlists, charset):
        """Run the batch cracking process in a separate thread."""
        try:
            # Call the batch cracker function
            batch_cracker.run_batch(
                input_path=self.input_path_var.get(),
                output_path=self.output_path_var.get(),
                wordlists=wordlists,
                jobs=self.threads_var.get(),
                salt_mode=self.salt_mode_var.get(),
                allow_bruteforce=self.bf_enabled_var.get(),
                bf_min=self.bf_min_var.get(),
                bf_max=self.bf_max_var.get(),
                bf_max_combinations=2000000,
                charset=charset,
                bf_max_tries=0,
                algorithm=self.algorithm_var.get() if self.algorithm_var.get() else None,
                log_callback=self.batch_log_callback,
                progress_callback=self.batch_progress_callback,
                stop_event=self.stop_event
            )
        except Exception as e:
            self.batch_log_callback(f"Error in batch process: {str(e)}", "ERROR")
        finally:
            # When done, reset UI
            self.root.after(0, self.reset_batch_ui)
    
    def batch_log_callback(self, message, msg_type="INFO"):
        """Callback for batch process logs."""
        def update_log():
            self.log_message(message, msg_type)
        
        # Schedule update in main thread
        self.root.after(0, update_log)
    
    def batch_progress_callback(self, current, total, message):
        """Callback for batch process progress."""
        def update_progress():
            if total > 0:
                progress = (current / total) * 100
                self.progress_var.set(progress)
            self.progress_label.config(text=message)
        
        # Schedule update in main thread
        self.root.after(0, update_progress)
    
    def reset_batch_ui(self):
        """Reset the batch UI after process completes."""
        self.is_running = False
        self.start_button.config(text="START BATCH IMPORT", bg="#4CAF50")
        self.progress_label.config(text="Ready")
        self.progress_var.set(100)
        self.update_status("Ready")
        self.log_message("Batch process completed", "INFO")
    
    def view_results(self):
        """View the results of the batch process."""
        output_path = self.output_path_var.get()
        if not output_path or not Path(output_path).exists():
            messagebox.showinfo("Info", "No results file found or output file not specified.")
            return
        
        try:
            import os
            os.startfile(output_path)
        except Exception as e:
            self.log_message(f"Could not open results file: {str(e)}", "ERROR")
    
    def clear_log(self):
        """Clear the log text area."""
        self.log_text.delete(1.0, tk.END)
        self.log_message("Log cleared", "INFO")
    
    def log_message(self, message, level="INFO"):
        """Add a message to the log."""
        timestamp = time.strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] [{level}] {message}\n"
        
        # Insert message
        self.log_text.insert(tk.END, formatted_message)
        
        # Apply color based on level
        if level == "ERROR":
            self.log_text.tag_config("error", foreground="red")
            start_index = self.log_text.index("end-2c linestart")
            end_index = self.log_text.index("end-1c")
            self.log_text.tag_add("error", start_index, end_index)
        elif level == "WARNING":
            self.log_text.tag_config("warning", foreground="orange")
            start_index = self.log_text.index("end-2c linestart")
            end_index = self.log_text.index("end-1c")
            self.log_text.tag_add("warning", start_index, end_index)
        
        # Scroll to bottom
        self.log_text.see(tk.END)
    
    def update_status(self, message):
        """Update the status bar."""
        self.status_bar.config(text=message)