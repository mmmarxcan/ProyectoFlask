from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

VALID_ROLES = ("admin", "cocinero","despacho")
class User(db.Model):
    __tablename__ = "users"


    id = db.Column(db.Integer, primary_key= True)
    name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable= False, default="despacho")
    is_active = db.Column(db.Boolean, nullable= False, default=True)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate= lambda: datetime.now(timezone.utc)
    )
    deleted_at = db.Column(
        db.DateTime, nullable=True, default=None
    )
    def set_password(self, raw_password: str) :
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str):
        return check_password_hash(self.password_hash, raw_password)

    def soft_delete(self):
        self.is_active = False
        self.deleted_at = datetime.now(timezone.utc)

    def to_dict(self):
        return {
            "id" :self.id ,
            "name" : self.name ,
            "email" : self.email,
            "role" : self.role,
            "is_active" : self.is_active ,
            "created_at" : self.created_at.isoformat() if self.created_at else None,
            "updated_at" : self.updated_at.isoformat() if self.updated_at else None,
            "deleted_at" : self.deleted_at.isoformat() if self.deleted_at else None ,
        }