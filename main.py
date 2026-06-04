from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

import models
import schemas
import auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/", tags=["Health"])
def read_root():
    return {"status": "API is running"}

@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}

@app.post("/auth/register", response_model=schemas.User, tags=["Auth"])
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    "register a new user"

    if db.query(models.User).filter(
        models.User.username == user.username
    ).first():
        raise HTTPException(
            status_code=400,
            detail="Username already exists"
        )

    user = models.User(
        username=user.username,
        hashed_password=auth.hash_password(user.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/auth/login", response_model=schemas.Token, tags=["Auth"])
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    "login and return access token"

    user = db.query(models.User).filter(
        models.User.username == form_data.username
    ).first()

    if not user or not auth.verify_password(
        form_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(
        minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    access_token = auth.create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }