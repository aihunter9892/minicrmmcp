"""Holiday 2026 wholesale book. Loaded once when the database is empty."""

from datetime import date, datetime

from sqlalchemy.orm import Session

from app.models import (
    Category,
    Client,
    ClientType,
    Deal,
    Product,
    Sale,
    SaleItem,
    SaleStatus,
    Stage,
    Temperature,
)


def seed(db: Session) -> None:
    products = [
        Product(sku="WD-TRN", name="Maple Freight Train", category=Category.wooden, age_range="3-5", unit_price=42, stock=180, description="Eight-piece beech train with magnetic couplers."),
        Product(sku="WD-BLK", name="Cedar Block Town", category=Category.wooden, age_range="3-5", unit_price=36, stock=240, description="Forty-two blocks, painted roofs, fits a standard shelf."),
        Product(sku="PL-DINO", name="Moss the Brontosaurus", category=Category.plush, age_range="0-2", unit_price=24, stock=320, description="Recycled-fill plush, embroidered eyes, machine washable."),
        Product(sku="PL-PNDA", name="Pocket Pal Panda", category=Category.plush, age_range="0-2", unit_price=14, stock=500, description="Counter plush sized for gift-with-purchase baskets."),
        Product(sku="ST-CIRC", name="Circuit City Junior", category=Category.stem, age_range="6-8", unit_price=58, stock=90, description="Snap circuits that light a cardboard city block."),
        Product(sku="ST-GEAR", name="Gear Garden Kit", category=Category.stem, age_range="6-8", unit_price=46, stock=110, description="Classroom kit: gears, axles, and a teacher card."),
        Product(sku="OD-BUB", name="Bubble Cannon XL", category=Category.outdoor, age_range="3-5", unit_price=22, stock=260, description="Hand crank, no batteries, refill bottle included."),
        Product(sku="DL-HSE", name="Willow Dollhouse", category=Category.dolls, age_range="6-8", unit_price=89, stock=40, description="Four-room wooden house, furniture sold separate."),
        Product(sku="VH-RMP", name="Rally Ramp Set", category=Category.vehicles, age_range="3-5", unit_price=31, stock=150, description="Two cars and a fold-flat ramp for a shop endcap."),
        Product(sku="GM-MZE", name="Lantern Maze Puzzle", category=Category.games, age_range="9-12", unit_price=19, stock=200, description="Sliding maze, ten minutes, no screen."),
    ]
    db.add_all(products)
    db.flush()
    by_sku = {product.sku: product for product in products}

    clients = [
        Client(name="Mara Ellison", company="Tiny Tots Boutique", email="mara@tinytots.example", phone="(512) 555-0148", city="Austin", client_type=ClientType.boutique, temperature=Temperature.hot, notes="Wants the holiday plush wall filled before Dec 12. Pays net 15.", created_at=datetime(2026, 9, 4, 10, 0), updated_at=datetime(2026, 11, 28, 16, 0)),
        Client(name="Devon Park", company="KidZone Retail", email="devon@kidzone.example", phone="(312) 555-0194", city="Chicago", client_type=ClientType.retailer, temperature=Temperature.warm, notes="Six stores. Wooden core is the reorder. Race-car promo went to another vendor.", created_at=datetime(2026, 8, 12, 11, 0), updated_at=datetime(2026, 11, 20, 9, 30)),
        Client(name="Priya Shah", company="Sunny Steps Daycare", email="priya@sunnysteps.example", phone="(206) 555-0172", city="Seattle", client_type=ClientType.daycare, temperature=Temperature.hot, notes="Four classrooms. Needs STEM kits in before winter break. PO ready once freight is confirmed.", created_at=datetime(2026, 10, 2, 14, 15), updated_at=datetime(2026, 11, 30, 11, 0)),
        Client(name="Luis Ortega", company="Block & Banner", email="luis@blockandbanner.example", phone="(303) 555-0119", city="Denver", client_type=ClientType.online, temperature=Temperature.cold, notes="Site relaunch slipped to February. Last sample order was cancelled.", created_at=datetime(2026, 7, 19, 9, 0), updated_at=datetime(2026, 11, 8, 13, 0)),
        Client(name="Helen Cho", company="Northwind Department Store", email="helen.cho@northwind.example", phone="(612) 555-0166", city="Minneapolis", client_type=ClientType.department, temperature=Temperature.hot, notes="Holiday endcap on the toy floor. Buyer wants a decision this week.", created_at=datetime(2026, 9, 15, 15, 45), updated_at=datetime(2026, 12, 1, 8, 30)),
        Client(name="Sam Okonkwo", company="Grandma's Attic Gifts", email="sam@grandmasattic.example", phone="(503) 555-0188", city="Portland", client_type=ClientType.boutique, temperature=Temperature.cold, notes="Asked for a catalog in August. No reply to the October check-in.", created_at=datetime(2026, 8, 2, 12, 0), updated_at=datetime(2026, 10, 3, 10, 0)),
        Client(name="Riley Chen", company="Play Yard Outdoors", email="riley@playyard.example", phone="(619) 555-0133", city="San Diego", client_type=ClientType.retailer, temperature=Temperature.hot, notes="Bubble cannons are a summer prebook, but the feature display can still ship in December.", created_at=datetime(2026, 6, 21, 17, 0), updated_at=datetime(2026, 11, 29, 15, 10)),
        Client(name="Nina Alvarez", company="Little Lantern Learning", email="nina@littlelantern.example", phone="(617) 555-0104", city="Boston", client_type=ClientType.daycare, temperature=Temperature.warm, notes="Infant room reorder landed in November. Ask about a spring dollhouse only after the new year.", created_at=datetime(2026, 5, 11, 9, 20), updated_at=datetime(2026, 11, 21, 12, 0)),
    ]
    db.add_all(clients)
    db.flush()
    by_company = {client.company: client for client in clients}

    def deal(company: str, title: str, stage: Stage, temperature: Temperature, value: float, close: date | None, notes: str, created: datetime) -> Deal:
        row = Deal(
            client_id=by_company[company].id,
            title=title,
            stage=stage,
            temperature=temperature,
            value=value,
            expected_close=close,
            notes=notes,
            created_at=created,
            updated_at=created,
        )
        db.add(row)
        return row

    holiday_plush = deal("Tiny Tots Boutique", "Holiday plush wall", Stage.negotiation, Temperature.hot, 4800, date(2026, 12, 12), "24 Moss, 80 Pocket Pals, plus a backup carton.", datetime(2026, 11, 2, 10, 0))
    deal("Tiny Tots Boutique", "Valentine pocket pals", Stage.qualified, Temperature.warm, 1600, date(2027, 1, 15), "Second drop if the holiday wall sells through.", datetime(2026, 11, 18, 11, 0))
    deal("KidZone Retail", "Q1 wooden core", Stage.proposal, Temperature.warm, 9200, date(2026, 12, 18), "Train and block town for six doors. Quote sent Nov 20.", datetime(2026, 11, 10, 9, 0))
    deal("Sunny Steps Daycare", "Classroom STEM kits", Stage.negotiation, Temperature.hot, 7400, date(2026, 12, 8), "Circuit City and Gear Garden, one set per classroom plus a spare.", datetime(2026, 11, 6, 13, 30))
    deal("Block & Banner", "Relaunch assortment", Stage.lead, Temperature.cold, 3500, date(2027, 2, 1), "Waiting on their new product page. Do not chase before January.", datetime(2026, 10, 14, 16, 0))
    deal("Northwind Department Store", "Holiday toy endcap", Stage.proposal, Temperature.hot, 15000, date(2026, 12, 6), "Mix of train, dollhouse, and maze. Floor plan due this week.", datetime(2026, 11, 12, 8, 40))
    deal("Grandma's Attic Gifts", "Counter gift toys", Stage.lead, Temperature.cold, 900, date(2027, 3, 1), "Small boutique. Catalog only. No buyer reply.", datetime(2026, 8, 20, 12, 0))
    deal("Play Yard Outdoors", "Summer bubble prebook", Stage.qualified, Temperature.warm, 6100, date(2027, 1, 20), "Hold the big buy until January. Feature qty is a separate deal.", datetime(2026, 10, 28, 15, 0))
    lantern = deal("Little Lantern Learning", "Infant soft-toy refill", Stage.won, Temperature.hot, 2800, date(2026, 11, 20), "Won. Order PC-1042 shipped and delivered.", datetime(2026, 11, 1, 9, 0))
    deal("KidZone Retail", "Race car promo", Stage.lost, Temperature.cold, 2200, date(2026, 11, 1), "Lost on price to a licensed brand.", datetime(2026, 10, 5, 14, 0))
    deal("Play Yard Outdoors", "Bubble cannon feature", Stage.negotiation, Temperature.hot, 4300, date(2026, 12, 14), "Forty cannons for the front table if freight hits Dec 14.", datetime(2026, 11, 22, 10, 20))
    db.flush()

    def add_sale(number: str, company: str, status: SaleStatus, when: datetime, lines: list[tuple[str, int]], notes: str, deal_row: Deal | None = None) -> None:
        client = by_company[company]
        sale = Sale(
            order_number=number,
            client_id=client.id,
            deal_id=deal_row.id if deal_row else None,
            status=status,
            notes=notes,
            order_date=when,
        )
        db.add(sale)
        db.flush()
        for sku, quantity in lines:
            product = by_sku[sku]
            db.add(SaleItem(sale_id=sale.id, product_id=product.id, quantity=quantity, unit_price=product.unit_price))

    add_sale("PC-1041", "Northwind Department Store", SaleStatus.shipped, datetime(2026, 11, 12, 9, 0), [("WD-TRN", 20), ("WD-BLK", 16)], "Floor samples ahead of the endcap decision.")
    add_sale("PC-1042", "Little Lantern Learning", SaleStatus.delivered, datetime(2026, 11, 20, 11, 30), [("PL-DINO", 36), ("PL-PNDA", 80)], "Infant room refill tied to the won deal.", lantern)
    add_sale("PC-1043", "Tiny Tots Boutique", SaleStatus.packed, datetime(2026, 11, 28, 15, 0), [("PL-DINO", 12), ("PL-PNDA", 24)], "Bridge order while the holiday wall quote is still open.")
    add_sale("PC-1044", "Sunny Steps Daycare", SaleStatus.pending, datetime(2026, 12, 1, 8, 15), [("ST-CIRC", 4), ("ST-GEAR", 4)], "Sample kits for the director before the classroom PO.")
    add_sale("PC-1045", "Play Yard Outdoors", SaleStatus.delivered, datetime(2026, 10, 30, 13, 0), [("OD-BUB", 18)], "Last summer's leftover feature. Paid.")
    add_sale("PC-1046", "Block & Banner", SaleStatus.cancelled, datetime(2026, 11, 8, 12, 0), [("GM-MZE", 10), ("VH-RMP", 6)], "Cancelled when the site relaunch slipped.")
