from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=List[ProductResponse], summary="List all products")
def list_products(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Max products to retrieve"),
    category: Optional[str] = Query(None, description="Filter by product category"),
    search: Optional[str] = Query(None, description="Search by name or SKU"),
    db: Session = Depends(get_db),
):
    """
    Retrieves all retail products registered in the inventory catalog.
    Supports filtering by category and full-text substring search on SKU and name.
    """
    query = db.query(Product)
    if category:
        query = query.filter(Product.category.ilike(f"%{category}%"))
    if search:
        query = query.filter(
            (Product.name.ilike(f"%{search}%")) | (Product.sku.ilike(f"%{search}%"))
        )
    return query.offset(skip).limit(limit).all()


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED, summary="Create a new product")
def create_product(product_in: ProductCreate, db: Session = Depends(get_db)):
    """
    Registers a new product with its SKU, expected COCO detection class,
    unit price, standard capacity, and minimum threshold.
    """
    existing = db.query(Product).filter(Product.sku == product_in.sku.strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product with SKU '{product_in.sku}' already exists in database.",
        )

    product = Product(
        sku=product_in.sku.strip(),
        name=product_in.name.strip(),
        category=product_in.category.strip() if product_in.category else "General Retail",
        price=product_in.price,
        expected_coco_class=product_in.expected_coco_class.strip().lower(),
        min_threshold=product_in.min_threshold,
        max_capacity=product_in.max_capacity,
        standard_stock=product_in.max_capacity,
        low_stock_threshold=product_in.min_threshold,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.get("/{product_id}", response_model=ProductResponse, summary="Get product by ID")
def get_product(product_id: int, db: Session = Depends(get_db)):
    """
    Retrieves full details for a specific product by its internal primary key.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )
    return product


@router.put("/{product_id}", response_model=ProductResponse, summary="Update product details")
def update_product(product_id: int, product_in: ProductUpdate, db: Session = Depends(get_db)):
    """
    Updates mutable product parameters (price, category, thresholds, or expected class).
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    update_data = product_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "max_capacity":
            product.max_capacity = value
            product.standard_stock = value
        elif field == "min_threshold":
            product.min_threshold = value
            product.low_stock_threshold = value
        elif field == "expected_coco_class" and value:
            product.expected_coco_class = value.strip().lower()
        else:
            setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a product")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """
    Removes a product from the catalog.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found.",
        )

    db.delete(product)
    db.commit()
    return None
