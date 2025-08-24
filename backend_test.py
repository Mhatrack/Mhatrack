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

def test_enhanced_user_management(results, admin_token, user_token):
    """Test NEW enhanced user management APIs"""
    print("\n👥 Testing ENHANCED User Management APIs...")
    
    if not admin_token:
        results.log_fail("Enhanced user management tests", "No admin token available")
        return None
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    test_user_id = None
    
    # First create a test user for update/delete operations
    try:
        new_user_data = {
            "username": f"enhancedtest_{datetime.now().strftime('%H%M%S')}",
            "password": "testpass123",
            "full_name": "Enhanced Test User",
            "role": "user"
        }
        
        response = make_request("POST", "/admin/users", new_user_data, admin_headers)
        
        if response.status_code == 200:
            user_data = response.json()
            test_user_id = user_data.get("id")
            results.log_pass("Create test user for enhanced testing")
        else:
            results.log_fail("Create test user for enhanced testing", f"Status {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        results.log_fail("Create test user for enhanced testing", str(e))
        return None
    
    # Test PUT /admin/users/{user_id} - Update user details
    if test_user_id:
        try:
            updated_user_data = {
                "username": f"updated_{datetime.now().strftime('%H%M%S')}",
                "password": "newpassword123",
                "full_name": "Updated Test User",
                "role": "user"
            }
            
            response = make_request("PUT", f"/admin/users/{test_user_id}", updated_user_data, admin_headers)
            
            if response.status_code == 200:
                results.log_pass("Update user details (PUT /admin/users/{user_id})")
                
                # Verify the update by getting the user
                response = make_request("GET", "/admin/users", headers=admin_headers)
                if response.status_code == 200:
                    users = response.json()
                    updated_user = next((u for u in users if u.get("id") == test_user_id), None)
                    if updated_user and updated_user.get("username") == updated_user_data["username"]:
                        results.log_pass("Verify user update persistence")
                    else:
                        results.log_fail("Verify user update persistence", f"User not updated correctly: {updated_user}")
                        
            else:
                results.log_fail("Update user details", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Update user details", str(e))
    
    # Test username conflict during update
    if test_user_id:
        try:
            conflict_data = {
                "username": "admin",  # Try to use existing admin username
                "password": "newpass",
                "full_name": "Conflict Test",
                "role": "user"
            }
            
            response = make_request("PUT", f"/admin/users/{test_user_id}", conflict_data, admin_headers)
            
            if response.status_code == 400:
                results.log_pass("Username conflict prevention during update")
            else:
                results.log_fail("Username conflict prevention during update", f"Expected 400, got {response.status_code}")
                
        except Exception as e:
            results.log_fail("Username conflict prevention during update", str(e))
    
    # Test DELETE /admin/users/{user_id} - Delete user with cascade
    if test_user_id:
        try:
            response = make_request("DELETE", f"/admin/users/{test_user_id}", headers=admin_headers)
            
            if response.status_code == 200:
                results.log_pass("Delete user (DELETE /admin/users/{user_id})")
                
                # Verify user is deleted
                response = make_request("GET", "/admin/users", headers=admin_headers)
                if response.status_code == 200:
                    users = response.json()
                    deleted_user = next((u for u in users if u.get("id") == test_user_id), None)
                    if not deleted_user:
                        results.log_pass("Verify user deletion")
                    else:
                        results.log_fail("Verify user deletion", "User still exists after deletion")
                        
            else:
                results.log_fail("Delete user", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Delete user", str(e))
    
    # Test admin self-deletion prevention
    try:
        # Get admin user ID
        response = make_request("GET", "/admin/users", headers=admin_headers)
        if response.status_code == 200:
            users = response.json()
            admin_user = next((u for u in users if u.get("username") == "admin"), None)
            if admin_user:
                admin_id = admin_user.get("id")
                
                response = make_request("DELETE", f"/admin/users/{admin_id}", headers=admin_headers)
                
                if response.status_code == 400:
                    results.log_pass("Admin self-deletion prevention")
                else:
                    results.log_fail("Admin self-deletion prevention", f"Expected 400, got {response.status_code}")
                    
    except Exception as e:
        results.log_fail("Admin self-deletion prevention", str(e))
    
    # Test non-admin access to enhanced user management
    if user_token:
        try:
            user_headers = {"Authorization": f"Bearer {user_token}"}
            
            # Try to update a user as regular user
            response = make_request("PUT", "/admin/users/fake-id", {"username": "test"}, user_headers)
            
            if response.status_code == 403:
                results.log_pass("Non-admin blocked from user updates")
            else:
                results.log_fail("Non-admin blocked from user updates", f"Expected 403, got {response.status_code}")
                
        except Exception as e:
            results.log_fail("Non-admin blocked from user updates", str(e))
    
    return test_user_id

def test_enhanced_point_management(results, admin_token, user_token):
    """Test NEW enhanced point management APIs"""
    print("\n📍 Testing ENHANCED Point Management APIs...")
    
    if not admin_token:
        results.log_fail("Enhanced point management tests", "No admin token available")
        return None
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    test_point_id = None
    
    # First create a test point for update/delete operations
    try:
        new_point_data = {
            "name": f"Enhanced Test Point {datetime.now().strftime('%H%M%S')}",
            "address": "Test Address for Enhanced Testing",
            "description": "Point for testing enhanced features"
        }
        
        response = make_request("POST", "/admin/points", new_point_data, admin_headers)
        
        if response.status_code == 200:
            point_data = response.json()
            test_point_id = point_data.get("id")
            results.log_pass("Create test point for enhanced testing")
        else:
            results.log_fail("Create test point for enhanced testing", f"Status {response.status_code}: {response.text}")
            return None
            
    except Exception as e:
        results.log_fail("Create test point for enhanced testing", str(e))
        return None
    
    # Test PUT /admin/points/{point_id} - Update point details
    if test_point_id:
        try:
            updated_point_data = {
                "name": f"Updated Point {datetime.now().strftime('%H%M%S')}",
                "address": "Updated Address 456",
                "description": "Updated description for testing"
            }
            
            response = make_request("PUT", f"/admin/points/{test_point_id}", updated_point_data, admin_headers)
            
            if response.status_code == 200:
                results.log_pass("Update point details (PUT /admin/points/{point_id})")
                
                # Verify the update by getting the point
                response = make_request("GET", "/admin/points", headers=admin_headers)
                if response.status_code == 200:
                    points = response.json()
                    updated_point = next((p for p in points if p.get("id") == test_point_id), None)
                    if updated_point and updated_point.get("name") == updated_point_data["name"]:
                        results.log_pass("Verify point update persistence")
                    else:
                        results.log_fail("Verify point update persistence", f"Point not updated correctly: {updated_point}")
                        
            else:
                results.log_fail("Update point details", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Update point details", str(e))
    
    # Test PUT /admin/points/{point_id}/toggle - Toggle active/inactive status
    if test_point_id:
        try:
            response = make_request("PUT", f"/admin/points/{test_point_id}/toggle", headers=admin_headers)
            
            if response.status_code == 200:
                toggle_data = response.json()
                if "is_active" in toggle_data and "message" in toggle_data:
                    results.log_pass("Toggle point status (PUT /admin/points/{point_id}/toggle)")
                    
                    # Toggle again to test both directions
                    response = make_request("PUT", f"/admin/points/{test_point_id}/toggle", headers=admin_headers)
                    if response.status_code == 200:
                        results.log_pass("Toggle point status back")
                    else:
                        results.log_fail("Toggle point status back", f"Status {response.status_code}")
                        
                else:
                    results.log_fail("Toggle point status", f"Invalid response: {toggle_data}")
            else:
                results.log_fail("Toggle point status", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Toggle point status", str(e))
    
    # Add some count records to test cascade deletion
    if test_point_id and user_token:
        try:
            user_headers = {"Authorization": f"Bearer {user_token}"}
            
            # First assign user to the point
            response = make_request("GET", "/admin/users", headers=admin_headers)
            if response.status_code == 200:
                users = response.json()
                user_id = None
                for user in users:
                    if user.get("username") == "sayici1":
                        user_id = user.get("id")
                        break
                
                if user_id:
                    # Assign user to test point
                    response = make_request("PUT", f"/admin/points/{test_point_id}/assign", [user_id], admin_headers)
                    
                    if response.status_code == 200:
                        # Create some count records
                        count_update = {"point_id": test_point_id, "gender": "male"}
                        response = make_request("POST", "/counts", count_update, user_headers)
                        
                        if response.status_code == 200:
                            results.log_pass("Create count records for cascade deletion test")
                        
        except Exception as e:
            results.log_fail("Setup count records for cascade test", str(e))
    
    # Test DELETE /admin/points/{point_id} - Delete point with cascade delete of count records
    if test_point_id:
        try:
            response = make_request("DELETE", f"/admin/points/{test_point_id}", headers=admin_headers)
            
            if response.status_code == 200:
                results.log_pass("Delete point with cascade (DELETE /admin/points/{point_id})")
                
                # Verify point is deleted
                response = make_request("GET", "/admin/points", headers=admin_headers)
                if response.status_code == 200:
                    points = response.json()
                    deleted_point = next((p for p in points if p.get("id") == test_point_id), None)
                    if not deleted_point:
                        results.log_pass("Verify point deletion")
                    else:
                        results.log_fail("Verify point deletion", "Point still exists after deletion")
                        
            else:
                results.log_fail("Delete point with cascade", f"Status {response.status_code}: {response.text}")
                
        except Exception as e:
            results.log_fail("Delete point with cascade", str(e))
    
    # Test non-admin access to enhanced point management
    if user_token:
        try:
            user_headers = {"Authorization": f"Bearer {user_token}"}
            
            # Try to update a point as regular user
            response = make_request("PUT", "/admin/points/fake-id", {"name": "test"}, user_headers)
            
            if response.status_code == 403:
                results.log_pass("Non-admin blocked from point updates")
            else:
                results.log_fail("Non-admin blocked from point updates", f"Expected 403, got {response.status_code}")
                
        except Exception as e:
            results.log_fail("Non-admin blocked from point updates", str(e))
    
    return test_point_id

def test_reporting_system(results, admin_token, user_token):
    """Test NEW reporting system APIs"""
    print("\n📊 Testing REPORTING System APIs...")
    
    if not admin_token:
        results.log_fail("Reporting system tests", "No admin token available")
        return
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Get a point ID for testing reports
    point_id = None
    try:
        response = make_request("GET", "/admin/points", headers=admin_headers)
        if response.status_code == 200:
            points = response.json()
            if points:
                point_id = points[0].get("id")
    except Exception as e:
        results.log_fail("Get point for reporting tests", str(e))
        return
    
    if not point_id:
        results.log_fail("Reporting system tests", "No point available for testing")
        return
    
    # Test GET /api/reports/point/{point_id}?report_type=hourly
    try:
        response = make_request("GET", f"/reports/point/{point_id}?report_type=hourly", headers=admin_headers)
        
        if response.status_code == 200:
            report_data = response.json()
            if (report_data.get("report_type") == "hourly" and 
                "hourly_data" in report_data and 
                "point_name" in report_data):
                results.log_pass("Hourly report generation")
            else:
                results.log_fail("Hourly report generation", f"Invalid report structure: {report_data}")
        else:
            results.log_fail("Hourly report generation", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Hourly report generation", str(e))
    
    # Test GET /api/reports/point/{point_id}?report_type=daily
    try:
        response = make_request("GET", f"/reports/point/{point_id}?report_type=daily", headers=admin_headers)
        
        if response.status_code == 200:
            report_data = response.json()
            if (report_data.get("report_type") == "daily" and 
                "daily_data" in report_data and 
                "point_name" in report_data):
                results.log_pass("Daily report generation (last 7 days)")
            else:
                results.log_fail("Daily report generation", f"Invalid report structure: {report_data}")
        else:
            results.log_fail("Daily report generation", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Daily report generation", str(e))
    
    # Test GET /api/reports/point/{point_id}?report_type=weekly
    try:
        response = make_request("GET", f"/reports/point/{point_id}?report_type=weekly", headers=admin_headers)
        
        if response.status_code == 200:
            report_data = response.json()
            if (report_data.get("report_type") == "weekly" and 
                "weekly_data" in report_data and 
                "point_name" in report_data):
                results.log_pass("Weekly report generation (last 4 weeks)")
            else:
                results.log_fail("Weekly report generation", f"Invalid report structure: {report_data}")
        else:
            results.log_fail("Weekly report generation", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Weekly report generation", str(e))
    
    # Test GET /api/reports/point/{point_id}?report_type=all
    try:
        response = make_request("GET", f"/reports/point/{point_id}?report_type=all", headers=admin_headers)
        
        if response.status_code == 200:
            report_data = response.json()
            if (report_data.get("report_type") == "all_time" and 
                "total_male" in report_data and 
                "total_female" in report_data and
                "total_count" in report_data and
                "point_name" in report_data):
                results.log_pass("All-time statistics report")
            else:
                results.log_fail("All-time statistics report", f"Invalid report structure: {report_data}")
        else:
            results.log_fail("All-time statistics report", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("All-time statistics report", str(e))
    
    # Test GET /api/reports/summary - System-wide summary (admin only)
    try:
        response = make_request("GET", "/reports/summary", headers=admin_headers)
        
        if response.status_code == 200:
            summary_data = response.json()
            if ("total_points" in summary_data and 
                "active_points" in summary_data and
                "total_users" in summary_data and
                "today_counts" in summary_data and
                "all_time_counts" in summary_data):
                results.log_pass("System-wide summary report")
            else:
                results.log_fail("System-wide summary report", f"Invalid summary structure: {summary_data}")
        else:
            results.log_fail("System-wide summary report", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("System-wide summary report", str(e))
    
    # Test invalid report type
    try:
        response = make_request("GET", f"/reports/point/{point_id}?report_type=invalid", headers=admin_headers)
        
        if response.status_code == 400:
            results.log_pass("Invalid report type rejection")
        else:
            results.log_fail("Invalid report type rejection", f"Expected 400, got {response.status_code}")
            
    except Exception as e:
        results.log_fail("Invalid report type rejection", str(e))
    
    # Test non-admin access to system summary
    if user_token:
        try:
            user_headers = {"Authorization": f"Bearer {user_token}"}
            response = make_request("GET", "/reports/summary", headers=user_headers)
            
            if response.status_code == 403:
                results.log_pass("Non-admin blocked from system summary")
            else:
                results.log_fail("Non-admin blocked from system summary", f"Expected 403, got {response.status_code}")
                
        except Exception as e:
            results.log_fail("Non-admin blocked from system summary", str(e))

def test_auto_reset_functionality(results, admin_token):
    """Test NEW auto-reset functionality"""
    print("\n🔄 Testing AUTO-RESET Functionality...")
    
    if not admin_token:
        results.log_fail("Auto-reset functionality tests", "No admin token available")
        return
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Test POST /api/admin/reset-daily-counts - Manual daily reset
    try:
        response = make_request("POST", "/admin/reset-daily-counts", headers=admin_headers)
        
        if response.status_code == 200:
            reset_data = response.json()
            if "message" in reset_data and "reset" in reset_data["message"].lower():
                results.log_pass("Manual daily reset (POST /admin/reset-daily-counts)")
            else:
                results.log_fail("Manual daily reset", f"Invalid response: {reset_data}")
        else:
            results.log_fail("Manual daily reset", f"Status {response.status_code}: {response.text}")
            
    except Exception as e:
        results.log_fail("Manual daily reset", str(e))
    
    # Test non-admin access to reset functionality
    try:
        # Try without authentication
        response = make_request("POST", "/admin/reset-daily-counts")
        
        if response.status_code == 401:
            results.log_pass("Unauthorized access to reset blocked")
        else:
            results.log_fail("Unauthorized access to reset blocked", f"Expected 401, got {response.status_code}")
            
    except Exception as e:
        results.log_fail("Unauthorized access to reset blocked", str(e))

def test_data_integrity(results, user_token, admin_token):
    """Test NEW data integrity features"""
    print("\n🔒 Testing DATA INTEGRITY...")
    
    if not user_token or not admin_token:
        results.log_fail("Data integrity tests", "Missing required tokens")
        return
    
    user_headers = {"Authorization": f"Bearer {user_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Create a test point and add some counts to test history tracking
    try:
        # Create test point
        new_point_data = {
            "name": f"Integrity Test Point {datetime.now().strftime('%H%M%S')}",
            "address": "Data Integrity Test Address",
            "description": "Point for testing data integrity"
        }
        
        response = make_request("POST", "/admin/points", new_point_data, admin_headers)
        
        if response.status_code == 200:
            point_data = response.json()
            test_point_id = point_data.get("id")
            
            # Assign user to point
            response = make_request("GET", "/admin/users", headers=admin_headers)
            if response.status_code == 200:
                users = response.json()
                user_id = None
                for user in users:
                    if user.get("username") == "sayici1":
                        user_id = user.get("id")
                        break
                
                if user_id:
                    response = make_request("PUT", f"/admin/points/{test_point_id}/assign", [user_id], admin_headers)
                    
                    if response.status_code == 200:
                        # Add multiple counts to test history tracking
                        for i in range(3):
                            count_update = {"point_id": test_point_id, "gender": "male"}
                            response = make_request("POST", "/counts", count_update, user_headers)
                            
                            if response.status_code != 200:
                                results.log_fail("Setup counts for integrity test", f"Failed to add count {i+1}")
                                return
                        
                        # Get the count record and verify history tracking
                        response = make_request("GET", f"/counts/{test_point_id}", headers=user_headers)
                        
                        if response.status_code == 200:
                            count_data = response.json()
                            if ("count_history" in count_data and 
                                len(count_data.get("count_history", [])) >= 3):
                                results.log_pass("Count history tracking verification")
                                
                                # Verify timestamps are in UTC and properly formatted
                                history = count_data.get("count_history", [])
                                if history:
                                    first_entry = history[0]
                                    if ("timestamp" in first_entry and 
                                        "gender" in first_entry and
                                        "male_count" in first_entry):
                                        results.log_pass("Count history entry structure verification")
                                        
                                        # Check timestamp format (should be ISO format)
                                        try:
                                            from datetime import datetime
                                            datetime.fromisoformat(first_entry["timestamp"].replace("Z", "+00:00"))
                                            results.log_pass("Timestamp format verification (UTC)")
                                        except ValueError:
                                            results.log_fail("Timestamp format verification", f"Invalid timestamp: {first_entry['timestamp']}")
                                    else:
                                        results.log_fail("Count history entry structure", f"Missing fields in history entry: {first_entry}")
                            else:
                                results.log_fail("Count history tracking", f"History not properly tracked: {count_data}")
                        else:
                            results.log_fail("Get count record for integrity test", f"Status {response.status_code}")
                        
                        # Test persistent data across sessions by getting counts again
                        response = make_request("GET", f"/counts/{test_point_id}", headers=user_headers)
                        
                        if response.status_code == 200:
                            count_data_2 = response.json()
                            if (count_data_2.get("male_count") == 3 and 
                                count_data_2.get("total_count") == 3):
                                results.log_pass("Data persistence across sessions")
                            else:
                                results.log_fail("Data persistence across sessions", f"Counts not persisted: {count_data_2}")
                        
                        # Clean up test point
                        make_request("DELETE", f"/admin/points/{test_point_id}", headers=admin_headers)
                        
    except Exception as e:
        results.log_fail("Data integrity tests", str(e))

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
        elif method.upper() == "DELETE":
            response = requests.delete(url, headers=headers, timeout=10)
        else:
            raise ValueError(f"Unsupported method: {method}")
            
        return response
    except requests.exceptions.RequestException as e:
        raise Exception(f"Request failed: {str(e)}")

def main():
    """Run all backend tests - focusing on NEW enhanced features"""
    print("🚀 Starting ENHANCED Backend API Tests for Pedestrian Counting Platform")
    print(f"Testing against: {BASE_URL}")
    print("🎯 Focus: Testing NEW enhanced features extensively")
    
    results = TestResults()
    
    # Quick verification of existing features
    print("\n" + "="*60)
    print("QUICK VERIFICATION OF EXISTING FEATURES")
    print("="*60)
    
    # Initialize system
    test_system_initialization(results)
    
    # Test authentication (quick verification)
    admin_token, user_token = test_authentication(results)
    
    # Test basic user management (quick verification)
    test_user_management(results, admin_token, user_token)
    
    # Test basic counting point management (quick verification)
    point_id = test_counting_point_management(results, admin_token, user_token)
    
    # Test user point access (quick verification)
    test_user_point_access(results, user_token, point_id)
    
    # Test basic counting functionality (quick verification)
    test_counting_functionality(results, user_token, point_id)
    
    # EXTENSIVE TESTING OF NEW FEATURES
    print("\n" + "="*60)
    print("EXTENSIVE TESTING OF NEW ENHANCED FEATURES")
    print("="*60)
    
    # Test NEW enhanced user management APIs
    test_enhanced_user_management(results, admin_token, user_token)
    
    # Test NEW enhanced point management APIs
    test_enhanced_point_management(results, admin_token, user_token)
    
    # Test NEW reporting system APIs
    test_reporting_system(results, admin_token, user_token)
    
    # Test NEW auto-reset functionality
    test_auto_reset_functionality(results, admin_token)
    
    # Test NEW data integrity features
    test_data_integrity(results, user_token, admin_token)
    
    # Print summary
    success = results.summary()
    
    if success:
        print("\n🎉 All backend tests passed!")
        print("✅ Core features verified")
        print("✅ Enhanced features thoroughly tested")
        return 0
    else:
        print(f"\n💥 {results.failed} backend tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())