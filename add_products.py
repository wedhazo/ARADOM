"""Add comprehensive sample products to each category."""
from app.db import create_engine_and_session, Base, get_session
from app.models import Product
from app.config import load_config

# Comprehensive products for each category
PRODUCTS = [
    # === ANTIBIOTICS (10 products) ===
    {"sku": "AMOX500", "name": "Amoxicillin 500mg", "category": "Antibiotics", "price": 85.00, "description": "Broad-spectrum antibiotic for bacterial infections. Take 3 times daily.", "requires_prescription": True},
    {"sku": "AZITH250", "name": "Azithromycin 250mg", "category": "Antibiotics", "price": 120.00, "description": "Z-pack antibiotic. 3-day course for respiratory infections.", "requires_prescription": True},
    {"sku": "CIPRO500", "name": "Ciprofloxacin 500mg", "category": "Antibiotics", "price": 95.00, "description": "For urinary tract and respiratory infections.", "requires_prescription": True},
    {"sku": "METRO400", "name": "Metronidazole 400mg", "category": "Antibiotics", "price": 55.00, "description": "For bacterial and parasitic infections.", "requires_prescription": True},
    {"sku": "DOXY100", "name": "Doxycycline 100mg", "category": "Antibiotics", "price": 75.00, "description": "For skin, respiratory, and urinary infections.", "requires_prescription": True},
    {"sku": "CEPH500", "name": "Cephalexin 500mg", "category": "Antibiotics", "price": 90.00, "description": "First-generation cephalosporin antibiotic.", "requires_prescription": True},
    {"sku": "ERYT500", "name": "Erythromycin 500mg", "category": "Antibiotics", "price": 65.00, "description": "Macrolide antibiotic for respiratory infections.", "requires_prescription": True},
    {"sku": "AUGM625", "name": "Augmentin 625mg", "category": "Antibiotics", "price": 150.00, "description": "Amoxicillin + Clavulanic acid combination.", "requires_prescription": True},
    {"sku": "CEFX200", "name": "Cefixime 200mg", "category": "Antibiotics", "price": 110.00, "description": "Third-generation cephalosporin.", "requires_prescription": True},
    {"sku": "CLARI500", "name": "Clarithromycin 500mg", "category": "Antibiotics", "price": 130.00, "description": "For H. pylori and respiratory infections.", "requires_prescription": True},
    
    # === PAIN RELIEF (10 products) ===
    {"sku": "PARA500", "name": "Paracetamol 500mg", "category": "Pain Relief", "price": 25.00, "description": "For headache, fever, and mild pain. Safe for most people.", "requires_prescription": False},
    {"sku": "IBU400", "name": "Ibuprofen 400mg", "category": "Pain Relief", "price": 35.00, "description": "Anti-inflammatory for pain and swelling. Take with food.", "requires_prescription": False},
    {"sku": "ASP100", "name": "Aspirin 100mg", "category": "Pain Relief", "price": 20.00, "description": "Pain relief and heart protection.", "requires_prescription": False},
    {"sku": "DICLO50", "name": "Diclofenac 50mg", "category": "Pain Relief", "price": 45.00, "description": "Strong anti-inflammatory for joint and muscle pain.", "requires_prescription": True},
    {"sku": "TRAM50", "name": "Tramadol 50mg", "category": "Pain Relief", "price": 80.00, "description": "For moderate to severe pain.", "requires_prescription": True},
    {"sku": "NAPRO500", "name": "Naproxen 500mg", "category": "Pain Relief", "price": 50.00, "description": "Long-lasting anti-inflammatory pain relief.", "requires_prescription": False},
    {"sku": "MELOX15", "name": "Meloxicam 15mg", "category": "Pain Relief", "price": 55.00, "description": "Once-daily anti-inflammatory.", "requires_prescription": True},
    {"sku": "PARACOD", "name": "Paracetamol + Codeine", "category": "Pain Relief", "price": 65.00, "description": "Strong pain relief combination.", "requires_prescription": True},
    {"sku": "VOLTGEL", "name": "Voltaren Gel 50g", "category": "Pain Relief", "price": 120.00, "description": "Topical pain relief for muscles and joints.", "requires_prescription": False},
    {"sku": "MUSCREL", "name": "Muscle Relaxant", "category": "Pain Relief", "price": 70.00, "description": "For muscle spasms and tension.", "requires_prescription": True},
    
    # === COLD & FLU (10 products) ===
    {"sku": "VICK", "name": "Vicks VapoRub 50g", "category": "Cold & Flu", "price": 75.00, "description": "Topical relief for cough and congestion.", "requires_prescription": False},
    {"sku": "COLD-C", "name": "Cold & Flu Capsules", "category": "Cold & Flu", "price": 40.00, "description": "Multi-symptom relief: fever, congestion, headache.", "requires_prescription": False},
    {"sku": "COUGH-S", "name": "Cough Syrup 100ml", "category": "Cold & Flu", "price": 65.00, "description": "Soothing relief for dry and wet cough.", "requires_prescription": False},
    {"sku": "VITC1000", "name": "Vitamin C 1000mg", "category": "Cold & Flu", "price": 55.00, "description": "Immune booster. Take daily during cold season.", "requires_prescription": False},
    {"sku": "DECONG", "name": "Decongestant Tablets", "category": "Cold & Flu", "price": 35.00, "description": "Clears nasal and sinus congestion.", "requires_prescription": False},
    {"sku": "NASALSP", "name": "Nasal Spray 15ml", "category": "Cold & Flu", "price": 85.00, "description": "Instant relief from blocked nose.", "requires_prescription": False},
    {"sku": "THROAT", "name": "Throat Lozenges (20)", "category": "Cold & Flu", "price": 45.00, "description": "Soothes sore throat and cough.", "requires_prescription": False},
    {"sku": "SINUST", "name": "Sinus Relief Tablets", "category": "Cold & Flu", "price": 50.00, "description": "For sinus pressure and headache.", "requires_prescription": False},
    {"sku": "MUCOLYT", "name": "Mucolytic Syrup 100ml", "category": "Cold & Flu", "price": 70.00, "description": "Breaks down mucus for easier breathing.", "requires_prescription": False},
    {"sku": "ANTIHIST", "name": "Antihistamine Tablets", "category": "Cold & Flu", "price": 40.00, "description": "For runny nose and sneezing.", "requires_prescription": False},
    
    # === DIGESTIVE (10 products) ===
    {"sku": "OMEP20", "name": "Omeprazole 20mg", "category": "Digestive", "price": 80.00, "description": "Reduces stomach acid. For ulcers and GERD.", "requires_prescription": True},
    {"sku": "ANTAC", "name": "Antacid Tablets (30)", "category": "Digestive", "price": 30.00, "description": "Fast relief from heartburn and indigestion.", "requires_prescription": False},
    {"sku": "ORS", "name": "ORS Sachets (10 pack)", "category": "Digestive", "price": 50.00, "description": "Oral rehydration for diarrhea.", "requires_prescription": False},
    {"sku": "LOPE2", "name": "Loperamide 2mg", "category": "Digestive", "price": 35.00, "description": "Stops diarrhea quickly.", "requires_prescription": False},
    {"sku": "RANT150", "name": "Ranitidine 150mg", "category": "Digestive", "price": 45.00, "description": "For acid reflux and stomach ulcers.", "requires_prescription": False},
    {"sku": "PROBIO", "name": "Probiotic Capsules (30)", "category": "Digestive", "price": 180.00, "description": "Healthy gut bacteria supplement.", "requires_prescription": False},
    {"sku": "LAXA", "name": "Laxative Tablets (20)", "category": "Digestive", "price": 40.00, "description": "Gentle relief from constipation.", "requires_prescription": False},
    {"sku": "BUSCO", "name": "Buscopan 10mg", "category": "Digestive", "price": 60.00, "description": "For stomach cramps and spasms.", "requires_prescription": False},
    {"sku": "ENOS", "name": "Eno Fruit Salt", "category": "Digestive", "price": 25.00, "description": "Fast relief from acidity.", "requires_prescription": False},
    {"sku": "METO10", "name": "Metoclopramide 10mg", "category": "Digestive", "price": 50.00, "description": "For nausea and vomiting.", "requires_prescription": True},
    
    # === VITAMINS (10 products) ===
    {"sku": "MULTIV", "name": "Multivitamin (30 tabs)", "category": "Vitamins", "price": 150.00, "description": "Complete daily vitamin and mineral supplement.", "requires_prescription": False},
    {"sku": "IRON", "name": "Iron + Folic Acid", "category": "Vitamins", "price": 70.00, "description": "For anemia and pregnancy support.", "requires_prescription": False},
    {"sku": "VITD3", "name": "Vitamin D3 1000IU", "category": "Vitamins", "price": 120.00, "description": "For bone health and immunity.", "requires_prescription": False},
    {"sku": "CALCI", "name": "Calcium + D3", "category": "Vitamins", "price": 130.00, "description": "For strong bones and teeth.", "requires_prescription": False},
    {"sku": "OMEGA3", "name": "Omega-3 Fish Oil", "category": "Vitamins", "price": 200.00, "description": "Heart and brain health supplement.", "requires_prescription": False},
    {"sku": "VITB12", "name": "Vitamin B12 1000mcg", "category": "Vitamins", "price": 110.00, "description": "For energy and nervous system.", "requires_prescription": False},
    {"sku": "ZINC50", "name": "Zinc 50mg", "category": "Vitamins", "price": 85.00, "description": "Immune support and wound healing.", "requires_prescription": False},
    {"sku": "MAGNE", "name": "Magnesium 400mg", "category": "Vitamins", "price": 95.00, "description": "For muscles, nerves, and sleep.", "requires_prescription": False},
    {"sku": "BIOTIN", "name": "Biotin 5000mcg", "category": "Vitamins", "price": 140.00, "description": "For hair, skin, and nails.", "requires_prescription": False},
    {"sku": "VITA-E", "name": "Vitamin E 400IU", "category": "Vitamins", "price": 100.00, "description": "Antioxidant for skin health.", "requires_prescription": False},
    
    # === FIRST AID (10 products) ===
    {"sku": "BAND", "name": "Band-Aid (20 pack)", "category": "First Aid", "price": 45.00, "description": "Adhesive bandages for minor cuts.", "requires_prescription": False},
    {"sku": "BETAD", "name": "Betadine Solution 60ml", "category": "First Aid", "price": 85.00, "description": "Antiseptic for wound cleaning.", "requires_prescription": False},
    {"sku": "COTTON", "name": "Cotton Wool 100g", "category": "First Aid", "price": 35.00, "description": "Medical grade cotton wool.", "requires_prescription": False},
    {"sku": "GAUZE", "name": "Gauze Bandage Roll", "category": "First Aid", "price": 25.00, "description": "Sterile bandage for wound dressing.", "requires_prescription": False},
    {"sku": "ALCO", "name": "Alcohol Swabs (100)", "category": "First Aid", "price": 50.00, "description": "For cleaning skin before injections.", "requires_prescription": False},
    {"sku": "BURNC", "name": "Burn Cream 30g", "category": "First Aid", "price": 75.00, "description": "Soothing relief for minor burns.", "requires_prescription": False},
    {"sku": "FIRSTK", "name": "First Aid Kit", "category": "First Aid", "price": 250.00, "description": "Complete home first aid kit.", "requires_prescription": False},
    {"sku": "ELASTB", "name": "Elastic Bandage", "category": "First Aid", "price": 40.00, "description": "For sprains and strains support.", "requires_prescription": False},
    {"sku": "THERMT", "name": "Digital Thermometer", "category": "First Aid", "price": 150.00, "description": "Accurate temperature reading.", "requires_prescription": False},
    {"sku": "HANDSAN", "name": "Hand Sanitizer 500ml", "category": "First Aid", "price": 80.00, "description": "70% alcohol antibacterial gel.", "requires_prescription": False},
    
    # === SKIN CARE (10 products) ===
    {"sku": "HYDRO", "name": "Hydrocortisone Cream 1%", "category": "Skin Care", "price": 60.00, "description": "For eczema, rashes, and itching.", "requires_prescription": False},
    {"sku": "ANTIF", "name": "Antifungal Cream 30g", "category": "Skin Care", "price": 75.00, "description": "For athlete's foot and ringworm.", "requires_prescription": False},
    {"sku": "VASLN", "name": "Petroleum Jelly 100g", "category": "Skin Care", "price": 40.00, "description": "Moisturizing skin protectant.", "requires_prescription": False},
    {"sku": "ALOEV", "name": "Aloe Vera Gel 100ml", "category": "Skin Care", "price": 65.00, "description": "Soothing gel for sunburn and skin.", "requires_prescription": False},
    {"sku": "SUNSCR", "name": "Sunscreen SPF50", "category": "Skin Care", "price": 180.00, "description": "Broad spectrum UV protection.", "requires_prescription": False},
    {"sku": "ACNEC", "name": "Acne Cream 30g", "category": "Skin Care", "price": 90.00, "description": "For pimples and acne treatment.", "requires_prescription": False},
    {"sku": "LIPBAL", "name": "Lip Balm SPF15", "category": "Skin Care", "price": 35.00, "description": "Moisturizing lip protection.", "requires_prescription": False},
    {"sku": "CALALO", "name": "Calamine Lotion 100ml", "category": "Skin Care", "price": 55.00, "description": "For itchy skin and insect bites.", "requires_prescription": False},
    {"sku": "ANTIBA", "name": "Antibacterial Soap", "category": "Skin Care", "price": 45.00, "description": "Kills germs and bacteria.", "requires_prescription": False},
    {"sku": "MOISTL", "name": "Body Moisturizer 200ml", "category": "Skin Care", "price": 120.00, "description": "Deep moisturizing lotion.", "requires_prescription": False},
    
    # === DIABETES (8 products) ===
    {"sku": "METF500", "name": "Metformin 500mg", "category": "Diabetes", "price": 65.00, "description": "First-line treatment for type 2 diabetes.", "requires_prescription": True},
    {"sku": "METF850", "name": "Metformin 850mg", "category": "Diabetes", "price": 85.00, "description": "Higher dose for diabetes control.", "requires_prescription": True},
    {"sku": "GLIBEN5", "name": "Glibenclamide 5mg", "category": "Diabetes", "price": 55.00, "description": "Stimulates insulin production.", "requires_prescription": True},
    {"sku": "GLUCOM", "name": "Glucose Monitor Kit", "category": "Diabetes", "price": 450.00, "description": "Blood sugar testing device.", "requires_prescription": False},
    {"sku": "TESTSTR", "name": "Test Strips (50)", "category": "Diabetes", "price": 280.00, "description": "For glucose monitor.", "requires_prescription": False},
    {"sku": "INSULSYR", "name": "Insulin Syringes (100)", "category": "Diabetes", "price": 150.00, "description": "For insulin injection.", "requires_prescription": False},
    {"sku": "LANCETS", "name": "Lancets (100)", "category": "Diabetes", "price": 80.00, "description": "For blood sampling.", "requires_prescription": False},
    {"sku": "GLUCOTAB", "name": "Glucose Tablets", "category": "Diabetes", "price": 45.00, "description": "Fast-acting for low blood sugar.", "requires_prescription": False},
    
    # === BLOOD PRESSURE (8 products) ===
    {"sku": "AMLO5", "name": "Amlodipine 5mg", "category": "Blood Pressure", "price": 55.00, "description": "Calcium channel blocker for hypertension.", "requires_prescription": True},
    {"sku": "AMLO10", "name": "Amlodipine 10mg", "category": "Blood Pressure", "price": 75.00, "description": "Higher dose blood pressure control.", "requires_prescription": True},
    {"sku": "LISIN10", "name": "Lisinopril 10mg", "category": "Blood Pressure", "price": 60.00, "description": "ACE inhibitor for blood pressure.", "requires_prescription": True},
    {"sku": "LOSAR50", "name": "Losartan 50mg", "category": "Blood Pressure", "price": 70.00, "description": "ARB for hypertension and heart protection.", "requires_prescription": True},
    {"sku": "ATEN50", "name": "Atenolol 50mg", "category": "Blood Pressure", "price": 45.00, "description": "Beta blocker for heart and BP.", "requires_prescription": True},
    {"sku": "HYDRO25", "name": "Hydrochlorothiazide 25mg", "category": "Blood Pressure", "price": 40.00, "description": "Diuretic for blood pressure.", "requires_prescription": True},
    {"sku": "BPMONIT", "name": "BP Monitor Digital", "category": "Blood Pressure", "price": 650.00, "description": "Home blood pressure monitor.", "requires_prescription": False},
    {"sku": "PROPRA40", "name": "Propranolol 40mg", "category": "Blood Pressure", "price": 50.00, "description": "Beta blocker for BP and anxiety.", "requires_prescription": True},
    
    # === CHOLESTEROL (6 products) ===
    {"sku": "ATOR10", "name": "Atorvastatin 10mg", "category": "Cholesterol", "price": 90.00, "description": "Statin for cholesterol management.", "requires_prescription": True},
    {"sku": "ATOR20", "name": "Atorvastatin 20mg", "category": "Cholesterol", "price": 120.00, "description": "Higher dose cholesterol control.", "requires_prescription": True},
    {"sku": "SIMVA20", "name": "Simvastatin 20mg", "category": "Cholesterol", "price": 85.00, "description": "Lowers LDL cholesterol.", "requires_prescription": True},
    {"sku": "ROSUV10", "name": "Rosuvastatin 10mg", "category": "Cholesterol", "price": 130.00, "description": "Powerful statin medication.", "requires_prescription": True},
    {"sku": "EZET10", "name": "Ezetimibe 10mg", "category": "Cholesterol", "price": 150.00, "description": "Cholesterol absorption inhibitor.", "requires_prescription": True},
    {"sku": "FENOF160", "name": "Fenofibrate 160mg", "category": "Cholesterol", "price": 110.00, "description": "For triglycerides and cholesterol.", "requires_prescription": True},
]


def add_products():
    """Add all products to database."""
    cfg = load_config()
    engine, Session = create_engine_and_session(cfg.database_url)
    Base.metadata.create_all(bind=engine)
    
    session = Session()
    added = 0
    updated = 0
    
    try:
        for p in PRODUCTS:
            existing = session.query(Product).filter_by(sku=p["sku"]).first()
            if existing:
                existing.name = p["name"]
                existing.category = p["category"]
                existing.price = p["price"]
                existing.description = p.get("description")
                existing.requires_prescription = p.get("requires_prescription", False)
                updated += 1
            else:
                product = Product(
                    sku=p["sku"],
                    name=p["name"],
                    category=p["category"],
                    price=p["price"],
                    currency="ETB",
                    in_stock=True,
                    requires_prescription=p.get("requires_prescription", False),
                    description=p.get("description"),
                )
                session.add(product)
                added += 1
        
        session.commit()
        
        print("\n📦 PRODUCT CATALOG SUMMARY")
        print("=" * 50)
        categories = session.query(Product.category).distinct().all()
        for (cat,) in sorted(categories):
            count = session.query(Product).filter_by(category=cat).count()
            print(f"  {cat}: {count} products")
        print("=" * 50)
        print(f"✅ Added: {added} new products")
        print(f"🔄 Updated: {updated} existing products")
        print(f"📦 Total: {session.query(Product).count()} products")
        
    except Exception as e:
        session.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    add_products()
