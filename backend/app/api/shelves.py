from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.shelf import Shelf
from app.schemas.shelf import ShelfCreate, ShelfUpdate, ShelfResponse

router = APIRouter(prefix="/shelves", tags=["Shelf Management"])


@router.get("", response_model=List[ShelfResponse], summary="List all monitored shelves")
def list_shelves(db: Session = Depends(get_db)):
    shelves = db.query(Shelf).all()
    return shelves


@router.post("", response_model=ShelfResponse, status_code=status.HTTP_201_CREATED, summary="Register a new shelf")
def create_shelf(shelf_in: ShelfCreate, db: Session = Depends(get_db)):
    existing = db.query(Shelf).filter(Shelf.shelf_code == shelf_in.shelf_code).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Shelf '{shelf_in.shelf_code}' already exists.")

    shelf = Shelf(**shelf_in.model_dump())
    db.add(shelf)
    db.commit()
    db.refresh(shelf)
    return shelf


@router.get("/{shelf_code}", response_model=ShelfResponse, summary="Get shelf status by code")
def get_shelf(shelf_code: str, db: Session = Depends(get_db)):
    shelf = db.query(Shelf).filter(Shelf.shelf_code == shelf_code).first()
    if not shelf:
        raise HTTPException(status_code=404, detail="Shelf not found.")
    return shelf


@router.put("/{shelf_code}", response_model=ShelfResponse, summary="Update shelf configuration")
def update_shelf(shelf_code: str, shelf_in: ShelfUpdate, db: Session = Depends(get_db)):
    shelf = db.query(Shelf).filter(Shelf.shelf_code == shelf_code).first()
    if not shelf:
        raise HTTPException(status_code=404, detail="Shelf not found.")

    update_data = shelf_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(shelf, field, value)

    db.commit()
    db.refresh(shelf)
    return shelf


@router.delete("/{shelf_code}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove a shelf")
def delete_shelf(shelf_code: str, db: Session = Depends(get_db)):
    shelf = db.query(Shelf).filter(Shelf.shelf_code == shelf_code).first()
    if not shelf:
        raise HTTPException(status_code=404, detail="Shelf not found.")

    db.delete(shelf)
    db.commit()
    return None
