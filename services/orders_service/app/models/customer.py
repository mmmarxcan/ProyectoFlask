from datetime import datetime, timezone
from app.extensions import db

class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer , primary_key=True)
    name = db.Column(db.String(100), nullable= False)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    address = db.Column(db.String(255), nullable=True, default=None)
    notes = db.Column(db.Text , nullable=True, default=None)
    created_at = db.Column(
        db.DateTime, nullable=False, 
        default=lambda:datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime, nullable= False,
        default=lambda: datetime.now(timezone.utc),
        onupdate= lambda: datetime.now(timezone.utc)
        
    )
    deleted_at = db.Column(db.DateTime, nullable= True, default=None)

    def soft_delete(self):
        self.deleted_at = datetime.now(timezone.utc)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "deleted_at": self.deleted_at.isoformat() if self.deleted_at else None,
        }