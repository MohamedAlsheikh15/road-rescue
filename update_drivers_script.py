# -*- coding: utf-8 -*-
import os
import django
import csv

# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
django.setup()

from accounts.models import User

# Correct path to the CSV file within the project structure
# Assuming the script is run from the project root directory
CSV_PATH = "workshops_and_drivers_egypt.csv"

def update_driver_data():
    print(f"Starting driver data update from {CSV_PATH}...")
    script_dir = os.path.dirname(__file__)
    absolute_csv_path = os.path.join(script_dir, CSV_PATH)
    print(f"Absolute CSV path: {absolute_csv_path}")

    if not os.path.exists(absolute_csv_path):
        print(f"Error: CSV file not found at {absolute_csv_path}")
        return

    updated_drivers = 0
    skipped_rows = 0
    processed_rows = 0
    users_not_found = 0
    not_drivers = 0

    with open(absolute_csv_path, mode="r", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            processed_rows += 1
            try:
                username = row.get("username", "").strip()
                latitude_str = row.get("latitude", "").strip()
                longitude_str = row.get("longitude", "").strip()
                rating_str = row.get("rating", "").strip()
                service = row.get("service", "").strip()
                is_driver_str = row.get("is_driver", "FALSE").strip().upper()

                if not username:
                    print(f"Skipping row {processed_rows}: Missing username.")
                    skipped_rows += 1
                    continue

                if is_driver_str != "TRUE":
                    # print(f"Skipping row {processed_rows}: User ", username, " is not a driver in CSV.")
                    skipped_rows += 1
                    continue

                try:
                    user = User.objects.get(username=username)
                except User.DoesNotExist:
                    print(f"Skipping row {processed_rows}: User ", username, " not found in database.")
                    users_not_found += 1
                    skipped_rows += 1
                    continue
                
                if not user.is_driver:
                    print(f"Skipping row {processed_rows}: User ", username, " exists but is not marked as a driver in database.")
                    not_drivers += 1
                    skipped_rows += 1
                    continue

                # Validate and convert geo/rating data
                latitude = None
                longitude = None
                rating = None
                data_changed = False
                try:
                    if latitude_str:
                        latitude = float(latitude_str)
                    if longitude_str:
                        longitude = float(longitude_str)
                    if rating_str:
                        rating = float(rating_str)
                        rating = max(0.0, min(5.0, rating)) # Clamp rating
                except (ValueError, TypeError):
                    print(f"Warning: Invalid geo/rating data for user {username}. Skipping update for these fields.")

                # Update fields if they are different or None
                if latitude is not None and user.latitude != latitude:
                    user.latitude = latitude
                    data_changed = True
                if longitude is not None and user.longitude != longitude:
                    user.longitude = longitude
                    data_changed = True
                if rating is not None and user.rating != rating:
                    user.rating = rating
                    data_changed = True
                if service and user.service != service:
                    user.service = service
                    data_changed = True

                if data_changed:
                    user.save()
                    updated_drivers += 1
                    print(f"Updated driver details for user: {username} (Lat={latitude}, Lng={longitude}, Rating={rating}, Service=\"{service}\")")
                # else:
                    # print(f"No changes needed for user: {username}")

            except Exception as e:
                print(f"Error processing row {processed_rows} for user {username}: {e}")
                skipped_rows += 1

    print("\n--- Update Summary ---")
    print(f"Total rows processed: {processed_rows}")
    print(f"Driver records updated in DB: {updated_drivers}")
    print(f"Rows skipped (not driver, user not found, DB not driver, no changes, errors): {skipped_rows}")
    print(f"  - Users not found in DB: {users_not_found}")
    print(f"  - Users found but not drivers in DB: {not_drivers}")
    print("Driver data update finished.")

if __name__ == "__main__":
    update_driver_data()

