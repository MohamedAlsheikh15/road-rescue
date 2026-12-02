# -*- coding: utf-8 -*-
import os
import django
import csv

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project.settings')
django.setup()

from accounts.models import User
from services.models import Workshop

# Correct path to the CSV file within the project structure
# Assuming the script is run from the project root directory
CSV_PATH = 'workshops_and_drivers_egypt.csv' 

def import_data():
    print(f"Starting data import from {CSV_PATH}...")
    # Get the absolute path based on the script's location if needed
    script_dir = os.path.dirname(__file__)
    absolute_csv_path = os.path.join(script_dir, CSV_PATH)
    print(f"Absolute CSV path: {absolute_csv_path}")

    if not os.path.exists(absolute_csv_path):
        print(f"Error: CSV file not found at {absolute_csv_path}")
        return

    with open(absolute_csv_path, mode='r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        created_users = 0
        updated_drivers = 0
        created_workshops = 0
        skipped_rows = 0
        processed_rows = 0

        for row in reader:
            processed_rows += 1
            try:
                username = row.get('username', '').strip()
                password = row.get('password', '').strip()
                location = row.get('location', '').strip()
                service = row.get('service', '').strip()
                latitude_str = row.get('latitude', '').strip()
                longitude_str = row.get('longitude', '').strip()
                rating_str = row.get('rating', '').strip()
                is_driver_str = row.get('is_driver', 'FALSE').strip().upper()
                is_workshop_str = row.get('is_workshop', 'FALSE').strip().upper()
                workshop_name = row.get('name', '').strip() # Workshop name from 'name' column

                if not username or not password:
                    print(f"Skipping row {processed_rows}: Missing username or password.")
                    skipped_rows += 1
                    continue

                is_driver = is_driver_str == 'TRUE'
                is_workshop = is_workshop_str == 'TRUE'

                # Skip if username already exists
                if User.objects.filter(username=username).exists():
                    print(f"Skipping existing user: {username}")
                    skipped_rows += 1
                    continue

                # Validate and convert geo/rating data
                latitude = None
                longitude = None
                rating = None
                try:
                    if latitude_str:
                        latitude = float(latitude_str)
                    if longitude_str:
                        longitude = float(longitude_str)
                    if rating_str:
                        rating = float(rating_str)
                        # Clamp rating between 0 and 5
                        rating = max(0.0, min(5.0, rating))
                except (ValueError, TypeError):
                    print(f"Warning: Invalid geo/rating data for user {username}. Setting to None.")

                # Create User object
                user = User.objects.create_user(
                    username=username,
                    password=password, # Use create_user to handle password hashing
                    is_driver=is_driver,
                    is_workshop=is_workshop,
                    location=location,
                    # Set driver-specific fields directly if is_driver
                    latitude=latitude if is_driver else None,
                    longitude=longitude if is_driver else None,
                    rating=rating if is_driver else None,
                    service=service if is_driver else None
                )
                created_users += 1
                print(f"Created user: {user.username}")
                if is_driver:
                    updated_drivers += 1 # Count as updated since fields were set on creation
                    print(f"  -> Set driver details: Lat={latitude}, Lng={longitude}, Rating={rating}, Service='{service}'")

                # Create Workshop object if the user is a workshop
                if is_workshop:
                    if not workshop_name:
                        print(f"Warning: Missing workshop name for user {username}. Skipping workshop creation.")
                        continue
                    
                    # Use validated geo/rating data for workshop
                    if latitude is None or longitude is None:
                         print(f"Warning: Invalid or missing geo data for workshop '{workshop_name}'. Skipping workshop creation.")
                         continue

                    workshop = Workshop.objects.create(
                        user=user,
                        name=workshop_name,
                        services=service, # Use 'service' column for workshop services too
                        latitude=latitude,
                        longitude=longitude,
                        rating=rating or 0 # Default workshop rating to 0 if not provided
                    )
                    created_workshops += 1
                    print(f"Created workshop: {workshop.name} for user {user.username}")

            except Exception as e:
                print(f"Error processing row {processed_rows}: {row} - {e}")
                skipped_rows += 1

    print("\n--- Import Summary ---")
    print(f"Total rows processed: {processed_rows}")
    print(f"Users created: {created_users}")
    print(f"Driver details set/updated: {updated_drivers}")
    print(f"Workshops created: {created_workshops}")
    print(f"Rows skipped (duplicates/errors): {skipped_rows}")
    print("Data import finished.")

if __name__ == '__main__':
    import_data()

