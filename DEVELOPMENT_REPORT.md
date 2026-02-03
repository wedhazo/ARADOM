# Aradom Pharmacy Telegram Bot - Development Report

## Project Information
- **Project Name:** አርዓዶም ፋርማሲ (Aradom Pharmacy) Telegram Bot
- **Development Date:** February 1, 2026
- **Project Path:** /home/kironix/Music/Aradom
- **Bot Username:** @AradomPharmacyBot
- **Bot Token:** 8470237178:AAEsCayu-LALRZ7mGHIyFGoPYMeDfjayITU
- **Admin Telegram ID:** 411431173
- **Admin Username:** @AdwaHospital

## Technology Stack
- Python 3.13
- python-telegram-bot 21.0
- SQLAlchemy 2.0.46
- SQLite Database
- python-dotenv for configuration

## Problems Encountered and Solutions

### Problem 1: Bot Only Responded to /start Command
The initial minimal bot (minimal/bot.py) only showed "Welcome to አርዓዶም ፋርማሲ 🏪" when user sent /start, but showed "?" for any other message. This happened because there was no fallback message handler to process unknown commands and messages.

**Solution:** Added a MessageHandler with filters.TEXT to catch all text messages and respond with a helpful menu showing available options.

### Problem 2: Python 3.13 Incompatibility
When trying to run the full bot with python-telegram-bot version 20.6, the application crashed with ImportError because the imghdr module was removed in Python 3.13.

**Solution:** Upgraded python-telegram-bot from version 20.6 to version 21.0 which supports Python 3.13. Created a fresh virtual environment at /home/kironix/Music/Aradom/venv with all correct dependencies.

### Problem 3: SQLAlchemy DetachedInstanceError
When users clicked on product categories in the catalog, they saw "Error loading products" message. The error log showed "Instance <Product> is not bound to a Session; attribute refresh operation cannot proceed". This happened because product objects were being accessed after the database session was closed.

**Solution:** Refactored the _render_category function in app/handlers/catalog.py to keep all product attribute access (name, price, in_stock, requires_prescription) inside the "with get_session()" context manager block, ensuring the session remains open while reading product data.

## Features Implemented

### 1. Admin Registration System
- Command: /register_admin aradom2026
- Password-protected admin registration
- Admin IDs stored in .env file
- Admin-only commands like /broadcast

### 2. Product Catalog System
Added 92 pharmaceutical products across 10 categories:

**Antibiotics (10 products):** Amoxicillin 500mg (85 ETB), Azithromycin 250mg (120 ETB), Ciprofloxacin 500mg (95 ETB), Metronidazole 400mg (55 ETB), Doxycycline 100mg (75 ETB), Cephalexin 500mg (90 ETB), Erythromycin 500mg (65 ETB), Augmentin 625mg (150 ETB), Cefixime 200mg (110 ETB), Clarithromycin 500mg (130 ETB). All require prescription.

**Pain Relief (10 products):** Paracetamol 500mg (25 ETB), Ibuprofen 400mg (35 ETB), Aspirin 100mg (20 ETB), Diclofenac 50mg (45 ETB), Tramadol 50mg (80 ETB), Naproxen 500mg (50 ETB), Meloxicam 15mg (55 ETB), Paracetamol + Codeine (65 ETB), Voltaren Gel 50g (120 ETB), Muscle Relaxant (70 ETB). Mixed prescription requirements.

**Cold & Flu (10 products):** Vicks VapoRub 50g (75 ETB), Cold & Flu Capsules (40 ETB), Cough Syrup 100ml (65 ETB), Vitamin C 1000mg (55 ETB), Decongestant Tablets (35 ETB), Nasal Spray 15ml (85 ETB), Throat Lozenges (45 ETB), Sinus Relief Tablets (50 ETB), Mucolytic Syrup 100ml (70 ETB), Antihistamine Tablets (40 ETB). No prescription required.

**Digestive (10 products):** Omeprazole 20mg (80 ETB), Antacid Tablets (30 ETB), ORS Sachets (50 ETB), Loperamide 2mg (35 ETB), Ranitidine 150mg (45 ETB), Probiotic Capsules (180 ETB), Laxative Tablets (40 ETB), Buscopan 10mg (60 ETB), Eno Fruit Salt (25 ETB), Metoclopramide 10mg (50 ETB). Mixed prescription requirements.

**Vitamins (10 products):** Multivitamin (150 ETB), Iron + Folic Acid (70 ETB), Vitamin D3 1000IU (120 ETB), Calcium + D3 (130 ETB), Omega-3 Fish Oil (200 ETB), Vitamin B12 1000mcg (110 ETB), Zinc 50mg (85 ETB), Magnesium 400mg (95 ETB), Biotin 5000mcg (140 ETB), Vitamin E 400IU (100 ETB). No prescription required.

**First Aid (10 products):** Band-Aid 20 pack (45 ETB), Betadine Solution 60ml (85 ETB), Cotton Wool 100g (35 ETB), Gauze Bandage Roll (25 ETB), Alcohol Swabs 100 (50 ETB), Burn Cream 30g (75 ETB), First Aid Kit (250 ETB), Elastic Bandage (40 ETB), Digital Thermometer (150 ETB), Hand Sanitizer 500ml (80 ETB). No prescription required.

**Skin Care (10 products):** Hydrocortisone Cream 1% (60 ETB), Antifungal Cream 30g (75 ETB), Petroleum Jelly 100g (40 ETB), Aloe Vera Gel 100ml (65 ETB), Sunscreen SPF50 (180 ETB), Acne Cream 30g (90 ETB), Lip Balm SPF15 (35 ETB), Calamine Lotion 100ml (55 ETB), Antibacterial Soap (45 ETB), Body Moisturizer 200ml (120 ETB). No prescription required.

**Diabetes (8 products):** Metformin 500mg (65 ETB), Metformin 850mg (85 ETB), Glibenclamide 5mg (55 ETB), Glucose Monitor Kit (450 ETB), Test Strips 50 (280 ETB), Insulin Syringes 100 (150 ETB), Lancets 100 (80 ETB), Glucose Tablets (45 ETB). Medications require prescription.

**Blood Pressure (8 products):** Amlodipine 5mg (55 ETB), Amlodipine 10mg (75 ETB), Lisinopril 10mg (60 ETB), Losartan 50mg (70 ETB), Atenolol 50mg (45 ETB), Hydrochlorothiazide 25mg (40 ETB), BP Monitor Digital (650 ETB), Propranolol 40mg (50 ETB). Medications require prescription.

**Cholesterol (6 products):** Atorvastatin 10mg (90 ETB), Atorvastatin 20mg (120 ETB), Simvastatin 20mg (85 ETB), Rosuvastatin 10mg (130 ETB), Ezetimibe 10mg (150 ETB), Fenofibrate 160mg (110 ETB). All require prescription.

### 3. Catalog Display Features
- Stock status indicators: ✅ for in stock, ❌ for out of stock
- Prescription indicator: 💊 for products requiring prescription
- Prices displayed in Ethiopian Birr (ETB)
- Pagination with Previous/Next navigation buttons
- Product detail view with full description
- Alternative product suggestions for out-of-stock items

### 4. Support System
- Phone number: +251 91 475 9738
- Support ticket submission
- Contact information display

### 5. Channel Subscription Feature (Prepared but Disabled)
- CHANNEL_USERNAME setting in .env file (currently empty to disable)
- Subscription verification handler
- Broadcast command for admins: /broadcast <message>
- Ready to enable when Telegram channel is created

## Files Created

### .env
Configuration file containing BOT_TOKEN, DATABASE_URL (sqlite:///aradom.db), PHARMACY_NAME (አርዓዶም ፋርማሲ), SUPPORT_PHONE (+251914759738), CHANNEL_USERNAME (empty), ADMIN_IDS (411431173).

### add_products.py
Python script to populate the database with 92 pharmaceutical products. Contains PRODUCTS list with dictionaries for each product including sku, name, category, price, description, and requires_prescription fields. Running this script adds or updates all products in the SQLite database.

### app/handlers/channel.py
New handler module for channel subscription features. Contains check_subscription function to verify user membership, admin_broadcast function for sending messages to all users, and subscription_required decorator for protecting handlers.

## Files Modified

### app/config.py
Added python-dotenv import and load_dotenv() call to load environment variables from .env file.

### app/handlers/catalog.py
Fixed _render_category function by moving all product attribute access inside the database session context. Improved product display with stock icons, prescription icons, and price formatting.

### app/handlers/start.py
Added channel subscription check integration (currently disabled via empty CHANNEL_USERNAME).

### app/main.py
Added broadcast command handler registration and subscription callback handler.

### app/utils/texts.py
Updated support_title() and support_received_text() functions to include the pharmacy phone number.

### requirements.txt
Updated python-telegram-bot version from 20.6 to 21.0 for Python 3.13 compatibility.

## Database Structure

### Products Table
- id: Integer, Primary Key, Auto-increment
- sku: String, Unique product identifier
- name: String, Product display name
- category: String, Product category
- price: Float, Price in ETB
- currency: String, Default "ETB"
- in_stock: Boolean, Stock availability
- requires_prescription: Boolean, Prescription requirement
- description: Text, Product description

### Users Table
- id: Integer, Primary Key
- telegram_id: Integer, Unique Telegram user ID
- username: String, Telegram username
- is_admin: Boolean, Admin status
- created_at: DateTime, Registration timestamp

## Running Instructions

### Start the Bot
```
cd /home/kironix/Music/Aradom
source venv/bin/activate
python -m app.main
```

### Add or Update Products
```
cd /home/kironix/Music/Aradom
source venv/bin/activate
python add_products.py
```

### Enable Channel Subscription
1. Create a Telegram channel
2. Add the bot as admin to the channel
3. Edit .env file and set CHANNEL_USERNAME=@YourChannelUsername
4. Restart the bot

## Bot Commands

### User Commands
- /start - Show welcome message and main menu

### Admin Commands
- /register_admin aradom2026 - Register as admin (password protected)
- /broadcast <message> - Send message to all registered users

## Menu Options
- 📦 Catalog - Browse products by category
- 🔍 Search - Search for specific products
- 🛒 Order - Place an order
- 🔁 Refill - Request prescription refill
- 💊 Pharmacist - Ask pharmacist questions
- 📞 Support - Contact support with phone number

## Summary
This development session transformed a basic Telegram bot that only responded to /start into a fully functional pharmacy management system. The main challenges were Python version compatibility and SQLAlchemy session management, both of which were resolved. The bot now has 92 products across 10 categories with proper stock tracking, prescription requirements, and Ethiopian Birr pricing. Admin features and channel subscription capability are ready for use.
