import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

def generate_crm_data(n_rows=1000):
    # Set seed for reproducibility
    np.random.seed(42)
    random.seed(42)
    
    first_names = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Ananya", "Rohan", "Kajal", "Deepak", "Sunita"]
    last_names = ["Patil", "Sharma", "Verma", "Joshi", "Mehta", "Singh", "Gupta", "Rao", "Nair", "Das"]
    domains = ["gmail.com", "yahoo.com", "outlook.com", "company.in", "internal.net"]
    
    data = []
    for i in range(1, n_rows + 1):
        cid = 1000 + i
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        name = f"{fname} {lname}"
        
        # Introduce invalid emails
        rand_val = random.random()
        if rand_val < 0.05: # Invalid email (missing TLD or @)
            email = f"{fname.lower()}{random.randint(10,99)}@" if random.choice([True, False]) else f"{fname.lower()}@{random.choice(domains).split('.')[0]}"
        elif rand_val < 0.15: # Missing email (null)
            email = np.nan
        else: # Valid email
            email = f"{fname.lower()}.{lname.lower()}{random.randint(10,99)}@{random.choice(domains)}"
            
        # Introduce phone number issues
        rand_val_p = random.random()
        if rand_val_p < 0.05: # Too short / invalid phone
            phone = str(random.randint(10000, 99999))
        elif rand_val_p < 0.10: # Missing phone (null)
            phone = np.nan
        else: # Valid phone (10 digit format)
            phone = f"{random.randint(7000000000, 9999999999)}"
            
        # Random DOB (between 1970 and 2010)
        start_date = datetime(1970, 1, 1)
        dob = start_date + timedelta(days=random.randint(0, 40 * 365))
        dob_str = dob.strftime(random.choice(["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"]))
        
        data.append([cid, name, email, phone, dob_str])
        
    df = pd.DataFrame(data, columns=["Customer_ID", "Name", "Email", "Phone", "DOB"])
    
    # Introduce duplicate rows (about 3%)
    dup_indices = random.sample(range(n_rows), int(n_rows * 0.03))
    df = pd.concat([df, df.iloc[dup_indices]], ignore_index=True)
    
    return df

def generate_inventory_data(n_rows=500):
    np.random.seed(123)
    random.seed(123)
    
    categories = ["Electronics", "Clothing", "Home & Kitchen", "Books", "Sports", "Beauty"]
    products = {
        "Electronics": ["Smartphone", "Laptop", "Wireless Mouse", "Headphones", "Smartwatch"],
        "Clothing": ["T-Shirt", "Jeans", "Jacket", "Sneakers", "Socks"],
        "Home & Kitchen": ["Blender", "Coffee Maker", "Toaster", "Air Fryer", "Microwave"],
        "Books": ["Fiction Novel", "Sci-Fi Book", "History Biography", "Self-Help Guide", "Cookbook"],
        "Sports": ["Yoga Mat", "Dumbbells", "Running Shoes", "Water Bottle", "Backpack"],
        "Beauty": ["Moisturizer", "Sunscreen", "Shampoo", "Lipstick", "Perfume"]
    }
    
    data = []
    for i in range(1, n_rows + 1):
        sku = f"SKU-{random.choice(categories)[:3].upper()}-{random.randint(10000, 99999)}"
        category = random.choice(categories)
        prod_name = random.choice(products[category])
        
        # Price with occasional nulls (about 5%)
        price = round(random.uniform(5.0, 1200.0), 2) if random.random() > 0.05 else np.nan
        
        # Stock (integer, occasionally null)
        stock = random.randint(0, 500) if random.random() > 0.02 else np.nan
        
        # Date added
        start_date = datetime(2023, 1, 1)
        added_date = start_date + timedelta(days=random.randint(0, 500))
        added_str = added_date.strftime("%Y-%m-%d")
        
        data.append([sku, prod_name, category, price, stock, added_str])
        
    df = pd.DataFrame(data, columns=["SKU", "Product_Name", "Category", "Price", "Stock_Level", "Restock_Date"])
    
    # Introduce duplicate SKUs (simulate duplicate rows)
    dup_indices = random.sample(range(n_rows), int(n_rows * 0.02))
    df = pd.concat([df, df.iloc[dup_indices]], ignore_index=True)
    
    return df

def generate_sensor_data(n_rows=2000):
    np.random.seed(456)
    random.seed(456)
    
    data = []
    base_time = datetime(2026, 8, 1, 0, 0, 0)
    for i in range(n_rows):
        timestamp = base_time + timedelta(minutes=i * 5)
        sensor_id = f"SENSOR_{random.randint(1, 5)}"
        
        # Float reading with occasional extreme spikes or nulls (about 4%)
        if random.random() < 0.04:
            reading = np.nan
        else:
            reading = round(random.normalvariate(22.5, 3.0), 3)
            
        status = "OK" if not pd.isnull(reading) else "ERROR"
        if reading is not None and (reading > 30.0 or reading < 15.0):
            status = "WARNING"
            
        data.append([timestamp.strftime("%Y-%m-%d %H:%M:%S"), sensor_id, reading, status])
        
    df = pd.DataFrame(data, columns=["Timestamp", "Sensor_ID", "Reading_Value", "Status"])
    return df

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    
    print("Generating CRM Contacts dataset...")
    crm_df = generate_crm_data(1000)
    crm_df.to_csv("data/crm_contacts.csv", index=False)
    print(f"Saved crm_contacts.csv (Shape: {crm_df.shape})")
    
    print("Generating Product Inventory dataset...")
    inv_df = generate_inventory_data(500)
    inv_df.to_excel("data/product_inventory.xlsx", index=False)
    print(f"Saved product_inventory.xlsx (Shape: {inv_df.shape})")
    
    print("Generating Sensor Logs dataset...")
    sensor_df = generate_sensor_data(2000)
    sensor_df.to_csv("data/sensor_logs.csv", index=False)
    print(f"Saved sensor_logs.csv (Shape: {sensor_df.shape})")
    
    print("All datasets generated successfully in data/ directory!")
