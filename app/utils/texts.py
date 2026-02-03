from __future__ import annotations

from app.utils.validators import sanitize_text


DISCLAIMER = "General information only, not medical advice."


def with_disclaimer(text: str) -> str:
    return f"{text}\n\n{DISCLAIMER}"


def welcome_text(pharmacy_name: str) -> str:
    return with_disclaimer(
        f"Welcome to {sanitize_text(pharmacy_name)} 💊\n"
        "How can we help you today?"
    )


def menu_title(pharmacy_name: str) -> str:
    return with_disclaimer(f"{sanitize_text(pharmacy_name)} — Main Menu ✅")


def browse_title() -> str:
    return with_disclaimer("Browse Products 🛒")


def search_title() -> str:
    return with_disclaimer("Search Product 🔎")


def order_title() -> str:
    return "Place Order 📦"


def delivery_title() -> str:
    return with_disclaimer("Delivery / Pickup 🚚🧾")


def refill_title() -> str:
    return "Refill Request 🧾💊⚠️"


def pharmacist_title() -> str:
    return "Ask Pharmacist 🧑‍⚕️💬"


def hours_title() -> str:
    return with_disclaimer("Hours & Location 🕒📍")


def support_title() -> str:
    return with_disclaimer(
        "Contact Support ☎️🧾\n\n"
        "📞 Phone: +251 91 475 9738\n"
        "⏰ Available: Mon-Sun 8AM-9PM"
    )


def use_menu_text() -> str:
    return with_disclaimer("Please use the menu buttons ✅")


def private_chat_only_text() -> str:
    return with_disclaimer("Please use the bot in a private chat only ⚠️")


def error_text() -> str:
    return with_disclaimer("Sorry, something went wrong. Please try again later ✅")


def order_start_prompt() -> str:
    return with_disclaimer(f"{order_title()}\n\nType the product name to start 🛒")


def no_products_found_text() -> str:
    return with_disclaimer("No products found ✅")


def search_results_text() -> str:
    return with_disclaimer("Search results 🔎")


def category_page_text(category: str, page: int, total_pages: int) -> str:
    return with_disclaimer(f"{sanitize_text(category)} — Page {page}/{total_pages}")


def delivery_info_text() -> str:
    return with_disclaimer(
        "Delivery 🚚 or Pickup 🧾\n\nChoose delivery for address-based service, or pickup to collect at the pharmacy."
    )


def hours_location_text() -> str:
    return with_disclaimer("Hours 🕒\nMon-Sun: 8:00 AM – 9:00 PM\n\nLocation 📍\nAdd your address here.")


def product_card(
    name: str,
    price: float,
    currency: str,
    in_stock: bool,
    requires_prescription: bool,
    description: str | None,
) -> str:
    stock = "In stock ✅" if in_stock else "Out of stock ❌"
    rx = "Required ⚠️" if requires_prescription else "Not required ✅"
    desc = sanitize_text(description or "")
    return with_disclaimer(
        f"{sanitize_text(name)} 💊\n"
        f"Price: {price:.2f} {sanitize_text(currency)} 💰\n"
        f"Stock: {stock}\n"
        f"Prescription: {rx}\n\n"
        f"{desc}".strip()
    )


def alternatives_text() -> str:
    return "Out of stock. Here are alternatives 📦"


def alternatives_message(items_text: str) -> str:
    return with_disclaimer(f"{alternatives_text()}\n{items_text}")


def qty_prompt() -> str:
    return with_disclaimer("Enter quantity (1-99) 📦")


def delivery_prompt() -> str:
    return with_disclaimer("Choose delivery or pickup 🚚🧾")


def address_prompt() -> str:
    return with_disclaimer("Please enter delivery address 📍")


def phone_prompt() -> str:
    return with_disclaimer("Please share or type phone number 📞")


def order_summary_text(summary: str) -> str:
    return with_disclaimer(f"Order Summary ✅\n\n{sanitize_text(summary)}")


def order_summary_content(
    product_name: str,
    quantity: int,
    price: float,
    currency: str,
    delivery: str,
    address: str,
    phone: str,
) -> str:
    return (
        f"Product: {sanitize_text(product_name)}\n"
        f"Quantity: {quantity}\n"
        f"Price: {price:.2f} {sanitize_text(currency)}\n"
        f"Delivery: {sanitize_text(delivery)}\n"
        f"Address: {sanitize_text(address)}\n"
        f"Phone: {sanitize_text(phone)}"
    )


def location_address(lat: float, lon: float) -> str:
    return f"Location: {lat},{lon}"


def order_confirmed_text() -> str:
    return with_disclaimer("Order received ✅ We will confirm shortly.")


def order_cancelled_text() -> str:
    return with_disclaimer("Order cancelled ✅")


def order_not_found_text() -> str:
    return with_disclaimer("Order not found ❌")


def not_authorized_text() -> str:
    return with_disclaimer("Not authorized ⚠️")


def order_updated_text(status: str) -> str:
    return with_disclaimer(f"Updated to {sanitize_text(status)} ✅")


def rx_required_text() -> str:
    return with_disclaimer(
        "This item requires a prescription ⚠️\n"
        "Please submit a refill request.\n"
    )


def refill_disclaimer_text() -> str:
    return with_disclaimer(
        "Refill requests require a valid prescription ⚠️\n"
    )


def refill_med_prompt() -> str:
    return with_disclaimer("Medication name + strength (optional)")


def refill_med_invalid_text() -> str:
    return with_disclaimer("Please enter medication name ✅")


def refill_qty_prompt() -> str:
    return with_disclaimer("Quantity (1-99) 📦")


def refill_qty_invalid_text() -> str:
    return with_disclaimer("Quantity (1-99) 📦")


def refill_upload_prompt() -> str:
    return with_disclaimer("Upload prescription photo or old label 📷")


def refill_upload_invalid_text() -> str:
    return with_disclaimer("Please upload a photo or document ✅")


def refill_patient_prompt() -> str:
    return with_disclaimer("Patient name")


def refill_patient_invalid_text() -> str:
    return with_disclaimer("Please enter patient name ✅")


def refill_phone_prompt() -> str:
    return with_disclaimer("Phone number 📞")


def refill_phone_invalid_text() -> str:
    return with_disclaimer("Phone number 📞")


def refill_delivery_prompt() -> str:
    return with_disclaimer("Delivery or Pickup? 🚚🧾")


def refill_confirm_text(summary: str) -> str:
    return with_disclaimer(f"Confirm refill request ✅\n\n{sanitize_text(summary)}")


def refill_summary_content(med: str, qty: int, patient: str, phone: str, delivery: str) -> str:
    return (
        f"Medication: {sanitize_text(med)}\n"
        f"Quantity: {qty}\n"
        f"Patient: {sanitize_text(patient)}\n"
        f"Phone: {sanitize_text(phone)}\n"
        f"Delivery: {sanitize_text(delivery)}"
    )


def refill_cancelled_text() -> str:
    return with_disclaimer("Request cancelled ✅")


def refill_received_text() -> str:
    return with_disclaimer("Request received ✅ A pharmacist will confirm shortly.")


def pharmacist_disclaimer_text() -> str:
    return with_disclaimer("Consult a doctor/pharmacist for personalized guidance.")


def pharmacist_received_text() -> str:
    return with_disclaimer("Thanks ✅ A pharmacist will reply soon.")


def pharmacist_question_prompt() -> str:
    return with_disclaimer("Type your question (optional) 🧑‍⚕️")


def faq_answer(key: str) -> str:
    answers = {
        "PAIN": "OTC pain relief basics: follow label directions, avoid double dosing, and ask a pharmacist if unsure.",
        "COLD": "Cold/flu tips: rest, fluids, and consider OTC symptom relief as directed.",
        "ALLERGY": "Allergy tips: avoid triggers when possible and use OTC options as directed.",
        "VITAMINS": "Vitamins: choose based on general dietary needs and avoid excessive doses.",
        "SIDE_EFFECTS": "Side effects: stop use and seek help if you have severe reactions.",
    }
    return answers.get(key, "")


def rate_limit_text() -> str:
    return with_disclaimer("Too many requests. Please try later ⚠️")


def support_received_text() -> str:
    return with_disclaimer(
        "Support ticket received ✅ We'll respond soon.\n\n"
        "For urgent matters, call us:\n"
        "📞 +251 91 475 9738"
    )


def support_issue_prompt() -> str:
    return with_disclaimer("Describe your issue 📝")


def support_attachment_prompt() -> str:
    return with_disclaimer("Optional: send a photo or document, or type 'skip' ✅")


def admin_new_order_text(order_id: int, summary: str) -> str:
    return f"New order #{order_id} 📦\n\n{sanitize_text(summary)}"


def admin_rx_attempt_text(product_name: str) -> str:
    return f"User attempted to order prescription item: {sanitize_text(product_name)} ⚠️"


def admin_new_refill_text(summary: str) -> str:
    return f"New refill request 🧾\n\n{sanitize_text(summary)}"


def admin_new_question_text(summary: str) -> str:
    return f"New pharmacist question 🧑‍⚕️\n\n{sanitize_text(summary)}"


def admin_new_support_text(summary: str) -> str:
    return f"New support ticket ☎️\n\n{sanitize_text(summary)}"


def status_update_text(status: str) -> str:
    return with_disclaimer(f"Order status update ✅\nStatus: {sanitize_text(status)}")
