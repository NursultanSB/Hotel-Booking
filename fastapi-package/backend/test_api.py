import requests
import datetime
import uuid

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    # Generate unique credentials
    unique_id = str(uuid.uuid4())[:8]
    username = f"user_{unique_id}"
    password = "testpassword123"
    full_name = "Тестовый Клиент"
    
    print("\n--- 1. Testing Registration ---")
    reg_url = f"{BASE_URL}/api/register"
    payload = {
        "username": username,
        "password": password,
        "full_name": full_name
    }
    response = requests.post(reg_url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 201
    
    print("\n--- 2. Testing Login ---")
    login_url = f"{BASE_URL}/api/login"
    response = requests.post(login_url, json={
        "username": username,
        "password": password
    })
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Response: {data}")
    assert response.status_code == 200
    assert "token" in data
    token = data["token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\n--- 3. Testing Rooms Retrieval ---")
    rooms_url = f"{BASE_URL}/api/rooms"
    response = requests.get(rooms_url)
    print(f"Status Code: {response.status_code}")
    rooms = response.json()
    print(f"Rooms found: {len(rooms)}")
    assert response.status_code == 200
    assert len(rooms) > 0
    room_id = rooms[0]["id"]
    print(f"Selected Room ID: {room_id}")
    
    print("\n--- 4. Testing Room Filtering (Type=1) ---")
    response = requests.get(f"{rooms_url}?type=1")
    print(f"Status Code: {response.status_code}")
    rooms_type1 = response.json()
    print(f"Type 1 rooms: {len(rooms_type1)}")
    assert response.status_code == 200
    for r in rooms_type1:
        assert r["type"] == 1
        
    print("\n--- 5. Testing Room Sorting (price_asc) ---")
    response = requests.get(f"{rooms_url}?sort=price_asc")
    rooms_sorted = response.json()
    prices = [r["price_per_night"] for r in rooms_sorted]
    print(f"Prices: {prices}")
    assert prices == sorted(prices)
    
    print("\n--- 6. Testing Booking Date Validation (Check-out before Check-in) ---")
    booking_url = f"{BASE_URL}/api/bookings"
    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)
    yesterday = today - datetime.timedelta(days=1)
    
    # Check-out before check-in
    bad_payload = {
        "room_id": room_id,
        "check_in_date": tomorrow.isoformat(),
        "check_out_date": today.isoformat()
    }
    response = requests.post(booking_url, json=bad_payload, headers=headers)
    print(f"Status Code (Expected 400): {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 400
    
    print("\n--- 7. Testing Booking Date Validation (Check-in in past) ---")
    # Check-in in past
    bad_payload2 = {
        "room_id": room_id,
        "check_in_date": yesterday.isoformat(),
        "check_out_date": tomorrow.isoformat()
    }
    response = requests.post(booking_url, json=bad_payload2, headers=headers)
    print(f"Status Code (Expected 400): {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 400

    print("\n--- 8. Testing Successful Booking ---")
    valid_payload = {
        "room_id": room_id,
        "check_in_date": today.isoformat(),
        "check_out_date": (today + datetime.timedelta(days=3)).isoformat() # 3 nights
    }
    response = requests.post(booking_url, json=valid_payload, headers=headers)
    print(f"Status Code: {response.status_code}")
    booking_data = response.json()
    print(f"Response: {booking_data}")
    assert response.status_code == 201
    assert "booking_id" in booking_data
    booking_id = booking_data["booking_id"]
    
    print("\n--- 9. Testing Profile and Bookings Retrieval ---")
    profile_url = f"{BASE_URL}/api/profile"
    response = requests.get(profile_url, headers=headers)
    print(f"Status Code: {response.status_code}")
    profile = response.json()
    print(f"Full Name: {profile['full_name']}")
    print(f"Bookings List count: {len(profile['bookings'])}")
    assert response.status_code == 200
    assert len(profile['bookings']) == 1
    assert profile['bookings'][0]['id'] == booking_id
    assert profile['bookings'][0]['status'] == "active"
    
    print("\n--- 10. Testing Booking Cancellation ---")
    cancel_url = f"{BASE_URL}/api/bookings/{booking_id}/cancel"
    response = requests.post(cancel_url, headers=headers)
    print(f"Status Code: {response.status_code}")
    cancel_data = response.json()
    print(f"Response: {cancel_data}")
    assert response.status_code == 200
    assert cancel_data["status"] == "cancelled"
    
    # Check profile again
    response = requests.get(profile_url, headers=headers)
    profile = response.json()
    assert profile['bookings'][0]['status'] == "cancelled"
    print("Verification passed! Cancel status successfully reflected in profile.")

if __name__ == "__main__":
    try:
        test_api()
        print("\nALL TESTS PASSED SUCCESSFULLY! API is fully working.")
    except AssertionError as e:
        print(f"\nTEST FAILED: Assertion Error: {e}")
    except Exception as e:
        print(f"\nTEST FAILED: Exception: {e}")
