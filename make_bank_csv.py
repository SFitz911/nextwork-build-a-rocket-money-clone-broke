"""Made-up bank export for a made-up person (three months, two accounts). Includes the traps a real import hits:
the same rent payment exported from both accounts (a transfer), a refund, and a column order that differs from the app's."""
import csv, random
random.seed(42)
MERCH = [("Fresh Thyme Market", "groceries", (25, 140)), ("Metro Transit", "transport", (2.5, 2.5)), ("Blue Door Coffee", "eating out", (4, 9)),
         ("Pho Saigon", "eating out", (14, 32)), ("Streamly", "subscriptions", (11.99, 11.99)), ("GymBox", "subscriptions", (29, 29)),
         ("City Power", "utilities", (60, 95)), ("Target", "shopping", (15, 120)), ("Shell", "transport", (30, 55))]
rows = []
for m in (9, 10, 11):
    rows.append([f"2026-{m:02d}-01", "RENT - Maple Court Apts", "-1250.00", "Checking"])
    rows.append([f"2026-{m:02d}-01", "RENT - Maple Court Apts", "-1250.00", "Savings->Checking transfer"])  # same payment seen twice
    rows.append([f"2026-{m:02d}-15", "PAYROLL Northwind Freight", "2140.00", "Checking"])
    rows.append([f"2026-{m:02d}-30", "PAYROLL Northwind Freight", "2140.00", "Checking"])
    for _ in range(26):
        name, cat, (lo, hi) = random.choice(MERCH)
        rows.append([f"2026-{m:02d}-{random.randint(1, 28):02d}", name, f"{-round(random.uniform(lo, hi), 2):.2f}", "Checking"])
rows.append(["2026-11-20", "Target REFUND", "34.99", "Checking"])
rows.sort()
with open("data/bank_export.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Posted", "Description", "Amount", "Account"]); w.writerows(rows)
print(len(rows), "rows")
