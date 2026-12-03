from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from database import engine
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="SmartStock API",
    description="Multi-Warehouse Inventory Management System",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "Welcome to SmartStock!"}


@app.get("/db-test")
def database_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "success", "message": "MySQL connected!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class Product(BaseModel):
    product_name: str
    sku: str
    barcode: str | None = None
    category: str | None = None
    description: str | None = None
    unit_price: float = 0
    reorder_level: int = 10


@app.post("/products")
def add_product(product: Product):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("""
                    INSERT INTO products
                    (product_name, sku, barcode, category,
                     description, unit_price, reorder_level)
                    VALUES
                    (:name, :sku, :barcode, :category,
                     :description, :price, :reorder)
                """),
                {
                    "name": product.product_name,
                    "sku": product.sku,
                    "barcode": product.barcode,
                    "category": product.category,
                    "description": product.description,
                    "price": product.unit_price,
                    "reorder": product.reorder_level
                }
            )

            product_id = result.lastrowid

        return {
            "message": "Product added successfully",
            "product_id": product_id
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/products")
def get_products():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT * FROM products")
        )
        return [dict(row) for row in result.mappings().all()]


@app.put("/products/{product_id}")
def update_product(product_id: int, product: Product):

    with engine.begin() as connection:
        result = connection.execute(
            text("""
                UPDATE products
                SET product_name = :name,
                    sku = :sku,
                    barcode = :barcode,
                    category = :category,
                    description = :description,
                    unit_price = :price,
                    reorder_level = :reorder
                WHERE product_id = :id
            """),
            {
                "name": product.product_name,
                "sku": product.sku,
                "barcode": product.barcode,
                "category": product.category,
                "description": product.description,
                "price": product.unit_price,
                "reorder": product.reorder_level,
                "id": product_id
            }
        )

        if result.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

    return {"message": "Product updated successfully"}


@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("DELETE FROM products WHERE product_id = :id"),
                {"id": product_id},
            )

            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Product not found")

        return {"message": "Product deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
class Warehouse(BaseModel):
    warehouse_name: str
    location: str


@app.post("/warehouses")
def add_warehouse(warehouse: Warehouse):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("""
                    INSERT INTO warehouses (warehouse_name, location)
                    VALUES (:name, :location)
                """),
                {
                    "name": warehouse.warehouse_name,
                    "location": warehouse.location,
                },
            )

            warehouse_id = result.lastrowid

        return {
            "message": "Warehouse added successfully",
            "warehouse_id": warehouse_id,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/warehouses")
def get_warehouses():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT * FROM warehouses")
            )
            return [dict(row) for row in result.mappings().all()]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/inventory")
def get_inventory():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        p.product_id,
                        p.product_name,
                        p.sku,
                        w.warehouse_name,
                        COALESCE(SUM(sb.remaining_quantity), 0) AS available_stock
                    FROM products p
                    CROSS JOIN warehouses w
                    LEFT JOIN stock_batches sb
                        ON p.product_id = sb.product_id
                        AND w.warehouse_id = sb.warehouse_id
                    GROUP BY
                        p.product_id,
                        p.product_name,
                        p.sku,
                        w.warehouse_name
                    ORDER BY p.product_name
                """)
            )

            return [dict(row) for row in result.mappings().all()]
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
class PurchaseItem(BaseModel):
    product_id: int
    quantity: int
    unit_cost: float


class Purchase(BaseModel):
    vendor_id: int | None = None
    warehouse_id: int
    items: list[PurchaseItem]
@app.post("/purchases")
def create_purchase(purchase: Purchase):
    try:
        total_amount = sum(
            item.quantity * item.unit_cost
            for item in purchase.items
        )

        with engine.begin() as connection:

            result = connection.execute(
                text("""
                    INSERT INTO purchases
                    (vendor_id, warehouse_id, total_amount)
                    VALUES (:vendor_id, :warehouse_id, :total)
                """),
                {
                    "vendor_id": purchase.vendor_id,
                    "warehouse_id": purchase.warehouse_id,
                    "total": total_amount
                }
            )

            purchase_id = result.lastrowid

            for item in purchase.items:

                connection.execute(
                    text("""
                        INSERT INTO purchase_items
                        (purchase_id, product_id, quantity, unit_cost)
                        VALUES (:purchase_id, :product_id, :quantity, :cost)
                    """),
                    {
                        "purchase_id": purchase_id,
                        "product_id": item.product_id,
                        "quantity": item.quantity,
                        "cost": item.unit_cost
                    }
                )

                connection.execute(
                    text("""
                        INSERT INTO stock_batches
                        (product_id, warehouse_id, batch_number,
                         quantity, remaining_quantity, unit_cost)
                        VALUES (:product_id, :warehouse_id, :batch,
                                :quantity, :quantity, :cost)
                    """),
                    {
                        "product_id": item.product_id,
                        "warehouse_id": purchase.warehouse_id,
                        "batch": f"PUR-{purchase_id}-{item.product_id}",
                        "quantity": item.quantity,
                        "cost": item.unit_cost
                    }
                )

                connection.execute(
                    text("""
                        INSERT INTO stock_movements
                        (product_id, warehouse_id, movement_type,
                         quantity, reference_type, notes)
                        VALUES (:product_id, :warehouse_id,
                                'PURCHASE', :quantity, 'PURCHASE',
                                :notes)
                    """),
                    {
                        "product_id": item.product_id,
                        "warehouse_id": purchase.warehouse_id,
                        "quantity": item.quantity,
                        "notes": f"Purchase ID: {purchase_id}"
                    }
                )

        return {
            "message": "Purchase recorded successfully",
            "purchase_id": purchase_id,
            "total_amount": total_amount
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
class SaleItem(BaseModel):
    product_id: int
    quantity: int
    unit_price: float


class Sale(BaseModel):
    customer_id: int | None = None
    warehouse_id: int
    items: list[SaleItem]
@app.post("/sales")
def create_sale(sale: Sale):
    try:
        if not sale.items:
            raise HTTPException(
                status_code=400,
                detail="Sale must contain at least one product"
            )

        total_amount = sum(
            item.quantity * item.unit_price
            for item in sale.items
        )

        with engine.begin() as connection:

            result = connection.execute(
                text("""
                    INSERT INTO sales
                    (customer_id, warehouse_id, total_amount)
                    VALUES (:customer_id, :warehouse_id, :total)
                """),
                {
                    "customer_id": sale.customer_id,
                    "warehouse_id": sale.warehouse_id,
                    "total": total_amount
                }
            )

            sale_id = result.lastrowid

            for item in sale.items:

                if item.quantity <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail="Quantity must be greater than zero"
                    )

                batches = connection.execute(
                    text("""
                        SELECT batch_id, remaining_quantity
                        FROM stock_batches
                        WHERE product_id = :product_id
                        AND warehouse_id = :warehouse_id
                        AND remaining_quantity > 0
                        ORDER BY received_at ASC, batch_id ASC
                        FOR UPDATE
                    """),
                    {
                        "product_id": item.product_id,
                        "warehouse_id": sale.warehouse_id
                    }
                ).mappings().all()

                available_stock = sum(
                    batch["remaining_quantity"]
                    for batch in batches
                )

                if available_stock < item.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient stock for product ID {item.product_id}"
                    )

                connection.execute(
                    text("""
                        INSERT INTO sale_items
                        (sale_id, product_id, quantity, unit_price)
                        VALUES (:sale_id, :product_id, :quantity, :price)
                    """),
                    {
                        "sale_id": sale_id,
                        "product_id": item.product_id,
                        "quantity": item.quantity,
                        "price": item.unit_price
                    }
                )

                remaining_to_sell = item.quantity

                for batch in batches:
                    if remaining_to_sell == 0:
                        break

                    available = batch["remaining_quantity"]
                    quantity_to_deduct = min(
                        available,
                        remaining_to_sell
                    )

                    connection.execute(
                        text("""
                            UPDATE stock_batches
                            SET remaining_quantity =
                                remaining_quantity - :quantity
                            WHERE batch_id = :batch_id
                        """),
                        {
                            "quantity": quantity_to_deduct,
                            "batch_id": batch["batch_id"]
                        }
                    )

                    connection.execute(
                        text("""
                            INSERT INTO stock_movements
                            (product_id, warehouse_id, batch_id,
                             movement_type, quantity,
                             reference_type, notes)
                            VALUES (:product_id, :warehouse_id,
                                    :batch_id, 'SALE', :quantity,
                                    'SALE', :notes)
                        """),
                        {
                            "product_id": item.product_id,
                            "warehouse_id": sale.warehouse_id,
                            "batch_id": batch["batch_id"],
                            "quantity": quantity_to_deduct,
                            "notes": f"Sale ID: {sale_id}"
                        }
                    )

                    remaining_to_sell -= quantity_to_deduct

        return {
            "message": "Sale recorded successfully",
            "sale_id": sale_id,
            "total_amount": total_amount
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
class TransferItem(BaseModel):
    product_id: int
    quantity: int


class StockTransfer(BaseModel):
    from_warehouse: int
    to_warehouse: int
    items: list[TransferItem]
@app.post("/transfers")
def create_transfer(transfer: StockTransfer):
    try:
        if transfer.from_warehouse == transfer.to_warehouse:
            raise HTTPException(
                status_code=400,
                detail="Source and destination warehouses must be different"
            )

        if not transfer.items:
            raise HTTPException(
                status_code=400,
                detail="Transfer must contain products"
            )

        with engine.begin() as connection:

            result = connection.execute(
                text("""
                    INSERT INTO stock_transfers
                    (from_warehouse, to_warehouse, status)
                    VALUES (:source, :destination, 'Completed')
                """),
                {
                    "source": transfer.from_warehouse,
                    "destination": transfer.to_warehouse
                }
            )

            transfer_id = result.lastrowid

            for item in transfer.items:
                if item.quantity <= 0:
                    raise HTTPException(
                        status_code=400,
                        detail="Quantity must be greater than zero"
                    )

                batches = connection.execute(
                    text("""
                        SELECT batch_id, remaining_quantity,
                               batch_number, unit_cost, expiry_date
                        FROM stock_batches
                        WHERE product_id = :product
                        AND warehouse_id = :warehouse
                        AND remaining_quantity > 0
                        ORDER BY received_at ASC, batch_id ASC
                        FOR UPDATE
                    """),
                    {
                        "product": item.product_id,
                        "warehouse": transfer.from_warehouse
                    }
                ).mappings().all()

                available = sum(
                    batch["remaining_quantity"] for batch in batches
                )

                if available < item.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient stock for product {item.product_id}"
                    )

                remaining = item.quantity

                for batch in batches:
                    if remaining == 0:
                        break

                    qty = min(batch["remaining_quantity"], remaining)

                    connection.execute(
                        text("""
                            UPDATE stock_batches
                            SET remaining_quantity = remaining_quantity - :qty
                            WHERE batch_id = :batch
                        """),
                        {"qty": qty, "batch": batch["batch_id"]}
                    )

                    connection.execute(
                        text("""
                            INSERT INTO stock_batches
                            (product_id, warehouse_id, batch_number,
                             quantity, remaining_quantity, unit_cost,
                             expiry_date)
                            VALUES (:product, :warehouse, :batch_number,
                                    :qty, :qty, :cost, :expiry)
                        """),
                        {
                            "product": item.product_id,
                            "warehouse": transfer.to_warehouse,
                            "batch_number": batch["batch_number"],
                            "qty": qty,
                            "cost": batch["unit_cost"],
                            "expiry": batch["expiry_date"]
                        }
                    )

                    connection.execute(
                        text("""
                            INSERT INTO stock_movements
                            (product_id, warehouse_id, batch_id,
                             movement_type, quantity, reference_type, notes)
                            VALUES (:product, :warehouse, :batch,
                                    'TRANSFER_OUT', :qty, 'TRANSFER', :notes)
                        """),
                        {
                            "product": item.product_id,
                            "warehouse": transfer.from_warehouse,
                            "batch": batch["batch_id"],
                            "qty": qty,
                            "notes": f"Transfer ID: {transfer_id}"
                        }
                    )

                    connection.execute(
                        text("""
                            INSERT INTO stock_movements
                            (product_id, warehouse_id, movement_type,
                             quantity, reference_type, notes)
                            VALUES (:product, :warehouse,
                                    'TRANSFER_IN', :qty, 'TRANSFER', :notes)
                        """),
                        {
                            "product": item.product_id,
                            "warehouse": transfer.to_warehouse,
                            "qty": qty,
                            "notes": f"Transfer ID: {transfer_id}"
                        }
                    )

                    remaining -= qty

        return {
            "message": "Stock transferred successfully",
            "transfer_id": transfer_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
class Vendor(BaseModel):
    vendor_name: str
    contact_person: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


@app.post("/vendors")
def add_vendor(vendor: Vendor):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("""
                    INSERT INTO vendors
                    (vendor_name, contact_person, phone, email, address)
                    VALUES (:name, :person, :phone, :email, :address)
                """),
                {
                    "name": vendor.vendor_name,
                    "person": vendor.contact_person,
                    "phone": vendor.phone,
                    "email": vendor.email,
                    "address": vendor.address
                }
            )

        return {
            "message": "Vendor added successfully",
            "vendor_id": result.lastrowid
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/vendors")
def get_vendors():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT * FROM vendors"))
        return [dict(row) for row in result.mappings().all()]
class Customer(BaseModel):
    customer_name: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None


@app.post("/customers")
def add_customer(customer: Customer):
    try:
        with engine.begin() as connection:
            result = connection.execute(
                text("""
                    INSERT INTO customers
                    (customer_name, phone, email, address)
                    VALUES (:name, :phone, :email, :address)
                """),
                {
                    "name": customer.customer_name,
                    "phone": customer.phone,
                    "email": customer.email,
                    "address": customer.address
                }
            )

            customer_id = result.lastrowid

        return {
            "message": "Customer added successfully",
            "customer_id": customer_id
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/customers")
def get_customers():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT * FROM customers")
        )
        return [dict(row) for row in result.mappings().all()]
class DamagedStock(BaseModel):
    product_id: int
    warehouse_id: int
    batch_id: int | None = None
    quantity: int
    reason: str


@app.post("/damaged-stock")
def report_damaged_stock(damage: DamagedStock):
    try:
        if damage.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Quantity must be greater than zero"
            )

        with engine.begin() as connection:

            if damage.batch_id is not None:
                batch = connection.execute(
                    text("""
                        SELECT remaining_quantity
                        FROM stock_batches
                        WHERE batch_id = :batch_id
                        AND product_id = :product_id
                        AND warehouse_id = :warehouse_id
                        FOR UPDATE
                    """),
                    {
                        "batch_id": damage.batch_id,
                        "product_id": damage.product_id,
                        "warehouse_id": damage.warehouse_id
                    }
                ).mappings().first()

                if not batch or batch["remaining_quantity"] < damage.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid batch or insufficient stock"
                    )

                connection.execute(
                    text("""
                        UPDATE stock_batches
                        SET remaining_quantity =
                            remaining_quantity - :quantity
                        WHERE batch_id = :batch_id
                    """),
                    {
                        "quantity": damage.quantity,
                        "batch_id": damage.batch_id
                    }
                )

            else:
                batches = connection.execute(
                    text("""
                        SELECT batch_id, remaining_quantity
                        FROM stock_batches
                        WHERE product_id = :product_id
                        AND warehouse_id = :warehouse_id
                        AND remaining_quantity > 0
                        ORDER BY received_at ASC, batch_id ASC
                        FOR UPDATE
                    """),
                    {
                        "product_id": damage.product_id,
                        "warehouse_id": damage.warehouse_id
                    }
                ).mappings().all()

                available = sum(
                    batch["remaining_quantity"] for batch in batches
                )

                if available < damage.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail="Insufficient stock"
                    )

                remaining = damage.quantity

                for batch in batches:
                    if remaining == 0:
                        break

                    qty = min(batch["remaining_quantity"], remaining)

                    connection.execute(
                        text("""
                            UPDATE stock_batches
                            SET remaining_quantity =
                                remaining_quantity - :qty
                            WHERE batch_id = :batch_id
                        """),
                        {
                            "qty": qty,
                            "batch_id": batch["batch_id"]
                        }
                    )

                    remaining -= qty

            result = connection.execute(
                text("""
                    INSERT INTO damaged_stock
                    (product_id, warehouse_id, batch_id, quantity, reason)
                    VALUES (:product, :warehouse, :batch, :quantity, :reason)
                """),
                {
                    "product": damage.product_id,
                    "warehouse": damage.warehouse_id,
                    "batch": damage.batch_id,
                    "quantity": damage.quantity,
                    "reason": damage.reason
                }
            )

            damage_id = result.lastrowid

            connection.execute(
                text("""
                    INSERT INTO stock_movements
                    (product_id, warehouse_id, batch_id,
                     movement_type, quantity, reference_type, notes)
                    VALUES (:product, :warehouse, :batch,
                            'DAMAGE', :quantity, 'DAMAGE', :notes)
                """),
                {
                    "product": damage.product_id,
                    "warehouse": damage.warehouse_id,
                    "batch": damage.batch_id,
                    "quantity": damage.quantity,
                    "notes": damage.reason
                }
            )

        return {
            "message": "Damaged stock recorded successfully",
            "damage_id": damage_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/damaged-stock")
def get_damaged_stock():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT * FROM damaged_stock")
        )
        return [dict(row) for row in result.mappings().all()]
class StockAdjustment(BaseModel):
    product_id: int
    warehouse_id: int
    quantity_change: int
    reason: str


@app.post("/stock-adjustments")
def adjust_stock(adjustment: StockAdjustment):
    try:
        if adjustment.quantity_change == 0:
            raise HTTPException(
                status_code=400,
                detail="Adjustment quantity cannot be zero"
            )

        with engine.begin() as connection:

            if adjustment.quantity_change < 0:
                batches = connection.execute(
                    text("""
                        SELECT batch_id, remaining_quantity
                        FROM stock_batches
                        WHERE product_id = :product
                        AND warehouse_id = :warehouse
                        AND remaining_quantity > 0
                        ORDER BY received_at ASC, batch_id ASC
                        FOR UPDATE
                    """),
                    {
                        "product": adjustment.product_id,
                        "warehouse": adjustment.warehouse_id
                    }
                ).mappings().all()

                available = sum(
                    batch["remaining_quantity"] for batch in batches
                )

                required = abs(adjustment.quantity_change)

                if available < required:
                    raise HTTPException(
                        status_code=400,
                        detail="Insufficient stock for adjustment"
                    )

                remaining = required

                for batch in batches:
                    if remaining == 0:
                        break

                    qty = min(batch["remaining_quantity"], remaining)

                    connection.execute(
                        text("""
                            UPDATE stock_batches
                            SET remaining_quantity =
                                remaining_quantity - :qty
                            WHERE batch_id = :batch_id
                        """),
                        {
                            "qty": qty,
                            "batch_id": batch["batch_id"]
                        }
                    )

                    remaining -= qty

            else:
                connection.execute(
                    text("""
                        INSERT INTO stock_batches
                        (product_id, warehouse_id, batch_number,
                         quantity, remaining_quantity, unit_cost)
                        VALUES (:product, :warehouse, :batch,
                                :quantity, :quantity, 0)
                    """),
                    {
                        "product": adjustment.product_id,
                        "warehouse": adjustment.warehouse_id,
                        "batch": f"ADJ-{adjustment.product_id}-{adjustment.warehouse_id}",
                        "quantity": adjustment.quantity_change
                    }
                )

            result = connection.execute(
                text("""
                    INSERT INTO stock_adjustments
                    (product_id, warehouse_id, quantity_change, reason)
                    VALUES (:product, :warehouse, :quantity, :reason)
                """),
                {
                    "product": adjustment.product_id,
                    "warehouse": adjustment.warehouse_id,
                    "quantity": adjustment.quantity_change,
                    "reason": adjustment.reason
                }
            )

            adjustment_id = result.lastrowid

            connection.execute(
                text("""
                    INSERT INTO stock_movements
                    (product_id, warehouse_id, movement_type,
                     quantity, reference_type, notes)
                    VALUES (:product, :warehouse, 'ADJUSTMENT',
                            :quantity, 'ADJUSTMENT', :notes)
                """),
                {
                    "product": adjustment.product_id,
                    "warehouse": adjustment.warehouse_id,
                    "quantity": adjustment.quantity_change,
                    "notes": adjustment.reason
                }
            )

        return {
            "message": "Stock adjusted successfully",
            "adjustment_id": adjustment_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/stock-adjustments")
def get_stock_adjustments():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT * FROM stock_adjustments")
        )
        return [dict(row) for row in result.mappings().all()]
@app.get("/low-stock")
def get_low_stock():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        p.product_id,
                        p.product_name,
                        p.sku,
                        w.warehouse_id,
                        w.warehouse_name,
                        p.reorder_level,
                        COALESCE(SUM(sb.remaining_quantity), 0)
                            AS available_stock
                    FROM products p
                    CROSS JOIN warehouses w
                    LEFT JOIN stock_batches sb
                        ON p.product_id = sb.product_id
                        AND w.warehouse_id = sb.warehouse_id
                    GROUP BY
                        p.product_id,
                        p.product_name,
                        p.sku,
                        w.warehouse_id,
                        w.warehouse_name,
                        p.reorder_level
                    HAVING available_stock <= p.reorder_level
                    ORDER BY available_stock ASC
                """)
            )

            return [dict(row) for row in result.mappings().all()]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))    
@app.get("/transactions")
def get_transactions():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        sm.movement_id,
                        p.product_name,
                        p.sku,
                        w.warehouse_name,
                        sm.movement_type,
                        sm.quantity,
                        sm.reference_type,
                        sm.notes,
                        sm.created_at
                    FROM stock_movements sm
                    JOIN products p
                        ON sm.product_id = p.product_id
                    JOIN warehouses w
                        ON sm.warehouse_id = w.warehouse_id
                    ORDER BY sm.created_at DESC
                """)
            )

            return [
                dict(row)
                for row in result.mappings().all()
            ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.get("/reports/summary")
def get_report_summary():
    try:
        with engine.connect() as connection:

            total_products = connection.execute(
                text("SELECT COUNT(*) FROM products")
            ).scalar()

            total_warehouses = connection.execute(
                text("SELECT COUNT(*) FROM warehouses")
            ).scalar()

            total_stock = connection.execute(
                text("SELECT COALESCE(SUM(remaining_quantity), 0) FROM stock_batches")
            ).scalar()

            total_purchases = connection.execute(
                text("SELECT COALESCE(SUM(total_amount), 0) FROM purchases")
            ).scalar()

            total_sales = connection.execute(
                text("SELECT COALESCE(SUM(total_amount), 0) FROM sales")
            ).scalar()

            damaged_quantity = connection.execute(
                text("SELECT COALESCE(SUM(quantity), 0) FROM damaged_stock")
            ).scalar()

            low_stock_count = connection.execute(
                text("""
                    SELECT COUNT(*) FROM (
                        SELECT p.product_id, w.warehouse_id
                        FROM products p
                        CROSS JOIN warehouses w
                        LEFT JOIN stock_batches sb
                            ON p.product_id = sb.product_id
                            AND w.warehouse_id = sb.warehouse_id
                        GROUP BY p.product_id, w.warehouse_id,
                                 p.reorder_level
                        HAVING COALESCE(SUM(sb.remaining_quantity), 0)
                               <= p.reorder_level
                    ) AS low_stock
                """)
            ).scalar()

        return {
            "total_products": total_products,
            "total_warehouses": total_warehouses,
            "total_available_stock": total_stock,
            "total_purchase_amount": float(total_purchases),
            "total_sales_amount": float(total_sales),
            "total_damaged_quantity": damaged_quantity,
            "low_stock_products": low_stock_count
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))