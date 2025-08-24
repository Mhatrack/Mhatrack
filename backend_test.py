#!/usr/bin/env python3
"""
Backend API Testing for Pedestrian Counting Platform
Tests authentication, user management, counting points, and counting functionality
"""

import requests
import json
import sys
from datetime import datetime

# Configuration
BASE_URL = "https://passerby-stats.preview.emergentagent.com/api"
ADMIN_CREDENTIALS = {"username": "admin", "password": "admin123"}
USER_CREDENTIALS = {"username": "sayici1", "password": "123456"}

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        
    def log_pass(self, test_name):
        print(f"✅ PASS: {test_name}")
        self.passed += 1
        
    def log_fail(self, test_name, error):
        print(f"❌ FAIL: {test_name} - {error}")
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        
    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.errors:
            print(f"\nFAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*60}")
        return self.failed == 0

def make_request(method, endpoint, data=None, headers=None, expected_status=200):
    """Make HTTP request and return response"""
    url = f"{BASE_URL}{endpoint}"
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=10)
        elif method.upper() == "PUT":
            response = requests.put(url, json=data, headers=headers, timeout=10)
        else:
            raise ValueError(f"Unsupported method: {method}")
            
        return response
    except requests.exceptions.RequestException as e:
        raise Exception(f"Request failed: {str(e)}")

def test_system_initialization(results):
    """Test /api/init endpoint"""
    print("\n🔧 Testing System Initialization...")
    
    try:
        response = make_request("POST", "/init")
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data and ("initialized" in data["message"] or "already" in data["message"]):
                results.log_pass("System initialization endpoint")
                return True
            else:
                results.log_fail("System initialization", f"Unexpected response: {data}")
        else:
            results.log_fail("System initialization", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("System initialization", str(e))
    
    return False

def test_authentication(results):
    """Test authentication endpoints"""
    print("\n🔐 Testing Authentication...")
    
    admin_token = None
    user_token = None
    
    # Test admin login
    try:
        response = make_request("POST", "/auth/login", ADMIN_CREDENTIALS)
        
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                admin_token = data["access_token"]
                user_info = data["user"]
                if user_info.get("role") == "admin" and user_info.get("username") == "admin":
                    results.log_pass("Admin login")
                else:
                    results.log_fail("Admin login", f"Invalid user info: {user_info}")
            else:
                results.log_fail("Admin login", f"Missing token or user info: {data}")
        else:
            results.log_fail("Admin login", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Admin login", str(e))
    
    # Test user login
    try:
        response = make_request("POST", "/auth/login", USER_CREDENTIALS)
        
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                user_token = data["access_token"]
                user_info = data["user"]
                if user_info.get("role") == "user" and user_info.get("username") == "sayici1":
                    results.log_pass("User login")
                else:
                    results.log_fail("User login", f"Invalid user info: {user_info}")
            else:
                results.log_fail("User login", f"Missing token or user info: {data}")
        else:
            results.log_fail("User login", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("User login", str(e))
    
    # Test invalid credentials
    try:
        response = make_request("POST", "/auth/login", {"username": "invalid", "password": "wrong"})
        
        if response.status_code == 400:
            results.log_pass("Invalid credentials rejection")
        else:
            results.log_fail("Invalid credentials rejection", f"Expected 400, got {response.status_code}")
            
    except Exception as e:
        results.log_fail("Invalid credentials rejection", str(e))
    
    # Test /auth/me with admin token
    if admin_token:
        try:
            headers = {"Authorization": f"Bearer {admin_token}"}
            response = make_request("GET", "/auth/me", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("role") == "admin" and data.get("username") == "admin":
                    results.log_pass("Admin /auth/me endpoint")
                else:
                    results.log_fail("Admin /auth/me endpoint", f"Invalid user data: {data}")
            else:
                results.log_fail("Admin /auth/me endpoint", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Admin /auth/me endpoint", str(e))
    
    # Test /auth/me with user token
    if user_token:
        try:
            headers = {"Authorization": f"Bearer {user_token}"}
            response = make_request("GET", "/auth/me", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("role") == "user" and data.get("username") == "sayici1":
                    results.log_pass("User /auth/me endpoint")
                else:
                    results.log_fail("User /auth/me endpoint", f"Invalid user data: {data}")
            else:
                results.log_fail("User /auth/me endpoint", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("User /auth/me endpoint", str(e))
    
    # Test unauthorized access
    try:
        response = make_request("GET", "/auth/me")
        
        if response.status_code == 401:
            results.log_pass("Unauthorized access rejection")
        else:
            results.log_fail("Unauthorized access rejection", f"Expected 401, got {response.status_code}")
            
    except Exception as e:
        results.log_fail("Unauthorized access rejection", str(e))
    
    return admin_token, user_token

def test_user_management(results, admin_token, user_token):
    """Test user management endpoints"""
    print("\n👥 Testing User Management...")
    
    if not admin_token:
        results.log_fail("User management tests", "No admin token available")
        return
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Test GET /admin/users (admin access)
    try:
        response = make_request("GET", "/admin/users", headers=admin_headers)
        
        if response.status_code == 200:
            users = response.json()
            if isinstance(users, list) and len(users) >= 2:  # Should have admin and sayici1
                admin_found = any(u.get("username") == "admin" for u in users)
                user_found = any(u.get("username") == "sayici1" for u in users)
                if admin_found and user_found:
                    results.log_pass("Admin get users")
                else:
                    results.log_fail("Admin get users", f"Missing expected users: {users}")
            else:
                results.log_fail("Admin get users", f"Invalid users list: {users}")
        else:
            results.log_fail("Admin get users", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Admin get users", str(e))
    
    # Test GET /admin/users (user access - should fail)
    if user_token:
        try:
            user_headers = {"Authorization": f"Bearer {user_token}"}
            response = make_request("GET", "/admin/users", headers=user_headers)
            
            if response.status_code == 403:
                results.log_pass("User access to admin endpoint blocked")
            else:
                results.log_fail("User access to admin endpoint blocked", f"Expected 403, got {response.status_code}")
                
        except Exception as e:
            results.log_fail("User access to admin endpoint blocked", str(e))
    
    # Test POST /admin/users (create new user)
    try:
        new_user_data = {
            "username": f"testuser_{datetime.now().strftime('%H%M%S')}",
            "password": "testpass123",
            "full_name": "Test User",
            "role": "user"
        }
        
        response = make_request("POST", "/admin/users", new_user_data, admin_headers)
        
        if response.status_code == 200:
            user_data = response.json()
            if (user_data.get("username") == new_user_data["username"] and 
                user_data.get("role") == "user"):
                results.log_pass("Admin create user")
            else:
                results.log_fail("Admin create user", f"Invalid user data: {user_data}")
        else:
            results.log_fail("Admin create user", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Admin create user", str(e))

def test_counting_point_management(results, admin_token, user_token):
    """Test counting point management"""
    print("\n📍 Testing Counting Point Management...")
    
    if not admin_token:
        results.log_fail("Counting point tests", "No admin token available")
        return None
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    point_id = None
    
    # Test GET /admin/points
    try:
        response = make_request("GET", "/admin/points", headers=admin_headers)
        
        if response.status_code == 200:
            points = response.json()
            if isinstance(points, list):
                results.log_pass("Admin get counting points")
                if points:
                    point_id = points[0].get("id")  # Get first point for later tests
            else:
                results.log_fail("Admin get counting points", f"Invalid points list: {points}")
        else:
            results.log_fail("Admin get counting points", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Admin get counting points", str(e))
    
    # Test POST /admin/points (create new point)
    try:
        new_point_data = {
            "name": f"Test Point {datetime.now().strftime('%H%M%S')}",
            "address": "Test Address 123",
            "description": "Test counting point"
        }
        
        response = make_request("POST", "/admin/points", new_point_data, admin_headers)
        
        if response.status_code == 200:
            point_data = response.json()
            if (point_data.get("name") == new_point_data["name"] and 
                point_data.get("address") == new_point_data["address"]):
                results.log_pass("Admin create counting point")
                if not point_id:  # Use this point if we don't have one
                    point_id = point_data.get("id")
            else:
                results.log_fail("Admin create counting point", f"Invalid point data: {point_data}")
        else:
            results.log_fail("Admin create counting point", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Admin create counting point", str(e))
    
    # Test user assignment to point
    if point_id:
        try:
            # First get user ID
            response = make_request("GET", "/admin/users", headers=admin_headers)
            if response.status_code == 200:
                users = response.json()
                user_id = None
                for user in users:
                    if user.get("username") == "sayici1":
                        user_id = user.get("id")
                        break
                
                if user_id:
                    response = make_request("PUT", f"/admin/points/{point_id}/assign", [user_id], admin_headers)
                    
                    if response.status_code == 200:
                        results.log_pass("Admin assign user to point")
                    else:
                        results.log_fail("Admin assign user to point", f"Status {response.status_code}: {response.text}")
                else:
                    results.log_fail("Admin assign user to point", "Could not find user ID")
            
        except Exception as e:
            results.log_fail("Admin assign user to point", str(e))
    
    return point_id

def test_user_point_access(results, user_token, point_id):
    """Test user access to counting points"""
    print("\n🎯 Testing User Point Access...")
    
    if not user_token:
        results.log_fail("User point access tests", "No user token available")
        return
    
    user_headers = {"Authorization": f"Bearer {user_token}"}
    
    # Test GET /points (user's assigned points)
    try:
        response = make_request("GET", "/points", headers=user_headers)
        
        if response.status_code == 200:
            points = response.json()
            if isinstance(points, list):
                results.log_pass("User get assigned points")
                # Check if user has access to at least one point
                if not points:
                    results.log_fail("User assigned points", "User has no assigned points")
            else:
                results.log_fail("User get assigned points", f"Invalid points list: {points}")
        else:
            results.log_fail("User get assigned points", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("User get assigned points", str(e))
    
    # Test GET /points/{point_id} if we have a point
    if point_id:
        try:
            response = make_request("GET", f"/points/{point_id}", headers=user_headers)
            
            if response.status_code in [200, 403]:  # 200 if assigned, 403 if not
                if response.status_code == 200:
                    point_data = response.json()
                    if point_data.get("id") == point_id:
                        results.log_pass("User get specific point")
                    else:
                        results.log_fail("User get specific point", f"Invalid point data: {point_data}")
                else:
                    results.log_pass("User access control for unassigned point")
            else:
                results.log_fail("User get specific point", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("User get specific point", str(e))

def test_counting_functionality(results, user_token, point_id):
    """Test counting functionality"""
    print("\n🔢 Testing Counting Functionality...")
    
    if not user_token or not point_id:
        results.log_fail("Counting functionality tests", "Missing user token or point ID")
        return
    
    user_headers = {"Authorization": f"Bearer {user_token}"}
    
    # Test GET /counts/{point_id} (get today's count)
    try:
        response = make_request("GET", f"/counts/{point_id}", headers=user_headers)
        
        if response.status_code == 200:
            count_data = response.json()
            if ("male_count" in count_data and "female_count" in count_data and 
                "total_count" in count_data):
                results.log_pass("Get today's count record")
                initial_male = count_data.get("male_count", 0)
                initial_female = count_data.get("female_count", 0)
            else:
                results.log_fail("Get today's count record", f"Invalid count data: {count_data}")
                return
        else:
            results.log_fail("Get today's count record", f"Status {response.status_code}: {response.text}")
            return
            
    except Exception as e:
        results.log_fail("Get today's count record", str(e))
        return
    
    # Test POST /counts (increment male count)
    try:
        count_update = {
            "point_id": point_id,
            "gender": "male"
        }
        
        response = make_request("POST", "/counts", count_update, user_headers)
        
        if response.status_code == 200:
            count_data = response.json()
            if (count_data.get("male_count") == initial_male + 1 and
                count_data.get("total_count") == initial_male + initial_female + 1):
                results.log_pass("Increment male count")
                new_male = count_data.get("male_count")
                new_total = count_data.get("total_count")
            else:
                results.log_fail("Increment male count", f"Invalid count update: {count_data}")
                return
        else:
            results.log_fail("Increment male count", f"Status {response.status_code}: {response.text}")
            return
            
    except Exception as e:
        results.log_fail("Increment male count", str(e))
        return
    
    # Test POST /counts (increment female count)
    try:
        count_update = {
            "point_id": point_id,
            "gender": "female"
        }
        
        response = make_request("POST", "/counts", count_update, user_headers)
        
        if response.status_code == 200:
            count_data = response.json()
            if (count_data.get("female_count") == initial_female + 1 and
                count_data.get("total_count") == new_total + 1):
                results.log_pass("Increment female count")
            else:
                results.log_fail("Increment female count", f"Invalid count update: {count_data}")
        else:
            results.log_fail("Increment female count", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Increment female count", str(e))
    
    # Test persistence - get count again to verify it persisted
    try:
        response = make_request("GET", f"/counts/{point_id}", headers=user_headers)
        
        if response.status_code == 200:
            count_data = response.json()
            if (count_data.get("male_count") == initial_male + 1 and
                count_data.get("female_count") == initial_female + 1):
                results.log_pass("Count persistence verification")
            else:
                results.log_fail("Count persistence verification", f"Counts not persisted: {count_data}")
        else:
            results.log_fail("Count persistence verification", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Count persistence verification", str(e))

def main():
    """Run all backend tests"""
    print("🚀 Starting Backend API Tests for Pedestrian Counting Platform")
    print(f"Testing against: {BASE_URL}")
    
    results = TestResults()
    
    # Initialize system
    test_system_initialization(results)
    
    # Test authentication
    admin_token, user_token = test_authentication(results)
    
    # Test user management
    test_user_management(results, admin_token, user_token)
    
    # Test counting point management
    point_id = test_counting_point_management(results, admin_token, user_token)
    
    # Test user point access
    test_user_point_access(results, user_token, point_id)
    
    # Test counting functionality
    test_counting_functionality(results, user_token, point_id)
    
    # Print summary
    success = results.summary()
    
    if success:
        print("\n🎉 All backend tests passed!")
        return 0
    else:
        print(f"\n💥 {results.failed} backend tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())