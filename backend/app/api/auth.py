from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import MeOut, TokenOut, TokenRequestIn
from app.db.session import get_db
from app.services.auth import get_current_user, issue_token


router = APIRouter(prefix="/auth")


@router.post("/token", response_model=TokenOut)
def create_token(payload: TokenRequestIn, db: Session = Depends(get_db)) -> TokenOut:
    """Issue a bearer token for an email (get-or-create the user).

    Note: this demo build issues tokens without a password step. Add password
    or OTP verification here before any real deployment.
    """
    user, raw_token = issue_token(db, email=payload.email, full_name=payload.full_name)
    return TokenOut(token=raw_token, token_type="bearer", user_id=user.id, email=user.email)


@router.get("/me", response_model=MeOut)
def read_me(current_user: models.User = Depends(get_current_user)) -> MeOut:
    return MeOut(user_id=current_user.id, email=current_user.email, full_name=current_user.full_name)
