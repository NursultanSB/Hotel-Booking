import os, datetime, uuid, jwt, bcrypt
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import create_engine, Column, Integer, String, Text, Date, ForeignKey, text
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from pydantic import BaseModel, Field

DATABASE_URL = "postgresql://postgres:1234@localhost:5432/hotel_booking_db"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

app = FastAPI(title="Hotel Booking API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

os.makedirs("static/avatars", exist_ok=True)
os.makedirs("static/images/rooms", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    ful_name = Column(String(255), nullable=True)
    avatar_path = Column(String(255), nullable=True)

class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True)
    room_number = Column(String(50), nullable=False)
    type = Column(Integer, nullable=False)  # 1 - standard, 2 - deluxe, 3 - suite
    price_per_night = Column(Integer, nullable=False)
    capacity = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    image_path = Column(String(255), nullable=True)

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    room_id = Column(Integer, ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    check_in_date = Column(Date, nullable=False)
    check_out_date = Column(Date, nullable=False)
    total_price = Column(Integer, nullable=False)
    status = Column(String(50), default="active", nullable=False)

class UserRegister(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)
    full_name: Optional[str] = Field(None)
    ful_name: Optional[str] = Field(None)

class UserLogin(BaseModel):
    username: str
    password: str

class BookingCreate(BaseModel):
    room_id: int
    check_in_date: datetime.date
    check_out_date: datetime.date

SECRET_KEY = "super-secret-hotel-key"
security = HTTPBearer()

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)) -> User:
    try:
        p = jwt.decode(creds.credentials, SECRET_KEY, algorithms=["HS256"])
        u = db.query(User).filter(User.username == p.get("sub")).first()
        if not u: raise Exception()
        return u
    except:
        raise HTTPException(401, "Невалидный токен")

@app.post("/api/register", status_code=201)
async def register(req: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(400, "Пользователь с таким именем уже существует")
    h_pwd = bcrypt.hashpw(req.password.encode(), bcrypt.gensalt()).decode()
    fn = req.full_name or req.ful_name
    if not fn: raise HTTPException(400, "ФИО обязательно")
    user = User(username=req.username, password_hash=h_pwd, full_name=fn, ful_name=fn)
    db.add(user)
    db.commit()
    return {"message": "Регистрация прошла успешно", "user_id": user.id}

@app.post("/api/login")
async def login(req: UserLogin, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.username == req.username).first()
    if not u or not bcrypt.checkpw(req.password.encode(), u.password_hash.encode()):
        raise HTTPException(401, "Неверное имя пользователя или пароль")
    token = jwt.encode({"sub": u.username, "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)}, SECRET_KEY, algorithm="HS256")
    return {"token": token}

@app.get("/api/rooms")
async def get_rooms(type: Optional[int] = None, capacity: Optional[int] = None, sort: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Room)
    if type is not None: q = q.filter(Room.type == type)
    if capacity is not None: q = q.filter(Room.capacity == capacity)
    if sort == "price_asc": q = q.order_by(Room.price_per_night.asc())
    elif sort == "price_desc": q = q.order_by(Room.price_per_night.desc())
    else: q = q.order_by(Room.id.asc())
    return q.all()

@app.post("/api/bookings", status_code=201)
async def create_booking(req: BookingCreate, u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = datetime.date.today()
    if req.check_in_date < today:
        raise HTTPException(400, "Дата заезда не может быть в прошлом")
    if req.check_out_date <= req.check_in_date:
        raise HTTPException(400, "Дата выезда должна быть строго позже даты заезда")
    room = db.query(Room).filter(Room.id == req.room_id).first()
    if not room:
        raise HTTPException(404, "Номер не найден")
        
    overlap = db.query(Booking).filter(
        Booking.room_id == room.id, Booking.status == "active",
        Booking.check_in_date < req.check_out_date, Booking.check_out_date > req.check_in_date
    ).first()
    if overlap:
        raise HTTPException(400, "Этот номер уже забронирован на выбранные даты")
        
    nights = (req.check_out_date - req.check_in_date).days
    total_price = room.price_per_night * nights
    
    b = Booking(user_id=u.id, room_id=room.id, check_in_date=req.check_in_date, check_out_date=req.check_out_date, total_price=total_price, status="active")
    db.add(b)
    db.commit()
    db.refresh(b)
    return {"message": "Номер успешно забронирован", "booking_id": b.id, "total_price": total_price}

@app.get("/api/profile")
async def get_profile(u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bkgs = db.query(Booking).filter(Booking.user_id == u.id).order_by(Booking.id.desc()).all()
    res = []
    for b in bkgs:
        room = db.query(Room).filter(Room.id == b.room_id).first()
        res.append({
            "id": b.id, "room_number": room.room_number if room else "Неизвестно", "room_type": room.type if room else 1,
            "check_in_date": b.check_in_date, "check_out_date": b.check_out_date, "total_price": b.total_price, "status": b.status
        })
    return {"id": u.id, "username": u.username, "full_name": u.full_name, "ful_name": u.full_name, "avatar_path": u.avatar_path, "bookings": res}

@app.post("/api/bookings/{id}/cancel")
async def cancel_booking(id: int, u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == id).first()
    if not b: raise HTTPException(404, "Бронирование не найдено")
    if b.user_id != u.id: raise HTTPException(403, "Вы не можете отменить чужое бронирование")
    if b.status == "cancelled": raise HTTPException(400, "Бронирование уже отменено")
    b.status = "cancelled"
    db.commit()
    db.refresh(b)
    return {"message": "Бронирование успешно отменено", "booking_id": b.id, "status": b.status}

@app.post("/api/profile/avatar")
async def upload_avatar(file: UploadFile = File(...), u: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".jpg", ".jpeg", ".png"]:
        raise HTTPException(400, "Допустимы только файлы форматов JPG и PNG")
    fn = f"{uuid.uuid4()}{ext}"
    fp = f"static/avatars/{fn}"
    with open(fp, "wb") as buffer:
        buffer.write(await file.read())
        
    if u.avatar_path:
        old_avatar = u.avatar_path.lstrip("/")
        if os.path.exists(old_avatar):
            try: os.remove(old_avatar)
            except: pass
            
    db_avatar = f"/static/avatars/{fn}"
    u.avatar_path = db_avatar
    db.commit()
    return {"message": "Аватар успешно обновлен", "avatar_path": db_avatar}

@app.get("/test")
async def test_endpoint(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "success", "message": "Works!", "database": "Connected successfully"}
    except Exception as e:
        return {"status": "error", "message": "Works!", "database": f"Connection failed: {e}"}

app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)