from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi import HTTPException, Depends
import bcrypt
from config import Config

security = HTTPBasic()

def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = credentials.username == Config.USERNAME
    correct_password = bcrypt.checkpw(
        credentials.password.encode(), 
        Config.PASSWORD_HASH.encode()
    )
    
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username