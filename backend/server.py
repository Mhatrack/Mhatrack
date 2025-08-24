from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
from bson import ObjectId
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import asyncio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Secret
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-secret-key-change-in-production')

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

security = HTTPBearer()

# Define Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password_hash: str
    full_name: str
    role: str = "user"  # "user" or "admin"
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "user"

class UserLogin(BaseModel):
    username: str
    password: str

class CountingPoint(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    address: str
    description: Optional[str] = None
    is_active: bool = True
    assigned_users: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CountingPointCreate(BaseModel):
    name: str
    address: str
    description: Optional[str] = None

class CountRecord(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    point_id: str
    user_id: str
    date: str  # YYYY-MM-DD format
    male_count: int = 0
    female_count: int = 0
    total_count: int = 0
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    count_history: List[dict] = []

class CountUpdate(BaseModel):
    point_id: str
    gender: str  # "male" or "female"

# Utility functions
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(hours=24)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm="HS256")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        user_data = await db.users.find_one({"id": user_id})
        if user_data is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        return User(**user_data)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Auth endpoints
@api_router.post("/auth/login")
async def login(user_login: UserLogin):
    user_data = await db.users.find_one({"username": user_login.username})
    if not user_data:
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    user = User(**user_data)
    if not verify_password(user_login.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    
    access_token = create_access_token(data={"sub": user.id, "role": user.role})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role
        }
    }

@api_router.get("/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role
    }

# User management endpoints (Admin only)
@api_router.post("/admin/users", response_model=User)
async def create_user(user_create: UserCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Check if username already exists
    existing_user = await db.users.find_one({"username": user_create.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    user_dict = user_create.dict()
    user_dict["password_hash"] = hash_password(user_dict.pop("password"))
    user = User(**user_dict)
    
    await db.users.insert_one(user.dict())
    return user

@api_router.get("/admin/users", response_model=List[User])
async def get_users(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    users = await db.users.find().to_list(1000)
    return [User(**user) for user in users]

@api_router.delete("/admin/users/{user_id}")
async def delete_user(user_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Don't allow deleting yourself
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
    
    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Remove user from all counting point assignments
    await db.counting_points.update_many(
        {"assigned_users": user_id},
        {"$pull": {"assigned_users": user_id}}
    )
    
    return {"message": "User deleted successfully"}

@api_router.put("/admin/users/{user_id}")
async def update_user(user_id: str, user_update: UserCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Check if user exists
    existing_user = await db.users.find_one({"id": user_id})
    if not existing_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if new username conflicts with another user
    username_conflict = await db.users.find_one({"username": user_update.username, "id": {"$ne": user_id}})
    if username_conflict:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    update_dict = user_update.dict()
    if update_dict["password"]:
        update_dict["password_hash"] = hash_password(update_dict.pop("password"))
    else:
        update_dict.pop("password")
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": update_dict}
    )
    
    return {"message": "User updated successfully"}

# Counting point management
@api_router.post("/admin/points", response_model=CountingPoint)
async def create_counting_point(point_create: CountingPointCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    point = CountingPoint(**point_create.dict())
    await db.counting_points.insert_one(point.dict())
    return point

@api_router.get("/admin/points", response_model=List[CountingPoint])
async def get_all_counting_points(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    points = await db.counting_points.find().to_list(1000)
    return [CountingPoint(**point) for point in points]

@api_router.put("/admin/points/{point_id}")
async def update_counting_point(point_id: str, point_update: CountingPointCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    result = await db.counting_points.update_one(
        {"id": point_id},
        {"$set": point_update.dict()}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    return {"message": "Counting point updated successfully"}

@api_router.delete("/admin/points/{point_id}")
async def delete_counting_point(point_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Delete the point
    result = await db.counting_points.delete_one({"id": point_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    # Delete all count records for this point
    await db.count_records.delete_many({"point_id": point_id})
    
    return {"message": "Counting point deleted successfully"}

@api_router.put("/admin/points/{point_id}/toggle")
async def toggle_point_status(point_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    point = await db.counting_points.find_one({"id": point_id})
    if not point:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    new_status = not point.get("is_active", True)
    await db.counting_points.update_one(
        {"id": point_id},
        {"$set": {"is_active": new_status}}
    )
    
    return {"message": f"Point {'activated' if new_status else 'deactivated'} successfully", "is_active": new_status}

@api_router.put("/admin/points/{point_id}/assign")
async def assign_user_to_point(point_id: str, user_ids: List[str], current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    await db.counting_points.update_one(
        {"id": point_id},
        {"$set": {"assigned_users": user_ids}}
    )
    return {"message": "Users assigned successfully"}

# User endpoints - get assigned points
@api_router.get("/points", response_model=List[CountingPoint])
async def get_user_counting_points(current_user: User = Depends(get_current_user)):
    if current_user.role == "admin":
        # Admin can see all active points
        points = await db.counting_points.find({"is_active": True}).to_list(1000)
    else:
        # Regular users see only assigned points
        points = await db.counting_points.find({
            "assigned_users": current_user.id,
            "is_active": True
        }).to_list(1000)
    
    return [CountingPoint(**point) for point in points]

@api_router.get("/points/{point_id}")
async def get_counting_point(point_id: str, current_user: User = Depends(get_current_user)):
    point_data = await db.counting_points.find_one({"id": point_id})
    if not point_data:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    point = CountingPoint(**point_data)
    
    # Check access
    if current_user.role != "admin" and current_user.id not in point.assigned_users:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return point

# Counting functionality
@api_router.get("/counts/{point_id}")
async def get_today_count(point_id: str, current_user: User = Depends(get_current_user)):
    # Check access to point
    point_data = await db.counting_points.find_one({"id": point_id})
    if not point_data:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    point = CountingPoint(**point_data)
    if current_user.role != "admin" and current_user.id not in point.assigned_users:
        raise HTTPException(status_code=403, detail="Access denied")
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    count_record = await db.count_records.find_one({
        "point_id": point_id,
        "user_id": current_user.id,
        "date": today
    })
    
    if not count_record:
        # Create new record for today
        new_record = CountRecord(
            point_id=point_id,
            user_id=current_user.id,
            date=today
        )
        await db.count_records.insert_one(new_record.dict())
        return new_record
    
    return CountRecord(**count_record)

@api_router.post("/counts")
async def update_count(count_update: CountUpdate, current_user: User = Depends(get_current_user)):
    # Check access to point
    point_data = await db.counting_points.find_one({"id": count_update.point_id})
    if not point_data:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    point = CountingPoint(**point_data)
    if current_user.role != "admin" and current_user.id not in point.assigned_users:
        raise HTTPException(status_code=403, detail="Access denied")
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)
    
    # Get or create today's record
    count_record = await db.count_records.find_one({
        "point_id": count_update.point_id,
        "user_id": current_user.id,
        "date": today
    })
    
    if not count_record:
        count_record = CountRecord(
            point_id=count_update.point_id,
            user_id=current_user.id,
            date=today
        ).dict()
        await db.count_records.insert_one(count_record)
    
    # Update count
    if count_update.gender == "male":
        new_male = count_record.get("male_count", 0) + 1
        new_female = count_record.get("female_count", 0)
    else:
        new_male = count_record.get("male_count", 0)
        new_female = count_record.get("female_count", 0) + 1
    
    new_total = new_male + new_female
    
    # Add to history
    history_entry = {
        "timestamp": now.isoformat(),
        "gender": count_update.gender,
        "male_count": new_male,
        "female_count": new_female,
        "total_count": new_total
    }
    
    # Update record
    await db.count_records.update_one(
        {
            "point_id": count_update.point_id,
            "user_id": current_user.id,
            "date": today
        },
        {
            "$set": {
                "male_count": new_male,
                "female_count": new_female,
                "total_count": new_total,
                "last_updated": now
            },
            "$push": {"count_history": history_entry}
        }
    )
    
    return {
        "male_count": new_male,
        "female_count": new_female,
        "total_count": new_total,
        "timestamp": now.isoformat()
    }

# Reporting endpoints
@api_router.get("/reports/point/{point_id}")
async def get_point_reports(
    point_id: str, 
    report_type: str = "daily",  # daily, hourly, weekly, all
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    # Check access to point
    point_data = await db.counting_points.find_one({"id": point_id})
    if not point_data:
        raise HTTPException(status_code=404, detail="Counting point not found")
    
    point = CountingPoint(**point_data)
    if current_user.role != "admin" and current_user.id not in point.assigned_users:
        raise HTTPException(status_code=403, detail="Access denied")
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    if report_type == "hourly":
        # Get today's hourly breakdown
        count_record = await db.count_records.find_one({
            "point_id": point_id,
            "date": today
        })
        
        if not count_record:
            return {"report_type": "hourly", "date": today, "hourly_data": []}
        
        # Process count history for hourly breakdown
        hourly_data = {}
        for entry in count_record.get("count_history", []):
            timestamp = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
            hour = timestamp.strftime("%H:00")
            if hour not in hourly_data:
                hourly_data[hour] = {"male": 0, "female": 0, "total": 0}
            hourly_data[hour]["male"] = entry["male_count"]
            hourly_data[hour]["female"] = entry["female_count"]
            hourly_data[hour]["total"] = entry["total_count"]
        
        return {
            "report_type": "hourly",
            "point_name": point.name,
            "date": today,
            "hourly_data": [{"hour": k, **v} for k, v in sorted(hourly_data.items())]
        }
    
    elif report_type == "daily":
        # Get last 7 days
        records = await db.count_records.find({
            "point_id": point_id
        }).sort("date", -1).limit(7).to_list(7)
        
        daily_data = []
        for record in records:
            daily_data.append({
                "date": record["date"],
                "male_count": record.get("male_count", 0),
                "female_count": record.get("female_count", 0),
                "total_count": record.get("total_count", 0)
            })
        
        return {
            "report_type": "daily", 
            "point_name": point.name,
            "daily_data": sorted(daily_data, key=lambda x: x["date"])
        }
    
    elif report_type == "weekly":
        # Get last 4 weeks of data
        from datetime import timedelta
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(days=28)
        
        records = await db.count_records.find({
            "point_id": point_id,
            "date": {
                "$gte": start_dt.strftime("%Y-%m-%d"),
                "$lte": end_dt.strftime("%Y-%m-%d")
            }
        }).to_list(1000)
        
        # Group by week
        weekly_data = {}
        for record in records:
            date_obj = datetime.strptime(record["date"], "%Y-%m-%d")
            week_start = date_obj - timedelta(days=date_obj.weekday())
            week_key = week_start.strftime("%Y-%m-%d")
            
            if week_key not in weekly_data:
                weekly_data[week_key] = {"male": 0, "female": 0, "total": 0, "days": 0}
            
            weekly_data[week_key]["male"] += record.get("male_count", 0)
            weekly_data[week_key]["female"] += record.get("female_count", 0) 
            weekly_data[week_key]["total"] += record.get("total_count", 0)
            weekly_data[week_key]["days"] += 1
        
        return {
            "report_type": "weekly",
            "point_name": point.name,
            "weekly_data": [{"week_start": k, **v} for k, v in sorted(weekly_data.items())]
        }
    
    elif report_type == "all":
        # Get all-time statistics
        records = await db.count_records.find({"point_id": point_id}).to_list(10000)
        
        total_male = sum(r.get("male_count", 0) for r in records)
        total_female = sum(r.get("female_count", 0) for r in records)
        total_count = sum(r.get("total_count", 0) for r in records)
        
        # Get busiest day
        busiest_day = max(records, key=lambda x: x.get("total_count", 0)) if records else None
        
        return {
            "report_type": "all_time",
            "point_name": point.name,
            "total_male": total_male,
            "total_female": total_female,
            "total_count": total_count,
            "total_days": len(records),
            "average_per_day": round(total_count / len(records), 2) if records else 0,
            "busiest_day": {
                "date": busiest_day["date"],
                "count": busiest_day.get("total_count", 0)
            } if busiest_day else None
        }
    
    else:
        raise HTTPException(status_code=400, detail="Invalid report type")

@api_router.get("/reports/summary")
async def get_system_summary(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    # Get all points
    points = await db.counting_points.find().to_list(1000)
    active_points = [p for p in points if p.get("is_active", True)]
    
    # Get all users
    users = await db.users.find().to_list(1000)
    
    # Get today's total counts
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_records = await db.count_records.find({"date": today}).to_list(1000)
    
    today_total_male = sum(r.get("male_count", 0) for r in today_records)
    today_total_female = sum(r.get("female_count", 0) for r in today_records)
    today_total = today_total_male + today_total_female
    
    # Get all-time totals
    all_records = await db.count_records.find().to_list(10000)
    all_time_male = sum(r.get("male_count", 0) for r in all_records)
    all_time_female = sum(r.get("female_count", 0) for r in all_records)
    all_time_total = all_time_male + all_time_female
    
    return {
        "total_points": len(points),
        "active_points": len(active_points),
        "total_users": len([u for u in users if u.get("role") != "admin"]),
        "today_counts": {
            "male": today_total_male,
            "female": today_total_female,
            "total": today_total
        },
        "all_time_counts": {
            "male": all_time_male,
            "female": all_time_female, 
            "total": all_time_total
        }
    }

# Auto-reset functionality
@api_router.post("/admin/reset-daily-counts")
async def reset_daily_counts(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Reset all today's counts to 0
    await db.count_records.update_many(
        {"date": today},
        {"$set": {"male_count": 0, "female_count": 0, "total_count": 0, "count_history": []}}
    )
    
    return {"message": f"Daily counts reset for {today}"}

# Initialize default admin user
@api_router.post("/init")
async def initialize_system():
    # Check if admin already exists
    admin_exists = await db.users.find_one({"role": "admin"})
    if admin_exists:
        return {"message": "System already initialized"}
    
    # Create default admin
    admin = User(
        username="admin",
        password_hash=hash_password("admin123"),
        full_name="System Administrator",
        role="admin"
    )
    
    # Create sample user
    user = User(
        username="sayici1",
        password_hash=hash_password("123456"),
        full_name="Sayım Görevlisi 1",
        role="user"
    )
    
    # Create sample counting point
    point = CountingPoint(
        name="Merkez Meydanı",
        address="Atatürk Caddesi No:1, Merkez",
        description="Şehir merkezindeki ana meydan"
    )
    
    await db.users.insert_one(admin.dict())
    await db.users.insert_one(user.dict())
    await db.counting_points.insert_one(point.dict())
    
    # Assign user to point
    await db.counting_points.update_one(
        {"id": point.id},
        {"$set": {"assigned_users": [user.id]}}
    )
    
    return {
        "message": "System initialized successfully",
        "admin_credentials": {"username": "admin", "password": "admin123"},
        "user_credentials": {"username": "sayici1", "password": "123456"}
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Scheduler for automatic daily reset
scheduler = AsyncIOScheduler()

async def auto_reset_daily_counts():
    """Automatically reset daily counts at midnight"""
    try:
        yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%d")
        
        # We don't actually reset existing data, but create new records for today
        # This preserves historical data while starting fresh counts
        logger.info(f"Daily auto-reset completed for {yesterday}")
        
    except Exception as e:
        logger.error(f"Error during auto-reset: {str(e)}")

# Start scheduler
@app.on_event("startup")
async def start_scheduler():
    # Schedule daily reset at midnight (Turkey time - UTC+3)
    scheduler.add_job(
        auto_reset_daily_counts,
        CronTrigger(hour=21, minute=0),  # 21:00 UTC = 00:00 Turkey time
        id="daily_reset",
        replace_existing=True
    )
    scheduler.start()
    logger.info("Scheduler started - Daily reset scheduled for midnight Turkey time")

@app.on_event("shutdown")
async def shutdown_db_client():
    scheduler.shutdown()
    client.close()