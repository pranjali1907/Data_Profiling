import csv
import os

def generate_dirty_dataset(target_path: str):
    """
    Generates a realistic, dirty dataset for testing Stage 1 and Stage 2 analysis.
    """
    headers = ["customer_id", "name", "email", "phone", "age", "gender", "city", "date_registered", "salary"]
    
    rows = [
        # Clean standard rows
        ["1001", "Amit Sharma", "amit.sharma@example.com", "9876543210", "32", "Male", "Mumbai", "2023-01-15", "75000"],
        ["1002", "Priya Patel", "priya.patel@example.com", "9812345678", "28", "Female", "Mumbai", "2023-02-20", "82000"],
        ["1003", "John Doe", "john.doe@test.com", "5551234567", "45", "Male", "Delhi", "2023-03-05", "95000"],
        
        # Casing discrepancies in city
        ["1004", "Vikram Singh", "vikram@example.com", "9988776655", "37", "Male", "mumbai", "2023-03-12", "68000"],
        ["1005", "Rohan Mehta", "rohan.mehta@test.com", "9876123456", "29", "Male", "MUMBAI", "2023-03-28", "72000"],
        
        # Leading/trailing spaces and casing in gender
        ["1006", "Sneha Rao", "sneha.rao@example.com", "9765432109", "25", " Female ", "Delhi", "2023-04-01", "55000"],
        ["1007", "Karan Johar", "karan@example.com", "9898989898", "41", "male", "Delhi", "2023-04-10", "120000"],
        
        # Missing values (NaN represented as empty strings)
        ["1008", "Rajesh Kumar", "", "9900887766", "50", "Male", "Chennai", "2023-04-15", "88000"],
        ["1009", "Anjali Gupta", "anjali@test.com", "", "34", "Female", "Chennai", "2023-04-20", "91000"],
        ["1010", "David Miller", "david@example.com", "5559876543", "", "Male", "Delhi", "2023-05-02", "105000"],
        
        # Format inconsistencies in email, phone, and date
        ["1011", "Kunal Shah", "kunal.shah_at_example.com", "987-654-3211", "30", "Male", "Mumbai", "12/05/2023", "80000"],
        ["1012", "Sunita Sharma", "sunita.sharma@example", "98123(456)78", "27", "Female", "Mumbai", "2023.05.18", "77000"],
        
        # Numeric Outlier in salary and age
        ["1013", "Billionaire Bob", "bob@mega.com", "5559998888", "38", "Male", "Delhi", "2023-05-25", "9999999"], # Salary outlier
        ["1014", "Old Timer", "old.timer@example.com", "9000800070", "150", "Male", "Chennai", "2023-06-01", "60000"], # Age outlier
        
        # Exact duplicate rows (Amit Sharma duplicated)
        ["1001", "Amit Sharma", "amit.sharma@example.com", "9876543210", "32", "Male", "Mumbai", "2023-01-15", "75000"],
        ["1001", "Amit Sharma", "amit.sharma@example.com", "9876543210", "32", "Male", "Mumbai", "2023-01-15", "75000"],
    ]

    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    with open(target_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"Generated dirty sample dataset at: {target_path}")

if __name__ == "__main__":
    generate_dirty_dataset("data/crm_contacts_dirty.csv")
