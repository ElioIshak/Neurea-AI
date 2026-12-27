import datetime
import os

from fastapi import HTTPException
from jose import jwt
from sqlalchemy import select, insert
from sqlalchemy.orm import Session

from db.models.Users import User
from schemas.auth import loginInput, signupInput, loginOutput, signupOutput
from utils.password import verify_pass, hash_pass


async def login(input: loginInput, db: Session) -> loginOutput:
    """
    Authenticate a user and generate an access token.

    Args:
        input: Login credentials.
        db: Database session.
    Returns:
        Token response with token type.
    """
    email, password = input.email, input.password

    stmt = select(User).where(User.email==email)
    user = db.execute(stmt).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail='Invalid email')

    if verify_pass(password, user.hashed_pass) is False:
        raise HTTPException(status_code=401, detail='Incorrect password')

    token = jwt.encode(
        {
            'sub': str(user.id),
            'email': user.email,
            'exp': datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=int(os.getenv('ACCESS_TOKEN_EXPIRE_DAYS')))
        },
        key=os.getenv('SECRET_KEY'),
        algorithm=os.getenv('ALGORITHM')
    )

    if token is None:
        raise HTTPException(status_code=500, detail='Error in encoding the token')

    return {'token': token, 'token_type': 'bearer'}


async def signup(input:signupInput, db: Session) -> signupOutput:
    """
    Create a new user with a hashed password.

    Args:
        input: New user details.
        db: Database session.
    Returns:
        The created user record.
    """
    name, email, password = input.name, input.email, input.password

    if email is None:
        raise HTTPException(status_code=400, detail='missing email')

    stmt = select(User).where(User.email == email)
    existing = db.execute(stmt).scalar_one_or_none()

    if existing is not None:
        raise HTTPException(status_code=409, detail='email already used')

    hashed_pass = hash_pass(password)
    
    stmt = insert(User).values(
        {
        'name': name,
        'email': email,
        'hashed_pass': hashed_pass
        }
    ).returning(User)

    data = db.execute(stmt).scalar_one_or_none()

    if data is None:
        raise HTTPException(status_code=500, detail='Error in creating user')

    db.commit()

    return data


    