# Electricity Consumption Portal (per-consumer monthly data) with admin signup/signin (using getpass and password conditions)
from tabulate import tabulate
import hashlib
import getpass
import json
import os

# === Global constants ===
DATA_FILE = "dubai_modified_dataset.json"

# --- Admin storage (in-memory) ---
admins = {}

# --- Global Dataset (loaded from JSON) ---
dataset = []

# --- Utility for hashing and password validation ---
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def is_valid_password(password: str, username: str) -> str:
    """Check if the password meets the specified conditions."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(char.isdigit() for char in password):
        return "Password must include at least one digit."
    if not any(char.isalpha() for char in password):
        return "Password must include at least one letter."
    if username.lower() in password.lower():
        return "Password must not contain the username."
    return ""

# --- JSON load/save ---
def load_dataset():
    """Load dataset from JSON file."""
    global dataset
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            dataset[:] = json.load(f)
        print(f"Loaded {len(dataset)} records from {DATA_FILE}.")
    else:
        print(f"Dataset file '{DATA_FILE}' not found. Starting with an empty dataset.")

def save_dataset():
    """Save dataset to JSON file."""
    with open(DATA_FILE, "w") as f:
        json.dump(dataset, f, indent=4)
    print(f"Changes saved to {DATA_FILE}.")

# --- Admin Functions ---
def create_admin():
    print("\n--- Create Admin Account ---")
    username = input("Username: ").strip()
    if not username:
        print("Username required.")
        return
    key = username.lower()
    if key in admins:
        print("Username already exists.")
        return
    email = input("Email: ").strip()
    if not email:
        print("Email required.")
        return

    while True:
        pw = getpass.getpass("Password: ").strip()
        validation_message = is_valid_password(pw, username)
        if validation_message:
            print(validation_message)
            continue
        pw2 = getpass.getpass("Confirm Password: ").strip()
        if pw != pw2:
            print("Passwords do not match.")
            continue
        break

    admins[key] = {"username": username, "password_hash": hash_password(pw), "email": email}
    print("Admin account created successfully.")

def signin_admin():
    print("\n--- Admin Sign In ---")
    username = input("Username: ").strip()
    if not username:
        print("Username required.")
        return False
    pw = getpass.getpass("Password: ").strip()
    key = username.lower()
    a = admins.get(key)
    if a and a["password_hash"] == hash_password(pw):
        print(f"Sign in successful. Welcome, {a['username']}.")
        return True
    print("Invalid credentials.")
    return False

# --- Dataset and months ---
months = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]

# --- Helper Functions ---
def calculate_bill(units):
    """Calculate electricity bill based on unit consumption."""
    if units <= 100:
        return units * 1.5
    elif units <= 300:
        return 100 * 1.5 + (units - 100) * 2
    else:
        return 100 * 1.5 + 200 * 2 + (units - 300) * 3

def reassign_consumer_ids():
    """Reassign sequential IDs like C001, C002, ... after add/delete."""
    for index, record in enumerate(dataset, start=1):
        record["consumer_id"] = f"C{index:03}"

def find_consumer_by_id(cid):
    cid = cid.strip()
    for record in dataset:
        if record["consumer_id"] == cid:
            return record
    return None

# --- CRUD Operations ---
def add_record():
    name = input("Enter consumer name: ").strip()
    if not name:
        print("Name required.")
        return

    choice = input("Enter monthly data now? (y/n): ").strip().lower()
    monthly = {}
    if choice == "y":
        for m in months:
            while True:
                val = input(f"  Units for {m}: ").strip()
                try:
                    monthly[m] = float(val)
                    break
                except ValueError:
                    print("  Enter a numeric value.")
    else:
        # default zeros
        for m in months:
            monthly[m] = 0.0

    dataset.append({
        "consumer_id": "",
        "name": name,
        "monthly_usage": monthly
    })
    reassign_consumer_ids()
    save_dataset()
    print("Consumer added successfully.")

def update_record():
    cid = input("Enter Consumer ID to update: ").strip()
    record = find_consumer_by_id(cid)
    if not record:
        print("No consumer found with that ID.")
        return

    print(f"Found: {record['consumer_id']} - {record['name']}")
    print("1) Update name")
    print("2) Update a month's usage")
    print("3) Update all months")
    opt = input("Choose option: ").strip()
    if opt == "1":
        record["name"] = input("Enter new name: ").strip()
        print("Name updated.")
    elif opt == "2":
        m = input("Enter month name (e.g. January): ").strip()
        matches = [mm for mm in months if mm.lower() == m.lower()]
        if not matches:
            print("Invalid month.")
            return
        mm = matches[0]
        try:
            val = float(input(f"Enter units for {mm}: ").strip())
        except ValueError:
            print("Invalid units.")
            return
        record["monthly_usage"][mm] = val
        print(f"{mm} usage updated.")
    elif opt == "3":
        for m in months:
            while True:
                v = input(f"Units for {m}: ").strip()
                try:
                    record["monthly_usage"][m] = float(v)
                    break
                except ValueError:
                    print("Enter numeric value.")
        print("All months updated.")
    else:
        print("Invalid option.")
        return
    save_dataset()

def delete_record():
    cid = input("Enter Consumer ID to delete: ").strip()
    record = find_consumer_by_id(cid)
    if not record:
        print("No consumer found with that ID.")
        return
    print("\nDeleting:")
    print(tabulate([[record["consumer_id"], record["name"]]],
                   headers=["Consumer ID", "Name"], tablefmt="grid"))
    dataset.remove(record)
    reassign_consumer_ids()
    save_dataset()
    print("Consumer deleted and IDs updated.")

def calculate_consumer_bill():
    cid = input("Enter Consumer ID: ").strip()
    record = find_consumer_by_id(cid)
    if not record:
        print("No consumer found with that ID.")
        return

    print("Enter month for bill or 'annual' for total year bill.")
    m = input("Month (or 'annual'): ").strip()
    if m.lower() == "annual":
        total_units = sum(record["monthly_usage"].values())
        amount = calculate_bill(total_units)
        print("\n=== Annual Bill ===")
        print(tabulate([[record["name"], total_units, f"₹{amount:.2f}"]],
                       headers=["Consumer Name", "Total Units (Year)", "Total Bill (₹)"], tablefmt="grid"))
    else:
        matches = [mm for mm in months if mm.lower() == m.lower()]
        if not matches:
            print("Invalid month.")
            return
        mm = matches[0]
        units = record["monthly_usage"].get(mm, 0)
        amount = calculate_bill(units)
        print(f"\n=== Bill for {mm} ===")
        print(tabulate([[record["name"], mm, units, f"₹{amount:.2f}"]],
                       headers=["Consumer Name", "Month", "Units", "Bill (₹)"], tablefmt="grid"))

def view_top_consumers():
    if not dataset:
        print("\nNo consumers available.")
        return
    totals = [(r, sum(r["monthly_usage"].values())) for r in dataset]
    sorted_totals = sorted(totals, key=lambda x: x[1], reverse=True)
    headers = ["Rank", "Consumer ID", "Name", "Total Units (Year)"]
    table = [[i+1, r["consumer_id"], r["name"], total] for i, (r, total) in enumerate(sorted_totals[:3])]
    print("\n=== Top 3 Consumers (by annual usage) ===")
    print(tabulate(table, headers=headers, tablefmt="grid"))

def print_consumers_by_month_order():
    if not dataset:
        print("\nNo consumers available.")
        return
    for record in dataset:
        print(f"\n--- {record['consumer_id']} : {record['name']} ---")
        rows = [[m, record["monthly_usage"].get(m, 0)] for m in months]
        print(tabulate(rows, headers=["Month", "Units"], tablefmt="grid"))

# --- Main Menu ---
def main_menu():
    while True:
        print("\n===== Electricity Consumption Portal (per-consumer monthly data) =====")
        print("1. Add Consumer")
        print("2. Print Consumers' monthly details (Jan-Dec per consumer)")
        print("3. Update Consumer")
        print("4. Delete Consumer")
        print("5. Calculate Bill (month or annual)")
        print("6. View Top Consumers (annual)")
        print("7. Exit")
        choice = input("Enter choice: ").strip()

        if choice == "1":
            add_record()
        elif choice == "2":
            print_consumers_by_month_order()
        elif choice == "3":
            update_record()
        elif choice == "4":
            delete_record()
        elif choice == "5":
            calculate_consumer_bill()
        elif choice == "6":
            view_top_consumers()
        elif choice == "7":
            print("Returning to admin menu.")
            break
        else:
            print("Invalid choice, try again!")

def admin_entrypoint():
    while True:
        print("\n--- Admin Portal ---")
        print("1. Sign Up (create admin)")
        print("2. Sign In (login)")
        print("3. Exit")
        opt = input("Choose: ").strip()
        if opt == "1":
            create_admin()
        elif opt == "2":
            if signin_admin():
                main_menu()
        elif opt == "3":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    load_dataset()
    admin_entrypoint()
